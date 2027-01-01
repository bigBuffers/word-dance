"""Authorization and isolation for the dashboard, companion and optional client measurements."""
from __future__ import annotations

import sqlite3

from wd import schemas, security
from wd.clock import to_iso
from wd.deps import SESSION_COOKIE
from wd.routers import listen_export
from wd.services import usage


def session(client, conn, clock, name, *, role="user", onboarded=True):
    now = clock.now_utc()
    uid = security.create_user(conn, username=name, password_hash="unused", password_set_at=to_iso(now), now=now, role=role)
    if onboarded:
        conn.execute("UPDATE users SET onboarding_state='done' WHERE id=?", (uid,))
    token = security.create_session(conn, uid, now, session_days=30)
    client.cookies.clear()
    client.cookies.set(SESSION_COOKIE, token)
    return uid


def test_account_permissions(client, conn, frozen_clock):
    body = {"user_id": 1, "large_words": False, "standalone": True}
    assert client.get("/api/admin/operations").status_code == 401
    assert client.get("/api/companion").status_code == 401
    assert client.post("/api/usage", json=body).status_code == 401
    uid = session(client, conn, frozen_clock, "pending", onboarded=False)
    assert client.get("/api/admin/operations").status_code == 403
    assert client.get("/api/companion").status_code == 409
    assert client.post("/api/usage", json={**body, "user_id": uid}).status_code == 409


def test_measurement_validation_and_admin_report(client, conn, frozen_clock):
    uid = session(client, conn, frozen_clock, "learner")
    body = {"user_id": uid, "large_words": True, "standalone": True, "listening_seconds": 60}
    assert client.get("/api/admin/operations").status_code == 403
    assert client.post("/api/usage", json={**body, "user_id": uid + 1}).status_code == 403
    for invalid in (-1, 61, "1", 2.5, True):
        assert client.post("/api/usage", json={**body, "listening_seconds": invalid}).status_code == 400
    for extra in ({"download": True}, {"word": "sensitive"}, {"standalone": 1}):
        assert client.post("/api/usage", json={**body, **extra}).status_code == 400
    assert client.post("/api/usage", json=body).status_code == 204
    assert client.post("/api/usage", json={**body, "listening_seconds": 0, "large_words": False}).status_code == 204

    session(client, conn, frozen_clock, "manager", role="admin")
    resp = client.get("/api/admin/operations")
    assert resp.status_code == 200, resp.text
    report = resp.json()
    assert set(report) == set(schemas.OperationsReport.model_fields)
    assert set(report["health"]) == set(schemas.SitePerformance.model_fields)
    assert len(report["trend"]) == 14 and report["registrations"] == 2
    assert report["features"] == dict(observed=1, large_words=0, standalone=1, listeners=1,
                                      listening_seconds=60, downloads=0, dance_enabled=2, dance_total=2)


def test_companion_cannot_read_someone_elses_history(client, conn, frozen_clock):
    owner = session(client, conn, frozen_clock, "owner")
    conn.execute("INSERT INTO daily_stats(user_id,local_date,graded,study_ms) VALUES (?,'2026-10-14',5,4000)", (owner,))
    response = client.get("/api/companion")
    assert response.status_code == 200
    report = response.json()
    assert set(report) == set(schemas.CompanionReport.model_fields)
    assert len(report["trend"]) == 7
    assert report["current"]["graded"] == 5 and report["previous"]["graded"] == 0
    session(client, conn, frozen_clock, "other")
    other = client.get("/api/companion", params={"user_id": owner})
    assert other.status_code == 200
    assert other.json()["current"]["graded"] == other.json()["streak_days"] == 0


def test_count_only_successful_downloads_and_survive_measurement_errors(client, conn, app, frozen_clock, monkeypatch):
    uid = session(client, conn, frozen_clock, "reader")
    opts = schemas.ListenExportOptions(source="today", assigned_only=False, start=1, start_word_id=1,
                                       minutes=30, zh=True, sentence=False, loop=True)
    info = schemas.ListenExport(id="example", options=opts, state="ready", count=1, seconds=10, size=4, missing_at=None)
    exports = app.state.listen_exports
    exports.jobs[uid] = listen_export.Job(info, None, listen_export._voice(app.state.settings), to_iso(frozen_clock.now_utc()), b"body")
    assert client.get("/api/listen/export/not-a-file").status_code == 404
    resp = client.get("/api/listen/export/example")
    assert resp.status_code == 200 and resp.content == b"body"
    assert usage.report(conn, to_iso(frozen_clock.now_utc()))["downloads"] == 1

    def unavailable(*args, **kwargs):
        raise sqlite3.OperationalError("storage offline")

    monkeypatch.setattr(usage, "record", unavailable)
    resp = client.get("/api/listen/export/example")
    assert resp.status_code == 200 and resp.content == b"body"

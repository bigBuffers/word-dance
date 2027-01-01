"""Per-day usage buckets retain no event timeline or stale account attribution."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest

from wd import db, family
from wd.services import usage

NOW = "2026-10-14T02:00:00Z"


def account(conn, uid, *, dance="full", created="2026-09-02T00:00:00Z"):
    conn.execute("INSERT INTO users(id,username,created_at,password_hash) VALUES (?, ?, ?, 'secret')",
                 (uid, f'person{uid}', created))
    conn.execute("INSERT INTO user_settings(user_id, dance_mode) VALUES (?, ?)", (uid, dance))
    return dict(id=uid, created_at=created)


def test_window_latest_state_and_no_access_timeline(conn):
    a, b, c = account(conn, 1), account(conn, 2, dance="off"), account(conn, 3, dance="form_only")
    usage.record(conn, a, "2026-10-07T15:59:59Z", listening_seconds=42, download=True)
    usage.record(conn, a, "2026-10-07T16:00:00Z", large_words=True, standalone=True, listening_seconds=23)
    usage.record(conn, a, NOW, large_words=False, standalone=False, listening_seconds=60, download=True)
    usage.record(conn, a, NOW, listening_seconds=3)
    usage.record(conn, b, NOW, large_words=True, standalone=False)
    usage.record(conn, c, NOW, download=True)
    assert usage.report(conn, NOW) == dict(observed=2, large_words=1, standalone=1, listeners=1,
                                          listening_seconds=86, downloads=2, dance_enabled=2, dance_total=3)
    rows = [tuple(r) for r in conn.execute("SELECT key,value,updated_at FROM kv WHERE key GLOB 'usage:*'")]
    assert len(rows) == 5
    assert all(t.endswith("T16:00:00Z") for _, _, t in rows)
    assert "secret" not in str(rows) and "person" not in str(rows) and NOW not in str(rows)


def test_retention_and_delete_recreate_same_second(conn):
    a, b = account(conn, 1), account(conn, 11)
    db.kv_set(conn, "unrelated", "preserve")
    usage.record(conn, a, "2026-09-14T15:59:59Z", standalone=True)
    usage.record(conn, a, "2026-09-14T16:00:00Z", standalone=False)
    usage.record(conn, a, NOW, listening_seconds=60, large_words=True)
    usage.record(conn, b, NOW, standalone=True)
    assert conn.execute("SELECT count(*) FROM kv WHERE key GLOB 'usage:*'").fetchone()[0] == 3
    conn.execute("INSERT INTO auth_throttle(key, window_start, count) VALUES ('usage:1',?,1)", (NOW,))
    with db.tx(conn):
        family.delete_user_rows(conn, 1, NOW)
    assert not conn.execute("SELECT 1 FROM kv WHERE key GLOB 'usage:*:1'").fetchone()
    assert not conn.execute("SELECT 1 FROM auth_throttle WHERE key = 'usage:1'").fetchone()
    usage.record(conn, a, NOW, download=True)  # completed after deletion
    account(conn, 1)
    summary = usage.report(conn, NOW)
    assert summary["observed"] == summary["standalone"] == 1
    assert summary["downloads"] == summary["listeners"] == summary["listening_seconds"] == 0
    assert db.kv_get(conn, "unrelated") == "preserve"


def test_old_generation_and_untrusted_values_never_count(conn):
    a = account(conn, 1)
    usage.record(conn, a, NOW, listening_seconds=1, download=True)
    conn.execute("DELETE FROM users WHERE id=1")
    other = account(conn, 1, created="2026-10-14T01:00:00Z")
    usage.record(conn, a, NOW, download=True)
    assert usage.report(conn, NOW)["downloads"] == 0
    for invalid in (-1, 61, True, 0.4, "10"):
        with pytest.raises(ValueError):
            usage.record(conn, other, NOW, listening_seconds=invalid)
    with pytest.raises(ValueError):
        usage.record(conn, other, NOW, standalone=1)
    usage.record(conn, other, NOW, listening_seconds=4)
    assert usage.report(conn, NOW)["listening_seconds"] == 4


def test_increments_are_serialized_across_request_connections(conn, connect):
    a = account(conn, 1)
    def add(_):
        with closing(connect()) as request_conn:
            usage.record(request_conn, a, NOW, listening_seconds=2, download=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(add, range(30)))
    totals = usage.report(conn, NOW)
    assert totals["listeners"] == 1 and totals["listening_seconds"] == 60 and totals["downloads"] == 30

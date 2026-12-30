"""会员 for the viewer — GET /api/membership (135) and POST /api/membership/redeem (136) through the TestClient with a frozen clock
(API.md 135 / 136, wd/routers/membership.py): the neutral answer while the feature is off, the standing per kind of viewer and
who is shown a price, every refusal of 136 in its order, the spellings a code is read in, the failures-only window, one consumer
per code under a race, the consent record, and the cap that leaves a code unused."""

from __future__ import annotations

import json
import logging
import secrets
import threading
from contextlib import contextmanager
from dataclasses import replace
from datetime import timedelta
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from test_today_flow import FAR, START, as_user, make_user, q1, qrows, run
from wd import schemas
from wd.deps import hash_token
from wd.main import create_app

NEUTRAL = {"enabled": False, "member": False, "until": None, "via": None, "can_redeem": False, "blocked": None, "listen_sources": [], "listen_preview": 0, "plans": [], "contact": "", "events": [], "warnings": []}
PLANS = [{"days": 30, "price": "15"}, {"days": 90, "price": "38"}]
CONTACT = "加微信 wd-admin 领取兑换码"
END_30 = "2026-11-13T16:00:00Z"  # START (09:00 on 10-14 in Shanghai) + 30 days, rounded up to the end of 11-13 there
UNKNOWN = "ZZZZ-ZZZZ-ZZZZ-ZZZZ"  # well-formed, never made


# -------------------------------------------------------------------------------------------- helpers
@contextmanager
def member_site(settings, frozen_clock, **overrides) -> Iterator[TestClient]:
    """A running app with 会员 switched on (plus ``overrides`` of the settings) and a client that carries ``X-WD-Request: 1`` — the
    environment of the ``client`` fixture has the feature off, and setting it inside a test body would be too late."""
    frozen_clock.set(START)
    app = create_app(replace(settings, membership_enabled=True, **overrides), clock=frozen_clock, configure_logs=False)
    with TestClient(app, base_url="http://testserver") as c:
        c.headers["X-WD-Request"] = "1"
        yield c


def another(client: TestClient) -> TestClient:
    """Another browser on the same running app."""
    c = TestClient(client.app, base_url="http://testserver")
    c.headers["X-WD-Request"] = "1"
    return c


def person(settings, username: str, *, role: str = "user", kind: str = "learner", age_band: str | None = None, guardian: int | None = None, **cols) -> tuple[int, str]:
    """``make_user`` plus what tells the viewer kinds apart: role, account_kind, age_band, guardian_user_id."""
    uid, token = make_user(settings, username, **cols)
    run(settings, "UPDATE users SET role = ?, account_kind = ?, age_band = ?, guardian_user_id = ? WHERE id = ?", (role, kind, age_band, guardian, uid))
    return uid, token


def switched_session(settings, child_id: int, guardian_id: int) -> str:
    """A session of the child that its guardian opened by switching into it (``sessions.actor_user_id``, API.md 104)."""
    token = secrets.token_urlsafe(32)
    run(settings, "INSERT INTO sessions(token_hash, user_id, expires_at, actor_user_id) VALUES (?, ?, ?, ?)", (hash_token(token), child_id, FAR, guardian_id))
    return token


def error(r) -> str:
    return r.json()["error"]["code"]


def make_codes(client: TestClient, admin_token: str, n: int = 1, days: int = 30, **extra) -> list[str]:
    as_user(client, admin_token)
    r = client.post("/api/admin/member-codes", json={"count": n, "days": days, **extra})
    assert r.status_code == 201, r.text
    return r.json()["codes"]


def redeem(client: TestClient, code: str, **body):
    return client.post("/api/membership/redeem", json={"code": code, "adult_declared": True, **body})


def mine(client: TestClient) -> dict:
    r = client.get("/api/membership")
    assert r.status_code == 200, r.text
    schemas.Membership.model_validate(r.json())
    return r.json()


def failures(settings, uid: int) -> int:
    rows = qrows(settings, "SELECT count FROM auth_throttle WHERE key = ?", (f"member_redeem:user:{uid}",))
    return int(rows[0]["count"]) if rows else 0


def code_rows(settings) -> list[dict]:
    return qrows(settings, "SELECT id, tail, redeemed_by, redeemed_at, voided_at FROM member_codes ORDER BY id")


@pytest.fixture
def member_client(settings, frozen_clock) -> Iterator[TestClient]:
    with member_site(settings, frozen_clock) as c:
        yield c


@pytest.fixture
def selling_client(settings, frozen_clock) -> Iterator[TestClient]:
    """会员 on with a price list — what an adult is offered and nobody else must see."""
    with member_site(settings, frozen_clock, member_plans=("30:15", "90:38"), member_contact=CONTACT, audio_provider="say") as c:
        yield c


@pytest.fixture
def people(member_client: TestClient, settings) -> dict:
    """An admin, two adults and a guardian with a child (own-device session and a session the guardian switched into)."""
    root, root_t = person(settings, "root", role="admin")
    alice, alice_t = person(settings, "alice", age_band="adult")
    bob, bob_t = person(settings, "bob", age_band="adult")
    mum, mum_t = person(settings, "mum", kind="guardian", age_band="adult")
    kid, kid_t = person(settings, "kid", age_band="u14", guardian=mum)
    return {"root": root, "root_t": root_t, "alice": alice, "alice_t": alice_t, "bob": bob, "bob_t": bob_t, "mum": mum, "mum_t": mum_t, "kid": kid, "kid_t": kid_t, "kid_switched_t": switched_session(settings, kid, mum)}


# ---------------------------------------------------------------------------------- the feature is off
def test_while_the_feature_is_off_135_is_neutral_and_136_answers_409(client: TestClient, settings, frozen_clock):
    frozen_clock.set(START)
    assert client.get("/api/membership").status_code == 401 and error(client.post("/api/membership/redeem", json={})) == "unauthorized"
    _, adult_t = person(settings, "alice", age_band="adult")
    _, root_t = person(settings, "root", role="admin")
    kid, kid_t = person(settings, "kid", age_band="u14", guardian=q1(settings, "SELECT id FROM users WHERE username = 'alice'"))
    for token in (adult_t, root_t, kid_t):
        as_user(client, token)
        r = client.get("/api/membership")
        assert r.status_code == 200 and r.json() == NEUTRAL and list(r.json()) == list(schemas.Membership.model_fields)  # 135 never fails on the switch
        assert client.get("/api/auth/me").json()["server"]["membership"] is False
        # 136: the switch is checked before who asks and before the body
        for body in ({"code": UNKNOWN, "adult_declared": True}, {}, {"code": 1}):
            r = client.post("/api/membership/redeem", json=body)
            assert (r.status_code, error(r)) == (409, "membership_disabled"), body
    assert q1(settings, "SELECT COUNT(*) FROM auth_throttle WHERE key LIKE 'member_redeem:%'") == 0 and q1(settings, "SELECT COUNT(*) FROM member_events") == 0


# ------------------------------------------------------------------------------------------------ 135
def test_135_says_who_is_a_member_and_shows_a_price_only_to_who_may_redeem(selling_client: TestClient, settings):
    client = selling_client
    assert client.get("/api/membership").status_code == 401
    mum, mum_t = person(settings, "mum", kind="guardian", age_band="adult")
    kid, kid_t = person(settings, "kid", age_band="u14", guardian=mum)
    viewers = {
        "adult": (person(settings, "alice", age_band="adult")[1], True, None),
        "undeclared": (person(settings, "legacy")[1], False, "undeclared"),  # every password registration starts here
        "14plus": (person(settings, "teen", age_band="14plus")[1], False, "minor"),
        "child, own session": (kid_t, False, "child"),
        "child, switched session": (switched_session(settings, kid, mum), False, "child"),
        "guardian": (mum_t, True, None),
    }
    for name, (token, can_redeem, blocked) in viewers.items():
        as_user(client, token)
        body = mine(client)
        assert client.get("/api/auth/me").json()["server"]["membership"] is True
        assert (body["enabled"], body["member"], body["until"], body["via"], body["can_redeem"], body["blocked"]) == (True, False, None, None, can_redeem, blocked), name
        assert (body["listen_sources"], body["listen_preview"], body["events"], body["warnings"]) == (["learning", "known"], 20, [], []), name
        assert (body["plans"], body["contact"]) == ((PLANS, CONTACT) if can_redeem else ([], "")), name  # a child, a minor and an undeclared account never receive a price
        assert ("¥" in json.dumps(body, ensure_ascii=False), "15" in json.dumps(body["plans"])) == (False, can_redeem), name
    # the admin: always a member, cannot redeem, sees the offer and what selling still needs
    _, root_t = person(settings, "root", role="admin")
    as_user(client, root_t)
    body = mine(client)
    assert (body["member"], body["until"], body["via"], body["can_redeem"], body["blocked"]) == (True, None, "admin", False, "admin")
    assert (body["plans"], body["contact"], body["warnings"]) == (PLANS, CONTACT, ["audio_licence"])
    # the guardian redeems: both sessions of the child read the guardian's end, still without a price or a record of their own
    [code] = make_codes(client, root_t)
    as_user(client, mum_t)
    assert redeem(client, code).status_code == 200
    assert (mine(client)["member"], mine(client)["until"], mine(client)["via"]) == (True, END_30, "self")
    for name in ("child, own session", "child, switched session"):
        as_user(client, viewers[name][0])
        body = mine(client)
        assert (body["member"], body["until"], body["via"], body["can_redeem"], body["blocked"], body["plans"], body["contact"], body["events"]) == (True, END_30, "guardian", False, "child", [], "", []), name
    assert q1(settings, "SELECT COUNT(*) FROM memberships") == 1  # inherited at read time, never copied


def test_a_lapsed_member_reads_when_the_membership_ran_out(member_client: TestClient, settings, frozen_clock, people):
    [code] = make_codes(member_client, people["root_t"], days=1)
    as_user(member_client, people["alice_t"])
    body = redeem(member_client, code).json()
    assert (body["member"], body["until"], body["via"]) == (True, "2026-10-15T16:00:00Z", "self")
    frozen_clock.set(START + timedelta(days=1, hours=14, minutes=59, seconds=59))  # 23:59:59 on 10-15 in Shanghai: the last second of 「含当天」
    assert mine(member_client)["member"] is True
    frozen_clock.advance(seconds=1)
    body = mine(member_client)
    assert (body["member"], body["until"], body["via"], body["can_redeem"]) == (False, "2026-10-15T16:00:00Z", None, True)
    assert [(e["kind"], e["days"], e["until"]) for e in body["events"]] == [("code", 1, "2026-10-15T16:00:00Z")]  # the record stays


# ------------------------------------------------------------------------------------- 136: refusals
def test_136_refuses_in_order_session_switch_viewer_body_code(member_client: TestClient, settings, people):
    client = member_client
    bad_bodies = ({}, {"code": UNKNOWN}, {"code": UNKNOWN, "adult_declared": False}, {"code": "", "adult_declared": True})
    for body in bad_bodies:
        client.cookies.clear()
        r = client.post("/api/membership/redeem", json=body)
        assert (r.status_code, error(r)) == (401, "unauthorized")
    _, teen_t = person(settings, "teen", age_band="14plus")
    _, small_t = person(settings, "small", age_band="u14")
    _, legacy_t = person(settings, "legacy")
    refused = {
        "child, own session": (people["kid_t"], 403, "guardian_required", None),
        "child, switched session": (people["kid_switched_t"], 403, "guardian_required", None),
        "14plus": (teen_t, 403, "adult_required", {"reason": "minor"}),
        "u14 without a guardian": (small_t, 403, "adult_required", {"reason": "minor"}),
        "undeclared": (legacy_t, 403, "adult_required", {"reason": "undeclared"}),
        "admin": (people["root_t"], 409, "invalid_transition", {"reason": "admin"}),
    }
    for name, (token, status, code, details) in refused.items():
        as_user(client, token)
        for body in ({"code": UNKNOWN, "adult_declared": True}, *bad_bodies):  # who asks is decided before the body is looked at
            r = client.post("/api/membership/redeem", json=body)
            assert (r.status_code, error(r), r.json()["error"].get("details")) == (status, code, details), (name, body)
    # an adult: now the body counts
    as_user(client, people["alice_t"])
    for body, fields in (
        ({}, {"code": "必填", "adult_declared": "必填"}),
        ({"code": UNKNOWN}, {"adult_declared": "必填"}),
        ({"code": UNKNOWN, "adult_declared": False}, {"adult_declared": schemas.MEMBER_ADULT_DECLARED_ZH}),
        ({"code": UNKNOWN, "adult_declared": 1}, {"adult_declared": schemas.MEMBER_ADULT_DECLARED_ZH}),  # the consent record wants the boolean itself
        ({"code": UNKNOWN, "adult_declared": "true"}, {"adult_declared": schemas.MEMBER_ADULT_DECLARED_ZH}),
        ({"code": "", "adult_declared": True}, {"code": "长度不符合要求"}),
        ({"code": "A" * 65, "adult_declared": True}, {"code": "长度不符合要求"}),
    ):
        r = client.post("/api/membership/redeem", json=body)
        assert (r.status_code, error(r)) == (400, "validation_error") and r.json()["error"]["details"]["fields"] == fields, body
    r = client.post("/api/membership/redeem", json={"code": UNKNOWN, "adult_declared": True, "days": 365})
    assert (r.status_code, error(r)) == (400, "validation_error")  # unknown fields are refused
    assert failures(settings, people["alice"]) == 0  # none of this reached the lookup
    r = redeem(client, UNKNOWN)
    assert (r.status_code, error(r), r.json()["error"]["message"]) == (400, "invalid_member_code", "兑换码无效、已使用或已过期") and failures(settings, people["alice"]) == 1
    assert q1(settings, "SELECT COUNT(*) FROM member_events") == 0 and q1(settings, "SELECT COUNT(*) FROM auth_throttle WHERE key LIKE 'member_redeem:%'") == 1


# ----------------------------------------------------------------------------- 136: a code that works
def test_a_valid_code_redeems_in_every_spelling_and_stacks(member_client: TestClient, settings, people, caplog):
    client = member_client
    codes = make_codes(client, people["root_t"], n=5, days=30)
    as_user(client, people["alice_t"])
    spellings = (
        codes[0],
        codes[1].lower(),
        codes[2].replace("-", ""),
        "  " + codes[3].lower().replace("-", " ") + " ",
        "".join(chr(ord(ch) + 0xFEE0) for ch in codes[4]),  # full-width letters, digits and dashes
    )
    ends = ["2026-11-13T16:00:00Z", "2026-12-13T16:00:00Z", "2027-01-12T16:00:00Z", "2027-02-11T16:00:00Z", "2027-03-13T16:00:00Z"]  # 30 days onto the end each time
    with caplog.at_level(logging.INFO, logger="wd"):
        for typed, end in zip(spellings, ends, strict=True):
            r = redeem(client, typed)
            assert r.status_code == 200, (typed, r.text)
            body = r.json()
            schemas.Membership.model_validate(body)
            assert (body["enabled"], body["member"], body["until"], body["via"], body["can_redeem"], body["blocked"]) == (True, True, end, "self", True, None), typed
            assert body == mine(client)  # the answer of 136 is the fresh answer of 135
    assert [(e["kind"], e["days"], e["until"], e["at"]) for e in body["events"]] == [("code", 30, end, "2026-10-14T01:00:00Z") for end in reversed(ends)]  # newest first
    assert not any(code in caplog.text or code.replace("-", "") in caplog.text for code in codes)  # a code never reaches a log line
    assert [rec.event for rec in caplog.records if rec.name == "wd.routers.membership" and getattr(rec, "event", None) == "member_redeemed"] == ["member_redeemed"] * 5
    assert failures(settings, people["alice"]) == 0  # a success is never counted
    assert [(r["redeemed_by"], r["redeemed_at"], r["voided_at"]) for r in code_rows(settings)] == [(people["alice"], "2026-10-14T01:00:00Z", None)] * 5
    # the consent record of each redemption: the declaration, its wording version and the address the server saw; the audit event carries ids only
    events = qrows(settings, "SELECT user_id, kind, days, code_id, actor_user_id, adult_declared, declaration, ip, note FROM member_events ORDER BY id")
    assert events == [{"user_id": people["alice"], "kind": "code", "days": 30, "code_id": row["id"], "actor_user_id": None, "adult_declared": 1, "declaration": "adult-guardian-v1", "ip": "testclient", "note": ""} for row in code_rows(settings)]
    audit = [json.loads(r["detail_json"]) for r in qrows(settings, "SELECT detail_json FROM system_events WHERE kind = 'member_redeemed' ORDER BY id")]
    assert audit == [{"user_id": people["alice"], "code_id": row["id"], "days": 30} for row in code_rows(settings)]


def test_unknown_used_voided_and_expired_codes_get_one_answer(member_client: TestClient, settings, frozen_clock, people):
    client = member_client
    used, voided = make_codes(client, people["root_t"], n=2)
    [expiring] = make_codes(client, people["root_t"], expires_in_days=1)
    void_id = code_rows(settings)[1]["id"]
    assert client.post(f"/api/admin/member-codes/{void_id}/void").status_code == 200
    as_user(client, people["bob_t"])
    assert redeem(client, used).status_code == 200
    frozen_clock.advance(days=1)  # expires_at itself is already too late
    as_user(client, people["alice_t"])
    answers = [redeem(client, code) for code in (UNKNOWN, used, voided, expiring, "not a code", "ABCD-EFGH")]
    assert {(r.status_code, r.text) for r in answers} == {(400, answers[0].text)}  # byte for byte the same: the answer tells nothing about a code
    assert answers[0].json() == {"error": {"code": "invalid_member_code", "message": "兑换码无效、已使用或已过期"}}
    assert failures(settings, people["alice"]) == 4  # the four well-formed misses; the two that are no codes at all are not counted
    assert mine(client)["member"] is False and q1(settings, "SELECT COUNT(*) FROM member_events WHERE user_id = ?", (people["alice"],)) == 0
    as_user(client, people["bob_t"])
    assert redeem(client, used).status_code == 400  # not even its own redeemer uses it twice


def test_ten_failures_in_an_hour_block_the_account_and_a_success_is_not_counted(member_client: TestClient, settings, frozen_clock, people):
    client = member_client
    good, later = make_codes(client, people["root_t"], n=2)
    as_user(client, people["alice_t"])
    for i in range(15):  # no code at all: never counted, never throttled
        assert error(redeem(client, f"nonsense {i}")) == "invalid_member_code"
    assert failures(settings, people["alice"]) == 0
    for _ in range(9):
        r = redeem(client, UNKNOWN)
        assert (r.status_code, error(r)) == (400, "invalid_member_code")
    assert redeem(client, good).status_code == 200 and failures(settings, people["alice"]) == 9  # the success in between spends nothing
    r = redeem(client, UNKNOWN)
    assert (r.status_code, error(r)) == (400, "invalid_member_code") and failures(settings, people["alice"]) == 10  # the tenth failure is still answered
    frozen_clock.advance(minutes=10)
    for code in (UNKNOWN, later):  # blocked before the lookup: a valid code waits too, and stays unused
        r = redeem(client, code)
        assert (r.status_code, error(r)) == (429, "rate_limited")
        assert r.json()["error"]["details"] == {"retry_after_s": 3000} and r.headers["retry-after"] == "3000"
    assert failures(settings, people["alice"]) == 10 and code_rows(settings)[1]["redeemed_at"] is None
    assert error(redeem(client, "nonsense")) == "invalid_member_code"  # the format answer comes before the window
    as_user(client, people["bob_t"])
    assert error(redeem(client, UNKNOWN)) == "invalid_member_code"  # the window is per account — no per-IP window locks the others out
    frozen_clock.advance(minutes=50)
    as_user(client, people["alice_t"])
    assert redeem(client, later).status_code == 200  # an hour after the first failure the window is over


# -------------------------------------------------------------------------------------- 136: the races
def test_two_accounts_racing_one_code_exactly_one_wins(member_client: TestClient, settings, people):
    [code] = make_codes(member_client, people["root_t"])
    results: dict[str, tuple[int, dict]] = {}
    barrier = threading.Barrier(2)

    def worker(name: str) -> None:
        c = another(member_client)
        as_user(c, people[f"{name}_t"])
        barrier.wait()
        r = redeem(c, code)
        results[name] = (r.status_code, r.json())

    threads = [threading.Thread(target=worker, args=(name,)) for name in ("alice", "bob")]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert sorted(status for status, _ in results.values()) == [200, 400], results
    winner = next(name for name, (status, _) in results.items() if status == 200)
    loser = "bob" if winner == "alice" else "alice"
    assert results[loser][1]["error"]["code"] == "invalid_member_code" and results[winner][1]["until"] == END_30
    assert [(r["redeemed_by"], r["redeemed_at"] is not None) for r in code_rows(settings)] == [(people[winner], True)]
    assert qrows(settings, "SELECT user_id, member_until FROM memberships") == [{"user_id": people[winner], "member_until": END_30}]
    assert q1(settings, "SELECT COUNT(*) FROM member_events") == 1 and (failures(settings, people[winner]), failures(settings, people[loser])) == (0, 1)
    # the same two, one after the other, on a second code: the first wins, the second reads the one answer
    [second] = make_codes(member_client, people["root_t"])
    as_user(member_client, people[loser + "_t"])
    assert redeem(member_client, second).status_code == 200
    as_user(member_client, people[winner + "_t"])
    assert error(redeem(member_client, second)) == "invalid_member_code"


def test_a_redemption_racing_a_void_exactly_one_wins(member_client: TestClient, settings, people):
    for _ in range(3):  # either order may win; whichever does, the other is refused and the row says one thing only
        [code] = make_codes(member_client, people["root_t"])
        code_id = code_rows(settings)[-1]["id"]
        results: dict[str, int] = {}
        barrier = threading.Barrier(2)

        def run_redeem() -> None:
            c = another(member_client)
            as_user(c, people["alice_t"])
            barrier.wait()
            results["redeem"] = redeem(c, code).status_code

        def run_void() -> None:
            c = another(member_client)
            as_user(c, people["root_t"])
            barrier.wait()
            results["void"] = c.post(f"/api/admin/member-codes/{code_id}/void").status_code

        threads = [threading.Thread(target=run_redeem), threading.Thread(target=run_void)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        row = code_rows(settings)[-1]
        assert (results["redeem"], results["void"]) in ((200, 409), (400, 200)), results
        assert (row["redeemed_at"] is not None, row["voided_at"] is not None) == ((True, False) if results["redeem"] == 200 else (False, True))
    redeemed = sum(1 for r in code_rows(settings) if r["redeemed_at"] is not None)
    assert q1(settings, "SELECT COUNT(*) FROM member_events") == redeemed == q1(settings, "SELECT COUNT(*) FROM system_events WHERE kind = 'member_redeemed'")
    assert q1(settings, "SELECT COUNT(*) FROM system_events WHERE kind = 'member_code_voided'") == 3 - redeemed


# ------------------------------------------------------------------------------ 136: what stays behind
def test_a_redeemed_code_stays_consumed_after_the_redeemer_is_deleted(member_client: TestClient, settings, people):
    client = member_client
    [code] = make_codes(client, people["root_t"], note="gift")
    as_user(client, people["alice_t"])
    assert redeem(client, code).status_code == 200
    as_user(client, people["root_t"])
    assert client.post(f"/api/admin/users/{people['alice']}/membership", json={"days": -3, "note": "refund"}).status_code == 200
    run(settings, "DELETE FROM users WHERE id = ?", (people["alice"],))  # the account is deleted (endpoint 8 does exactly this DELETE)
    assert q1(settings, "SELECT COUNT(*) FROM memberships") == 0 and q1(settings, "SELECT COUNT(*) FROM member_events") == 0  # the membership and its record go with the account
    # what stays: the code row (redeemed_at, days, note — redeemed_by NULL) and the audit rows of system_events, which nothing prunes
    assert qrows(settings, "SELECT redeemed_by, redeemed_at, days, note FROM member_codes") == [{"redeemed_by": None, "redeemed_at": "2026-10-14T01:00:00Z", "days": 30, "note": "gift"}]
    kept = qrows(settings, "SELECT kind, detail_json, created_at FROM system_events WHERE kind IN ('member_redeemed', 'member_adjusted') ORDER BY id")
    assert [(k["kind"], json.loads(k["detail_json"]), k["created_at"]) for k in kept] == [
        ("member_redeemed", {"user_id": people["alice"], "code_id": 1, "days": 30}, "2026-10-14T01:00:00Z"),
        ("member_adjusted", {"user_id": people["alice"], "days": -3, "by": people["root"]}, "2026-10-14T01:00:00Z"),
    ]
    as_user(client, people["bob_t"])
    assert error(redeem(client, code)) == "invalid_member_code" and mine(client)["member"] is False  # consumed for good
    as_user(client, people["root_t"])
    [listed] = client.get("/api/admin/member-codes").json()["items"]
    assert (listed["status"], listed["redeemed_at"], listed["redeemed_by"], listed["redeemed_username"]) == ("redeemed", "2026-10-14T01:00:00Z", None, None)
    by_status = {s: [i["id"] for i in client.get(f"/api/admin/member-codes?status={s}").json()["items"]] for s in ("redeemed", "unused")}
    assert by_status == {"redeemed": [listed["id"]], "unused": []}  # redeemed_at, not redeemed_by, is the consumption marker: never offered as unused again
    r = client.post(f"/api/admin/member-codes/{listed['id']}/void")
    assert (r.status_code, error(r)) == (409, "invalid_transition")


def test_a_redemption_past_the_cap_is_refused_and_leaves_the_code_unused(member_client: TestClient, settings, people):
    client = member_client
    [code] = make_codes(client, people["root_t"])
    assert client.post(f"/api/admin/users/{people['alice']}/membership", json={"days": 3660}).status_code == 200  # as far ahead as a membership may end
    as_user(client, people["alice_t"])
    before = mine(client)
    r = redeem(client, code)
    assert (r.status_code, error(r)) == (400, "validation_error") and list(r.json()["error"]["details"]["fields"]) == ["days"]
    assert code_rows(settings)[0]["redeemed_at"] is None and code_rows(settings)[0]["redeemed_by"] is None  # rolled back: the code is still good
    assert failures(settings, people["alice"]) == 0 and mine(client) == before  # not a failed guess, nothing granted
    assert q1(settings, "SELECT COUNT(*) FROM system_events WHERE kind = 'member_redeemed'") == 0
    as_user(client, people["bob_t"])
    assert redeem(client, code).status_code == 200


def test_an_account_claimed_as_a_child_no_longer_redeems_and_inherits_instead(member_client: TestClient, settings, people):
    client = member_client
    first, second = make_codes(client, people["root_t"], n=2)
    as_user(client, people["alice_t"])
    assert redeem(client, first).status_code == 200
    run(settings, "UPDATE users SET guardian_user_id = ?, age_band = 'u14' WHERE id = ?", (people["mum"], people["alice"]))  # claimed by a guardian (endpoint 109)
    r = redeem(client, second)
    assert (r.status_code, error(r)) == (403, "guardian_required") and code_rows(settings)[1]["redeemed_at"] is None
    body = mine(client)
    assert (body["member"], body["until"], body["via"], body["can_redeem"], body["blocked"]) == (True, END_30, "self", False, "child")  # its own time is kept
    run(settings, "UPDATE users SET guardian_user_id = NULL, age_band = '14plus' WHERE id = ?", (people["kid"],))  # the other child is set free (emancipation)
    as_user(client, people["mum_t"])
    assert redeem(client, second).status_code == 200
    as_user(client, people["kid_t"])
    body = mine(client)
    assert (body["member"], body["via"], body["blocked"]) == (False, None, "minor")  # no longer covered by the guardian, and cannot redeem either — the admin grants (141)

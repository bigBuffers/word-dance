"""会员 for the admin — endpoints 137–141 (API.md, wd/routers/membership.py) through the TestClient with a frozen clock: the guard
(a non-admin gets 403 whatever the switch says, an admin 409 while it is off), making codes (shown once, stored hashed), the list
with its paging and status filter, the void rules, the member list, and the adjustment of one account with its arithmetic."""

from __future__ import annotations

import json
import logging
from datetime import timedelta
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from test_membership_api import END_30, error, make_codes, member_site, mine, person, redeem
from test_today_flow import START, as_user, q1, qrows
from wd import membership, schemas, security

ADMIN_CALLS = (
    ("GET", "/api/admin/member-codes", None),
    ("POST", "/api/admin/member-codes", {"days": 30}),
    ("POST", "/api/admin/member-codes/1/void", None),
    ("GET", "/api/admin/members", None),
    ("POST", "/api/admin/users/1/membership", {"days": 30}),
)
BAD_BODIES = {"/api/admin/member-codes": {"days": 0}, "/api/admin/users/1/membership": {"days": 0}}
NOW_ISO = "2026-10-14T01:00:00Z"


def call(client: TestClient, method: str, path: str, body: dict | None):
    return client.get(path) if method == "GET" else client.post(path, json=body) if body is not None else client.post(path)


def code_list(client: TestClient, query: str = "") -> dict:
    r = client.get("/api/admin/member-codes" + query)
    assert r.status_code == 200, r.text
    schemas.Page[schemas.AdminMemberCode].model_validate(r.json())
    return r.json()


def members(client: TestClient, query: str = "") -> dict:
    r = client.get("/api/admin/members" + query)
    assert r.status_code == 200, r.text
    schemas.Page[schemas.AdminMember].model_validate(r.json())
    return r.json()


def adjust(client: TestClient, user_id: int, days: int, **extra):
    return client.post(f"/api/admin/users/{user_id}/membership", json={"days": days, **extra})


def logged(caplog) -> list[str]:
    """The ``event`` names the 会员 router logged (other loggers may be captured too, depending on what ran before)."""
    return [getattr(rec, "event", None) for rec in caplog.records if rec.name == "wd.routers.membership"]


def audit(settings, kind: str) -> list[dict]:
    return [json.loads(r["detail_json"]) for r in qrows(settings, "SELECT detail_json FROM system_events WHERE kind = ? ORDER BY id", (kind,))]


@pytest.fixture
def member_client(settings, frozen_clock) -> Iterator[TestClient]:
    with member_site(settings, frozen_clock) as c:
        yield c


@pytest.fixture
def staff(member_client: TestClient, settings) -> dict:
    root, root_t = person(settings, "root", role="admin")
    alice, alice_t = person(settings, "alice", age_band="adult")
    bob, bob_t = person(settings, "bob", age_band="adult")
    as_user(member_client, root_t)
    return {"root": root, "root_t": root_t, "alice": alice, "alice_t": alice_t, "bob": bob, "bob_t": bob_t}


# --------------------------------------------------------------------------------------------- guard
def test_admin_endpoints_answer_403_to_a_non_admin_and_409_to_an_admin_while_the_feature_is_off(client: TestClient, settings, frozen_clock):
    frozen_clock.set(START)
    _, root_t = person(settings, "root", role="admin")
    _, alice_t = person(settings, "alice", age_band="adult")
    for method, path, body in ADMIN_CALLS:
        client.cookies.clear()
        assert call(client, method, path, body).status_code == 401, path
        for payload in (body, BAD_BODIES.get(path, body)):
            as_user(client, alice_t)
            r = call(client, method, path, payload)
            assert (r.status_code, error(r)) == (403, "forbidden"), (path, payload)  # not admin comes first: 403, never 409
            as_user(client, root_t)
            r = call(client, method, path, payload)
            assert (r.status_code, error(r)) == (409, "membership_disabled"), (path, payload)  # … then the switch, before the body
    assert q1(settings, "SELECT COUNT(*) FROM member_codes") == 0 and q1(settings, "SELECT COUNT(*) FROM memberships") == 0


def test_admin_endpoints_answer_403_to_a_non_admin_while_the_feature_is_on(member_client: TestClient, settings, staff):
    [code] = make_codes(member_client, staff["root_t"])
    as_user(member_client, staff["alice_t"])
    for method, path, body in ADMIN_CALLS:
        r = call(member_client, method, path, body)
        assert (r.status_code, error(r)) == (403, "forbidden"), path
    assert q1(settings, "SELECT COUNT(*) FROM member_codes WHERE voided_at IS NULL") == 1 and q1(settings, "SELECT COUNT(*) FROM memberships") == 0


# ------------------------------------------------------------------------------------- 138: making codes
def test_138_makes_codes_shown_once_and_stored_hashed(member_client: TestClient, settings, staff, caplog):
    client = member_client
    caplog.clear()  # what the set-up logged (captured whenever an earlier test left the logger at INFO)
    with caplog.at_level(logging.INFO, logger="wd"):
        r = client.post("/api/admin/member-codes", json={"count": 3, "days": 30, "note": "  第一批  ", "expires_in_days": 14})
    assert r.status_code == 201, r.text
    body = r.json()
    schemas.AdminMemberCodesCreated.model_validate(body)
    codes = body["codes"]
    assert list(body) == ["codes", "days", "expires_at"] and (body["days"], body["expires_at"]) == (30, "2026-10-28T01:00:00Z")
    assert len(codes) == 3 == len(set(codes)) and all(membership.normalise_code(c) == c for c in codes)
    stored = qrows(settings, "SELECT * FROM member_codes ORDER BY id")
    assert [(s["code_hash"], s["tail"], s["days"], s["note"], s["created_by"], s["created_at"], s["expires_at"]) for s in stored] == [(security.hash_invite_code(c), c[-4:], 30, "第一批", staff["root"], NOW_ISO, "2026-10-28T01:00:00Z") for c in codes]
    assert not any(c in json.dumps(stored) for c in codes) and not any(c in caplog.text for c in codes)  # the plaintext is in the answer and nowhere else
    assert audit(settings, "member_codes_created") == [{"count": 3, "days": 30, "code_ids": [s["id"] for s in stored], "by": staff["root"]}]
    assert logged(caplog) == ["member_codes_created"]
    # the defaults: one code, no note, never expires
    r = client.post("/api/admin/member-codes", json={"days": 3660})
    assert r.status_code == 201 and len(r.json()["codes"]) == 1 and (r.json()["days"], r.json()["expires_at"]) == (3660, None)
    last = qrows(settings, "SELECT note, expires_at FROM member_codes ORDER BY id DESC LIMIT 1")[0]
    assert last == {"note": "", "expires_at": None}
    assert len(client.post("/api/admin/member-codes", json={"count": 100, "days": 1}).json()["codes"]) == 100
    for bad, field in (({}, "days"), ({"days": 0}, "days"), ({"days": 3661}, "days"), ({"days": 30, "count": 0}, "count"), ({"days": 30, "count": 101}, "count"), ({"days": 30, "note": "x" * 101}, "note"), ({"days": 30, "expires_in_days": 0}, "expires_in_days"), ({"days": 30, "expires_in_days": 3661}, "expires_in_days"), ({"days": 30, "price": "15"}, "price")):
        r = client.post("/api/admin/member-codes", json=bad)
        assert (r.status_code, error(r)) == (400, "validation_error") and list(r.json()["error"]["details"]["fields"]) == [field], bad
    assert q1(settings, "SELECT COUNT(*) FROM member_codes") == 104


# --------------------------------------------------------------------------- 137: the list and its filter
def test_137_lists_codes_newest_first_with_paging_and_a_status_filter(member_client: TestClient, settings, frozen_clock, staff):
    client = member_client
    old = make_codes(client, staff["root_t"], n=2, days=7, note="old")  # ids 1, 2
    frozen_clock.advance(hours=1)
    expiring = make_codes(client, staff["root_t"], n=2, days=30, expires_in_days=1, note="short")  # ids 3, 4
    frozen_clock.advance(hours=1)
    fresh = make_codes(client, staff["root_t"], n=1, days=90)  # id 5
    assert client.post("/api/admin/member-codes/2/void").status_code == 200
    as_user(client, staff["alice_t"])
    assert redeem(client, old[0]).status_code == 200 and redeem(client, expiring[0]).status_code == 200
    as_user(client, staff["root_t"])
    page = code_list(client)
    assert (page["page"], page["page_size"], page["total"]) == (1, 50, 5)
    assert [(i["id"], i["status"]) for i in page["items"]] == [(5, "unused"), (4, "unused"), (3, "redeemed"), (2, "voided"), (1, "redeemed")]  # newest first, then the higher id
    first = page["items"][0]
    assert list(first) == list(schemas.AdminMemberCode.model_fields) and "code" not in first and "code_hash" not in first
    assert first == {"id": 5, "tail": fresh[0][-4:], "days": 90, "note": "", "status": "unused", "created_at": "2026-10-14T03:00:00Z", "expires_at": None, "redeemed_at": None, "redeemed_by": None, "redeemed_username": None, "voided_at": None}
    assert page["items"][2] == {"id": 3, "tail": expiring[0][-4:], "days": 30, "note": "short", "status": "redeemed", "created_at": "2026-10-14T02:00:00Z", "expires_at": "2026-10-15T02:00:00Z", "redeemed_at": "2026-10-14T03:00:00Z", "redeemed_by": staff["alice"], "redeemed_username": "alice", "voided_at": None}
    assert (page["items"][3]["voided_at"], page["items"][3]["tail"]) == ("2026-10-14T03:00:00Z", old[1][-4:])
    # paging
    assert [[i["id"] for i in code_list(client, f"?page={n}&page_size=2")["items"]] for n in (1, 2, 3, 4)] == [[5, 4], [3, 2], [1], []]
    assert code_list(client, "?page=3&page_size=2")["total"] == 5
    # the filter; a day later the unused code with an expiry has expired — a redeemed one stays redeemed (redeemed > voided > expired > unused)
    by_status = lambda: {s: [i["id"] for i in code_list(client, f"?status={s}")["items"]] for s in ("all", "unused", "redeemed", "voided", "expired")}  # noqa: E731
    assert by_status() == {"all": [5, 4, 3, 2, 1], "unused": [5, 4], "redeemed": [3, 1], "voided": [2], "expired": []}
    frozen_clock.set(START + timedelta(days=1, hours=1))  # expires_at of 3 and 4 exactly
    assert by_status() == {"all": [5, 4, 3, 2, 1], "unused": [5], "redeemed": [3, 1], "voided": [2], "expired": [4]}
    assert {i["id"]: i["status"] for i in code_list(client)["items"]} == {5: "unused", 4: "expired", 3: "redeemed", 2: "voided", 1: "redeemed"}
    assert (code_list(client, "?status=expired&page_size=1")["total"], code_list(client, "?status=redeemed&page=2&page_size=1")["items"][0]["id"]) == (1, 1)
    for query in ("?status=used", "?page=0", f"?page={10**30}", "?page_size=101", "?sort=days"):  # a page past SQLite's INTEGER is refused, not a 500 at the OFFSET
        r = client.get("/api/admin/member-codes" + query)
        assert (r.status_code, error(r)) == (400, "validation_error"), query


# ----------------------------------------------------------------------------------------- 139: void
def test_139_voids_an_unused_code_only(member_client: TestClient, settings, frozen_clock, staff, caplog):
    client = member_client
    spare, used = make_codes(client, staff["root_t"], n=2)
    [short] = make_codes(client, staff["root_t"], expires_in_days=1)
    as_user(client, staff["alice_t"])
    assert redeem(client, used).status_code == 200
    as_user(client, staff["root_t"])
    caplog.clear()  # what the set-up logged (captured whenever an earlier test left the logger at INFO)
    with caplog.at_level(logging.INFO, logger="wd.routers.membership"):
        r = client.post("/api/admin/member-codes/1/void")
    assert r.status_code == 200 and schemas.AdminMemberCode.model_validate(r.json())
    assert (r.json()["id"], r.json()["status"], r.json()["voided_at"], r.json()["tail"]) == (1, "voided", NOW_ISO, spare[-4:])
    assert audit(settings, "member_code_voided") == [{"code_id": 1, "by": staff["root"]}] and logged(caplog) == ["member_code_voided"]
    frozen_clock.advance(hours=1)
    r = client.post("/api/admin/member-codes/1/void")  # already voided
    assert (r.status_code, error(r)) == (409, "invalid_transition") and q1(settings, "SELECT voided_at FROM member_codes WHERE id = 1") == NOW_ISO
    r = client.post("/api/admin/member-codes/2/void")  # redeemed
    assert (r.status_code, error(r)) == (409, "invalid_transition") and q1(settings, "SELECT voided_at FROM member_codes WHERE id = 2") is None
    r = client.post("/api/admin/member-codes/999/void")
    assert (r.status_code, error(r)) == (404, "not_found")
    assert error(client.post("/api/admin/member-codes/abc/void")) == "validation_error"
    for beyond in (2**63, -(2**63) - 1):  # outside SQLite's INTEGER on either side: refused before the bind, not a 500
        r = client.post(f"/api/admin/member-codes/{beyond}/void")
        assert (r.status_code, error(r)) == (400, "validation_error")
    assert [error(client.post(f"/api/admin/member-codes/{n}/void")) for n in (2**63 - 1, 0, -1, -(2**63))] == ["not_found"] * 4  # the largest and smallest ids, 0 and -1 are just unknown
    frozen_clock.advance(days=2)
    assert code_list(client, "?status=expired")["items"][0]["id"] == 3
    r = client.post("/api/admin/member-codes/3/void")  # an expired unused code may be voided
    assert r.status_code == 200 and r.json()["status"] == "voided"
    assert code_list(client, "?status=expired")["items"] == [] and [i["id"] for i in code_list(client, "?status=voided")["items"]] == [3, 1]  # voided and expired: listed as voided only
    assert len(audit(settings, "member_code_voided")) == 2
    as_user(client, staff["bob_t"])
    for code in (spare, short):
        assert error(redeem(client, code)) == "invalid_member_code"


# ------------------------------------------------------------------------ 140 / 141: members, adjustment
def test_141_adjusts_one_account_and_140_lists_the_members(member_client: TestClient, settings, frozen_clock, staff, caplog):
    client = member_client
    assert members(client) == {"items": [], "page": 1, "page_size": 50, "total": 0}
    caplog.clear()  # what the set-up logged (captured whenever an earlier test left the logger at INFO)
    with caplog.at_level(logging.INFO, logger="wd.routers.membership"):
        r = adjust(client, staff["alice"], 30, note="  试用  ")
    assert r.status_code == 200 and schemas.AdminMember.model_validate(r.json())
    assert r.json() == {"user_id": staff["alice"], "username": "alice", "display_name": None, "member": True, "until": END_30, "updated_at": NOW_ISO}
    assert logged(caplog) == ["member_adjusted"]
    [event] = qrows(settings, "SELECT user_id, kind, days, until_before, until_after, code_id, actor_user_id, adult_declared, declaration, ip, note FROM member_events")
    assert event == {"user_id": staff["alice"], "kind": "admin", "days": 30, "until_before": None, "until_after": END_30, "code_id": None, "actor_user_id": staff["root"], "adult_declared": 0, "declaration": "", "ip": None, "note": "试用"}
    assert audit(settings, "member_adjusted") == [{"user_id": staff["alice"], "days": 30, "by": staff["root"]}]
    # the arithmetic: stacking onto the end, a deduction without rounding, never before now
    assert adjust(client, staff["alice"], 60).json()["until"] == "2027-01-12T16:00:00Z"
    frozen_clock.advance(days=1)
    assert adjust(client, staff["alice"], -80, note="refund").json() == {"user_id": staff["alice"], "username": "alice", "display_name": None, "member": True, "until": "2026-10-24T16:00:00Z", "updated_at": "2026-10-15T01:00:00Z"}
    gone = adjust(client, staff["alice"], -3660).json()
    assert (gone["member"], gone["until"]) == (False, "2026-10-15T01:00:00Z")  # it ends this instant
    r = adjust(client, staff["alice"], -1)
    assert (r.status_code, error(r)) == (409, "invalid_transition")  # nothing in force to take from
    r = adjust(client, staff["bob"], -5)
    assert (r.status_code, error(r)) == (409, "invalid_transition") and q1(settings, "SELECT COUNT(*) FROM memberships WHERE user_id = ?", (staff["bob"],)) == 0
    # the refusals of the body, the unknown account, the cap
    for bad, text in (({"days": 0}, schemas.MEMBER_DAYS_NONZERO_ZH), ({"days": 3661}, None), ({"days": -3661}, None), ({}, "必填"), ({"days": 1.5}, None)):
        r = client.post(f"/api/admin/users/{staff['bob']}/membership", json=bad)
        assert (r.status_code, error(r)) == (400, "validation_error") and list(r.json()["error"]["details"]["fields"]) == ["days"], bad
        assert text is None or r.json()["error"]["details"]["fields"]["days"] == text
    assert error(adjust(client, staff["bob"], 5, note="x" * 201)) == "validation_error"
    r = adjust(client, 9999, 5)
    assert (r.status_code, error(r)) == (404, "not_found")
    for beyond in (2**63, -(2**63) - 1):  # outside SQLite's INTEGER on either side: refused before the bind, not a 500
        r = adjust(client, beyond, 5)
        assert (r.status_code, error(r)) == (400, "validation_error")
    assert [error(adjust(client, n, 5)) for n in (2**63 - 1, 0, -1, -(2**63))] == ["not_found"] * 4
    assert adjust(client, staff["bob"], 3660).status_code == 200
    r = adjust(client, staff["bob"], 1)
    assert (r.status_code, error(r)) == (400, "validation_error") and r.json()["error"]["details"]["fields"] == {"days": membership.MEMBER_CAP_ZH}
    assert q1(settings, "SELECT COUNT(*) FROM member_events WHERE user_id = ?", (staff["bob"],)) == 1
    # an admin and a child can be adjusted too: the row is the account's own, whatever it has anyway
    kid, kid_t = person(settings, "kid", age_band="u14", guardian=staff["alice"])
    assert adjust(client, staff["root"], 10).json()["member"] is True and adjust(client, kid, 20).json()["until"] == "2026-11-04T16:00:00Z"
    as_user(client, kid_t)
    assert (mine(client)["member"], mine(client)["until"], mine(client)["via"]) == (True, "2026-11-04T16:00:00Z", "self")
    # 140: the accounts with a row of their own, latest end first — `member` / `until` describe that row
    as_user(client, staff["root_t"])
    listed = members(client)
    assert listed["total"] == 4 and [(m["username"], m["member"]) for m in listed["items"]] == [("bob", True), ("kid", True), ("root", True), ("alice", False)]
    assert listed["items"][3] == {"user_id": staff["alice"], "username": "alice", "display_name": None, "member": False, "until": "2026-10-15T01:00:00Z", "updated_at": "2026-10-15T01:00:00Z"}
    assert [[m["username"] for m in members(client, f"?page={n}&page_size=3")["items"]] for n in (1, 2, 3)] == [["bob", "kid", "root"], ["alice"], []]
    for query in ("?page=0", f"?page={10**30}", "?page_size=101", "?q=alice"):
        assert error(client.get("/api/admin/members" + query)) == "validation_error", query


def test_an_independent_14plus_account_is_granted_by_the_admin_and_never_sees_a_price(settings, frozen_clock):
    with member_site(settings, frozen_clock, member_plans=("30:15",), member_contact="加微信 wd-admin") as client:
        _, root_t = person(settings, "root", role="admin")
        teen, teen_t = person(settings, "teen", age_band="14plus")  # an emancipated child, or a learner who signed up as 14+
        [code] = make_codes(client, root_t)
        as_user(client, teen_t)
        r = redeem(client, code)
        assert (r.status_code, error(r), r.json()["error"]["details"]) == (403, "adult_required", {"reason": "minor"})
        before = mine(client)
        assert (before["member"], before["can_redeem"], before["blocked"], before["plans"], before["contact"]) == (False, False, "minor", [], "")
        as_user(client, root_t)
        assert adjust(client, teen, 30, note="gift").status_code == 200
        as_user(client, teen_t)
        after = mine(client)
        assert (after["member"], after["until"], after["via"], after["can_redeem"], after["blocked"]) == (True, END_30, "self", False, "minor")
        assert (after["plans"], after["contact"], after["warnings"]) == ([], "", []) and "15" not in json.dumps(after["plans"])  # a member, and still no price
        assert [(e["kind"], e["days"], e["until"]) for e in after["events"]] == [("admin", 30, END_30)]
        assert q1(settings, "SELECT COUNT(*) FROM member_codes WHERE redeemed_at IS NOT NULL") == 0

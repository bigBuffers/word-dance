"""会员 on the two 磨耳朵 playlists — GET /api/bank/playlist (133) and GET /api/today/playlist (123) with the gate of
``membership.cut`` / ``membership.listen_preview`` (API.md §9.1 ``locked``): off → both lists whole with ``locked: 0``; on → a
non-member gets the first N words of a gated source and the number withheld, a member, the child of a member and the admin get
everything, a lapsed member the preview again; with one bank set configured 133 cuts that set and leaves the other whole; today's
list is gated only when configured and then never withholds an assigned word; a preview of 0; a list shorter than the preview."""

from __future__ import annotations

from datetime import timedelta
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from test_bank_study import learning
from test_membership_api import make_codes, member_site, person, redeem
from test_today_flow import LISTEN_ITEM_KEYS, START, as_user, q1, qrows, row_counts, run
from wd import schemas

LISTEN_WORD_KEYS = {"word_id", "display", "phonetic", "spoken_en", "meaning_zh", "gloss_zh", "sentence_en", "sentence_zh"}


# -------------------------------------------------------------------------------------------- helpers
def fill_bank(settings, uid: int, n: int, state: str = "learning", *, skip: int = 0) -> list[int]:
    """Put ``n`` words of the seed (after the first ``skip``) into the account's ``state`` set, added one minute apart; returns the
    word ids in the order the playlist reads them — newest added first."""
    words = [int(r["id"]) for r in qrows(settings, "SELECT id FROM words ORDER BY id LIMIT ? OFFSET ?", (n, skip))]
    assert len(words) == n
    for i, wid in enumerate(words):
        added = (START - timedelta(days=1) + timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        run(settings, "INSERT INTO user_words(user_id, word_id, state, origin, added_at, first_added_at) VALUES (?, ?, ?, 'browse', ?, ?)", (uid, wid, state, added, added))
    return words[::-1]


def bank_list(client: TestClient, state: str = "learning") -> dict:
    r = client.get(f"/api/bank/playlist?state={state}")
    assert r.status_code == 200, r.text
    body = r.json()
    schemas.BankPlaylist.model_validate(body)
    assert list(body) == ["state", "total", "items", "locked"] and len(body["items"]) + body["locked"] == body["total"]  # `total` stays the whole set
    assert all(set(i) == LISTEN_WORD_KEYS for i in body["items"])
    return body


def today_list(client: TestClient) -> dict:
    r = client.get("/api/today/playlist")
    assert r.status_code == 200, r.text
    body = r.json()
    schemas.ListenPlaylist.model_validate(body)
    assert list(body) == ["batch_id", "local_date", "items", "locked"] and all(set(i) == LISTEN_ITEM_KEYS for i in body["items"])
    return body


def shape(body: dict) -> tuple[int, int, int]:
    return body["total"], len(body["items"]), body["locked"]


def ids(body: dict) -> list[int]:
    return [i["word_id"] for i in body["items"]]


@pytest.fixture
def member_client(settings, frozen_clock) -> Iterator[TestClient]:
    with member_site(settings, frozen_clock) as c:
        yield c


# ---------------------------------------------------------------------------------- the feature is off
def test_while_the_feature_is_off_both_playlists_are_whole_and_say_locked_0(client: TestClient, settings, frozen_clock):
    frozen_clock.set(START)
    alice, alice_t = person(settings, "alice", daily_new_count=3, daily_screen_count=0, max_reviews=60)  # an undeclared non-member: the least entitled viewer
    order = fill_bank(settings, alice, 43)
    known = fill_bank(settings, alice, 3, "known", skip=43)
    as_user(client, alice_t)
    assert client.get("/api/auth/me").json()["server"]["membership"] is False
    due = [learning(client, settings, alice, r["lemma"], days_left=0) for r in qrows(settings, "SELECT lemma FROM words ORDER BY id LIMIT 2 OFFSET 50")]  # two reviews for today, added last
    body = bank_list(client)
    assert shape(body) == (45, 45, 0) and sorted(ids(body)[:2]) == sorted(due) and ids(body)[2:] == order
    assert shape(bank_list(client, "known")) == (3, 3, 0) and ids(bank_list(client, "known")) == known
    assert client.post("/api/today/build").status_code == 200
    today = today_list(client)
    assert today["locked"] == 0 and sorted(ids(today)) == sorted(due)


# ------------------------------------------------------------------------------ the bank sets (default)
def test_a_non_member_hears_the_first_20_of_a_bank_set_and_a_member_all_of_it(member_client: TestClient, settings, frozen_clock):
    client = member_client
    _, root_t = person(settings, "root", role="admin")
    alice, alice_t = person(settings, "alice", age_band="adult")
    order = fill_bank(settings, alice, 45)
    known = fill_bank(settings, alice, 3, "known", skip=45)
    as_user(client, alice_t)
    before = row_counts(settings)
    body = bank_list(client)
    assert shape(body) == (45, 20, 25) and ids(body) == order[:20]  # the preview is the head of the very list a member gets
    assert shape(bank_list(client, "known")) == (3, 3, 0) and ids(bank_list(client, "known")) == known  # fewer words than the preview: nothing is locked
    assert row_counts(settings) == before and q1(settings, "SELECT COUNT(*) FROM member_events") == 0  # still a read: nothing written
    assert client.get("/api/bank?state=learning").json()["total"] == 45  # a product gate, not secrecy: the bank page lists every word
    # a member: the whole set, in the same order
    [code] = make_codes(client, root_t, days=30)
    as_user(client, alice_t)
    assert redeem(client, code).status_code == 200
    body = bank_list(client)
    assert shape(body) == (45, 45, 0) and ids(body) == order
    # the membership runs out: the preview again — at the very instant it ends
    frozen_clock.set(START + timedelta(days=30, hours=14, minutes=59, seconds=59))  # 23:59:59 on the last day (含当天)
    assert shape(bank_list(client)) == (45, 45, 0)
    frozen_clock.advance(seconds=1)
    assert shape(bank_list(client)) == (45, 20, 25) and ids(bank_list(client)) == order[:20]


def test_the_child_of_a_member_and_the_admin_hear_everything(member_client: TestClient, settings, frozen_clock):
    client = member_client
    root, root_t = person(settings, "root", role="admin")
    mum, mum_t = person(settings, "mum", kind="guardian", age_band="adult")
    kid, kid_t = person(settings, "kid", age_band="u14", guardian=mum)
    order = fill_bank(settings, kid, 45)
    fill_bank(settings, root, 45)
    fill_bank(settings, mum, 25)
    as_user(client, root_t)
    assert shape(bank_list(client)) == (45, 45, 0)  # an admin is always a member
    as_user(client, kid_t)
    assert shape(bank_list(client)) == (45, 20, 25)
    as_user(client, mum_t)
    assert shape(bank_list(client)) == (25, 20, 5)
    [code] = make_codes(client, root_t, days=30)
    as_user(client, mum_t)
    assert redeem(client, code).status_code == 200 and shape(bank_list(client)) == (25, 25, 0)
    as_user(client, kid_t)
    body = bank_list(client)
    assert shape(body) == (45, 45, 0) and ids(body) == order  # one membership covers the guardian and the child
    assert q1(settings, "SELECT COUNT(*) FROM memberships") == 1
    run(settings, "UPDATE users SET guardian_user_id = NULL, age_band = '14plus' WHERE id = ?", (kid,))  # set free: no longer covered, from the next request on
    assert shape(bank_list(client)) == (45, 20, 25)
    run(settings, "UPDATE users SET guardian_user_id = ? WHERE id = ?", (mum, kid))
    frozen_clock.advance(days=31)  # the guardian's membership has run out
    assert shape(bank_list(client)) == (45, 20, 25)
    as_user(client, mum_t)
    assert shape(bank_list(client)) == (25, 20, 5)


@pytest.mark.parametrize("gated, free", [("known", "learning"), ("learning", "known")])
def test_133_gates_the_bank_set_that_was_asked_for_and_not_the_other(settings, frozen_clock, gated, free):
    with member_site(settings, frozen_clock, member_listen_sources=(gated,), member_listen_preview=2) as client:
        alice, alice_t = person(settings, "alice", age_band="adult")
        order = {"learning": fill_bank(settings, alice, 5), "known": fill_bank(settings, alice, 4, "known", skip=5)}
        as_user(client, alice_t)
        whole = bank_list(client, free)
        assert shape(whole) == (len(order[free]), len(order[free]), 0) and ids(whole) == order[free]  # not a gated source: the whole set
        body = bank_list(client, gated)
        assert shape(body) == (len(order[gated]), 2, len(order[gated]) - 2) and ids(body) == order[gated][:2]  # the source is the `state` of the request


# --------------------------------------------------------------------------------------- today's list
def kid_with_assigned_words(client: TestClient, settings) -> dict:
    """A learner with three reviews due today and two words the admin assigned for today; returns ids, tokens and today's whole
    playlist as the learner hears it while a member."""
    root, root_t = person(settings, "root", role="admin")
    kid, kid_t = person(settings, "kid", age_band="14plus", daily_new_count=3, daily_screen_count=0, max_reviews=60)
    as_user(client, kid_t)
    for lemma in ("cat", "dog", "glass"):
        learning(client, settings, kid, lemma, days_left=0)
    as_user(client, root_t)
    r = client.post("/api/assignments", json={"learner_id": kid, "text": "apple\nbank", "mode": "today"})
    assert r.status_code == 201, r.text
    as_user(client, kid_t)
    assert client.post("/api/today/build").status_code == 200
    return {"root_t": root_t, "kid": kid, "kid_t": kid_t}


def test_todays_list_is_free_by_default(member_client: TestClient, settings):
    who = kid_with_assigned_words(member_client, settings)
    as_user(member_client, who["kid_t"])
    body = today_list(member_client)
    assert body["locked"] == 0 and sorted(i["display"] for i in body["items"]) == ["apple", "bank", "cat", "dog", "glass"]
    assert sorted(i["display"] for i in body["items"] if i["assigned"]) == ["apple", "bank"]
    assert shape(bank_list(member_client)) == (3, 3, 0)  # cat, dog, glass are 学习中: fewer than the preview


def test_todays_list_is_gated_only_when_configured_and_never_withholds_an_assigned_word(settings, frozen_clock):
    with member_site(settings, frozen_clock, member_listen_sources=("today",), member_listen_preview=1) as client:
        who = kid_with_assigned_words(client, settings)
        fill_bank(settings, who["kid"], 30, skip=20)  # a bank set far longer than the preview
        # the whole list, heard as a member (the admin grants a day, then takes it back)
        as_user(client, who["root_t"])
        assert client.post(f"/api/admin/users/{who['kid']}/membership", json={"days": 1}).status_code == 200
        as_user(client, who["kid_t"])
        whole = today_list(client)
        assert whole["locked"] == 0 and len(whole["items"]) == 5
        as_user(client, who["root_t"])
        assert client.post(f"/api/admin/users/{who['kid']}/membership", json={"days": -3660}).status_code == 200
        as_user(client, who["kid_t"])
        before = row_counts(settings)
        body = today_list(client)
        assigned = [i for i in whole["items"] if i["assigned"]]
        others = [i for i in whole["items"] if not i["assigned"]]
        assert len(assigned) == 2 and len(others) == 3
        kept = [i for i in whole["items"] if i["assigned"] or i == others[0]]  # every assigned word, and one of the others — the first
        assert body == {**whole, "items": kept, "locked": 2}
        assert row_counts(settings) == before
        # the bank sets are not on the list of sources now: whole
        assert shape(bank_list(client)) == (33, 33, 0)
        assert client.get("/api/membership").json()["listen_sources"] == ["today"] and client.get("/api/membership").json()["listen_preview"] == 1
    with member_site(settings, frozen_clock, member_listen_sources=("today", "learning", "known"), member_listen_preview=0) as client:
        as_user(client, who["kid_t"])
        body = today_list(client)
        assert [i["display"] for i in body["items"]] == [i["display"] for i in assigned] and body["locked"] == 3  # a preview of 0 still plays what was assigned
        assert all(i["assigned"] for i in body["items"])
        empty = bank_list(client)
        assert shape(empty) == (33, 0, 33) and empty["items"] == []  # a preview of 0: no word of a bank set
        assert shape(bank_list(client, "known")) == (0, 0, 0)  # an empty set is empty, not locked
        as_user(client, who["root_t"])
        assert today_list(client) == {"batch_id": None, "local_date": "2026-10-14", "items": [], "locked": 0}  # the admin has no batch today — and no gate

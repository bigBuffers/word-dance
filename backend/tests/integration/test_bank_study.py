"""自由复习 /api/bank/study* (API.md 130–132, services/bank_study.py) through the TestClient with a frozen clock: the deck's three
tiers and the local-day boundary → cards equal to the today payload → grades ahead of the due date → the daily list's open
item → 已认识 words → 已掌握 + restore → duplicate events → the refusals."""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from test_today_flow import START, UTC, as_user, grade as grade_item, items_by_kind, make_user, mark, q1, qrows, row_counts, run, word_id
from wd.clock import day_start, to_iso
from wd.services import bank_study, srs

TZ = "Asia/Shanghai"
TODAY = date(2026, 10, 14)  # the local date of START (09:00 Shanghai)
CARD_KEYS = {"word", "mine", "content", "content_state", "content_deferred_until", "image", "requeue_at", "preview"}
GRADE_KEYS = {"word_id", "state", "mine", "requeue_at", "next_due_zh", "mastery_suggested", "preview", "via", "duplicate"}
PREVIEW_KEYS = {"again", "hard", "good", "master", "skip"}


# -------------------------------------------------------------------------------------------- helpers
def due_in(days: int) -> str:
    """``due_at`` of a word due ``days`` days after TODAY: local midnight of that day, as the SRS writes it."""
    return to_iso(day_start(TODAY + timedelta(days=days), TZ))


def set_row(settings, uid: int, wid: int, **cols) -> None:
    run(settings, f"UPDATE user_words SET {', '.join(f'{k} = ?' for k in cols)} WHERE user_id = ? AND word_id = ?", (*cols.values(), uid, wid))


def learning(client: TestClient, settings, uid: int, lemma: str, *, interval: int = 8, days_left: int = 4, **cols) -> int:
    """Put ``lemma`` into the bank as a 学习中 word in the review phase, due ``days_left`` days from TODAY; returns its word id."""
    wid = word_id(settings, lemma)
    mark(client, wid, context="browse")
    set_row(settings, uid, wid, **{"state": "learning", "interval_days": interval, "due_at": due_in(days_left), "step": 0, "ease": 2.5, "repetitions": 3, "consecutive_good": 1, **cols})
    return wid


def known(client: TestClient, settings, lemma: str) -> int:
    wid = word_id(settings, lemma)
    assert mark(client, wid, "known", context="browse")["state"] == "known"
    return wid


def row(settings, uid: int, wid: int) -> dict:
    (r,) = qrows(settings, "SELECT * FROM user_words WHERE user_id = ? AND word_id = ?", (uid, wid))
    return r


def logs(settings, uid: int, wid: int) -> list[dict]:
    return qrows(settings, "SELECT action, context, prev_state, new_state, prev_interval, new_interval, batch_id, push_item_id, client_event_id, elapsed_ms, local_date FROM review_logs WHERE user_id = ? AND word_id = ? ORDER BY id", (uid, wid))


def day_stats(settings, uid: int, local_date: str = "2026-10-14") -> dict:
    rows = qrows(settings, "SELECT graded, again, hard, good, mastered, known, added, study_ms FROM daily_stats WHERE user_id = ? AND local_date = ?", (uid, local_date))
    return rows[0] if rows else {}


def deck(client: TestClient, state: str = "learning") -> dict:
    r = client.get(f"/api/bank/study?state={state}")
    assert r.status_code == 200, r.text
    return r.json()


def cards(client: TestClient, ids) -> list[dict]:
    r = client.get("/api/bank/study/cards?ids=" + ",".join(str(i) for i in ids))
    assert r.status_code == 200, r.text
    return r.json()["items"]


def study(client: TestClient, wid: int, g: str, *, status: int = 200, event: str | None = None, elapsed_ms: int | None = 1500) -> dict:
    body: dict = {"client_event_id": event or str(uuid.uuid4()), "grade": g}
    if elapsed_ms is not None:
        body["elapsed_ms"] = elapsed_ms
    r = client.post(f"/api/bank/study/{wid}/grade", json=body)
    assert r.status_code == status, r.text
    return r.json()


def add_content(settings, wid: int, lemma: str) -> None:
    content = {
        "word": lemma, "valid": True, "meaning_zh": "n. 测试义", "meaning_en": "a test sense", "examples": [{"en": f"This is {lemma}.", "zh": "这是一个例句。"}],
        "collocations": [], "mnemonic_zh": "", "image_keywords": [lemma], "image_alt_zh": "示意", "difficulty": 1,
        "version": 1, "prompt_version": "content-v1", "model": "claude-sonnet-fake", "created_at": "2026-10-14T00:00:00Z",
    }
    cid = run(settings, "INSERT INTO word_contents(word_id, version, prompt_version, model, content_json) VALUES (?, 1, 'content-v1', 'm', ?)", (wid, json.dumps(content, ensure_ascii=False)))
    run(settings, "UPDATE words SET active_content_id = ?, content_state = 'ready' WHERE id = ?", (cid, wid))


@pytest.fixture
def alice(client: TestClient, settings, frozen_clock) -> int:
    frozen_clock.set(START)
    uid, token = make_user(settings, "alice", daily_new_count=3, daily_screen_count=0, max_reviews=60)
    as_user(client, token)
    return uid


# ----------------------------------------------------------------------------------------------- deck (130)
def test_deck_is_due_first_then_longest_unreviewed_and_the_words_graded_today_last(client: TestClient, settings, frozen_clock, alice):
    w = {}
    # tier 1 — due and not graded today: a step row without a due date first, then the most overdue
    w["cat"] = learning(client, settings, alice, "cat", step=1, due_at=None, last_graded_at="2026-10-12T02:00:00Z")
    w["apple"] = learning(client, settings, alice, "apple", days_left=-1, last_graded_at="2026-10-10T02:00:00Z")
    w["bank"] = learning(client, settings, alice, "bank", days_left=0, last_graded_at="2026-10-11T02:00:00Z")  # due today: before today's end
    # tier 2 — not due, not graded today: never graded first (by added_at), then longest unreviewed
    w["dog"] = learning(client, settings, alice, "dog", days_left=5, added_at="2026-10-02T00:00:00Z")
    w["run"] = learning(client, settings, alice, "run", days_left=3, added_at="2026-10-01T00:00:00Z")
    w["glass"] = learning(client, settings, alice, "glass", days_left=9, last_graded_at="2026-10-01T02:00:00Z")
    w["house"] = learning(client, settings, alice, "house", days_left=1, last_graded_at="2026-10-13T15:00:00Z")  # 23:00 Shanghai yesterday
    # tier 3 — graded today (the local day began at 2026-10-13T16:00:00Z), a due word among them
    w["water"] = learning(client, settings, alice, "water", days_left=0, last_graded_at="2026-10-13T18:00:00Z")
    w["book"] = learning(client, settings, alice, "book", days_left=6, last_graded_at="2026-10-13T17:00:00Z")  # 01:00 Shanghai today
    # not in the deck: a merged word, the other states, another learner's words
    child = learning(client, settings, alice, "child", days_left=-3)
    run(settings, "UPDATE words SET merged_into_word_id = ? WHERE id = ?", (w["cat"], child))
    mark(client, word_id(settings, "happy"), context="browse")
    learning(client, settings, alice, "teacher")
    mark(client, word_id(settings, "teacher"), "mastered", context="bank")
    learning(client, settings, alice, "mountain")
    mark(client, word_id(settings, "mountain"), "remove", context="bank")
    good, go = known(client, settings, "good"), known(client, settings, "go")
    alice_token = client.cookies.get("wd_session")
    bob, bob_token = make_user(settings, "bob")
    as_user(client, bob_token)
    computer = learning(client, settings, bob, "computer", days_left=-2)
    assert deck(client) == {"state": "learning", "total": 1, "pending": 1, "due": 1, "ids": [computer]}
    assert deck(client, "known") == {"state": "known", "total": 0, "pending": 0, "due": 0, "ids": []}
    as_user(client, alice_token)

    before = row_counts(settings)
    d = deck(client)
    assert d["ids"] == [w[k] for k in ("cat", "apple", "bank", "run", "dog", "glass", "house", "book", "water")]
    assert (d["state"], d["total"], d["pending"], d["due"]) == ("learning", 9, 7, 3)
    k = deck(client, "known")
    assert k == {"state": "known", "total": 2, "pending": 2, "due": 0, "ids": [good, go]}  # never graded: by added_at, then id
    assert row_counts(settings) == before  # a GET: no row written, no job queued

    # a graded word drops to the back, whatever its tier was — no cursor, the row itself says where the walk is
    frozen_clock.advance(minutes=1)
    study(client, w["apple"], "good")
    study(client, good, "good")
    d = deck(client)
    assert d["ids"] == [w[k] for k in ("cat", "bank", "run", "dog", "glass", "house", "book", "water", "apple")]
    assert (d["total"], d["pending"], d["due"]) == (9, 6, 2)
    assert deck(client, "known") == {"state": "known", "total": 2, "pending": 1, "due": 0, "ids": [go, good]}
    # the next local day everything is pending again; the word graded today is now the longest reviewed, not the first
    frozen_clock.set(datetime(2026, 10, 14, 16, 30, tzinfo=UTC))  # 00:30 Shanghai on the 15th
    d = deck(client)
    assert (d["total"], d["pending"]) == (9, 9) and d["ids"].index(w["apple"]) > d["ids"].index(w["book"])
    assert set(d["ids"][: d["due"]]) == {w["cat"], w["bank"], w["water"], w["house"]}  # house is due on the 15th


def test_a_word_left_in_its_10_minute_step_stays_at_the_front_of_the_deck(client: TestClient, settings, frozen_clock, alice):
    """不熟悉 outside an open item (and 不熟悉 / 模糊 on a 已认识 word) leaves the word in its step with ``last_graded_at`` = now. Such a
    word is not walked yet: whenever the deck is asked again — the same day or the next — it is pending, due and FIRST, as the
    daily study brings such a card back on re-entry. Filed under "graded today" it would not be met again that day, and the next
    day it would sort behind the whole overdue backlog (its due time is later than every midnight due date)."""
    apple = learning(client, settings, alice, "apple", days_left=-8)
    bank = learning(client, settings, alice, "bank", days_left=-5)
    cat = learning(client, settings, alice, "cat", days_left=-2)
    dog = learning(client, settings, alice, "dog", days_left=0)
    glass = learning(client, settings, alice, "glass", days_left=6, last_graded_at="2026-10-01T02:00:00Z")
    good, go = known(client, settings, "good"), known(client, settings, "go")
    set_row(settings, alice, go, step=1, due_at="2026-10-01T00:00:00Z")  # a 已认识 row may keep the step of its earlier life: no step of this deck
    assert deck(client) == {"state": "learning", "total": 5, "pending": 5, "due": 4, "ids": [apple, bank, cat, dog, glass]}
    assert deck(client, "known") == {"state": "known", "total": 2, "pending": 2, "due": 0, "ids": [good, go]}

    assert study(client, cat, "again")["requeue_at"] == "2026-10-14T01:10:00Z"
    frozen_clock.advance(minutes=1)
    assert study(client, apple, "good")["requeue_at"] is None  # walked: to the back
    assert study(client, good, "hard")["requeue_at"] == "2026-10-14T01:11:00Z"  # a 已认识 word sent into study the same way
    assert study(client, go, "good")["state"] == "known"
    frozen_clock.advance(minutes=1)
    assert study(client, bank, "again")["requeue_at"] == "2026-10-14T01:12:00Z"
    # the learner leaves before a parked card returns. At once, or when the steps have long run out: the three step words lead the
    # deck in the order their steps end, then the words not walked yet, the walked one last — and `pending` / `due` count them
    for minutes in (0, 30):
        frozen_clock.advance(minutes=minutes)
        assert deck(client) == {"state": "learning", "total": 6, "pending": 5, "due": 4, "ids": [cat, good, bank, dog, glass, apple]}, minutes
    assert deck(client, "known") == {"state": "known", "total": 1, "pending": 0, "due": 0, "ids": [go]}  # graded today, whatever its stale step says

    # 模糊 repeats the step (still in front, its step ends last now); 记住了 graduates the card: walked, to the back
    assert study(client, cat, "hard")["requeue_at"] == "2026-10-14T01:42:00Z"
    d = deck(client)
    assert (d["ids"], d["pending"], d["due"]) == ([good, bank, cat, dog, glass, apple], 5, 4)
    back = study(client, cat, "good")
    assert (back["requeue_at"], back["mine"]["srs"]["step"]) == (None, 0)
    d = deck(client)
    assert (d["ids"], d["pending"], d["due"]) == ([good, bank, dog, glass, apple, cat], 4, 3)

    # the next local day the two words still in their step come before the overdue backlog, not behind it
    frozen_clock.set(datetime(2026, 10, 14, 16, 30, tzinfo=UTC))  # 00:30 Shanghai on the 15th
    d = deck(client)
    assert (d["ids"], d["pending"], d["due"]) == ([good, bank, dog, glass, apple, cat], 6, 3)
    assert study(client, bank, "good")["requeue_at"] is None
    d = deck(client)
    assert (d["ids"], d["pending"], d["due"]) == ([good, dog, glass, apple, cat, bank], 5, 2)


def test_deck_wants_one_of_the_two_states(client: TestClient, settings, alice):
    for query in ("", "?state=mastered", "?state=active", "?state=learning&sort=due"):
        r = client.get("/api/bank/study" + query)
        assert r.status_code == 400 and r.json()["error"]["code"] == "validation_error", query
    assert deck(client) == {"state": "learning", "total": 0, "pending": 0, "due": 0, "ids": []}


# ---------------------------------------------------------------------------------------------- cards (131)
def test_cards_are_the_word_level_part_of_the_today_payload_in_request_order(client: TestClient, settings, frozen_clock, alice):
    dog = learning(client, settings, alice, "dog", days_left=0)
    absorb = learning(client, settings, alice, "absorb", days_left=-2)
    add_content(settings, dog, "dog")
    run(settings, "INSERT INTO bank_suggestions(user_id, type, status, payload_json) VALUES (?, 'confusable_group', 'accepted', ?)", (alice, json.dumps({"group": ["absorb", "absurd", "abstract"]})))
    apple = word_id(settings, "apple")
    mark(client, apple, context="browse")
    today = client.post("/api/today/build").json()
    (new_item,) = items_by_kind(today, "new")
    grade_item(client, new_item["item_id"], "good")  # apple: learning now, in its 10-minute step, content queued
    today = client.get("/api/today").json()
    by_word = {i["word"]["id"]: i for i in today["batch"]["items"]}
    assert set(by_word) == {dog, absorb, apple}

    before = row_counts(settings)
    got = cards(client, [apple, dog, absorb])
    assert row_counts(settings) == before
    assert [c["word"]["id"] for c in got] == [apple, dog, absorb] and all(set(c) == CARD_KEYS and set(c["preview"]) == PREVIEW_KEYS for c in got)
    for card in got:
        item = by_word[card["word"]["id"]]
        assert {k: v for k, v in card.items() if k != "preview"} == {k: item[k] for k in CARD_KEYS - {"preview"}}
    a, d, ab = got
    assert a["requeue_at"] == "2026-10-14T01:10:00Z" and a["content_state"] == "queued" and a["content"] is None and a["image"]["kind"] == "card"
    assert d["content"]["meaning_zh"] == "n. 测试义" and d["content_state"] == "ready" and d["requeue_at"] is None and d["mine"]["state"] == "learning"
    assert ab["word"]["confusables"] == ["absurd", "abstract"] and ab["word"]["forms"] == ["absorbed", "absorbing", "absorbs"] and ab["word"]["dance"]["letters"] == ["ab", "sorb"]
    assert [c["word"]["id"] for c in cards(client, [absorb, apple])] == [absorb, apple]  # the order asked for, not the deck's

    # left out without a word: unknown ids, a word I have no row for, rows outside the two decks, a merged word
    happy, teacher, cat = word_id(settings, "happy"), learning(client, settings, alice, "teacher"), learning(client, settings, alice, "cat")
    mark(client, happy, context="browse")  # new
    mark(client, teacher, "mastered", context="bank")
    run(settings, "UPDATE words SET merged_into_word_id = ? WHERE id = ?", (dog, cat))
    good = known(client, settings, "good")
    before = row_counts(settings)
    got = cards(client, [999999, happy, good, word_id(settings, "computer"), teacher, cat, dog])
    assert [c["word"]["id"] for c in got] == [good, dog]
    assert got[0]["mine"]["state"] == "known" and got[0]["preview"] == {"again": "转入学习中", "hard": "转入学习中", "good": "已认识", "master": "已认识", "skip": "已跳过"}
    assert cards(client, [999999]) == []
    assert row_counts(settings) == before  # GETs: nothing written, no content / dance / image job queued by showing a card


def test_cards_take_one_to_thirty_distinct_ids(client: TestClient, settings, alice):
    dog = learning(client, settings, alice, "dog")
    assert len(cards(client, [dog, *range(900001, 900001 + bank_study.CARDS_MAX - 1)])) == 1  # 30 ids
    for query in ("", "?ids=", f"?ids={','.join(str(i) for i in range(1, bank_study.CARDS_MAX + 2))}", "?ids=1,,2", "?ids=a", f"?ids={dog},{dog}", "?ids=0", "?ids=-1", "?ids=1, 2", "?ids=1.5", "?ids=1&state=learning", "?ids=9999999999999999999"):
        r = client.get("/api/bank/study/cards" + query)
        assert r.status_code == 400 and r.json()["error"]["code"] == "validation_error", query
    assert "ids" in client.get("/api/bank/study/cards?ids=1,1").json()["error"]["details"]["fields"]


# -------------------------------------------------------------------------- grades ahead of the due date (132)
def test_an_early_good_grows_by_the_days_elapsed_and_a_second_one_the_same_day_changes_nothing(client: TestClient, settings, frozen_clock, alice):
    wid = learning(client, settings, alice, "apple", interval=8, days_left=4)  # 4 of its 8 days have passed
    before, items_before = row(settings, alice, wid), q1(settings, "SELECT COUNT(*) FROM push_items")
    event = str(uuid.uuid4())
    g = study(client, wid, "good", event=event)
    grown = max(8, srs.fuzz(before["id"], 3, 10))  # rnd(4 × 2.5) = 10, not the 20 of an on-time review
    assert set(g) == GRADE_KEYS and (g["word_id"], g["state"], g["via"], g["duplicate"], g["requeue_at"], g["mastery_suggested"]) == (wid, "learning", "bank", False, None, False)
    assert g["next_due_zh"] == f"{grown} 天后" and g["mine"]["srs"]["interval_days"] == grown and g["mine"]["srs"]["due_at"] == due_in(grown)
    after = row(settings, alice, wid)
    assert (after["ease"], after["consecutive_good"], after["repetitions"], after["lapses"], after["step"], after["last_graded_at"]) == (2.5, 1, 4, 0, 0, "2026-10-14T01:00:00Z")
    assert after["times_pushed"] == before["times_pushed"] and q1(settings, "SELECT COUNT(*) FROM push_items") == items_before  # nothing of the daily list is touched
    assert logs(settings, alice, wid)[-1] == {
        "action": "good", "context": "bank", "prev_state": "learning", "new_state": "learning", "prev_interval": 8, "new_interval": grown,
        "batch_id": None, "push_item_id": None, "client_event_id": event, "elapsed_ms": 1500, "local_date": "2026-10-14",
    }
    assert day_stats(settings, alice) == {"graded": 1, "again": 0, "hard": 0, "good": 1, "mastered": 0, "known": 0, "added": 1, "study_ms": 1500}  # counts like a card of the daily list

    # met again the same day (再来一轮, a second device): only the counters move
    frozen_clock.advance(hours=2)
    again_today = study(client, wid, "good")
    assert (again_today["mine"]["srs"]["interval_days"], again_today["mine"]["srs"]["due_at"], again_today["next_due_zh"]) == (grown, due_in(grown), f"{grown} 天后")
    assert (again_today["mine"]["srs"]["repetitions"], again_today["mine"]["srs"]["consecutive_good"], again_today["mine"]["srs"]["ease"]) == (5, 1, 2.5)
    assert day_stats(settings, alice)["graded"] == 2


def test_an_early_good_without_growth_and_an_early_hard_leave_interval_and_due_date_alone(client: TestClient, settings, frozen_clock, alice):
    wid = learning(client, settings, alice, "apple", interval=8, days_left=7, consecutive_good=2)  # one day elapsed: rnd(1 × 2.5) = 3 is no growth
    g = study(client, wid, "good")
    assert (g["next_due_zh"], g["mine"]["srs"]["interval_days"], g["mine"]["srs"]["due_at"], g["requeue_at"]) == ("7 天后", 8, due_in(7), None)
    assert (g["mine"]["srs"]["consecutive_good"], g["mine"]["srs"]["ease"], g["mine"]["srs"]["repetitions"], g["mine"]["srs"]["last_graded_at"]) == (2, 2.5, 4, "2026-10-14T01:00:00Z")

    hard = learning(client, settings, alice, "bank", interval=20, days_left=12, consecutive_good=2)
    h = study(client, hard, "hard")
    assert (h["next_due_zh"], h["mine"]["srs"]["interval_days"], h["mine"]["srs"]["due_at"]) == ("12 天后", 20, due_in(12))
    assert (h["mine"]["srs"]["ease"], h["mine"]["srs"]["consecutive_good"], h["via"], h["requeue_at"]) == (2.35, 0, "bank", None)
    frozen_clock.advance(minutes=5)
    for _ in range(3):  # 模糊 costs its ease once a day
        h = study(client, hard, "hard")
        assert (h["mine"]["srs"]["ease"], h["mine"]["srs"]["interval_days"], h["mine"]["srs"]["due_at"], h["next_due_zh"]) == (2.35, 20, due_in(12), "12 天后")
    assert [l["action"] for l in logs(settings, alice, hard)][-4:] == ["hard"] * 4 and day_stats(settings, alice)["hard"] == 4
    frozen_clock.advance(days=1)
    assert study(client, hard, "hard")["mine"]["srs"]["ease"] == 2.2

    # a row due further away than its interval (an import): nothing moves, least of all the due date towards today
    far = learning(client, settings, alice, "cat", interval=5, days_left=100)
    f = study(client, far, "good")
    assert (f["mine"]["srs"]["interval_days"], f["mine"]["srs"]["due_at"], f["next_due_zh"]) == (5, due_in(100), "约 3 个月后")


def test_an_early_again_is_the_ordinary_lapse_and_the_card_comes_back_in_the_session(client: TestClient, settings, frozen_clock, alice):
    wid = learning(client, settings, alice, "apple", interval=8, days_left=4)
    g = study(client, wid, "again")
    assert (g["state"], g["via"], g["next_due_zh"], g["requeue_at"]) == ("learning", "bank", "10 分钟后", "2026-10-14T01:10:00Z")
    assert (g["mine"]["srs"]["lapses"], g["mine"]["srs"]["ease"], g["mine"]["srs"]["step"], g["mine"]["srs"]["interval_days"], g["mine"]["srs"]["consecutive_good"]) == (1, 2.3, 1, 8, 0)
    assert g["preview"] == {"again": "10 分钟后", "hard": "10 分钟后", "good": "4 天后", "master": "已掌握", "skip": "已跳过"}
    (card,) = cards(client, [wid])
    assert card["requeue_at"] == "2026-10-14T01:10:00Z" and card["preview"] == g["preview"]
    frozen_clock.advance(minutes=10)
    back = study(client, wid, "good")  # relearned at half the interval; the card is finished for the session
    assert (back["requeue_at"], back["next_due_zh"], back["mine"]["srs"]["interval_days"], back["mine"]["srs"]["step"], back["mine"]["srs"]["due_at"]) == (None, "4 天后", 4, 0, due_in(4))
    assert [(l["action"], l["context"]) for l in logs(settings, alice, wid)][-2:] == [("again", "bank"), ("good", "bank")]
    assert (day_stats(settings, alice)["graded"], day_stats(settings, alice)["again"], day_stats(settings, alice)["good"]) == (2, 1, 1)


def test_a_due_word_and_a_step_word_outside_any_batch_take_the_ordinary_rule(client: TestClient, settings, frozen_clock, alice):
    due = learning(client, settings, alice, "apple", interval=1, days_left=0)
    overdue = learning(client, settings, alice, "bank", interval=10, days_left=-5, repetitions=5)
    step = learning(client, settings, alice, "cat", interval=0, step=1, due_at="2026-10-13T08:00:00Z", repetitions=1, consecutive_good=0)  # left in its step yesterday
    assert q1(settings, "SELECT COUNT(*) FROM push_batches") == 0
    g = study(client, due, "good")
    assert (g["via"], g["next_due_zh"], g["mine"]["srs"]["interval_days"], g["mine"]["srs"]["due_at"], g["mine"]["srs"]["consecutive_good"]) == ("bank", "3 天后", 3, due_in(3), 2)
    o = study(client, overdue, "good")
    credit = srs.fuzz(row(settings, alice, overdue)["id"], 5, 31)  # rnd((10 + 5 / 2) × 2.5): the overdue credit of the daily rule
    assert (o["mine"]["srs"]["interval_days"], o["next_due_zh"], o["mine"]["srs"]["due_at"]) == (credit, f"{credit} 天后", due_in(credit))
    s = study(client, step, "hard")
    assert (s["requeue_at"], s["next_due_zh"], s["mine"]["srs"]["step"]) == ("2026-10-14T01:10:00Z", "10 分钟后", 1)
    frozen_clock.advance(minutes=10)
    s = study(client, step, "good")
    assert (s["requeue_at"], s["next_due_zh"], s["mine"]["srs"]["interval_days"], s["mine"]["srs"]["step"]) == (None, "明天", 1, 0)
    assert all(l["context"] == "bank" and l["batch_id"] is None and l["push_item_id"] is None for wid in (due, overdue, step) for l in logs(settings, alice, wid)[1:])
    assert (day_stats(settings, alice)["graded"], day_stats(settings, alice)["good"], day_stats(settings, alice)["hard"]) == (4, 3, 1)
    assert q1(settings, "SELECT COUNT(*) FROM push_batches") == 0 and q1(settings, "SELECT COUNT(*) FROM push_items") == 0


@pytest.mark.parametrize("g", ["again", "hard", "good"])
def test_the_previews_of_a_learning_card_are_what_the_grade_then_answers(client: TestClient, settings, frozen_clock, alice, g):
    words = {
        "early, growing": learning(client, settings, alice, "apple", interval=8, days_left=2),
        "early, not growing": learning(client, settings, alice, "bank", interval=8, days_left=7),
        "due tomorrow": learning(client, settings, alice, "cat", interval=1, days_left=1),
        "due today": learning(client, settings, alice, "dog", interval=3, days_left=0),
        "overdue": learning(client, settings, alice, "glass", interval=20, days_left=-9),
        "in its step": learning(client, settings, alice, "house", interval=6, step=1, due_at="2026-10-14T00:55:00Z"),
        "graded today": learning(client, settings, alice, "water", interval=30, days_left=12, last_graded_at="2026-10-13T20:00:00Z"),
    }
    previews = {c["word"]["id"]: c["preview"] for c in cards(client, list(words.values()))}
    frozen_clock.advance(minutes=3)
    for name, wid in words.items():
        assert previews[wid]["master"] == "已掌握" and previews[wid]["skip"] == "已跳过", name
        answer = study(client, wid, g)
        assert answer["next_due_zh"] == previews[wid][g], name
        (card,) = cards(client, [wid])
        assert card["preview"] == answer["preview"] and card["mine"] == answer["mine"], name  # the response patches the card: same row, same preview
    assert previews[words["early, not growing"]] == {"again": "10 分钟后", "hard": "7 天后", "good": "7 天后", "master": "已掌握", "skip": "已跳过"}
    assert previews[words["in its step"]] == {"again": "10 分钟后", "hard": "10 分钟后", "good": "3 天后", "master": "已掌握", "skip": "已跳过"}


# ------------------------------------------------------------------------------ the daily list's open item
def test_a_word_with_an_open_item_of_todays_list_is_graded_there(client: TestClient, settings, frozen_clock, alice):
    dog = learning(client, settings, alice, "dog", interval=8, days_left=0)
    cat = learning(client, settings, alice, "cat", interval=8, days_left=-1)
    apple, bank = word_id(settings, "apple"), word_id(settings, "bank")
    mark(client, apple, context="browse")
    mark(client, bank, context="browse")
    today = client.post("/api/today/build").json()
    items = {i["word"]["id"]: i["item_id"] for i in today["batch"]["items"]}
    assert [i["kind"] for i in today["batch"]["items"]].count("review") == 2 and today["batch"]["counts"]["done"] == 0
    batch_id = today["batch"]["id"]

    preview = cards(client, [dog])[0]["preview"]
    event = str(uuid.uuid4())
    g = study(client, dog, "good", event=event)
    iv = g["mine"]["srs"]["interval_days"]
    assert set(g) == GRADE_KEYS and (g["via"], g["state"], g["duplicate"], g["requeue_at"], g["word_id"]) == ("today", "learning", False, None, dog)
    assert 19 <= iv <= 21 and g["next_due_zh"] == f"{iv} 天后" == preview["good"] and g["mine"]["srs"]["consecutive_good"] == 2  # the ordinary rule: 8 × 2.5
    assert qrows(settings, "SELECT result, graded_at FROM push_items WHERE id = ?", (items[dog],)) == [{"result": "good", "graded_at": "2026-10-14T01:00:00Z"}]
    assert logs(settings, alice, dog)[-1] == {
        "action": "good", "context": "today", "prev_state": "learning", "new_state": "learning", "prev_interval": 8, "new_interval": iv,
        "batch_id": batch_id, "push_item_id": items[dog], "client_event_id": event, "elapsed_ms": 1500, "local_date": "2026-10-14",
    }
    counts = client.get("/api/today").json()["batch"]["counts"]
    assert (counts["done"], counts["review_done"]) == (1, 1) and day_stats(settings, alice)["graded"] == 1
    # the item has its result now: a second grade the same day is a grade ahead of the due date, outside the batch — never a 409
    again_today = study(client, dog, "good")
    assert (again_today["via"], again_today["mine"]["srs"]["interval_days"], again_today["next_due_zh"]) == ("bank", iv, f"{iv} 天后")
    assert g["preview"]["good"] == f"{iv} 天后" and logs(settings, alice, dog)[-1]["context"] == "bank"

    # an intermediate grade leaves the item open, so the card's next grade goes to the item as well
    g = study(client, cat, "again")
    assert (g["via"], g["requeue_at"], g["next_due_zh"]) == ("today", "2026-10-14T01:10:00Z", "10 分钟后")
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (items[cat],)) is None
    frozen_clock.advance(minutes=10)
    g = study(client, cat, "good")
    assert (g["via"], g["requeue_at"], g["mine"]["srs"]["interval_days"]) == ("today", None, 4)
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (items[cat],)) == "good"

    # a word still 未学 is no card of this deck; once the daily study made it 学习中 its open item takes the grades
    r = study(client, apple, "good", status=409)
    assert r["error"]["code"] == "invalid_transition" and r["error"]["details"] == {"from": "new", "action": "good", "reason": "not_in_deck"}
    grade_item(client, items[apple], "good")
    frozen_clock.advance(minutes=10)
    g = study(client, apple, "good")
    assert (g["via"], g["next_due_zh"], g["requeue_at"]) == ("today", "明天", None) and q1(settings, "SELECT result FROM push_items WHERE id = ?", (items[apple],)) == "good"

    # 已掌握 through the item is the card grade of the daily study: it counts `graded` too, and restore re-opens the item
    grade_item(client, items[bank], "hard")
    graded_before = day_stats(settings, alice)["graded"]
    m = study(client, bank, "master", elapsed_ms=4000)
    assert (m["via"], m["state"], m["next_due_zh"], m["requeue_at"], m["mastery_suggested"]) == ("today", "mastered", "已掌握", None, False)
    assert m["preview"] == dict.fromkeys(PREVIEW_KEYS, "已掌握") and q1(settings, "SELECT result FROM push_items WHERE id = ?", (items[bank],)) == "master"
    assert (day_stats(settings, alice)["graded"], day_stats(settings, alice)["mastered"]) == (graded_before + 1, 1)
    final = client.get("/api/today").json()
    assert final["goal_met"] is True and final["batch"]["counts"]["done"] == 4  # the daily list was completed from here
    frozen_clock.advance(seconds=3)
    assert mark(client, bank, "restore", context="bank")["state"] == "learning"
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (items[bank],)) is None
    assert (day_stats(settings, alice)["graded"], day_stats(settings, alice)["mastered"]) == (graded_before, 0)


def test_an_open_item_decides_the_rule_also_for_a_word_that_is_not_due(client: TestClient, settings, frozen_clock, alice):
    """An assigned 学习中 word is an `extra` item of today's list although its due date lies ahead: graded on its item it takes the
    ordinary rule, as it would in the daily study — and the card's preview says so beforehand."""
    apple = learning(client, settings, alice, "apple", interval=8, days_left=4)
    mark(client, word_id(settings, "bank"), context="browse")
    batch_id = client.post("/api/today/build").json()["batch"]["id"]
    assert cards(client, [apple])[0]["preview"]["good"] == f"{max(8, srs.fuzz(row(settings, alice, apple)['id'], 3, 10))} 天后"  # no item yet: ahead of the due date
    item = run(settings, "INSERT INTO push_items(batch_id, word_id, user_word_id, kind, position) SELECT ?, word_id, id, 'extra', 9 FROM user_words WHERE user_id = ? AND word_id = ?", (batch_id, alice, apple))
    on_time = srs.fuzz(row(settings, alice, apple)["id"], 3, 20)
    assert cards(client, [apple])[0]["preview"]["good"] == f"{on_time} 天后"
    g = study(client, apple, "good")
    assert (g["via"], g["mine"]["srs"]["interval_days"], g["next_due_zh"]) == ("today", on_time, f"{on_time} 天后")
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (item,)) == "good" and logs(settings, alice, apple)[-1]["context"] == "extra"


def test_yesterdays_open_item_takes_the_grade_and_a_superseded_copy_never_does(client: TestClient, settings, frozen_clock, alice):
    dog = learning(client, settings, alice, "dog", interval=1, days_left=0)
    cat = learning(client, settings, alice, "cat", interval=1, days_left=0)
    day1 = client.post("/api/today/build").json()
    y_items = {i["word"]["id"]: i["item_id"] for i in day1["batch"]["items"]}
    frozen_clock.advance(days=1)  # 09:00 on the 15th, nothing graded yesterday, no batch yet today
    assert client.get("/api/today").json()["previous_open_batch"]["remaining"] == 2

    g = study(client, dog, "good")  # the late session's rule: yesterday's item is still the word's one gradable card
    assert (g["via"], g["mine"]["srs"]["interval_days"], g["next_due_zh"]) == ("today", 4, "4 天后")  # rnd((1 + 1 / 2) × 2.5): one day overdue
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (y_items[dog],)) == "good"
    last = logs(settings, alice, dog)[-1]
    assert (last["context"], last["batch_id"], last["push_item_id"], last["local_date"]) == ("today", day1["batch"]["id"], y_items[dog], "2026-10-15")
    assert client.get("/api/today").json()["previous_open_batch"]["remaining"] == 1

    # today's batch re-selects cat: yesterday's copy is superseded. Graded in the daily study, the word has no open item left —
    # "the latest ungraded row" would be yesterday's copy, and grade_item answers 409 for it
    day2 = client.post("/api/today/build").json()
    (t_item,) = [i["item_id"] for i in day2["batch"]["items"] if i["word"]["id"] == cat]
    assert grade_item(client, t_item, "good")["item"]["result"] == "good"
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (y_items[cat],)) is None
    assert cards(client, [cat])[0]["preview"]["good"] == "4 天后"  # the card says so beforehand: ahead of the due date, not 4 × 2.5
    g = study(client, cat, "good")
    assert (g["via"], g["mine"]["srs"]["interval_days"], g["next_due_zh"], g["requeue_at"]) == ("bank", 4, "4 天后", None)
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (y_items[cat],)) is None and logs(settings, alice, cat)[-1]["context"] == "bank"
    # … and before it is graded today, the open item is today's, not yesterday's
    bank = learning(client, settings, alice, "bank", interval=1, days_left=1)  # due on the 15th
    run(settings, "INSERT INTO push_items(batch_id, word_id, user_word_id, kind, position) SELECT ?, word_id, id, 'review', 8 FROM user_words WHERE user_id = ? AND word_id = ?", (day1["batch"]["id"], alice, bank))
    t_bank = run(settings, "INSERT INTO push_items(batch_id, word_id, user_word_id, kind, position) SELECT ?, word_id, id, 'review', 9 FROM user_words WHERE user_id = ? AND word_id = ?", (day2["batch"]["id"], alice, bank))
    g = study(client, bank, "good")
    assert g["via"] == "today" and logs(settings, alice, bank)[-1]["push_item_id"] == t_bank


# -------------------------------------------------------------------------------------- 已掌握 and restore
def test_master_outside_a_batch_is_the_bank_pages_mark_and_restore_takes_it_back(client: TestClient, settings, frozen_clock, alice):
    wid = learning(client, settings, alice, "apple", interval=8, days_left=4, last_graded_at="2026-10-10T01:00:00Z")
    before = row(settings, alice, wid)
    event = str(uuid.uuid4())
    m = study(client, wid, "master", event=event, elapsed_ms=4000)
    assert (m["state"], m["via"], m["next_due_zh"], m["requeue_at"], m["mastery_suggested"], m["duplicate"]) == ("mastered", "bank", "已掌握", None, False, False)
    assert m["preview"] == dict.fromkeys(PREVIEW_KEYS, "已掌握") and m["mine"]["mastered_at"] == "2026-10-14T01:00:00Z"
    last = logs(settings, alice, wid)[-1]
    assert (last["action"], last["context"], last["prev_state"], last["new_state"], last["client_event_id"], last["batch_id"]) == ("master", "bank", "learning", "mastered", event, None)
    stats = day_stats(settings, alice)
    assert (stats["mastered"], stats["graded"], stats["study_ms"]) == (1, 0, 0)  # a mark, not a card grade: no `graded`, no streak from it
    assert deck(client)["ids"] == [] and cards(client, [wid]) == []
    r = study(client, wid, "good", status=409)
    assert r["error"]["details"] == {"from": "mastered", "action": "good", "reason": "not_in_deck"}

    frozen_clock.advance(seconds=5)
    assert mark(client, wid, "restore", context="bank")["state"] == "learning"
    after = row(settings, alice, wid)
    assert {k: after[k] for k in ("state", "ease", "interval_days", "step", "repetitions", "due_at", "last_graded_at", "mastered_at")} == {k: before[k] for k in ("state", "ease", "interval_days", "step", "repetitions", "due_at", "last_graded_at", "mastered_at")}
    assert day_stats(settings, alice)["mastered"] == 0
    assert deck(client) == {"state": "learning", "total": 1, "pending": 1, "due": 0, "ids": [wid]}  # the old last_graded_at is back: first again
    assert cards(client, [wid])[0]["preview"]["master"] == "已掌握" and study(client, wid, "hard")["state"] == "learning"


# ----------------------------------------------------------------------------------------------- 已认识
def test_a_known_word_graded_good_stays_known_and_is_recorded(client: TestClient, settings, frozen_clock, alice):
    good, go = known(client, settings, "good"), known(client, settings, "go")
    frozen_clock.advance(minutes=30)
    before, counts = row(settings, alice, good), row_counts(settings)
    event = str(uuid.uuid4())
    g = study(client, good, "good", event=event)
    assert set(g) == GRADE_KEYS and (g["state"], g["via"], g["next_due_zh"], g["requeue_at"], g["mastery_suggested"], g["duplicate"]) == ("known", "bank", "已认识", None, False, False)
    assert g["preview"] == {"again": "转入学习中", "hard": "转入学习中", "good": "已认识", "master": "已认识", "skip": "已跳过"}
    assert g["mine"]["srs"]["last_graded_at"] == "2026-10-14T01:30:00Z" and g["mine"]["state"] == "known"
    after = row(settings, alice, good)
    assert {k: v for k, v in after.items() if k not in ("last_graded_at", "updated_at")} == {k: v for k, v in before.items() if k not in ("last_graded_at", "updated_at")}
    assert (after["last_graded_at"], after["updated_at"], after["due_at"], after["repetitions"]) == ("2026-10-14T01:30:00Z", "2026-10-14T01:30:00Z", None, 0)
    assert logs(settings, alice, good)[1:] == [{
        "action": "good", "context": "bank", "prev_state": "known", "new_state": "known", "prev_interval": 0, "new_interval": 0,
        "batch_id": None, "push_item_id": None, "client_event_id": event, "elapsed_ms": 1500, "local_date": "2026-10-14",
    }]
    stats = day_stats(settings, alice)
    assert (stats["graded"], stats["good"], stats["known"], stats["added"], stats["study_ms"]) == (1, 1, 2, 0, 1500)  # known 2 = the two marks above
    now = row_counts(settings)
    assert now == {**counts, "review_logs": counts["review_logs"] + 1}  # one log row; no job, no item, no new row
    # `master` on a 已认识 card (the page never sends it) is the same 记住了
    m = study(client, go, "master")
    assert (m["state"], m["next_due_zh"], m["via"]) == ("known", "已认识", "bank") and logs(settings, alice, go)[-1]["action"] == "good"
    assert (day_stats(settings, alice)["graded"], day_stats(settings, alice)["good"], day_stats(settings, alice)["mastered"]) == (2, 2, 0)
    assert client.get("/api/history?from=2026-10-14&to=2026-10-14").json()["streak_days"] == 1  # a day of 自由复习 is a day of study


@pytest.mark.parametrize("g", ["again", "hard"])
def test_a_known_word_graded_again_or_hard_enters_study_through_the_re_add(client: TestClient, settings, frozen_clock, alice, g):
    wid = known(client, settings, "good")
    before = row(settings, alice, wid)
    jobs_before = q1(settings, "SELECT COUNT(*) FROM jobs WHERE type = 'generate_content'")
    frozen_clock.advance(minutes=30)
    event = str(uuid.uuid4())
    r = study(client, wid, g, event=event)
    assert (r["state"], r["via"], r["next_due_zh"], r["requeue_at"], r["duplicate"]) == ("learning", "bank", "10 分钟后", "2026-10-14T01:40:00Z", False)
    assert r["preview"] == {"again": "10 分钟后", "hard": "10 分钟后", "good": "明天", "master": "已掌握", "skip": "已跳过"}
    after = row(settings, alice, wid)
    assert (after["state"], after["step"], after["interval_days"], after["due_at"], after["repetitions"], after["last_graded_at"]) == ("learning", 1, 0, "2026-10-14T01:40:00Z", 1, "2026-10-14T01:30:00Z")
    assert (after["lapses"], after["ease"], after["consecutive_good"]) == (0, 2.5, 0)  # the grade met a `new` row: no lapse, no ease penalty
    assert (after["times_added"], after["priority"], after["added_at"], after["origin"]) == (before["times_added"] + 1, 80, "2026-10-14T01:30:00Z", before["origin"])
    readd, graded = logs(settings, alice, wid)[-2:]
    assert (readd["action"], readd["context"], readd["prev_state"], readd["new_state"], readd["client_event_id"]) == ("readd", "bank", "known", "new", None)
    assert (graded["action"], graded["context"], graded["prev_state"], graded["new_state"], graded["client_event_id"], graded["batch_id"]) == (g, "bank", "new", "learning", event, None)
    stats = day_stats(settings, alice)
    assert (stats["added"], stats["graded"], stats[g], stats["known"]) == (1, 1, 1, 1)
    # the re-add queues the word's content under the learner's own quota, like 不熟悉 on the bank page
    assert q1(settings, "SELECT COUNT(*) FROM jobs WHERE type = 'generate_content'") == jobs_before + 1
    assert q1(settings, "SELECT count FROM auth_throttle WHERE key = ?", (f"ai:user:{alice}",)) == 1
    assert deck(client, "known")["ids"] == [] and deck(client)["ids"] == [wid]
    r = client.post(f"/api/words/{wid}/mark", json={"action": "restore", "context": "bank"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "undo_expired"  # no way back on the server (hence the page's delayed send)
    frozen_clock.advance(minutes=10)
    back = study(client, wid, "good")  # like any card in the 10-minute step
    assert (back["requeue_at"], back["next_due_zh"], back["mine"]["srs"]["interval_days"], back["mine"]["srs"]["step"]) == (None, "明天", 1, 0)


def test_a_removed_then_known_row_with_stale_srs_values_starts_from_the_beginning(client: TestClient, settings, frozen_clock, alice):
    """removed → known keeps whatever the row had learned. The grade must run on the row the re-add left (state new, interval 0),
    not on the row read before it: from the stale one, 不熟悉 would be a lapse and 记住了 would graduate at half of 20 days."""
    wid = learning(client, settings, alice, "apple", interval=20, step=1, due_at="2026-10-01T00:00:00Z", lapses=2, ease=2.1, repetitions=9, consecutive_good=0)
    mark(client, wid, "remove", context="bank")
    assert mark(client, wid, "known", context="bank")["state"] == "known"
    stale = row(settings, alice, wid)
    assert (stale["state"], stale["interval_days"], stale["step"], stale["lapses"], stale["ease"]) == ("known", 20, 1, 2, 2.1)
    card = cards(client, [wid])[0]
    assert card["requeue_at"] is None and card["preview"]["again"] == "转入学习中"
    g = study(client, wid, "again")
    after = row(settings, alice, wid)
    assert (g["state"], g["next_due_zh"], after["step"], after["interval_days"], after["lapses"], after["ease"], after["repetitions"]) == ("learning", "10 分钟后", 1, 0, 2, 2.1, 10)
    assert logs(settings, alice, wid)[-1]["prev_state"] == "new"
    frozen_clock.advance(minutes=10)
    back = study(client, wid, "good")
    assert (back["mine"]["srs"]["interval_days"], back["next_due_zh"], back["mine"]["srs"]["lapses"]) == (1, "明天", 2)


# ------------------------------------------------------------------------------------------ duplicate events
def test_a_duplicate_event_writes_nothing_and_answers_from_the_current_row(client: TestClient, settings, frozen_clock, alice):
    early = learning(client, settings, alice, "apple", interval=8, days_left=2)
    gone = learning(client, settings, alice, "bank", interval=8, days_left=4)
    in_batch = learning(client, settings, alice, "cat", interval=8, days_left=0)
    kn = known(client, settings, "good")
    client.post("/api/today/build")
    events = {wid: str(uuid.uuid4()) for wid in (early, gone, in_batch, kn)}
    first = {
        early: study(client, early, "good", event=events[early]),
        gone: study(client, gone, "master", event=events[gone]),
        in_batch: study(client, in_batch, "good", event=events[in_batch]),
        kn: study(client, kn, "good", event=events[kn]),
    }
    assert [first[w]["via"] for w in (early, gone, in_batch, kn)] == ["bank", "bank", "today", "bank"]
    frozen_clock.advance(minutes=2)
    rows, counts = {w: row(settings, alice, w) for w in events}, row_counts(settings)
    stats = day_stats(settings, alice)
    for wid, g in ((early, "good"), (gone, "master"), (in_batch, "good"), (kn, "good")):
        dup = study(client, wid, g, event=events[wid])
        assert dup["duplicate"] is True and {k: v for k, v in dup.items() if k != "duplicate"} == {k: v for k, v in first[wid].items() if k != "duplicate"}, wid
    assert study(client, gone, "master", event=events[gone])["state"] == "mastered"  # the retry of a 已掌握 is 200, not 409 not_in_deck
    assert {w: row(settings, alice, w) for w in events} == rows and row_counts(settings) == counts and day_stats(settings, alice) == stats
    assert all(q1(settings, "SELECT COUNT(*) FROM review_logs WHERE client_event_id = ?", (e,)) == 1 for e in events.values())
    # the answer is a function of the row as it is now, not a stored snapshot: after the undo of the 已掌握 it says 学习中 again
    assert mark(client, gone, "restore", context="bank")["state"] == "learning"
    dup = study(client, gone, "master", event=events[gone])
    assert (dup["duplicate"], dup["state"], dup["next_due_zh"], dup["preview"]["master"], dup["via"]) == (True, "learning", "4 天后", "已掌握", "bank")
    assert row(settings, alice, gone)["state"] == "learning"
    # an event id that belongs to another word is refused
    counts = row_counts(settings)
    r = study(client, early, "good", event=events[kn], status=400)
    assert r["error"]["code"] == "validation_error" and "client_event_id" in r["error"]["details"]["fields"]
    assert row_counts(settings) == counts and row(settings, alice, early) == rows[early]
    # a row that has left the two decks for 已移除 since has no answer of this shape: the retry gets the ordinary refusal
    mark(client, early, "remove", context="bank")
    counts = row_counts(settings)
    r = study(client, early, "good", event=events[early], status=409)
    assert r["error"]["details"] == {"from": "removed", "action": "good", "reason": "not_in_deck"} and row_counts(settings) == counts


def test_the_late_retry_of_a_grade_that_left_the_word_in_its_step_still_answers_the_steps_time(client: TestClient, settings, frozen_clock, alice):
    """The first POST committed (step 1, due in 10 minutes) but its answer was lost, and the retry gets through after the step
    has run out. The row still sits in the step, so the duplicate answers the step's due time, past as it is — the card is due
    for its re-check at once. ``requeue_at: null`` would tell the page that the card is finished for the session."""
    in_batch = learning(client, settings, alice, "cat", days_left=-1)
    client.post("/api/today/build")
    due = learning(client, settings, alice, "apple", days_left=0)  # no item of today's list: graded outside the batch
    kn = known(client, settings, "good")
    grades = {due: "again", kn: "hard", in_batch: "again"}
    events = {wid: str(uuid.uuid4()) for wid in grades}
    first = {wid: study(client, wid, g, event=events[wid]) for wid, g in grades.items()}
    assert [first[w]["via"] for w in (due, kn, in_batch)] == ["bank", "bank", "today"]
    assert all((first[w]["state"], first[w]["requeue_at"]) == ("learning", "2026-10-14T01:10:00Z") for w in grades)

    frozen_clock.advance(minutes=11)
    rows, counts = {w: row(settings, alice, w) for w in grades}, row_counts(settings)
    for wid, g in grades.items():
        dup = study(client, wid, g, event=events[wid])
        assert (dup["duplicate"], dup["state"], dup["requeue_at"], dup["next_due_zh"], dup["mine"]["srs"]["step"]) == (True, "learning", "2026-10-14T01:10:00Z", "10 分钟后", 1), wid
        assert {k: v for k, v in dup.items() if k != "duplicate"} == {k: v for k, v in first[wid].items() if k != "duplicate"}, wid
    assert {w: row(settings, alice, w) for w in grades} == rows and row_counts(settings) == counts
    # the card of endpoint 131 keeps the rule of the daily study: no requeue time once the step's time has come — the word is first
    # in the deck and its card is simply shown
    assert [c["requeue_at"] for c in cards(client, [due, kn, in_batch])] == [None, None, None]
    assert deck(client)["ids"] == [in_batch, due, kn]  # one step time for the three: in the order of their rows
    # once a 记住了 took the word out of the step there is nothing to come back for, whatever event is replayed
    assert study(client, due, "good")["requeue_at"] is None
    late = study(client, due, "again", event=events[due])
    assert (late["duplicate"], late["requeue_at"], late["mine"]["srs"]["step"]) == (True, None, 0)


def test_a_daily_item_with_a_final_result_never_carries_requeue_at(client: TestClient, settings, frozen_clock, alice):
    """API.md §9.1: ``StudyItem.requeue_at`` is always paired with ``result: null``. Before 自由复习 a finally graded item could not
    be in the step; now a later grade outside the batch can put its word there — the item still answers ``requeue_at: null``,
    in endpoint 43 and in the replay of endpoint 50, while the card of endpoint 131 (no item) keeps the step's time."""
    dog = learning(client, settings, alice, "dog", days_left=0)
    cat = learning(client, settings, alice, "cat", days_left=-1)
    today = client.post("/api/today/build").json()
    items = {i["word"]["id"]: i["item_id"] for i in items_by_kind(today, "review")}
    assert grade_item(client, items[dog], "good")["item"]["result"] == "good"  # final in the daily list
    frozen_clock.advance(minutes=30)
    g = study(client, dog, "again")  # met again in 自由复习: no open item, a lapse outside the batch
    assert (g["via"], g["requeue_at"]) == ("bank", "2026-10-14T01:40:00Z")
    assert study(client, cat, "again")["via"] == "today"  # an intermediate grade of an open item: the pairing as it always was

    payload = client.get("/api/today").json()
    by_word = {i["word"]["id"]: i for i in payload["batch"]["items"]}
    assert (by_word[dog]["result"], by_word[dog]["requeue_at"], by_word[dog]["mine"]["srs"]["step"]) == ("good", None, 1)
    assert (by_word[cat]["result"], by_word[cat]["requeue_at"]) == (None, "2026-10-14T01:40:00Z")
    assert payload["batch"]["counts"]["done"] == 1
    replay = {i["word"]["id"]: i for i in client.get(f"/api/batches/{today['batch']['id']}").json()["batch"]["items"]}
    assert (replay[dog]["result"], replay[dog]["requeue_at"]) == ("good", None) and replay[cat]["requeue_at"] == "2026-10-14T01:40:00Z"
    assert [c["requeue_at"] for c in cards(client, [dog, cat])] == ["2026-10-14T01:40:00Z", "2026-10-14T01:40:00Z"]


# ------------------------------------------------------------------------------------------------ refusals
def test_grade_refuses_what_is_not_a_card_of_the_two_decks(client: TestClient, settings, frozen_clock, alice):
    wid = learning(client, settings, alice, "apple")
    new = word_id(settings, "bank")
    mark(client, new, context="browse")
    mastered = learning(client, settings, alice, "cat")
    mark(client, mastered, "mastered", context="bank")
    removed = learning(client, settings, alice, "dog")
    mark(client, removed, "remove", context="bank")
    merged = learning(client, settings, alice, "glass")
    run(settings, "UPDATE words SET merged_into_word_id = ? WHERE id = ?", (wid, merged))
    no_row = word_id(settings, "house")
    alice_token = client.cookies.get("wd_session")
    _bob, bob_token = make_user(settings, "bob")
    as_user(client, bob_token)
    assert client.post("/api/bank/add", json={"text": "flibbertigibbet"}).status_code == 200
    private = word_id(settings, "flibbertigibbet")  # bob's own unvalidated word: invisible to alice
    as_user(client, alice_token)

    counts = row_counts(settings)
    for target, state in ((new, "new"), (mastered, "mastered"), (removed, "removed"), (merged, "learning"), (no_row, None)):
        for g in ("again", "good", "master"):
            r = study(client, target, g, status=409)
            assert r["error"]["code"] == "invalid_transition" and r["error"]["details"] == {"from": state, "action": g, "reason": "not_in_deck"}, (target, g)
    for target in (999999, private):
        assert study(client, target, "good", status=404)["error"]["code"] == "word_not_found"
    for body in (
        {"client_event_id": "not-a-uuid", "grade": "good"},
        {"grade": "good"},
        {"client_event_id": str(uuid.uuid4())},
        {"client_event_id": str(uuid.uuid4()), "grade": "skip"},  # 跳过 is the client's alone: nothing is sent
        {"client_event_id": str(uuid.uuid4()), "grade": "known"},
        {"client_event_id": str(uuid.uuid4()), "grade": "good", "elapsed_ms": -1},
        {"client_event_id": str(uuid.uuid4()), "grade": "good", "context": "bank"},
    ):
        r = client.post(f"/api/bank/study/{wid}/grade", json=body)
        assert r.status_code == 400 and r.json()["error"]["code"] == "validation_error", body
    assert client.post("/api/bank/study/apple/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "good"}).status_code == 400
    assert row_counts(settings) == counts and row(settings, alice, wid)["repetitions"] == 3


def test_the_three_endpoints_want_a_session_an_onboarded_account_and_the_csrf_header(client: TestClient, raw_client: TestClient, settings, frozen_clock, alice):
    wid = learning(client, settings, alice, "apple")
    body = {"client_event_id": str(uuid.uuid4()), "grade": "good"}
    token = client.cookies.get("wd_session")
    raw_client.cookies.set("wd_session", token)
    r = raw_client.post(f"/api/bank/study/{wid}/grade", json=body)
    assert r.status_code == 403 and r.json()["error"]["code"] == "csrf_rejected"
    assert raw_client.get("/api/bank/study?state=learning").status_code == 200  # the reads need no header
    assert row(settings, alice, wid)["repetitions"] == 3

    client.cookies.clear()
    calls = (("GET", "/api/bank/study?state=learning"), ("GET", f"/api/bank/study/cards?ids={wid}"), ("POST", f"/api/bank/study/{wid}/grade"))
    for method, path in calls:
        r = client.request(method, path, json=body if method == "POST" else None)
        assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized", path
    # an account that has not finished onboarding may browse its bank (U) but not study it (O), like 今日
    pending, pending_token = make_user(settings, "pending", onboarding="screen")
    as_user(client, pending_token)
    theirs = known(client, settings, "good")
    assert client.get("/api/bank?state=known").json()["total"] == 1
    for method, path in (("GET", "/api/bank/study?state=known"), ("GET", f"/api/bank/study/cards?ids={theirs}"), ("POST", f"/api/bank/study/{theirs}/grade")):
        r = client.request(method, path, json=body if method == "POST" else None)
        assert r.status_code == 409 and r.json()["error"]["code"] == "onboarding_required", path
    assert row(settings, pending, theirs)["last_graded_at"] is None

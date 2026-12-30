"""/api/today* (WP4, API.md 43–47) through the TestClient with a frozen clock: build → intermediate and final grades →
duplicates → skip → master + restore → in-batch 推荐词 → stale items → /more rounds → late sessions → confusables."""

from __future__ import annotations

import json
import secrets
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from wd import db
from wd.deps import hash_token

UTC = timezone.utc
TZ = "Asia/Shanghai"
FAR = "2030-01-01T00:00:00Z"
START = datetime(2026, 10, 14, 1, 0, tzinfo=UTC)  # 09:00 Shanghai → local date 2026-10-14


# -------------------------------------------------------------------------------------------- helpers
def make_user(settings, username: str, *, onboarding: str = "done", **cols) -> tuple[int, str]:
    conn = db.connect(settings.db_path)
    try:
        with db.tx(conn):
            cur = conn.execute("INSERT INTO users(username, password_hash, onboarding_state) VALUES (?, 'x', ?)", (username, onboarding))
            uid = int(cur.lastrowid)
            cols.setdefault("next_push_at", "2026-10-15T00:00:00Z")
            names = ["user_id", *cols]
            conn.execute(f"INSERT INTO user_settings({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", (uid, *cols.values()))
            token = secrets.token_urlsafe(32)
            conn.execute("INSERT INTO sessions(token_hash, user_id, expires_at) VALUES (?, ?, ?)", (hash_token(token), uid, FAR))
        return uid, token
    finally:
        conn.close()


def as_user(client: TestClient, token: str) -> None:
    client.cookies.set("wd_session", token)


def q1(settings, sql: str, params=()):
    conn = db.connect(settings.db_path)
    try:
        return conn.execute(sql, params).fetchone()[0]
    finally:
        conn.close()


def qrows(settings, sql: str, params=()) -> list[dict]:
    conn = db.connect(settings.db_path)
    try:
        return [db.row_to_dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def run(settings, sql: str, params=()) -> int:
    conn = db.connect(settings.db_path)
    try:
        with db.tx(conn):
            return int(conn.execute(sql, params).lastrowid or 0)
    finally:
        conn.close()


def word_id(settings, lemma: str) -> int:
    return int(q1(settings, "SELECT id FROM words WHERE lemma = ?", (lemma,)))


def mark(client: TestClient, wid: int, action: str = "unfamiliar", **extra) -> dict:
    r = client.post(f"/api/words/{wid}/mark", json={"action": action, **extra})
    assert r.status_code == 200, r.text
    return r.json()


def grade(client: TestClient, item_id: int, g: str, *, status: int = 200, event: str | None = None, elapsed_ms: int | None = 1500) -> dict:
    body: dict = {"client_event_id": event or str(uuid.uuid4()), "grade": g}
    if elapsed_ms is not None:
        body["elapsed_ms"] = elapsed_ms
    r = client.post(f"/api/today/items/{item_id}/grade", json=body)
    assert r.status_code == status, r.text
    return r.json()


def items_by_kind(today: dict, kind: str) -> list[dict]:
    return [i for i in today["batch"]["items"] if i["kind"] == kind]


def row_counts(settings) -> dict[str, int]:
    return {t: q1(settings, f"SELECT COUNT(*) FROM {t}") for t in ("push_batches", "push_items", "jobs", "review_logs", "daily_stats", "user_words")}


@pytest.fixture
def alice(client: TestClient, settings, frozen_clock) -> int:
    frozen_clock.set(START)
    uid, token = make_user(settings, "alice", daily_new_count=3, daily_screen_count=2, max_reviews=60)
    as_user(client, token)
    return uid


# ------------------------------------------------------------------------------------------- gate etc.
def test_today_requires_onboarding_and_never_builds(client: TestClient, settings, frozen_clock):
    frozen_clock.set(START)
    _, pending = make_user(settings, "pending", onboarding="screen")
    as_user(client, pending)
    r = client.get("/api/today")
    assert r.status_code == 409 and r.json()["error"]["code"] == "onboarding_required"
    assert client.get("/api/history?from=2026-10-01&to=2026-10-14").status_code == 409
    assert client.get("/api/stats").status_code == 409
    _, token = make_user(settings, "done")
    as_user(client, token)
    before = row_counts(settings)
    r = client.get("/api/today")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "none" and body["batch"] is None and body["can_build_now"] is True and body["added"] is None
    assert body["local_date"] == "2026-10-14" and body["push_time"] == "08:00" and body["next_push_at"] == "2026-10-15T00:00:00Z"
    assert body["previous_open_batch"] is None and body["suggestions_open"] == 0 and body["streak_days"] == 0 and body["goal_met"] is False
    assert row_counts(settings) == before
    assert client.post("/api/today/more", json={"source": "new"}).status_code == 409
    assert client.post("/api/today/more", json={"source": "new"}).json()["error"]["code"] == "batch_not_ready"
    assert client.post("/api/today/complete").status_code == 409


# ------------------------------------------------------------------------------------------- the flow
def test_today_flow_intermediate_final_duplicate_skip_master_restore_screen_complete(client: TestClient, settings, frozen_clock, alice):
    ids = {l: word_id(settings, l) for l in ("apple", "bank", "cat")}
    for wid in ids.values():
        mark(client, wid, context="browse")
    r = client.post("/api/today/build")
    assert r.status_code == 200, r.text
    today = r.json()
    assert today["status"] == "building" and today["can_build_now"] is False and today["batch"]["gradable"] is True
    counts = today["batch"]["counts"]
    assert (counts["total"], counts["new"], counts["screen"], counts["done"], counts["pending_content"], counts["deferred_reviews"]) == (5, 3, 2, 0, 5, 0)
    assert [i["kind"] for i in today["batch"]["items"]] == ["new", "new", "new", "screen", "screen"]
    assert all(i["result"] is None and i["requeue_at"] is None and i["image"]["kind"] == "card" for i in today["batch"]["items"])
    assert today["batch"]["trigger"] == "manual" and today["batch"]["can_request_more"] is True
    again = client.post("/api/today/build").json()
    assert again["batch"]["id"] == today["batch"]["id"] and q1(settings, "SELECT COUNT(*) FROM push_batches") == 1
    news = items_by_kind(today, "new")
    first, second, third = news

    # intermediate grade: the card enters the 10-minute step
    g1 = grade(client, first["item_id"], "good")
    assert g1["item"] == {"item_id": first["item_id"], "result": None, "skip_count": 0, "requeue_at": "2026-10-14T01:10:00Z"}
    assert g1["next_due_zh"] == "10 分钟后" and g1["mastery_suggested"] is False and g1["duplicate"] is False and g1["study_item"] is None
    assert g1["mine"]["state"] == "learning" and g1["mine"]["srs"]["step"] == 1 and g1["mine"]["srs"]["repetitions"] == 1
    assert g1["today"]["done"] == 0 and g1["today"]["new_done"] == 0
    assert qrows(settings, "SELECT result, graded_at FROM push_items WHERE id = ?", (first["item_id"],))[0] == {"result": None, "graded_at": None}
    listed = client.get("/api/today").json()
    item_now = next(i for i in listed["batch"]["items"] if i["item_id"] == first["item_id"])
    assert item_now["result"] is None and item_now["requeue_at"] == "2026-10-14T01:10:00Z"
    stats = qrows(settings, "SELECT graded, good, study_ms FROM daily_stats WHERE user_id = ?", (alice,))[0]
    assert (stats["graded"], stats["good"], stats["study_ms"]) == (1, 1, 1500)

    # 10 minutes later: the second good graduates (200, not 409)
    frozen_clock.advance(minutes=10)
    g2 = grade(client, first["item_id"], "good")
    assert g2["item"]["result"] == "good" and g2["item"]["requeue_at"] is None and g2["next_due_zh"] == "明天"
    assert g2["mine"]["srs"]["interval_days"] == 1 and g2["mine"]["srs"]["step"] == 0 and g2["mine"]["srs"]["due_at"] == "2026-10-14T16:00:00Z"
    assert g2["today"]["done"] == 1 and g2["today"]["new_done"] == 1
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (first["item_id"],)) == "good"
    listed = client.get("/api/today").json()
    item_now = next(i for i in listed["batch"]["items"] if i["item_id"] == first["item_id"])
    assert item_now["result"] == "good" and item_now["requeue_at"] is None

    # duplicate client_event_id → stored outcome; another event on a final item → 409
    event = str(uuid.uuid4())
    g3 = grade(client, second["item_id"], "hard", event=event)
    assert g3["item"]["result"] is None and g3["item"]["requeue_at"] == "2026-10-14T01:20:00Z"
    dup = grade(client, second["item_id"], "hard", event=event)
    assert dup["duplicate"] is True and {k: v for k, v in dup.items() if k != "duplicate"} == {k: v for k, v in g3.items() if k != "duplicate"}
    assert q1(settings, "SELECT COUNT(*) FROM review_logs WHERE client_event_id = ?", (event,)) == 1
    r = client.post(f"/api/today/items/{first['item_id']}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "good"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "item_already_graded"
    r = client.post(f"/api/today/items/{first['item_id']}/grade", json={"client_event_id": "not-a-uuid", "grade": "good"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "validation_error"
    r = client.post(f"/api/today/items/{second['item_id']}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "known"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_grade"

    # skip moves the card behind the other ungraded cards and is never final
    s = grade(client, second["item_id"], "skip")
    assert s["item"] == {"item_id": second["item_id"], "result": None, "skip_count": 1, "requeue_at": "2026-10-14T01:20:00Z"} and s["next_due_zh"] == "已跳过"
    order = [i["item_id"] for i in client.get("/api/today").json()["batch"]["items"]]
    assert order.index(second["item_id"]) > order.index(third["item_id"]) and order[-1] == first["item_id"]  # graded last

    # master → mastered; the 8-second 撤销 → restore puts the snapshot back and the item is gradable again
    m = grade(client, third["item_id"], "master", elapsed_ms=4000)
    assert m["item"]["result"] == "master" and m["next_due_zh"] == "已掌握" and m["mine"]["state"] == "mastered" and m["today"]["done"] == 2
    assert q1(settings, "SELECT state FROM user_words WHERE user_id = ? AND word_id = ?", (alice, ids["cat"])) == "mastered"
    frozen_clock.advance(seconds=3)
    rs = mark(client, ids["cat"], "restore", context="today")
    assert rs["status"] == "restored" and rs["state"] == "new" and rs["mine"]["srs"]["repetitions"] == 0
    assert qrows(settings, "SELECT result, graded_at FROM push_items WHERE id = ?", (third["item_id"],))[0] == {"result": None, "graded_at": None}
    listed = client.get("/api/today").json()
    assert listed["batch"]["counts"]["done"] == 1 and next(i for i in listed["batch"]["items"] if i["item_id"] == third["item_id"])["result"] is None
    ds = qrows(settings, "SELECT graded, mastered FROM daily_stats WHERE user_id = ?", (alice,))[0]
    assert (ds["graded"], ds["mastered"]) == (3, 0)  # good, good, hard remain; the master grade was reversed
    m2 = grade(client, third["item_id"], "master", elapsed_ms=4000)
    assert m2["item"]["result"] == "master" and m2["today"]["done"] == 2

    # in-batch 推荐词: quota exhausted (3 new rows already) → no study row, next_due_zh 明天
    scr1, scr2 = items_by_kind(today, "screen")
    v1 = grade(client, scr1["item_id"], "unfamiliar", elapsed_ms=None)
    assert v1["item"]["result"] == "unfamiliar" and v1["study_item"] is None and v1["next_due_zh"] == "明天" and v1["mine"]["state"] == "new" and v1["mine"]["origin"] == "push"
    assert q1(settings, "SELECT COUNT(*) FROM push_items WHERE batch_id = ? AND word_id = ?", (today["batch"]["id"], scr1["word"]["id"])) == 1
    run(settings, "UPDATE user_settings SET daily_new_count = 10 WHERE user_id = ?", (alice,))
    v2 = grade(client, scr2["item_id"], "unfamiliar", elapsed_ms=None)
    assert v2["item"]["result"] == "unfamiliar" and v2["study_item"] is not None and v2["next_due_zh"] == "今天"
    si = v2["study_item"]
    assert si["kind"] == "new" and si["word"]["id"] == scr2["word"]["id"] and si["result"] is None and si["mine"]["state"] == "new"
    rows = qrows(settings, "SELECT kind, result FROM push_items WHERE batch_id = ? AND word_id = ? ORDER BY position", (today["batch"]["id"], scr2["word"]["id"]))
    assert rows == [{"kind": "screen", "result": "unfamiliar"}, {"kind": "new", "result": None}]
    assert v2["today"]["screen_done"] == 2 and v2["today"]["new"] == 4
    dupv = grade(client, scr2["item_id"], "unfamiliar", elapsed_ms=None, status=409)
    assert dupv["error"]["code"] == "item_already_graded"

    # finish: remaining study cards → complete → goal_met
    frozen_clock.advance(minutes=10)
    g4 = grade(client, second["item_id"], "good")
    assert g4["item"]["result"] == "good"
    g5 = grade(client, si["item_id"], "good")
    assert g5["item"]["result"] is None and g5["today"]["done"] == 5  # first, second, third, scr1, scr2 are final; the appended card is in its step
    frozen_clock.advance(minutes=10)
    assert grade(client, si["item_id"], "good")["item"]["result"] == "good"
    summary = client.post("/api/today/complete").json()["summary"]
    assert summary["goal_met"] is True and summary["mastered"] == 1 and summary["unfamiliar"] == 2 and summary["good"] >= 4 and summary["streak_days"] == 1
    final = client.get("/api/today").json()
    assert final["goal_met"] is True and final["batch"]["completed_at"] is not None and final["batch"]["counts"]["done"] == final["batch"]["counts"]["total"]
    assert final["streak_days"] == 1


def test_a_grade_stored_before_migration_0021_replays_with_todays_image_meta(client: TestClient, settings, frozen_clock, alice):
    """review_logs.result_json keeps the WHOLE GradeResponse, study_item.image included, as the build of its day wrote it. A 不熟悉
    on a 推荐词 that the server committed before the 记忆图卡 deploy and the tablet never saw acknowledged is re-sent afterwards with
    the same client_event_id: the nine-key ImageMeta of that day must come back as today's twelve-key one (the picture was no
    card: false / null / null), not as a 500 the client retries for ever."""
    mark(client, word_id(settings, "apple"), context="browse")
    today = client.post("/api/today/build").json()
    scr = items_by_kind(today, "screen")[0]
    event = str(uuid.uuid4())
    first = grade(client, scr["item_id"], "unfamiliar", event=event, elapsed_ms=None)
    assert first["study_item"] is not None and first["duplicate"] is False
    assert (first["study_item"]["image"]["word_layer"], first["study_item"]["image"]["hook_zh"], first["study_item"]["image"]["note_zh"]) == (False, None, None)
    stored = json.loads(q1(settings, "SELECT result_json FROM review_logs WHERE client_event_id = ?", (event,)))
    for key in ("word_layer", "dancing", "hook_zh", "note_zh"):
        del stored["study_item"]["image"][key]  # the snapshot as ea77832 wrote it
    assert len(stored["study_item"]["image"]) == 9
    run(settings, "UPDATE review_logs SET result_json = ? WHERE client_event_id = ?", (json.dumps(stored, ensure_ascii=False), event))
    again = grade(client, scr["item_id"], "unfamiliar", event=event, elapsed_ms=None)
    assert again["duplicate"] is True and {k: v for k, v in again.items() if k != "duplicate"} == {k: v for k, v in first.items() if k != "duplicate"}
    # only what is missing is filled in: a snapshot of today that carries a card's fields is answered as stored
    stored["study_item"]["image"].update(word_layer=True, hook_zh="两个 o 像两轮圆月。", note_zh=None)
    run(settings, "UPDATE review_logs SET result_json = ? WHERE client_event_id = ?", (json.dumps(stored, ensure_ascii=False), event))
    card = grade(client, scr["item_id"], "unfamiliar", event=event, elapsed_ms=None)["study_item"]["image"]
    assert (card["word_layer"], card["hook_zh"], card["note_zh"]) == (True, "两个 o 像两轮圆月。", None)
    assert q1(settings, "SELECT COUNT(*) FROM review_logs WHERE client_event_id = ?", (event,)) == 1


def test_again_then_left_alone_is_still_listed_tomorrow(client: TestClient, settings, frozen_clock, alice):
    w = word_id(settings, "apple")
    mark(client, w)
    today = client.post("/api/today/build").json()
    (card,) = items_by_kind(today, "new")
    g = grade(client, card["item_id"], "again")
    assert g["item"]["result"] is None and g["mine"]["srs"]["step"] == 1 and g["next_due_zh"] == "10 分钟后"
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (card["item_id"],)) is None
    frozen_clock.advance(days=1)  # 09:00 the next day
    nxt = client.get("/api/today").json()
    assert nxt["status"] == "none" and nxt["previous_open_batch"] == {"id": today["batch"]["id"], "local_date": "2026-10-14", "remaining": 1}
    built = client.post("/api/today/build").json()
    review = items_by_kind(built, "review")
    assert [i["word"]["id"] for i in review] == [w] and review[0]["mine"]["srs"]["step"] == 1  # still due: due_at = +10 min < day end
    # today's row supersedes yesterday's copy: one gradable card per word, so 继续昨天的学习 has nothing left to offer
    assert built["previous_open_batch"] is None
    y = client.get(f"/api/batches/{today['batch']['id']}").json()
    assert y["batch"]["gradable"] is False and card["item_id"] not in [i["item_id"] for i in y["batch"]["items"]]
    r = client.post(f"/api/today/items/{card['item_id']}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "good"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "invalid_transition" and r.json()["error"]["details"]["reason"] == "superseded_item"
    assert grade(client, review[0]["item_id"], "good")["item"]["result"] == "good"  # graduates from its step in today's batch


def test_skipped_day_leftovers_are_one_gradable_card_in_todays_batch(client: TestClient, settings, frozen_clock, alice):
    """A day skipped entirely: yesterday's ungraded cards are re-selected today and studied ONCE (today's copy);
    yesterday's copies are superseded (hidden, 409), so one exposure can never be graded twice and 1 d → 3 d takes two days."""
    ids = {l: word_id(settings, l) for l in ("apple", "bank", "cat")}
    for wid in ids.values():
        mark(client, wid)
    day1 = client.post("/api/today/build").json()
    b1 = day1["batch"]["id"]
    y_items = {i["word"]["id"]: i for i in items_by_kind(day1, "new")}
    assert set(y_items) == set(ids.values())
    frozen_clock.advance(days=1)  # 2026-10-15 09:00 local, nothing graded yesterday
    before = client.get("/api/today").json()
    assert before["status"] == "none" and before["previous_open_batch"] == {"id": b1, "local_date": "2026-10-14", "remaining": 3}
    day2 = client.post("/api/today/build").json()
    t_items = {i["word"]["id"]: i for i in items_by_kind(day2, "new")}
    assert set(t_items) == set(ids.values()) and all(i["result"] is None for i in t_items.values())  # reappear tomorrow (DESIGN §6.3)
    assert day2["previous_open_batch"] is None  # every leftover moved to today's batch
    y = client.get(f"/api/batches/{b1}").json()
    assert y["batch"]["gradable"] is False and y["batch"]["counts"]["new"] == 0 and y["batch"]["counts"]["total"] == y["batch"]["counts"]["screen"]
    assert not any(i["kind"] == "new" for i in y["batch"]["items"])
    r = client.post(f"/api/today/items/{y_items[ids['apple']]['item_id']}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "good"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "invalid_transition" and r.json()["error"]["details"]["reason"] == "superseded_item"
    # today's copy is the single gradable row: good → step → good graduates to 1 day
    apple_t = t_items[ids["apple"]]["item_id"]
    assert grade(client, apple_t, "good")["item"]["result"] is None
    frozen_clock.advance(minutes=10)
    g = grade(client, apple_t, "good")
    assert g["item"]["result"] == "good" and g["next_due_zh"] == "明天" and g["mine"]["srs"]["interval_days"] == 1 and g["mine"]["srs"]["repetitions"] == 2
    assert q1(settings, "SELECT COUNT(*) FROM review_logs WHERE user_id = ? AND word_id = ? AND action IN ('again','hard','good','master')", (alice, ids["apple"])) == 2
    assert qrows(settings, "SELECT graded, good FROM daily_stats WHERE user_id = ? AND local_date = '2026-10-15'", (alice,)) == [{"graded": 2, "good": 2}]
    # no further gradable row for apple anywhere today (yesterday's copy stays hidden, today's is final)
    listed = client.get("/api/today").json()
    assert [i["result"] for i in listed["batch"]["items"] if i["word"]["id"] == ids["apple"]] == ["good"]
    assert client.get(f"/api/batches/{b1}").json()["batch"]["gradable"] is False
    assert client.post(f"/api/today/items/{y_items[ids['apple']]['item_id']}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "good"}).status_code == 409
    # the 3-day step comes only on the next review day
    frozen_clock.advance(days=1)
    day3 = client.post("/api/today/build").json()
    (apple_r,) = [i for i in items_by_kind(day3, "review") if i["word"]["id"] == ids["apple"]]
    g3 = grade(client, apple_r["item_id"], "good")
    assert g3["item"]["result"] == "good" and g3["mine"]["srs"]["interval_days"] == 3 and g3["next_due_zh"] == "3 天后"


def test_leftovers_beyond_todays_caps_stay_gradable_in_yesterdays_batch(client: TestClient, settings, frozen_clock, alice):
    ids = {l: word_id(settings, l) for l in ("apple", "bank", "cat")}
    for wid in ids.values():
        mark(client, wid)
    day1 = client.post("/api/today/build").json()
    b1 = day1["batch"]["id"]
    assert len(items_by_kind(day1, "new")) == 3
    frozen_clock.advance(days=1)
    run(settings, "UPDATE user_settings SET daily_new_count = 2 WHERE user_id = ?", (alice,))  # today re-selects only two of the three
    day2 = client.post("/api/today/build").json()
    picked = {i["word"]["id"] for i in items_by_kind(day2, "new")}
    assert len(picked) == 2 and picked < set(ids.values())
    (left,) = set(ids.values()) - picked
    assert day2["previous_open_batch"] == {"id": b1, "local_date": "2026-10-14", "remaining": 1}
    y = client.get(f"/api/batches/{b1}").json()
    assert y["batch"]["gradable"] is True and [i["word"]["id"] for i in y["batch"]["items"] if i["kind"] == "new"] == [left]
    left_item = next(i for i in items_by_kind(day1, "new") if i["word"]["id"] == left)
    assert grade(client, left_item["item_id"], "master")["item"]["result"] == "master"  # the word nobody re-selected is studied where it is
    assert client.get("/api/today").json()["previous_open_batch"] is None


def test_stale_items_are_hidden_and_refuse_grades_until_restored(client: TestClient, settings, frozen_clock, alice):
    ids = {l: word_id(settings, l) for l in ("apple", "bank", "cat")}
    for wid in ids.values():
        mark(client, wid)
    run(settings, "UPDATE user_settings SET daily_screen_count = 1 WHERE user_id = ?", (alice,))
    today = client.post("/api/today/build").json()
    assert today["batch"]["counts"]["total"] == 4
    apple_item = next(i for i in today["batch"]["items"] if i["word"]["id"] == ids["apple"])
    mark(client, ids["apple"], "mastered", context="bank")  # marked from a page before studying → stale
    listed = client.get("/api/today").json()
    assert ids["apple"] not in [i["word"]["id"] for i in listed["batch"]["items"]]
    assert listed["batch"]["counts"]["total"] == 3 and listed["batch"]["counts"]["new"] == 2
    r = client.post(f"/api/today/items/{apple_item['item_id']}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "good"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "invalid_transition"
    frozen_clock.advance(seconds=5)
    assert mark(client, ids["apple"], "restore", context="bank")["state"] == "new"
    listed = client.get("/api/today").json()
    assert ids["apple"] in [i["word"]["id"] for i in listed["batch"]["items"]] and listed["batch"]["counts"]["total"] == 4
    assert grade(client, apple_item["item_id"], "master")["item"]["result"] == "master"
    # a merged word is hidden (consolidation repoint pending), a screen word marked in the 词库 is hidden
    run(settings, "UPDATE words SET merged_into_word_id = ? WHERE id = ?", (ids["cat"], ids["bank"]))
    screen_item = items_by_kind(today, "screen")[0]
    mark(client, screen_item["word"]["id"], "known", context="browse")
    listed = client.get("/api/today").json()
    visible = [i["word"]["id"] for i in listed["batch"]["items"]]
    assert ids["bank"] not in visible and screen_item["word"]["id"] not in visible and listed["batch"]["counts"]["total"] == 2
    bank_item = next(i for i in today["batch"]["items"] if i["word"]["id"] == ids["bank"])
    assert client.post(f"/api/today/items/{bank_item['item_id']}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "good"}).status_code == 409
    assert client.post(f"/api/today/items/{screen_item['item_id']}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "unfamiliar"}).status_code == 409
    # graded items are history and always stay
    assert apple_item["item_id"] in [i["item_id"] for i in listed["batch"]["items"]]


def test_more_rounds_building_batch_and_no_duplicates(client: TestClient, settings, frozen_clock, alice, monkeypatch):
    run(settings, "UPDATE user_settings SET daily_new_count = 1, daily_screen_count = 1 WHERE user_id = ?", (alice,))
    for lemma in ("apple", "bank", "cat", "dog", "glass"):
        mark(client, word_id(settings, lemma))
    today = client.post("/api/today/build").json()
    assert today["status"] == "building" and today["batch"]["counts"]["new"] == 1
    r1 = client.post("/api/today/more", json={"source": "new", "count": 2})
    assert r1.status_code == 200, r1.text
    b1 = r1.json()
    assert b1["added"] == 2 and b1["batch"]["extra_rounds"] == 1 and b1["batch"]["counts"]["extra"] == 2 and b1["status"] == "building"
    r2 = client.post("/api/today/more", json={"source": "screen"}).json()
    assert r2["added"] == 10 and r2["batch"]["counts"]["screen"] == 11 and r2["batch"]["extra_rounds"] == 2
    r3 = client.post("/api/today/more", json={"source": "new", "count": 20}).json()
    assert r3["added"] == 2 and r3["batch"]["extra_rounds"] == 3 and r3["batch"]["can_request_more"] is True  # no limit on rounds (2026-11-21)
    r4 = client.post("/api/today/more", json={"source": "screen", "count": 1}).json()
    assert r4["added"] == 1 and r4["batch"]["extra_rounds"] == 4 and r4["batch"]["can_request_more"] is True  # a fourth round is a round like the others
    monkeypatch.setattr("wd.services.batches.MAX_EXTRA_ROUNDS", 4)  # with a cap in force the answer is 429 and the flag goes off
    r5 = client.post("/api/today/more", json={"source": "screen"})
    assert r5.status_code == 429 and r5.json()["error"]["code"] == "rate_limited" and r5.headers.get("Retry-After")
    assert client.get("/api/today").json()["batch"]["can_request_more"] is False
    monkeypatch.setattr("wd.services.batches.MAX_EXTRA_ROUNDS", None)
    study_words = [i["word"]["id"] for i in r3["batch"]["items"] if i["kind"] in ("review", "new", "extra")]
    assert len(study_words) == len(set(study_words)) == 5  # every bank word exactly once as new/extra
    all_words = [(i["word"]["id"], i["kind"]) for i in r3["batch"]["items"]]
    assert len(all_words) == len(set(all_words))
    assert client.post("/api/today/more", json={"source": "bogus"}).status_code == 400


def test_late_session_yesterdays_batch_is_gradable_older_is_not(client: TestClient, settings, frozen_clock, alice):
    for lemma in ("apple", "bank"):
        mark(client, word_id(settings, lemma))
    today = client.post("/api/today/build").json()
    bid = today["batch"]["id"]
    first, second = items_by_kind(today, "new")
    assert grade(client, first["item_id"], "master")["item"]["result"] == "master"
    frozen_clock.set(datetime(2026, 10, 14, 16, 30, tzinfo=UTC))  # 00:30 the next local day
    t = client.get("/api/today").json()
    assert t["status"] == "none" and t["local_date"] == "2026-10-15"
    assert t["previous_open_batch"] == {"id": bid, "local_date": "2026-10-14", "remaining": 1}
    y = client.get(f"/api/batches/{bid}").json()
    assert y["batch"]["gradable"] is True and y["local_date"] == "2026-10-14" and y["batch"]["can_request_more"] is False and y["status"] == "building"
    g = grade(client, second["item_id"], "good")
    assert g["item"]["result"] is None and g["item"]["requeue_at"] == "2026-10-14T16:40:00Z"
    frozen_clock.advance(minutes=10)
    assert grade(client, second["item_id"], "good")["item"]["result"] == "good"
    assert client.get("/api/today").json()["previous_open_batch"] is None
    y2 = client.get(f"/api/batches/{bid}").json()
    assert y2["batch"]["gradable"] is False and y2["goal_met"] is True  # nothing left to grade
    # two days later: replay only
    frozen_clock.set(datetime(2026, 10, 16, 1, 0, tzinfo=UTC))
    old = client.get(f"/api/batches/{bid}").json()
    assert old["batch"]["gradable"] is False
    mark(client, word_id(settings, "cat"))
    run(settings, "INSERT INTO push_items(batch_id, word_id, user_word_id, kind, position) SELECT ?, word_id, id, 'new', 9 FROM user_words WHERE user_id = ? AND word_id = ?", (bid, alice, word_id(settings, "cat")))
    item = q1(settings, "SELECT id FROM push_items WHERE batch_id = ? AND position = 9", (bid,))
    r = client.post(f"/api/today/items/{item}/grade", json={"client_event_id": str(uuid.uuid4()), "grade": "good"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "batch_not_found"
    assert client.get(f"/api/batches/{bid}").json()["batch"]["gradable"] is False
    # someone else's batch → 404, unknown → 404
    _, bob = make_user(settings, "bob")
    as_user(client, bob)
    assert client.get(f"/api/batches/{bid}").status_code == 404
    assert client.get("/api/batches/999").status_code == 404


def test_confusables_and_suggestions_open_on_today(client: TestClient, settings, frozen_clock, alice):
    w = word_id(settings, "absorb")
    mark(client, w)
    run(settings, "UPDATE user_settings SET daily_screen_count = 0 WHERE user_id = ?", (alice,))
    run(
        settings,
        "INSERT INTO bank_suggestions(user_id, type, status, payload_json) VALUES (?, 'confusable_group', 'accepted', ?)",
        (alice, json.dumps({"group": ["absorb", "absurd", "abstract"]})),
    )
    run(
        settings,
        "INSERT INTO bank_suggestions(user_id, type, status, payload_json, expires_at) VALUES (?, 'fix_spelling', 'open', ?, '2026-11-13T00:00:00Z')",
        (alice, json.dumps({"from": "absorb", "to": "absorbs", "note_zh": "x"})),
    )
    today = client.post("/api/today/build").json()
    (card,) = items_by_kind(today, "new")
    assert card["word"]["confusables"] == ["absurd", "abstract"] and card["word"]["forms"] == ["absorbed", "absorbing", "absorbs"]
    assert today["suggestions_open"] == 1
    detail = client.get(f"/api/words/{w}").json()
    assert detail["word"]["confusables"] == card["word"]["confusables"]
    # 单词之舞 P1: both DTOs carry the rule-derived DanceSpec of display + phonetic (API.md §9.1), never stored
    from wd import dance

    assert card["word"]["dance"] is not None
    assert card["word"]["dance"] == dance.spec_for(card["word"]["display"], card["word"]["phonetic"]) == detail["word"]["dance"]
    assert card["word"]["dance"]["letters"] == ["ab", "sorb"] and card["word"]["dance"]["stress"] == 1


# ------------------------------------------------------------------------- 磨耳朵 (123 GET /api/today/playlist)
LISTEN_ITEM_KEYS = {"item_id", "word_id", "kind", "assigned", "done", "display", "phonetic", "spoken_en", "meaning_zh", "gloss_zh", "sentence_en", "sentence_zh"}


def test_playlist_requires_a_session_and_onboarding_and_never_builds(client: TestClient, settings, frozen_clock):
    frozen_clock.set(START)
    r = client.get("/api/today/playlist")
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    _, pending = make_user(settings, "pending", onboarding="screen")
    as_user(client, pending)
    r = client.get("/api/today/playlist")
    assert r.status_code == 409 and r.json()["error"]["code"] == "onboarding_required"
    _, token = make_user(settings, "done")
    as_user(client, token)
    before = row_counts(settings)
    r = client.get("/api/today/playlist")
    assert r.status_code == 200, r.text
    assert r.json() == {"batch_id": None, "local_date": "2026-10-14", "items": [], "locked": 0}  # no batch today: nothing to listen to, and nothing is built (`locked`: 会员 is off)
    assert r.headers["cache-control"] == "no-store" and row_counts(settings) == before


def test_playlist_is_todays_study_words_as_a_voice_reads_them(client: TestClient, settings, frozen_clock, alice):
    ids = {l: word_id(settings, l) for l in ("apple", "bank", "cat")}
    for wid in ids.values():
        mark(client, wid, context="browse")
    content = {
        "word": "apple", "valid": True, "meaning_zh": "n. 苹果；苹果树", "meaning_en": "a round fruit", "examples": [{"en": "She eats an apple every day.", "zh": "她每天吃一个苹果。"}, {"en": "The apple fell.", "zh": "苹果掉了。"}],
        "collocations": [], "mnemonic_zh": "", "image_keywords": ["apple"], "image_alt_zh": "一个苹果", "difficulty": 1,
        "version": 1, "prompt_version": "content-v1", "model": "claude-sonnet-fake", "created_at": "2026-10-14T00:00:00Z",
    }
    cid = run(settings, "INSERT INTO word_contents(word_id, version, prompt_version, model, content_json) VALUES (?, 1, 'content-v1', 'm', ?)", (ids["apple"], json.dumps(content, ensure_ascii=False)))
    run(settings, "UPDATE words SET active_content_id = ?, content_state = 'ready' WHERE id = ?", (cid, ids["apple"]))
    today = client.post("/api/today/build").json()
    assert len(items_by_kind(today, "screen")) == 2  # the batch has 推荐词 …
    before = row_counts(settings)
    r = client.get("/api/today/playlist")
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"batch_id", "local_date", "items", "locked"} and (body["batch_id"], body["local_date"], body["locked"]) == (today["batch"]["id"], "2026-10-14", 0)
    study = sorted((i for i in today["batch"]["items"] if i["kind"] != "screen"), key=lambda i: i["position"])
    assert [(i["item_id"], i["word_id"], i["kind"]) for i in body["items"]] == [(i["item_id"], i["word"]["id"], "new") for i in study]  # … the playlist only the three study words, in batch order
    assert all(set(i) == LISTEN_ITEM_KEYS and i["done"] is False for i in body["items"])
    by_word = {i["word_id"]: i for i in body["items"]}
    assert {k: by_word[ids["apple"]][k] for k in ("display", "phonetic", "spoken_en", "meaning_zh", "gloss_zh", "sentence_en", "sentence_zh")} == {
        "display": "apple", "phonetic": "'æpl", "spoken_en": "apple", "meaning_zh": "n. 苹果；苹果树", "gloss_zh": "苹果，苹果树",
        "sentence_en": "She eats an apple every day.", "sentence_zh": "她每天吃一个苹果。",  # one sentence: the first
    }
    bank_item = by_word[ids["bank"]]  # no content yet: the dictionary's main sense, nothing to read as a sentence
    assert (bank_item["meaning_zh"], bank_item["gloss_zh"], bank_item["sentence_en"], bank_item["sentence_zh"]) == ("n. 银行, 堤, 岸", "银行，堤，岸", None, None)
    assert row_counts(settings) == before  # a GET: no rows written, no job enqueued
    # listening follows the study session: 已掌握 leaves the list, every other word stays whatever its grade
    grade(client, by_word[ids["bank"]]["item_id"], "master")
    grade(client, by_word[ids["cat"]]["item_id"], "good")  # a new card's first 记住了 is the 10-minute step: not done yet
    after = client.get("/api/today/playlist").json()["items"]
    assert [(i["word_id"], i["done"]) for i in after] == [(i["word_id"], False) for i in body["items"] if i["word_id"] != ids["bank"]]
    # … and it is the word's state that decides, not the grade of its item: `cat` graduates (a final 记住了, listed as done) and is
    # then marked 已掌握 on its word page — the item keeps its `good`, the word has left the bank and the list
    frozen_clock.advance(minutes=10)
    assert grade(client, by_word[ids["cat"]]["item_id"], "good")["item"]["result"] == "good"
    assert [(i["word_id"], i["done"]) for i in client.get("/api/today/playlist").json()["items"]] == [(i["word_id"], i["word_id"] == ids["cat"]) for i in body["items"] if i["word_id"] != ids["bank"]]
    assert mark(client, ids["cat"], "mastered", context="detail")["state"] == "mastered"
    assert q1(settings, "SELECT result FROM push_items WHERE id = ?", (by_word[ids["cat"]]["item_id"],)) == "good"
    assert [(i["word_id"], i["done"]) for i in client.get("/api/today/playlist").json()["items"]] == [(ids["apple"], False)]
    assert client.get("/api/today").json()["batch"]["counts"]["new"] == 3  # the 今日 counts still say three (they count items): the entry and the list both go by the words still in the bank

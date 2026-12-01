"""抽查 — GET /api/bank/quiz (API.md 134, services/bank_quiz.py) through the TestClient with a frozen clock: the gate and the
query → who is asked in each of the two sets (the last grade, its age, the step; the caller's own rows and grade rows only) →
fewer than ten → what can be an option (never another learner's private word) → the words that cannot be used → nothing is
written → the draw through the service with a seed, a new one on every call of the route."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from test_bank_playlist import give_content
from test_bank_study import day_stats, due_in, known, learning, logs, row, set_row, study
from test_today_flow import START, as_user, make_user, mark, qrows, row_counts, run, word_id
from wd import schemas
from wd.services import bank_quiz

ALL_STAGES = json.dumps(list(schemas.STAGE_ORDER))
QUESTION_KEYS = ["word_id", "display", "phonetic", "options", "answer"]
# the option text of a mini-seed word without content: the first senses of its dictionary line
TEXT = {
    "apple": "苹果，家伙", "bank": "银行，堤，岸", "book": "书，书籍，帐簿", "cat": "猫，恶妇", "child": "孩子，产物，追随者", "dog": "狗，坏蛋",
    "glass": "玻璃，玻璃杯，透镜", "house": "房子，住宅，机构", "mountain": "山，山脉，大堆", "teacher": "教师，老师，导师", "water": "水，雨水，海水",
    "absence": "缺席，缺乏，没有", "analysis": "分析", "basis": "基础，主要成分",
}


# -------------------------------------------------------------------------------------------- helpers
def quiz(client: TestClient, state: str = "learning") -> dict:
    r = client.get(f"/api/bank/quiz?state={state}")
    assert r.status_code == 200, r.text
    return r.json()


def asked(client: TestClient, state: str = "learning") -> set[int]:
    return {q["word_id"] for q in quiz(client, state)["questions"]}


def draw(connect, uid: int, state: str, *, seed: int | None, now=START) -> dict:
    """The quiz as the service makes it — the route passes no seed, a test can."""
    conn = connect()
    try:
        return bank_quiz.quiz(conn, uid, state, now=now, seed=seed)
    finally:
        conn.close()


def texts(result: dict) -> set[str]:
    return {text for q in result["questions"] for text in q["options"]}


def private_word(settings, lemma: str, translation: str, owner: int, **cols) -> int:
    """A custom word only ``owner`` may see, validated, and — to make it as tempting an option as a word can be — in 小学 / 初中."""
    base = {"lemma": lemma, "display": lemma, "source": "user", "is_public": 0, "is_valid_english": 1, "translation": translation, "stage_xs": 1, "stage_zk": 1, "stage_min": 1, "created_by_user_id": owner, **cols}
    return run(settings, f"INSERT INTO words({', '.join(base)}) VALUES ({', '.join('?' * len(base))})", tuple(base.values()))


def bank_rows(settings) -> list[dict]:
    return qrows(settings, "SELECT * FROM user_words ORDER BY id")


@pytest.fixture
def alice(client: TestClient, settings, frozen_clock) -> int:
    frozen_clock.set(START)
    uid, token = make_user(settings, "alice", daily_new_count=3, daily_screen_count=0, max_reviews=60, stages_json=ALL_STAGES)
    as_user(client, token)
    return uid


# ------------------------------------------------------------------------------------ the gate, the query
def test_quiz_wants_a_session_an_onboarded_account_and_one_of_the_two_states(client: TestClient, raw_client: TestClient, settings, frozen_clock):
    frozen_clock.set(START)
    r = client.get("/api/bank/quiz?state=known")
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    # an account that has not finished onboarding may browse its bank (U) but is not quizzed on it (O), like 自由复习 and its playlist
    _pending, pending_token = make_user(settings, "pending", onboarding="screen")
    as_user(client, pending_token)
    known(client, settings, "good")
    assert client.get("/api/bank?state=known").json()["total"] == 1
    for state in ("learning", "known"):
        r = client.get(f"/api/bank/quiz?state={state}")
        assert r.status_code == 409 and r.json()["error"]["code"] == "onboarding_required", state

    _done, token = make_user(settings, "done")
    as_user(client, token)
    before = row_counts(settings)
    # `seed` is the service's keyword for the tests, not a parameter of the endpoint
    for query, field in (("", "state"), ("?state=", "state"), ("?state=new", "state"), ("?state=mastered", "state"), ("?state=active", "state"), ("?state=known&seed=7", "seed"), ("?state=learning&count=5", "count"), ("?state=known&page=2", "page")):
        r = client.get("/api/bank/quiz" + query)
        assert r.status_code == 400 and r.json()["error"]["code"] == "validation_error", query
        assert list(r.json()["error"]["details"]["fields"]) == [field], query
    r = client.get("/api/bank/quiz?state=learning")
    assert r.status_code == 200 and r.json() == {"state": "learning", "questions": []}  # nothing to ask is an answer, not an error
    assert r.headers["cache-control"] == "no-store"
    assert quiz(client, "known") == {"state": "known", "questions": []}
    raw_client.cookies.set("wd_session", token)
    assert raw_client.get("/api/bank/quiz?state=known").status_code == 200  # a read: no CSRF header needed
    assert row_counts(settings) == before


# ------------------------------------------------------------------------------------------- 学习中
def test_learning_quiz_asks_the_words_out_of_the_step_whose_last_grade_was_a_good_one_day_old(client: TestClient, settings, frozen_clock, alice):
    w = {lemma: learning(client, settings, alice, lemma) for lemma in ("apple", "bank", "book", "cat", "dog", "glass", "house", "water")}
    set_row(settings, alice, w["water"], last_graded_at="2026-10-10T01:00:00Z")  # an import: SRS values and a date, no grade row
    known(client, settings, "teacher")
    assert asked(client) == set()  # 学习中, out of the step, but nobody was graded 记住了

    for lemma in ("apple", "bank", "cat", "dog", "house"):  # 09:00
        assert study(client, w[lemma], "good")["mine"]["srs"]["step"] == 0
    assert study(client, w["book"], "again")["requeue_at"] is not None
    assert study(client, word_id(settings, "teacher"), "good")["state"] == "known"  # a 记住了 of the other set
    set_row(settings, alice, w["bank"], due_at=due_in(-3))  # overdue — the quiz asks due and not due alike
    set_row(settings, alice, w["house"], step=1, due_at="2026-10-14T01:10:00Z")  # in its 10-minute step, the last grade still a 记住了
    frozen_clock.advance(minutes=11)
    study(client, w["cat"], "hard")  # 记住了, then 模糊: the last grade counts
    study(client, w["dog"], "again")
    set_row(settings, alice, w["dog"], step=0)  # … also for a row out of the step again by other means
    assert study(client, w["book"], "good")["mine"]["srs"]["step"] == 0  # 不熟悉, then 记住了 out of the step
    frozen_clock.advance(minutes=49)
    study(client, w["glass"], "good")  # 10:00
    assert asked(client) == set()  # every grade is younger than a day

    before, rows_before = row_counts(settings), bank_rows(settings)
    frozen_clock.set(START + timedelta(hours=24) - timedelta(seconds=1))
    assert asked(client) == set()
    frozen_clock.set(START + timedelta(hours=24))  # 24 hours to the second
    assert asked(client) == {w["apple"], w["bank"]}
    frozen_clock.set(START + timedelta(hours=26))
    result = quiz(client)
    assert {q["word_id"] for q in result["questions"]} == {w[k] for k in ("apple", "bank", "book", "glass")}
    assert asked(client, "known") == {word_id(settings, "teacher")}  # the other set is the other quiz
    assert result["state"] == "learning" and all(list(q) == QUESTION_KEYS for q in result["questions"])
    by_word = {q["word_id"]: q for q in result["questions"]}
    for lemma in ("apple", "bank", "book", "glass"):
        q = by_word[w[lemma]]
        assert (q["display"], q["options"][q["answer"]], len(set(q["options"]))) == (lemma, TEXT[lemma], 4)
    assert by_word[w["apple"]]["phonetic"] == "'æpl"
    # nothing of all this was written: no grade, no log, no stat, no job, and every row of the bank as it was
    assert row_counts(settings) == before and bank_rows(settings) == rows_before
    assert [log["action"] for log in logs(settings, alice, w["apple"])] == ["unfamiliar", "good"] and day_stats(settings, alice, "2026-10-15") == {}

    # a later 模糊 takes a word out; leaving the step lets one in
    study(client, w["apple"], "hard")
    set_row(settings, alice, w["house"], step=0, due_at=due_in(2))
    frozen_clock.set(START + timedelta(hours=51))
    assert asked(client) == {w[k] for k in ("bank", "book", "glass", "house")}
    # 已掌握 and removed words are in no set
    mark(client, w["bank"], "mastered", context="bank")
    mark(client, w["glass"], "remove", context="bank")
    assert asked(client) == {w["book"], w["house"]}
    assert asked(client, "known") == {word_id(settings, "teacher")}  # … the 已认识 quiz asks neither of the two


def test_learning_quiz_reads_only_the_callers_rows_and_the_callers_grades(client: TestClient, settings, frozen_clock, alice):
    w = {lemma: learning(client, settings, alice, lemma) for lemma in ("apple", "bank")}
    study(client, w["apple"], "good")
    study(client, w["bank"], "good")
    frozen_clock.advance(minutes=1)
    study(client, w["bank"], "hard")  # alice: apple 记住了 · bank 记住了, then 模糊
    alice_token = client.cookies.get("wd_session")
    bob, bob_token = make_user(settings, "bob", stages_json=ALL_STAGES)
    as_user(client, bob_token)
    b = {lemma: learning(client, settings, bob, lemma) for lemma in ("apple", "bank", "cat")}
    assert b["apple"] == w["apple"] and b["bank"] == w["bank"]  # the same two words, and one only bob learns
    frozen_clock.advance(minutes=1)
    for lemma in ("apple", "bank", "cat"):
        study(client, b[lemma], "good")
    frozen_clock.advance(minutes=1)
    study(client, b["apple"], "hard")  # bob: the other last grade on both words, and each time the newer row of the two learners
    assert [[log["action"] for log in logs(settings, uid, w[lemma])] for uid in (alice, bob) for lemma in ("apple", "bank")] == [
        ["unfamiliar", "good"], ["unfamiliar", "good", "hard"], ["unfamiliar", "good", "hard"], ["unfamiliar", "good"],
    ]
    frozen_clock.set(START + timedelta(hours=26))
    assert asked(client) == {b["bank"], b["cat"]}
    as_user(client, alice_token)
    assert asked(client) == {w["apple"]}  # not cat, a row of bob's; apple although bob's 模糊 is newer; not bank although bob's 记住了 is


def test_only_again_hard_and_good_rows_decide_the_last_grade(client: TestClient, settings, frozen_clock, alice):
    w = {lemma: learning(client, settings, alice, lemma) for lemma in ("apple", "bank", "book", "cat", "dog")}
    for lemma in w:
        study(client, w[lemma], "good")
    frozen_clock.advance(minutes=5)
    study(client, w["cat"], "hard")
    frozen_clock.advance(minutes=5)
    # rows that are no grade, each newer than the word's last grade
    mark(client, w["apple"], context="bank")  # 不熟悉 on a word already in the bank: nothing changes, one more `unfamiliar` row
    run(settings, "INSERT INTO review_logs(user_id, word_id, action, context, local_date, created_at) VALUES (?, ?, 'skip', 'today', '2026-10-14', '2026-10-14T01:10:00Z')", (alice, w["bank"]))  # 跳过 in the daily list
    assert client.patch(f"/api/bank/{w['book']}", json={"note": "备注"}).status_code == 200
    for lemma in ("cat", "dog"):  # 已掌握 and its undo
        mark(client, w[lemma], "mastered", context="bank")
        mark(client, w[lemma], "restore", context="bank")
    assert {lemma: [log["action"] for log in logs(settings, alice, w[lemma])][1:] for lemma in w} == {
        "apple": ["good", "unfamiliar"], "bank": ["good", "skip"], "book": ["good", "note"], "cat": ["good", "hard", "master", "restore"], "dog": ["good", "master", "restore"],
    }
    assert all((row(settings, alice, wid)["state"], row(settings, alice, wid)["step"]) == ("learning", 0) for wid in w.values())
    frozen_clock.set(START + timedelta(hours=26))
    assert asked(client) == {w[k] for k in ("apple", "bank", "book", "dog")}  # the last grade is still the 记住了 — and cat's still the 模糊


# ------------------------------------------------------------------------------------------- 已认识
def test_known_quiz_asks_every_known_word_and_at_most_ten(client: TestClient, settings, frozen_clock, alice, connect):
    four = [known(client, settings, lemma) for lemma in ("apple", "cat", "dog", "water")]
    learning(client, settings, alice, "bank")
    alice_token = client.cookies.get("wd_session")
    _bob, bob_token = make_user(settings, "bob", stages_json=ALL_STAGES)
    as_user(client, bob_token)
    teacher = known(client, settings, "teacher")
    assert asked(client, "known") == {teacher}
    as_user(client, alice_token)

    # just marked, never graded: a 已认识 word needs no grade and no age. Fewer than ten: the quiz is as long as the set
    before, rows_before = row_counts(settings), bank_rows(settings)
    result = quiz(client, "known")
    assert result["state"] == "known" and {q["word_id"] for q in result["questions"]} == set(four) and len(result["questions"]) == 4
    for q in result["questions"]:
        assert list(q) == QUESTION_KEYS and len(q["options"]) == len(set(q["options"])) == 4 and 0 <= q["answer"] <= 3
    assert {q["options"][q["answer"]] for q in result["questions"]} == {TEXT[k] for k in ("apple", "cat", "dog", "water")}
    assert asked(client) == set()
    assert row_counts(settings) == before and bank_rows(settings) == rows_before

    # a small set is kept whole for the questions: none of its words is spent as a distractor, whatever the draw
    nine = [*four, *(known(client, settings, lemma) for lemma in ("book", "glass", "house", "mountain", "child"))]
    for seed in range(120):
        result = draw(connect, alice, "known", seed=seed)
        assert {q["word_id"] for q in result["questions"]} == set(nine), seed
        own = {q["options"][q["answer"]] for q in result["questions"]}
        assert not own & {text for q in result["questions"] for i, text in enumerate(q["options"]) if i != q["answer"]}, seed
    assert asked(client, "known") == set(nine)

    # more than ten: ten of them, each word once in the quiz — as a question or as an option
    more = [*nine, *(known(client, settings, lemma) for lemma in ("teacher", "computer", "happy", "run", "study", "take", "clothes", "some", "person"))]
    before, rows_before = row_counts(settings), bank_rows(settings)
    result = quiz(client, "known")
    assert len(result["questions"]) == 10 == len({q["word_id"] for q in result["questions"]}) and {q["word_id"] for q in result["questions"]} <= set(more)
    assert len(texts(result)) == 40
    assert len({json.dumps(quiz(client, "known"), ensure_ascii=False) for _ in range(6)}) > 1  # the route passes no seed: every call is a new draw
    assert row_counts(settings) == before and bank_rows(settings) == rows_before


# ------------------------------------------------------------------------------------ what can be an option
def test_another_learners_private_word_is_never_an_option(client: TestClient, settings, frozen_clock, connect):
    frozen_clock.set(START)
    alice, alice_token = make_user(settings, "alice")  # 目标阶段 小学 + 初中, the default
    bob, bob_token = make_user(settings, "bob")
    secret = private_word(settings, "zzqx", "n. 秘密词", bob)
    as_user(client, bob_token)
    known(client, settings, "zzqx")
    (q,) = quiz(client, "known")["questions"]
    assert (q["word_id"], q["options"][q["answer"]]) == (secret, "秘密词")  # a word like any other — for its owner
    known(client, settings, "teacher")  # bob's sets are not alice's

    as_user(client, alice_token)
    mine = private_word(settings, "zzqy", "n. 私房词", alice)
    four = [known(client, settings, lemma) for lemma in ("zzqy", "cat", "water", "book")]
    assert four[0] == mine
    # nouns all of them: a question about a noun takes nouns first, so any of these would be picked if it were in the pool
    mark(client, word_id(settings, "absence"), context="browse")  # 高中 and up, outside my stages — but in my bank
    mark(client, word_id(settings, "basis"), context="browse")
    mark(client, word_id(settings, "basis"), "remove", context="bank")  # … and one I removed again
    mark(client, word_id(settings, "apple"), context="browse")
    mark(client, word_id(settings, "apple"), "remove", context="bank")  # removed, but public and in my stages
    child = known(client, settings, "child")
    run(settings, "UPDATE words SET merged_into_word_id = ? WHERE id = ?", (word_id(settings, "cat"), child))  # merged away
    dog = known(client, settings, "dog")
    run(settings, "UPDATE words SET is_valid_english = 0 WHERE id = ?", (dog,))  # 仅收藏: not a word to be asked about
    glass = known(client, settings, "glass")
    run(settings, "UPDATE words SET is_valid_english = NULL WHERE id = ?", (glass,))  # 待校验

    seen: set[str] = set()
    for seed in range(200):
        result = draw(connect, alice, "known", seed=seed)
        assert {q["word_id"] for q in result["questions"]} == set(four), seed  # not the merged word, not the two that are no valid English
        seen |= texts(result)
    assert "秘密词" not in seen
    assert "私房词" in seen  # my own private word
    assert TEXT["absence"] in seen  # a row of my bank, whatever its stage
    assert TEXT["apple"] in seen  # a public word of my stages, whatever became of my row
    assert TEXT["mountain"] in seen and TEXT["teacher"] in seen  # 初中 / 小学 words I never touched (and one bob has)
    assert TEXT["basis"] not in seen  # removed and outside my stages
    assert TEXT["analysis"] not in seen and "斧头" not in seen  # public, 高中 / 四级 only: not in my stages, not in my bank
    assert not seen & {TEXT["child"], TEXT["dog"], TEXT["glass"]}
    # the same holds for what the endpoint answers
    assert "秘密词" not in texts(quiz(client, "known"))


def test_words_that_cannot_be_shown_are_neither_asked_nor_offered(client: TestClient, settings, frozen_clock, alice, connect):
    cat, water = known(client, settings, "cat"), known(client, settings, "water")
    share = known(client, settings, "apple")
    give_content(settings, share, "apple", "v. 分享；共用 n. 一份；股份", [])  # the card's meaning, not the dictionary's: its first group
    known(client, settings, "is")  # 「be的现在式第三人称」: Latin text in the option
    give_content(settings, known(client, settings, "book"), "book", "n. 一种生活在热带雨林里的大型猫科动物；书", [])  # a first sense of 17 characters is not cut
    run(settings, "UPDATE words SET translation = NULL WHERE id = ?", (known(client, settings, "glass"),))  # nothing to show
    give_content(settings, known(client, settings, "dog"), "dog", "n. DOG (animal)", [])  # no Chinese
    seen: set[str] = set()
    for seed in range(60):
        result = draw(connect, alice, "known", seed=seed)
        assert {q["word_id"] for q in result["questions"]} == {cat, water, share}, seed
        seen |= texts(result)
    assert "分享，共用" in seen and not seen & {TEXT["apple"], TEXT["book"], TEXT["glass"], TEXT["dog"], "书"}
    assert not any("be" in text or "DOG" in text or len(text) > 16 for text in seen)
    assert asked(client, "known") == {cat, water, share}

    # a library too small for three distractors: no question, and no error
    run(settings, "UPDATE words SET is_valid_english = 0 WHERE id NOT IN (?, ?, ?)", (cat, water, share))
    assert quiz(client, "known") == {"state": "known", "questions": []}
    run(settings, "UPDATE words SET is_valid_english = 1 WHERE lemma IN ('teacher', 'mountain')")
    assert quiz(client, "known")["questions"] == []  # two distractors do not make a question
    run(settings, "UPDATE words SET is_valid_english = 1 WHERE lemma = 'house'")
    (q,) = quiz(client, "known")["questions"]  # three: the options of one question — and of one only, a word is used once in a quiz
    assert set(q["options"]) - {q["options"][q["answer"]]} == {TEXT[k] for k in ("teacher", "mountain", "house")}


# --------------------------------------------------------------------------------------------- the draw
def test_the_draw_is_a_function_of_the_rows_the_clock_and_the_seed(client: TestClient, settings, frozen_clock, alice, connect):
    for lemma in ("apple", "bank", "book", "cat", "child", "dog", "glass", "house", "mountain", "teacher", "water", "computer", "happy", "run"):
        known(client, settings, lemma)
        study(client, word_id(settings, lemma), "good")
    studied = [learning(client, settings, alice, lemma) for lemma in ("study", "take", "clothes", "person", "color", "ability")]
    for wid in studied:
        study(client, wid, "good")
    later = START + timedelta(hours=24)
    before, rows_before = row_counts(settings), bank_rows(settings)
    for state, now, size in (("known", START, 10), ("learning", later, 6)):
        first = draw(connect, alice, state, seed=7, now=now)
        schemas.BankQuiz.model_validate(first)
        assert list(first) == ["state", "questions"] and first["state"] == state and len(first["questions"]) == size
        assert draw(connect, alice, state, seed=7, now=now) == first  # the same seed: the same questions, options and answers
        others = [draw(connect, alice, state, seed=seed, now=now) for seed in range(8)]
        assert any(other != first for other in others)  # another seed: another draw
        assert len({json.dumps(other, ensure_ascii=False) for other in others}) > 4
    # the clock is part of it for 学习中: an hour earlier nobody's 记住了 is a day old
    assert draw(connect, alice, "learning", seed=7, now=later - timedelta(hours=1))["questions"] == []
    # a uniform draw: over many seeds every word of the set is asked, and each about as often as the next
    counts: dict[int, int] = {}
    for seed in range(280):
        for q in draw(connect, alice, "known", seed=seed)["questions"]:
            counts[q["word_id"]] = counts.get(q["word_id"], 0) + 1
    assert len(counts) == 14 and min(counts.values()) > 150 and max(counts.values()) < 250  # 280 × 10 / 14 = 200 each
    assert row_counts(settings) == before and bank_rows(settings) == rows_before
    assert row(settings, alice, studied[0])["last_graded_at"] == "2026-10-14T01:00:00Z"

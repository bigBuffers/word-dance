"""磨耳朵 for the bank's 学习中 / 已认识 — GET /api/bank/playlist (API.md 133, services/listen.bank_playlist) through the TestClient with
a frozen clock: the gate and the query → the whole set, newest added first, as a voice reads it → the texts are the ones endpoint
123 hands out for the same words, and 123 itself answers byte for byte what it did before the two shared ``listen.listen_word``."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from test_bank_study import add_content, deck, known, learning, set_row, study
from test_today_flow import LISTEN_ITEM_KEYS, START, as_user, make_user, mark, row_counts, run, word_id

LISTEN_WORD_KEYS = {"word_id", "display", "phonetic", "spoken_en", "meaning_zh", "gloss_zh", "sentence_en", "sentence_zh"}
ITEM_ONLY_KEYS = {"item_id", "kind", "assigned", "done"}


# -------------------------------------------------------------------------------------------- helpers
def playlist(client: TestClient, state: str = "learning") -> dict:
    r = client.get(f"/api/bank/playlist?state={state}")
    assert r.status_code == 200, r.text
    return r.json()


def give_content(settings, wid: int, lemma: str, meaning_zh: str, examples: list) -> None:
    content = {
        "word": lemma, "valid": True, "meaning_zh": meaning_zh, "meaning_en": "", "examples": examples,
        "collocations": [], "mnemonic_zh": "", "image_keywords": [lemma], "image_alt_zh": "示意", "difficulty": 1,
        "version": 1, "prompt_version": "content-v1", "model": "claude-sonnet-fake", "created_at": "2026-10-14T00:00:00Z",
    }
    cid = run(settings, "INSERT INTO word_contents(word_id, version, prompt_version, model, content_json) VALUES (?, 1, 'content-v1', 'm', ?)", (wid, json.dumps(content, ensure_ascii=False)))
    run(settings, "UPDATE words SET active_content_id = ?, content_state = 'ready' WHERE id = ?", (cid, wid))


def wire(payload) -> str:
    """A JSON body as the app writes it: compact, non-ASCII as it is, the keys in the order given."""
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


@pytest.fixture
def alice(client: TestClient, settings, frozen_clock) -> int:
    frozen_clock.set(START)
    uid, token = make_user(settings, "alice", daily_new_count=3, daily_screen_count=0, max_reviews=60)
    as_user(client, token)
    return uid


def five_kinds_of_word(client: TestClient, settings, uid: int) -> dict[str, int]:
    """Five 学习中 words due today, one of each kind the derivation tells apart: content with a speakable sentence (the first
    example is not), no content, a shorthand headword, content whose strings endpoint 76 refuses, and a word with neither content
    nor a dictionary line."""
    ids = {lemma: learning(client, settings, uid, lemma, days_left=0) for lemma in ("apple", "bank", "cat", "dog", "glass")}
    give_content(settings, ids["apple"], "apple", "n. 苹果；苹果树", [{"en": "bad text ✓", "zh": "坏的。"}, {"en": "She eats an apple  every day.", "zh": "她每天吃一个苹果。"}, {"en": "The apple fell.", "zh": "苹果掉了。"}])
    run(settings, "UPDATE words SET display = 'give sb. a hand' WHERE id = ?", (ids["cat"],))
    give_content(settings, ids["dog"], "dog", "n. DOG (animal)", [{"en": "✓ only", "zh": "只有这个"}])
    run(settings, "UPDATE words SET translation = NULL, phonetic = '' WHERE id = ?", (ids["glass"],))
    return ids


# what a voice says for the five, as endpoint 123 answered before `listen_word` existed (the eight word-level fields without the id)
SPOKEN = {
    "apple": {"display": "apple", "phonetic": "'æpl", "spoken_en": "apple", "meaning_zh": "n. 苹果；苹果树", "gloss_zh": "苹果，苹果树", "sentence_en": "She eats an apple every day.", "sentence_zh": "她每天吃一个苹果。"},
    "bank": {"display": "bank", "phonetic": "bæŋk", "spoken_en": "bank", "meaning_zh": "n. 银行, 堤, 岸", "gloss_zh": "银行，堤，岸", "sentence_en": None, "sentence_zh": None},
    "cat": {"display": "give sb. a hand", "phonetic": "kæt", "spoken_en": "give somebody a hand", "meaning_zh": "n. 猫, 恶妇", "gloss_zh": "猫，恶妇", "sentence_en": None, "sentence_zh": None},
    "dog": {"display": "dog", "phonetic": "dɒg", "spoken_en": "dog", "meaning_zh": "n. DOG (animal)", "gloss_zh": None, "sentence_en": None, "sentence_zh": None},
    "glass": {"display": "glass", "phonetic": None, "spoken_en": "glass", "meaning_zh": "", "gloss_zh": None, "sentence_en": None, "sentence_zh": None},
}


# ------------------------------------------------------------------------------------ the gate, the query
def test_bank_playlist_wants_a_session_an_onboarded_account_and_one_of_the_two_states(client: TestClient, raw_client: TestClient, settings, frozen_clock):
    frozen_clock.set(START)
    r = client.get("/api/bank/playlist?state=learning")
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    # an account that has not finished onboarding may browse its bank (U) but not listen to it (O), like 今日's playlist and 自由复习
    pending, pending_token = make_user(settings, "pending", onboarding="screen")
    as_user(client, pending_token)
    known(client, settings, "good")
    assert client.get("/api/bank?state=known").json()["total"] == 1
    for state in ("learning", "known"):
        r = client.get(f"/api/bank/playlist?state={state}")
        assert r.status_code == 409 and r.json()["error"]["code"] == "onboarding_required", state

    _done, token = make_user(settings, "done")
    as_user(client, token)
    before = row_counts(settings)
    for query, field in (("", "state"), ("?state=", "state"), ("?state=new", "state"), ("?state=mastered", "state"), ("?state=active", "state"), ("?state=learning&sort=added", "sort"), ("?state=known&page=2", "page"), ("?state=learning&q=a", "q")):
        r = client.get("/api/bank/playlist" + query)
        assert r.status_code == 400 and r.json()["error"]["code"] == "validation_error", query
        assert list(r.json()["error"]["details"]["fields"]) == [field], query
    r = client.get("/api/bank/playlist?state=learning")
    assert r.status_code == 200 and r.json() == {"state": "learning", "total": 0, "items": [], "locked": 0}  # an empty set is an answer, not an error
    assert r.headers["cache-control"] == "no-store"
    assert playlist(client, "known") == {"state": "known", "total": 0, "items": [], "locked": 0}
    raw_client.cookies.set("wd_session", token)
    assert raw_client.get("/api/bank/playlist?state=known").status_code == 200  # a read: no CSRF header needed
    assert row_counts(settings) == before


# --------------------------------------------------------------------------------------------- the set
def test_bank_playlist_is_the_whole_set_newest_added_first_as_a_voice_reads_it(client: TestClient, settings, frozen_clock, alice):
    w = {}
    # user_words ids ascend in this order; two rows share one added_at, where the later ROW comes first — not the larger word id
    # (cat's), and not the deck's order (never graded: oldest added first)
    w["dog"] = learning(client, settings, alice, "dog", added_at="2026-10-01T00:00:00Z")
    w["cat"] = learning(client, settings, alice, "cat", added_at="2026-10-12T00:00:00Z")
    w["bank"] = learning(client, settings, alice, "bank", added_at="2026-10-12T00:00:00Z")
    w["apple"] = learning(client, settings, alice, "apple", added_at="2026-10-10T00:00:00Z")
    assert w["cat"] > w["bank"]
    add_content(settings, w["apple"], "apple")
    go, good = known(client, settings, "go"), known(client, settings, "good")
    set_row(settings, alice, go, added_at="2026-10-13T00:00:00Z")
    set_row(settings, alice, good, added_at="2026-10-11T00:00:00Z")
    give_content(settings, good, "good", "adj. 好的；优秀的", [{"en": "A good idea.", "zh": "好主意。"}])
    # in neither list: a merged word, the other states, another learner's words
    child = learning(client, settings, alice, "child", added_at="2026-10-13T00:00:00Z")
    run(settings, "UPDATE words SET merged_into_word_id = ? WHERE id = ?", (w["cat"], child))
    mark(client, word_id(settings, "happy"), context="browse")
    mark(client, learning(client, settings, alice, "teacher"), "mastered", context="bank")
    mark(client, learning(client, settings, alice, "mountain"), "remove", context="bank")
    alice_token = client.cookies.get("wd_session")
    bob, bob_token = make_user(settings, "bob")
    as_user(client, bob_token)
    computer, water = learning(client, settings, bob, "computer"), known(client, settings, "water")
    assert [i["word_id"] for i in playlist(client)["items"]] == [computer] and [i["word_id"] for i in playlist(client, "known")["items"]] == [water]
    as_user(client, alice_token)

    before = row_counts(settings)
    r = client.get("/api/bank/playlist?state=learning")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    body = r.json()
    assert list(body) == ["state", "total", "items", "locked"] and all(set(i) == LISTEN_WORD_KEYS for i in body["items"])
    assert (body["state"], body["total"]) == ("learning", 4) == ("learning", len(body["items"])) and body["locked"] == 0  # 会员 is off: the whole set
    assert [i["word_id"] for i in body["items"]] == [w[k] for k in ("bank", "cat", "apple", "dog")]
    assert deck(client)["ids"] == [w[k] for k in ("dog", "apple", "cat", "bank")]  # 自由复习 walks the same set in another order
    assert client.get("/api/bank?state=learning").json()["counts"]["learning"] == 5  # the tab's count includes the merged word; `total` does not
    by_word = {i["word_id"]: i for i in body["items"]}
    assert by_word[w["apple"]] == {
        "word_id": w["apple"], "display": "apple", "phonetic": "'æpl", "spoken_en": "apple", "meaning_zh": "n. 测试义", "gloss_zh": "测试义",
        "sentence_en": "This is apple.", "sentence_zh": "这是一个例句。",
    }
    assert by_word[w["bank"]] == {  # no content: the dictionary's main sense, nothing to read as a sentence
        "word_id": w["bank"], "display": "bank", "phonetic": "bæŋk", "spoken_en": "bank", "meaning_zh": "n. 银行, 堤, 岸", "gloss_zh": "银行，堤，岸",
        "sentence_en": None, "sentence_zh": None,
    }
    # 已认识: the same shape and the same order; a word nobody studies any more still has its card's meaning and sentence
    k = playlist(client, "known")
    assert (k["state"], k["total"], k["locked"], [i["word_id"] for i in k["items"]]) == ("known", 2, 0, [go, good]) and all(set(i) == LISTEN_WORD_KEYS for i in k["items"])
    assert k["items"][1] == {
        "word_id": good, "display": "good", "phonetic": "gud", "spoken_en": "good", "meaning_zh": "adj. 好的；优秀的", "gloss_zh": "好的，优秀的",
        "sentence_en": "A good idea.", "sentence_zh": "好主意。",
    }
    assert row_counts(settings) == before  # GETs: no row written, no content / dance / image job queued by listing a word

    # a grade moves a word in the deck of 自由复习, never in the playlist: a place in it can be kept between visits
    frozen_clock.advance(minutes=1)
    study(client, w["dog"], "good")
    study(client, go, "good")
    assert deck(client)["ids"] == [w[k] for k in ("apple", "cat", "bank", "dog")]
    assert playlist(client) == body and playlist(client, "known") == k
    # what changes it is the set itself: 不熟悉 on a 已认识 word re-adds it — it leaves that list and leads the other
    frozen_clock.advance(minutes=1)
    assert study(client, good, "again")["state"] == "learning"
    assert [i["word_id"] for i in playlist(client, "known")["items"]] == [go]
    assert [i["word_id"] for i in playlist(client)["items"]] == [good, *(w[k] for k in ("bank", "cat", "apple", "dog"))]


# ------------------------------------------------------------------- the same texts as endpoint 123, and 123 as it was
def test_todays_playlist_answers_byte_for_byte_what_it_did_before_listen_word(client: TestClient, settings, frozen_clock, alice):
    """Endpoint 123 builds the eight word-level fields of an item with ``listen.listen_word`` now, shared with endpoint 133. Its
    body is pinned as text — the wire order of ``ListenItem`` included — to what it answered before the split, plus the one key
    会员 added behind the items: ``locked``, 0 while the feature is off (``membership.cut`` in the route)."""
    ids = five_kinds_of_word(client, settings, alice)
    today = client.post("/api/today/build").json()
    items = sorted(today["batch"]["items"], key=lambda i: i["position"])
    assert {i["word"]["id"] for i in items} == set(ids.values()) and all(i["kind"] == "review" for i in items)
    lemma_of = {wid: lemma for lemma, wid in ids.items()}
    expected = {
        "batch_id": today["batch"]["id"],
        "local_date": "2026-10-14",
        "items": [{"item_id": i["item_id"], "word_id": i["word"]["id"], "kind": "review", "assigned": False, "done": False, **SPOKEN[lemma_of[i["word"]["id"]]]} for i in items],
        "locked": 0,
    }
    r = client.get("/api/today/playlist")
    assert r.status_code == 200 and r.text == wire(expected)
    assert all(list(i) == ["item_id", "word_id", "kind", "assigned", "done", "display", "phonetic", "spoken_en", "meaning_zh", "gloss_zh", "sentence_en", "sentence_zh"] for i in json.loads(r.text)["items"])


def test_bank_playlist_hands_out_the_texts_of_todays_playlist_for_the_same_words(client: TestClient, settings, frozen_clock, alice):
    """The clips are cached by text (`wd audio-prewarm` made them from the strings endpoint 123 derives): a word must read the
    same in both lists, character for character, or the bank playlist would synthesise what is already there."""
    ids = five_kinds_of_word(client, settings, alice)
    client.post("/api/today/build")
    today_before = client.get("/api/today/playlist")
    before = row_counts(settings)
    r = client.get("/api/bank/playlist?state=learning")
    assert r.status_code == 200 and row_counts(settings) == before
    body = r.json()
    assert {i["word_id"] for i in body["items"]} == set(ids.values()) and body["total"] == 5
    by_today = {i["word_id"]: i for i in today_before.json()["items"]}
    for item in body["items"]:
        assert set(by_today[item["word_id"]]) == LISTEN_ITEM_KEYS == LISTEN_WORD_KEYS | ITEM_ONLY_KEYS
        assert item == {key: by_today[item["word_id"]][key] for key in by_today[item["word_id"]] if key not in ITEM_ONLY_KEYS}, item["display"]
    assert {lemma: {k: v for k, v in item.items() if k != "word_id"} for lemma, wid in ids.items() for item in body["items"] if item["word_id"] == wid} == SPOKEN
    # the wire order of a word is that of the item without its four item fields
    assert r.text == wire({"state": "learning", "total": 5, "items": [{"word_id": i["word_id"], **SPOKEN[lemma]} for i in body["items"] for lemma, wid in ids.items() if wid == i["word_id"]], "locked": 0})
    # listening to the bank leaves today's list as it was
    today_after = client.get("/api/today/playlist")
    assert today_after.status_code == 200 and today_after.content == today_before.content and row_counts(settings) == before

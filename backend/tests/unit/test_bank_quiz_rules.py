"""services/bank_quiz.py (抽查, API.md 134) — the pure rules: the option text cut from the spoken gloss and the words that
cannot be used, the part-of-speech class, the overlap that refuses a distractor, the order distractors are taken in; then the
quiz on the mini seed: what every question must look like, whatever the draw, and where a small set ends (40 words)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

import pytest

from wd import schemas
from wd.services import bank, bank_quiz

UTC = timezone.utc
TZ = "Asia/Shanghai"
NOW = datetime(2026, 10, 14, 1, 0, tzinfo=UTC)  # 09:00 Shanghai → local date 2026-10-14
ALL_STAGES = json.dumps(list(schemas.STAGE_ORDER))


# ------------------------------------------------------------------------------------------- helpers
def row(meaning: str | None = None, *, translation: str | None = None, pos: str = "", wid: int = 1, **cols) -> dict:
    """A pool row as ``bank_quiz._POOL_SQL`` reads it: ``meaning`` is the active content's ``meaning_zh``."""
    return {"id": wid, "lemma": "word", "display": "word", "phonetic": None, "pos": pos, "translation": translation, "meaning_zh": meaning, **cols}


def opt(meaning: str, **cols) -> bank_quiz.Option:
    made = bank_quiz.option(row(meaning, **cols))
    assert made is not None, meaning
    return made


def make_user(conn: sqlite3.Connection, username: str = "alice", **cols) -> int:
    cur = conn.execute("INSERT INTO users(username, password_hash, onboarding_state) VALUES (?, 'x', 'done')", (username,))
    uid = int(cur.lastrowid)
    cols.setdefault("next_push_at", "2026-10-15T00:00:00Z")
    names = ["user_id", *cols]
    conn.execute(f"INSERT INTO user_settings({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", (uid, *cols.values()))
    return uid


def wid(conn: sqlite3.Connection, lemma: str) -> int:
    return int(conn.execute("SELECT id FROM words WHERE lemma = ?", (lemma.lower(),)).fetchone()[0])


def mark_known(conn, uid, lemma) -> int:
    bank.apply_action(conn, uid, wid(conn, lemma), "known", origin=bank.origin_for_context("browse"), context="browse", now=NOW, tz=TZ)
    return wid(conn, lemma)


# ----------------------------------------------------------------------------------------- option text
@pytest.mark.parametrize(
    "gloss, text",
    [
        ("分享，共用；一份，股份", "分享，共用"),  # the first part-of-speech group, no label
        ("苹果", "苹果"),
        ("猫，恶妇，甲，乙", "猫，恶妇，甲"),  # at most three senses
        ("一二三四五六七八九十，甲乙丙丁戊，己", "一二三四五六七八九十，甲乙丙丁戊"),  # 10 + 1 + 5 = 16 fits, nothing more does
        ("一二三四五六七八九十，甲乙丙丁戊己，庚", "一二三四五六七八九十"),  # the sense that does not fit ends the text: 庚 is not tried
        ("一二三四五六七八九十甲乙丙丁戊己", "一二三四五六七八九十甲乙丙丁戊己"),  # a first sense of 16 characters
        ("一二三四五六七八九十甲乙丙丁戊己庚", None),  # … of 17: the word is unusable, a meaning is never cut
        ("一二三四五六七八九十甲乙丙丁戊己庚，短", None),
        ("圆领汗衫，T恤", "圆领汗衫，T恤"),  # one Latin letter is no English word
        ("X射线的", "X射线的"),
        ("be的现在式第三人称", None),  # ECDICT lines that give the answer away
        ("copper便士，分，分币", None),
        ("便士，copper分", None),  # anywhere in the option
        ("便士，分，分币，copper币", "便士，分，分币"),  # … but not in what the option does not show
        ("猫；cat科", "猫"),
        (None, None),
        ("", None),
    ],
)
def test_option_text_is_the_first_senses_of_the_first_group(gloss, text):
    assert bank_quiz.option_text(gloss) == text
    assert text is None or len(text) <= bank_quiz.OPTION_MAX_CHARS == 16


def test_option_reads_the_card_meaning_then_the_dictionary_and_refuses_what_cannot_be_shown():
    made = opt("v. 分享；共用 n. 一份；股份", wid=7, display="share", phonetic="ʃeə", translation="n. 份额", pos="n:100")
    assert (made.word_id, made.display, made.phonetic, made.text, made.cls) == (7, "share", "ʃeə", "分享，共用", "v")  # the content, not the dictionary
    assert made.cores == {"分享", "共用", "一份", "股份"} and made.chars == set("分享共用一份股")  # every sense, not only the ones shown
    # no content (none, blank, not a string): the dictionary's main sense — the line of the dominant part of speech
    for meaning in (None, "  ", 5):
        fly = bank_quiz.option(row(meaning, translation="n. 苍蝇\nv. 飞, 飞行", pos="n:20/v:80", display="", lemma="fly", phonetic=""))
        assert fly is not None and (fly.text, fly.cls, fly.display, fly.phonetic) == ("飞，飞行", "v", "fly", None)
    assert opt("adv./prep. 在船(飞机、车)上;上船(车、飞机)").text == "在船上，上船"  # brackets go with the gloss rules of 磨耳朵
    # unusable: nothing to show, no Han character, Latin text, a first sense that is too long
    for meaning, translation in ((None, None), ("n. DOG (animal)", None), (None, "be的现在式第三人称"), ("n. 一种生活在热带雨林里的大型猫科动物", None), (None, "abbr. Mississippi 美国密西西比州州名")):
        assert bank_quiz.option(row(meaning, translation=translation)) is None, (meaning, translation)


# ------------------------------------------------------------------------------------------- the class
@pytest.mark.parametrize(
    "meaning, pos, cls",
    [
        ("n. 苹果", "", "n"),
        ("v. 是", "", "v"), ("vt. 放弃", "", "v"), ("vi. 去", "", "v"), ("vt.& vi. 放弃, 遗弃", "", "v"),
        ("a. 快乐的", "", "adj"), ("adj. 好的", "", "adj"),
        ("ad. 很", "", "adv"), ("adv./prep. 在船上", "", "adv"),  # a run of labels: the first one
        ("prep. 在...之上", "", "prep"), ("conj. 和", "", "conj"), ("pron. 一些", "", "pron"), ("num. 七", "", "num"),
        ("int. 喂", "", "int"), ("interj. 哎呀", "", "int"),
        ("  n. 苹果", "v:100", "n"),  # the label of the card beats the corpus tag
        # a label outside the map is class None — the tag is not asked
        ("art. 一", "n:100", None), ("pl. 资料, 数据", "n:100", None), ("abbr. 上午", "r:100", None), ("phr. 照顾", "v:100", None),
        # no label: the dominant ECDICT tag
        ("苹果", "n:100", "n"), ("飞", "n:20/v:80", "v"), ("较好的", "r:47/j:51/v:1/n:1", "adj"), ("很", "r:100", "adv"),
        ("在上", "i:66/r:34", "prep"), ("和", "c:100", "conj"), ("他", "p:100", "pron"), ("七", "m:100", "num"), ("喂", "u:100", "int"),
        ("一些", "p:1/d:99", None),  # a tag outside the map
        ("冰淇淋", "", None), ("冰淇淋", None, None), ("", "", None),  # neither
        ("N. 苹果", "", None),  # labels are lower-case
    ],
)
def test_word_class_is_the_first_label_else_the_dominant_tag(meaning, pos, cls):
    assert bank_quiz.word_class(meaning, pos) == cls


# ------------------------------------------------------------------------------------------- overlap
@pytest.mark.parametrize(
    "a, b, expected",
    [
        # one sense in common is enough, however little else the two glosses share
        ("n. 能力；才干；本领；技能", "n. 天赋；资质；禀性；才干", True),  # an equal sense, wherever it stands
        ("v. 分享；共用 n. 一份；股份", "n. 股份；证券；债券；基金", True),  # … also one the option does not show
        ("n. 花；植物；精华", "v. 花费；度过；耗尽", True),  # a sense contained in another
        ("adv. 完全地；确确实实地；一定地", "adj. 完全的；专制的；独立的；绝对的", True),  # 的 / 地 / 得 at the end of a sense tell no two words apart
        ("v. 跑得；甲乙丙丁", "adv. 跑地；戊己庚辛", True),
        # no sense in common: the characters decide
        ("n. 教师；老师；导师", "n. 师傅", True),  # one of the two characters of the smaller gloss is shared: half
        ("n. 教师；老师；导师", "n. 老虎；大虫；猫", False),  # one of four: not half
        ("adj. 不好的", "adj. 不对的", False),  # 不 and 的 are not counted
        ("prep. 的；属于", "adj. 红色的", False),  # a one-character sense keeps its character: 「的」 is not the empty string
        ("prep. 的；属于", "v. 属于；归于", True),
        ("adv. 不", "n. 苹果", True),  # nothing left to compare: refused
        ("n. 苹果；家伙", "n. 银行；堤；岸", False),
        ("n. 猫", "v. 决定；判决", False),
    ],
)
def test_overlap_refuses_what_could_be_read_as_the_same_meaning(a, b, expected):
    assert bank_quiz.overlap(opt(a), opt(b)) is expected
    assert bank_quiz.overlap(opt(b), opt(a)) is expected  # symmetric


# --------------------------------------------------------------------------------------- distractors
def test_distractors_prefer_the_question_class_then_the_first_of_any_other(monkeypatch):
    made = {
        1: opt("n. 苹果", wid=1), 2: opt("adj. 快乐的", wid=2), 3: opt("n. 银行", wid=3), 4: opt("n. 苹果树", wid=4), 5: opt("v. 决定", wid=5),
        6: opt("n. 猫", wid=6), 7: opt("n. 银行家", wid=7), 8: opt("n. 山脉", wid=8), 9: None, 10: opt("冰淇淋", wid=10), 11: opt("电视", wid=11),
    }
    own = made[1]

    def picked(candidates):
        return [o.word_id for o in bank_quiz._distractors(own, candidates, made.__getitem__)]

    # the first three of the question's class, in the order given: 4 overlaps the question, 7 a distractor already taken, 9 is unusable
    assert picked([2, 3, 4, 5, 9, 6, 7, 8]) == [3, 6, 8]
    assert picked([2, 3, 4, 5, 6]) == [3, 6, 2]  # two of the class, then the first of another one
    assert picked([4, 9, 3, 2]) == [3, 2]  # fewer than three: the caller passes the word over
    assert [o.word_id for o in bank_quiz._distractors(made[10], [2, 3, 11, 5], made.__getitem__)] == [11, 2, 3]  # None is a class like the others
    # the class is preferred among the first SCAN_MAX candidates only; behind them any class is taken as it comes
    monkeypatch.setattr(bank_quiz, "SCAN_MAX", 2)
    assert picked([2, 5, 3, 6, 8]) == [2, 5, 3]
    assert picked([2, 3, 10, 5, 6]) == [3, 2, 10]


# ------------------------------------------------------------------------------- the quiz on the mini seed
def test_every_question_has_four_distinct_options_that_cannot_be_confused_and_no_word_twice(seeded):
    conn = seeded
    uid = make_user(conn, stages_json=ALL_STAGES)
    pool = {}
    for r in conn.execute(bank_quiz._POOL_SQL.format(flags="1"), {"me": uid}).fetchall():
        made = bank_quiz.option({key: r[key] for key in r.keys()})
        if made is not None:
            pool[made.word_id] = made
    by_text = {made.text: made for made in pool.values()}
    assert len(by_text) == len(pool) > 50  # the mini seed has no two words with one option text: a text names its word
    known = [mark_known(conn, uid, lemma) for lemma in sorted(r[0] for r in conn.execute("SELECT lemma FROM words WHERE stage_min IS NOT NULL"))]
    assert len(known) > bank_quiz.SMALL_SET

    seen: set[int] = set()
    places = [0, 0, 0, 0]
    draws = set()
    for seed in range(60):
        result = bank_quiz.quiz(conn, uid, "known", now=NOW, seed=seed)
        schemas.BankQuiz.model_validate(result)  # exactly the fields of API.md §9
        assert list(result) == ["state", "questions"] and result["state"] == "known" and len(result["questions"]) == bank_quiz.QUIZ_SIZE == 10
        words_used: list[int] = []
        for q in result["questions"]:
            assert list(q) == ["word_id", "display", "phonetic", "options", "answer"]
            assert q["word_id"] in known and q["options"][q["answer"]] == pool[q["word_id"]].text
            assert len(set(q["options"])) == len(q["options"]) == bank_quiz.OPTIONS == 4
            four = [by_text[text] for text in q["options"]]
            assert not any(bank_quiz.overlap(a, b) for i, a in enumerate(four) for b in four[i + 1 :]), q
            words_used += [o.word_id for o in four]
            places[q["answer"]] += 1
        assert len(set(words_used)) == len(words_used) == 40  # once per quiz, as a question or as an option
        seen.update(q["word_id"] for q in result["questions"])
        draws.add(json.dumps(result, ensure_ascii=False))
        assert bank_quiz.quiz(conn, uid, "known", now=NOW, seed=seed) == result  # the same seed, rows and clock: the same quiz
    assert len(draws) > 50 and len(seen) > 40  # another seed is another draw, and the draw reaches the whole set
    assert sum(places) == 600 and min(places) > 100  # the right option stands in each of the four places about as often
    assert len(schemas.BankQuiz.model_validate(bank_quiz.quiz(conn, uid, "known", now=NOW)).questions) == 10  # no seed: any draw
    for state in ("new", "mastered", "active", "", "KNOWN"):  # the two sets of 自由复习 and nothing else
        with pytest.raises(ValueError):
            bank_quiz.quiz(conn, uid, state, now=NOW, seed=1)


def test_a_set_of_at_most_forty_words_is_kept_whole_and_a_larger_one_lends_its_words_as_options(seeded):
    conn = seeded
    uid = make_user(conn, stages_json=ALL_STAGES)
    assert bank_quiz.SMALL_SET == 40  # the number API.md 134 and DESIGN §6.8 give
    text = {}
    for r in conn.execute(bank_quiz._POOL_SQL.format(flags="1"), {"me": uid}).fetchall():
        made = bank_quiz.option({key: r[key] for key in r.keys()})
        if made is not None:
            text[made.word_id] = made.text
    lemmas = sorted(r[0] for r in conn.execute("SELECT lemma FROM words WHERE stage_min IS NOT NULL"))
    known = [mark_known(conn, uid, lemma) for lemma in lemmas[:40]]
    assert len(set(known)) == 40 and all(word in text for word in known)

    def lent(seed: int) -> set[str]:
        """The texts of the set's own words that the draw of ``seed`` shows as a wrong option."""
        result = bank_quiz.quiz(conn, uid, "known", now=NOW, seed=seed)
        assert result["questions"], seed
        return {text[word] for word in known} & {t for q in result["questions"] for i, t in enumerate(q["options"]) if i != q["answer"]}

    assert not any(lent(seed) for seed in range(20))  # exactly 40 words can be asked: none of them is spent as an option
    known.append(mark_known(conn, uid, lemmas[40]))
    assert len(set(known)) == 41 and known[-1] in text
    assert any(lent(seed) for seed in range(20))  # 41: a word of the set is an option like any other word of the pool

"""抽查 — up to ten four-choice questions (the word → its Chinese meaning) over the learner's 学习中 or 已认识 set (API.md 134,
DESIGN §6.8).

Every grade of the daily list and of 自由复习 is the learner's own judgement, and a 已认识 word was never tested at all. The spot
check asks instead: a word, four meanings, one of them its own. :func:`quiz` is the whole feature on the server — it answers
ready questions with the index of the right option, and it is a pure read: no grade, no ``last_graded_at``, no ``review_logs``
/ ``daily_stats`` row, no job. What a wrong answer leads to is the page's business, through the ordinary grade of endpoint 132.

**Who can be asked.** 学习中: the words out of their 10-minute step whose last grade was 记住了 and is at least :data:`MIN_AGE`
old — due or not. A row without a grade row under its current word id has no last grade and is not asked: that is an import,
and also a row that a spelling fix or a merge repointed onto another word (its grade rows stay under the old word id). 已认识:
every word of the set. Either way the draw is a uniform random sample.

**Option text** (:func:`option_text`). The gloss 磨耳朵 reads (``listen.listen_word``: no part-of-speech labels, no brackets) cut
to its first part-of-speech group: the first sense, then the second and third while the text stays within
:data:`OPTION_MAX_CHARS`. A word is unusable — never asked, never offered — without a gloss, with a first sense longer than
that (a meaning is not cut in the middle) or with Latin text in its option (ECDICT lines such as 「be的现在式第三人称」 give the
answer away). ``listen.py`` is used as it is: its output is the cache key of the Chinese clips.

**Distractors** come from the pool: the learner's own bank plus the public words of the target stages — never another
learner's private word. A candidate is refused when it overlaps the question's word or a distractor already taken
(:func:`overlap`: a sense equal to or contained in another, or half of the smaller gloss's characters shared), so two options
of one question never say the same thing; the words of the question's part of speech (:func:`word_class`) are preferred.
Every word appears once in a quiz, as a question or as an option, so one question never answers another.

**Part-of-speech class.** The first label of the card's meaning, mapped onto nine classes; a label outside the map (``art.``,
``pl.``, ``abbr.``) is class None. A meaning without a label takes the dominant ECDICT tag, None when that is unknown too. None
is a class like the others: a phrase is asked among phrases.

**Determinism.** Every list is in ascending id order before the generator touches it and the generator is consumed in a fixed
order, so the same rows, ``now`` and ``seed`` give the same quiz — what the tests rely on. The route passes no seed.
"""

from __future__ import annotations

import random
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Callable, Mapping, Sequence

from .. import audio
from ..clock import to_iso
from . import bank, bank_study, listen

QUIZ_SIZE = 10
OPTIONS = 4
MIN_AGE = timedelta(hours=24)  # a 学习中 word is asked only when its last grade is at least this old
OPTION_MAX_CHARS = 16
OPTION_MAX_SENSES = 3
SCAN_MAX = 400  # candidates looked at for distractors of the question's own class before another class is taken
# a set this small is kept whole for the questions: its words are not offered as distractors, or the once-per-quiz rule would
# use up words that could have been asked and the quiz would be shorter than the set
SMALL_SET = 4 * QUIZ_SIZE

_LATIN_RUN = re.compile(r"[A-Za-z]{2,}")  # 「T恤」 and 「X射线的」 pass
_LABEL = re.compile(r"^\s*([a-z]{1,7})\.")
_LABEL_CLASS = {"n": "n", "v": "v", "vt": "v", "vi": "v", "a": "adj", "adj": "adj", "ad": "adv", "adv": "adv", "prep": "prep", "conj": "conj", "pron": "pron", "num": "num", "int": "int", "interj": "int"}
_TAG_CLASS = {"n": "n", "v": "v", "j": "adj", "r": "adv", "i": "prep", "c": "conj", "p": "pron", "m": "num", "u": "int"}  # ECDICT `pos` tags
_PARTICLES = "的地得"  # dropped from the end of a sense before two senses are compared (快乐的 / 快乐)
_LIGHT = frozenset("的地得了使不")  # characters that say nothing about the meaning two glosses share

# Question words and distractors come from this one statement. My own rows are visible by the API.md §1 rule; every other row
# must be public — another learner's private word can never become an option — and in one of my target stages. Words merged
# into another and words that are not valid English (待校验, 仅收藏) are in no quiz
_POOL_SQL = """
SELECT w.id, w.lemma, w.display, w.phonetic, w.pos, w.translation,
       CASE WHEN wc.id IS NOT NULL AND json_valid(wc.content_json) THEN json_extract(wc.content_json, '$.meaning_zh') END AS meaning_zh
FROM words w
LEFT JOIN word_contents wc ON wc.id = w.active_content_id AND wc.status = 'active'
LEFT JOIN user_words uw ON uw.word_id = w.id AND uw.user_id = :me
WHERE w.merged_into_word_id IS NULL AND w.is_valid_english = 1
  AND ((uw.id IS NOT NULL AND uw.state != 'removed') OR (w.is_public = 1 AND ({flags})))
ORDER BY w.id
"""
# the last grade of a word = its newest again / hard / good row (`ix_review_logs_user_word`: one seek per word)
_LEARNING_SQL = """
SELECT uw.word_id FROM user_words uw
WHERE uw.user_id = :me AND uw.state = 'learning' AND uw.step = 0
  AND uw.last_graded_at IS NOT NULL AND uw.last_graded_at <= :cutoff
  AND (SELECT rl.action FROM review_logs rl
       WHERE rl.user_id = uw.user_id AND rl.word_id = uw.word_id AND rl.action IN ('again','hard','good')
       ORDER BY rl.created_at DESC, rl.id DESC LIMIT 1) = 'good'
ORDER BY uw.word_id
"""
_KNOWN_SQL = "SELECT uw.word_id FROM user_words uw WHERE uw.user_id = :me AND uw.state = 'known' ORDER BY uw.word_id"


@dataclass(frozen=True)
class Option:
    """A pool word as a quiz uses it: ``text`` is what an option shows, ``cls`` the part-of-speech class, ``cores`` / ``chars``
    what :func:`overlap` compares — **every** sense of the gloss, not only the ones in ``text``."""

    word_id: int
    display: str
    phonetic: str | None
    text: str
    cls: str | None
    cores: frozenset[str]
    chars: frozenset[str]


def option_text(gloss: str | None) -> str | None:
    """The option text for a spoken gloss (``listen.speakable_gloss``: senses joined by 「，」, part-of-speech groups by 「；」), None
    when the word cannot be used (module docstring). ``分享，共用；一份，股份`` → ``分享，共用``."""
    if not gloss:
        return None
    senses = gloss.split("；", 1)[0].split("，")
    text = senses[0]
    if len(text) > OPTION_MAX_CHARS:
        return None
    for sense in senses[1:OPTION_MAX_SENSES]:
        if len(text) + 1 + len(sense) > OPTION_MAX_CHARS:
            break
        text += "，" + sense
    return None if _LATIN_RUN.search(text) else text


def word_class(meaning: str, pos: str | None) -> str | None:
    """The part-of-speech class of a word from the meaning its card shows and its ECDICT ``pos`` field (module docstring)."""
    from ..ai import dance as annotate  # local import: services → ai must not become a module cycle at import time

    label = _LABEL.match(meaning)
    if label:
        return _LABEL_CLASS.get(label.group(1))
    return _TAG_CLASS.get(annotate.dominant_pos(pos) or "")


def option(word: Mapping[str, Any]) -> Option | None:
    """The :class:`Option` of a :data:`_POOL_SQL` row (as a dict: ``listen.listen_word`` calls ``.get``), None when the word
    cannot be used. Pure."""
    meaning = word.get("meaning_zh")
    spoken = listen.listen_word(word, {"meaning_zh": meaning} if isinstance(meaning, str) and meaning.strip() else None)
    text = option_text(spoken["gloss_zh"])
    if text is None:
        return None
    senses = [sense for group in spoken["gloss_zh"].split("；") for sense in group.split("，")]
    return Option(
        word_id=spoken["word_id"],
        display=spoken["display"],
        phonetic=spoken["phonetic"],
        text=text,
        cls=word_class(spoken["meaning_zh"], word.get("pos")),
        # a one-character sense keeps its character: 「的」 (of) stripped would be the empty string, contained in everything
        cores=frozenset(sense[:-1] if len(sense) > 1 and sense[-1] in _PARTICLES else sense for sense in senses),
        chars=frozenset(c for sense in senses for c in sense if audio.HAN_RE.match(c)) - _LIGHT,
    )


def overlap(a: Option, b: Option) -> bool:
    """Whether ``a`` and ``b`` could be read as the same meaning: a sense of one equals or contains a sense of the other (花 / 花费,
    快乐的 / 快乐), or their glosses share at least half of the characters of the smaller one (a gloss left without characters
    overlaps everything). It only ever refuses a distractor, and the pool has thousands of words, so being strict costs nothing."""
    if any(x in y or y in x for x in a.cores for y in b.cores):
        return True
    return 2 * len(a.chars & b.chars) >= min(len(a.chars), len(b.chars))


def _distractors(own: Option, candidates: Sequence[int], option_of: Callable[[int], Option | None]) -> list[Option]:
    """Up to three options for the question ``own`` out of ``candidates`` (word ids, in the order to try them): the first of
    ``own``'s class among the first :data:`SCAN_MAX`, what is missing from the other classes there, then from the rest."""
    picked: list[Option] = []

    def scan(ids: Sequence[int], wanted: Callable[[Option], bool]) -> None:
        for word_id in ids:
            if len(picked) == OPTIONS - 1:
                return
            other = option_of(word_id)
            if other is None or not wanted(other) or overlap(other, own) or any(overlap(other, p) for p in picked):
                continue
            picked.append(other)

    scan(candidates[:SCAN_MAX], lambda o: o.cls == own.cls)
    scan(candidates[:SCAN_MAX], lambda o: o.cls != own.cls)
    scan(candidates[SCAN_MAX:], lambda o: True)
    return picked


def quiz(conn: sqlite3.Connection, user_id: int, state: str, *, now: datetime | str | None, seed: int | None = None) -> dict[str, Any]:
    """API.md 134 ``BankQuiz``: at most :data:`QUIZ_SIZE` questions over the user's ``state`` set, each with exactly
    :data:`OPTIONS` distinct option texts and the index of the word's own. Fewer when fewer words can be asked (a word is passed
    over when it is unusable, already in this quiz, or has fewer than three acceptable distractors), none is an answer too.
    ``seed`` fixes the draw for the tests. Read-only."""
    if state not in bank_study.DECK_STATES:
        raise ValueError(f"unknown quiz state {state!r}")
    now_dt, _ = bank.coerce_now(now)
    uid = int(user_id)
    flags = " OR ".join(f"w.stage_{s} = 1" for s in bank.user_settings_row(conn, uid)["stages"]) or "0"
    pool = {int(row["id"]): row for row in conn.execute(_POOL_SQL.format(flags=flags), {"me": uid}).fetchall()}
    if state == "learning":
        rows = conn.execute(_LEARNING_SQL, {"me": uid, "cutoff": to_iso(now_dt - MIN_AGE)}).fetchall()
    else:
        rows = conn.execute(_KNOWN_SQL, {"me": uid}).fetchall()
    eligible = [int(r[0]) for r in rows if int(r[0]) in pool]

    options: dict[int, Option | None] = {}

    def option_of(word_id: int) -> Option | None:
        if word_id not in options:
            row = pool[word_id]
            options[word_id] = option({key: row[key] for key in row.keys()})
        return options[word_id]

    rng = random.Random(seed)
    order = list(eligible)
    rng.shuffle(order)
    kept = set(eligible) if len(eligible) <= SMALL_SET else set()
    used: set[int] = set()
    questions: list[dict[str, Any]] = []
    for word_id in order:
        if len(questions) == QUIZ_SIZE:
            break
        own = None if word_id in used else option_of(word_id)
        if own is None:
            continue
        candidates = [c for c in pool if c != word_id and c not in used and c not in kept]
        rng.shuffle(candidates)
        picked = _distractors(own, candidates, option_of)
        if len(picked) < OPTIONS - 1:
            continue
        used.add(word_id)
        used.update(p.word_id for p in picked)
        texts = [own.text, *(p.text for p in picked)]
        rng.shuffle(texts)
        questions.append({"word_id": word_id, "display": own.display, "phonetic": own.phonetic, "options": texts, "answer": texts.index(own.text)})
    return {"state": state, "questions": questions}


__all__ = ["MIN_AGE", "OPTIONS", "OPTION_MAX_CHARS", "OPTION_MAX_SENSES", "QUIZ_SIZE", "SMALL_SET", "Option", "option", "option_text", "overlap", "quiz", "word_class"]

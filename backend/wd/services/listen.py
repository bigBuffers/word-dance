"""磨耳朵 — today's words, or one of the bank's two sets, as a listening playlist (API.md endpoint 123 ``ListenPlaylist`` and
endpoint 133 ``BankPlaylist``; docs/LISTEN_MODE_DESIGN.md §3.2 / §4.3 / §4.4, DESIGN §6.6).

The study DTO is written for a card, not for a voice: ``meaning_zh`` carries part-of-speech labels, brackets and several senses
(``v. 分享；共用 n. 一份；股份``, ``adv./prep. 在船(飞机、车)上``), a headword may carry dictionary shorthand (``give sb. a hand``)
and a word has two to four example sentences. Read out as they are, a learner would hear 「v 点 分享 …」. This module derives,
per word, exactly what a voice should say — the headword spelled out (:func:`spoken_headword`), the meaning as a gloss
(:func:`speakable_gloss`: every sense the card shows) and ONE example sentence with its translation (:func:`pick_sentence`) — and every string it hands out
has passed the text rule of ``GET /media/audio`` (``wd.audio.normalize_text``), so the player never asks endpoint 76 for a clip it
would refuse; what cannot be spoken is ``null`` and the player skips that segment.

Everything is rule-derived from strings that are already stored: no prompt change (the whole library is pre-generated), no
regeneration, no schema change. :func:`listen_word` is that derivation for one word, and the two lists are made of it:
:func:`playlist` (today's batch, each word with its item) and :func:`bank_playlist` (every word of the learner's 学习中 or 已认识
set, newest added first) — a word reads the same in both, character for character, because the clips are cached by text. Both
are read-only — 磨耳朵 grades nothing, moves no review interval and leaves no trace in ``daily_stats``. :func:`chinese_texts` is
the whole library's side of the same derivation: every gloss and translation a playlist can hand out, for ``wd audio-prewarm
--accent zh-CN``.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime
from typing import Any, Mapping

from .. import audio, personal_audio
from ..clock import local_date as clock_local_date
from ..config import Settings
from . import bank, bank_study, batches, words

# of the spoken gloss (≈ 10 s of Chinese): whole senses are read while they fit. No count of senses any more — until 2026-11-21 only
# the first two were read, and a learner who sees 「v. 落下；跌倒；下降 n. 秋天；瀑布」 on the stage heard 「落下，跌倒」 and never 「秋天」;
# the longest gloss of the live library (9618 words that day) is 37 characters, so today the limit cuts nothing
GLOSS_MAX_CHARS = 40

# dictionary shorthand in a headword, spelled out for the voice (the seed has `give sb. a hand`, `talk to sb.`; custom words add
# `sth.` and the possessive): `sb's` / `sb.'s` → somebody's, `sb.` → somebody, `sth.` → something
_SHORTHAND: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bsb\.?(?=['’]s\b)"), "somebody"),
    (re.compile(r"\bsb\.(?!\w)"), "somebody"),
    (re.compile(r"\bsth\.(?!\w)"), "something"),
)
# the part-of-speech labels of a Chinese dictionary line, alone or in a run (`adv./prep. `, `vt.& vi. `, ECDICT's `vt.vi. `): the
# one-letter `n.` `v.` `a.` and ANY lower-case abbreviation of two to seven letters with its dot — the content prompt's (`adj.`,
# `prep.`), every one ECDICT uses in the seed (`ad.`, `vt.`, `na.`, `un.`, `pref.` …) and whatever else a model writes in that
# style (`phr.`, `excl.`, `quant.`: the generated library cannot be listed here, and a label read aloud is 「p h r 照顾」). Not the
# shorthand `sb.` / `sth.`, not a capitalised abbreviation (`Mr.`, `U.S.`), and the run must not lead into a letter, so `a.m.` is
# no label
_POS_RUN = r"(?:(?:[nva]|(?!sb\.|sth\.)[a-z]{2,7})\.\s*(?:[/&]\s*)?)+(?![A-Za-z])"
_POS_LABELS = re.compile("^" + _POS_RUN)
# the senses of one part of speech form a group: it ends at a line break (ECDICT writes one line per part of speech) or before
# the next run of labels (`v. 放弃 n. 放纵`) — and at a label right after a separator (`抛弃；n. 放纵`), which speakable_gloss sees
# sense by sense
_GROUP_SPLIT = re.compile(rf"\n|\s+(?={_POS_RUN})")
# inside a group a sense ends at `;` / `；`, at a comma (`，` `,` `、` — ECDICT separates synonyms with `, `) or at a slash (`他/她`,
# `相连/联系`: the Chinese voice of `say` reads a slash out as 「斜杠」)
_SENSE_SPLIT = re.compile(r"[；;，,、/／]")
# bracketed asides are for the eye — `在船(飞机、车)上`, `（gross domestic product 的缩写）`, ECDICT's `[计]` / `<口>` — innermost first.
# A round pair may mix widths (`使（某人)高兴`, `(使）高兴` — a common slip in model-written Chinese): either closer ends either
# opener, or the pair would count as cut off below and take the rest of its sense with it
_BRACKETED = re.compile(r"[（(][^（）()]*[）)]|\[[^\[\]]*\]|【[^【】]*】|<[^<>]*>")
_UNCLOSED = re.compile(r"[（(\[【<][^；;\n]*")  # an aside cut off by the 120-char limit of meaning_zh: gone up to the end of its sense
_STRAY_CLOSERS = re.compile(r"[）)\]】>]")
_EDGES = re.compile(r"^\W+|\W+$")  # whatever is not a letter, a digit or a Han character at either end of a sense: punctuation, `+`, `=`, spaces


def spoken_headword(display: str) -> str | None:
    """``display`` as a voice should read it — ``sb.`` / ``sth.`` / ``sb's`` spelled out (``give sb. a hand`` → ``give somebody a
    hand``) — when the English rule of endpoint 76 accepts the result, else None (the player then has no word segment)."""
    text = str(display or "")
    for pattern, spoken in _SHORTHAND:
        text = pattern.sub(spoken, text)
    return audio.normalize_text(text)


def _without_brackets(text: str) -> str:
    previous = None
    while previous != text:  # innermost first, until nothing balanced is left
        previous, text = text, _BRACKETED.sub("", text)
    return _STRAY_CLOSERS.sub("", _UNCLOSED.sub("", text))


def speakable_gloss(meaning: str) -> str | None:
    """The Chinese a voice says for a word, from the card's ``meaning_zh`` (or a dictionary line) — **every** sense it shows:
    bracketed asides dropped, the text cut into part-of-speech groups (:data:`_GROUP_SPLIT`) and each group into senses
    (:data:`_SENSE_SPLIT`), each sense freed of its part-of-speech labels and of punctuation at its edges, senses the Chinese
    rule of endpoint 76 refuses (no Han character, a stray symbol) and repeats dropped; the senses of a group are joined by 「，」
    and the groups by 「；」 — the voices make the longer pause there (measured: the Premium voices pause as after 「。」, Tingting as
    after a comma; none reads the mark out). Whole senses are kept while the gloss stays within :data:`GLOSS_MAX_CHARS` — the
    first one that does not fit ends it —, a first sense longer than that alone is cut to the length. None when nothing is left —
    the player then skips the gloss, it never reads a label or an aside.

    ``v. 分享；共用 n. 一份；股份`` → ``分享，共用；一份，股份`` · ``adv./prep. 在船(飞机、车)上;上船(车、飞机)`` → ``在船上，上船`` ·
    ``国内生产总值（gross domestic product 的缩写）`` → ``国内生产总值`` · ``n. 能力, 才干`` → ``能力，才干``."""
    groups: list[list[str]] = []
    seen: set[str] = set()
    for chunk in _GROUP_SPLIT.split(_without_brackets(str(meaning or ""))):
        group: list[str] = []
        for raw in _SENSE_SPLIT.split(chunk):
            raw = raw.strip()
            if group and _POS_LABELS.match(raw):  # a label right after a separator opens the next group
                groups.append(group)
                group = []
            sense = _EDGES.sub("", " ".join(_POS_LABELS.sub("", raw).split()))
            if sense not in seen and audio.normalize_text(sense, audio.ZH) is not None:  # a Han character, and nothing endpoint 76 refuses
                seen.add(sense)
                group.append(sense)
        if group:
            groups.append(group)
    if not groups:
        return None
    gloss = ""
    for sense, joiner in ((sense, "，" if i else "；") for group in groups for i, sense in enumerate(group)):
        if not gloss:
            gloss = sense if len(sense) <= GLOSS_MAX_CHARS else _EDGES.sub("", sense[:GLOSS_MAX_CHARS])
        elif len(gloss) + len(joiner) + len(sense) > GLOSS_MAX_CHARS:
            break
        else:
            gloss += joiner + sense
    return audio.normalize_text(gloss, audio.ZH)


def pick_sentence(content: Mapping[str, Any] | None) -> tuple[str | None, str | None]:
    """``(sentence_en, sentence_zh)``: the first example of ``content`` whose English endpoint 76 accepts (whitespace-collapsed,
    so it is the very text ``wd audio-prewarm`` made a clip for) and its translation when the Chinese rule accepts that too;
    ``(None, None)`` without content or without a speakable example."""
    examples = (content or {}).get("examples")
    for example in examples if isinstance(examples, list) else []:
        if not isinstance(example, Mapping):
            continue
        en = audio.normalize_text(str(example.get("en") or ""))
        if en is not None:
            return en, audio.normalize_text(str(example.get("zh") or ""), audio.ZH)
    return None, None


def _card_meaning(content: Mapping[str, Any] | None, word: Mapping[str, Any]) -> str:
    """What the card shows as the meaning of ``word`` — the content's ``meaning_zh``, else the dictionary's main sense
    (``ai.dance.dictionary_sense``: the line of the dominant part of speech), else ``''``."""
    from ..ai import dance as annotate  # local import: services → ai must not become a module cycle at import time

    return str((content or {}).get("meaning_zh") or "").strip() or annotate.dictionary_sense(word)


def listen_word(word: Mapping[str, Any], content: Mapping[str, Any] | None) -> dict[str, Any]:
    """API.md ``ListenWord`` — the eight word-level fields of a ``ListenItem`` — for a ``words`` row and its active content (None
    when it has none). ``meaning_zh`` is what the card shows (:func:`_card_meaning`) and ``gloss_zh`` its speakable form. Pure: no
    query, so a caller that read word and content in one statement pays nothing per word."""
    meaning = _card_meaning(content, word)
    display = str(word.get("display") or word["lemma"])
    sentence_en, sentence_zh = pick_sentence(content)
    return {
        "word_id": int(word["id"]),
        "display": display,
        "phonetic": word.get("phonetic") or None,
        "spoken_en": spoken_headword(display),
        "meaning_zh": meaning,
        "gloss_zh": speakable_gloss(meaning),
        "sentence_en": sentence_en,
        "sentence_zh": sentence_zh,
    }


def listen_item(conn: sqlite3.Connection, item: Mapping[str, Any], word: Mapping[str, Any]) -> dict[str, Any]:
    """API.md ``ListenItem`` for a ``push_items`` row and its ``words`` row: the four fields of the item and the word's
    :func:`listen_word`."""
    spoken = listen_word(word, words.active_content(conn, word))
    return {
        "item_id": int(item["id"]),
        "word_id": spoken["word_id"],  # named here for its place: the keys keep the order they always had
        "kind": item["kind"],
        "done": item.get("result") is not None,
        "assigned": bool(item.get("assigned")),
        **spoken,
    }


def playlist(conn: sqlite3.Connection, user_id: int, now: datetime | str | None, *, cfg: Any = None) -> dict[str, Any]:
    """API.md ``ListenPlaylist`` for the user's current local date. Side-effect free, like ``GET /api/today``.

    Today's batch whatever its status (``building`` / ``ready`` / ``published`` — listening never waits for content), its stale and
    superseded items hidden by the rule of the 今日 page (``batches.visible_items``); of those the ``review`` / ``new`` / ``extra``
    rows in ``position, id`` order — 推荐词 are not in the bank yet and are not listened to —, without the words that have left the
    bank since (``user_words.state`` now 已掌握 / 已认识 / removed, i.e. not in ``bank.BANK_STATES``) and with one row per word. The
    word's state decides, not the item's grade: the stale rule looks at ungraded rows only, so a word marked 已掌握 on its word
    page, or removed, after its final grade would keep playing on the strength of its ``good`` item; back in the bank it is listed
    again. Items that already have their final grade stay (``done``): the list is what today was about, not what is left of it.
    No batch today → ``batch_id`` null and no items; the endpoint never builds.
    ``cfg`` is accepted like ``batches.today_response``'s and unused so far — the text rules are the provider-independent ones.
    """
    now_dt, _now_s = bank.coerce_now(now)
    uid = int(user_id)
    today = clock_local_date(now_dt, bank.user_timezone(conn, uid)).isoformat()
    batch = bank.today_batch(conn, uid, today)
    if batch is None:
        return {"batch_id": None, "local_date": today, "items": []}
    items: list[dict[str, Any]] = []
    seen: set[int] = set()
    for it in batches.visible_items(conn, uid, int(batch["id"])):
        wid = int(it["word_id"])
        if it["kind"] not in batches.STUDY_KINDS or it.get("uw_state") not in bank.BANK_STATES or wid in seen:
            continue
        word = words.word_row(conn, wid)
        if word is None:
            continue
        seen.add(wid)
        items.append(listen_item(conn, it, word))
    items.sort(key=lambda row: 0 if row["assigned"] else 1)  # 布置词汇 first; stable, so batch order holds inside each group
    return {"batch_id": int(batch["id"]), "local_date": str(batch["local_date"]), "items": items}


# One statement for the whole set (the owner's sets held 983 学习中 and 1643 已认识 words on 2026-11-29; ``words.word_row`` +
# ``words.active_content`` per word would be twice that many point queries): the ``words`` row as ``word_row`` reads it, and the
# content row ``active_content`` would find for it — the same join condition, so a superseded or rejected row is no content
# here either. The order is the default of the bank tab (endpoint 33 ``sort=added``): no grade moves a row in it — ``added_at``
# is rewritten only when a word enters the bank again, and then it changes sets as well —, so the page can cut the list into
# groups and keep a place in it between visits; the walking order of 自由复习 (``bank_study._DECK_SQL``) changes with every
# grade. Merged words are left out, as in that deck (endpoint 33 lists them): they have no clips of their own
# (``audio.PREWARM_TEXTS_SQL``)
_BANK_PLAYLIST_SQL = """
SELECT w.*, wc.id AS wc_id, wc.content_json AS wc_content_json
FROM user_words uw
JOIN words w ON w.id = uw.word_id
LEFT JOIN word_contents wc ON wc.id = w.active_content_id AND wc.status = 'active'
WHERE uw.user_id = :me AND uw.state = :state AND w.merged_into_word_id IS NULL
ORDER BY uw.added_at DESC, uw.id DESC
"""
_CONTENT_COLUMNS = ("wc_id", "wc_content_json")  # of a _BANK_PLAYLIST_SQL row: everything else is the `words` row


def sample_playlist(conn: sqlite3.Connection, cfg: Settings) -> list[dict[str, Any]]:
    """Optional, server-curated US/Chinese sound check. Never read or modify a learner's bank."""
    if cfg.audio_provider_effective != "polly":
        return []
    path = personal_audio.sample_path(cfg)
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 4096:
            return []
        lemmas = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, UnicodeError):
        return []
    if len(lemmas) > 20 or len(set(lemmas)) != len(lemmas):
        return []
    items = []
    for lemma in lemmas:
        word = words.word_by_lemma(conn, lemma)
        if not word or word["merged_into_word_id"] is not None:
            return []
        item = listen_word(word, None)  # dictionary meaning only, even after content is generated
        for lang, key in (("en-US", "spoken_en"), (audio.ZH, "gloss_zh")):
            if not item[key] or audio.lookup(cfg, lang, item[key]) is None:
                return []
        items.append(item)
    return items


def bank_playlist(conn: sqlite3.Connection, user_id: int, state: str) -> dict[str, Any]:
    """API.md ``BankPlaylist`` (endpoint 133): every word of the user's ``state`` set — 学习中 or 已认识, the two sets of 自由复习
    (``bank_study.DECK_STATES``) — as :func:`listen_word` reads it, newest added first, merged words left out; ``total`` is the
    number of items. One query whatever the size of the set, no row written, no job queued: a word without content is listed
    with its dictionary gloss and no sentence, and nothing is generated for it."""
    if state not in bank_study.DECK_STATES:
        raise ValueError(f"unknown playlist state {state!r}")
    items: list[dict[str, Any]] = []
    for row in conn.execute(_BANK_PLAYLIST_SQL, {"me": int(user_id), "state": state}).fetchall():
        word = {key: row[key] for key in row.keys() if key not in _CONTENT_COLUMNS}
        content = None if row["wc_id"] is None else words.parse_content(row["wc_content_json"], word_id=word["id"], content_id=row["wc_id"])
        items.append(listen_word(word, content))
    return {"state": state, "total": len(items), "items": items}


# the words a playlist can come to hold: the ones of the study path (the words of ``audio.PREWARM_TEXTS_SQL`` without a stage) —
# with active content or in somebody's bank —, in learning order
_SPOKEN_WORDS_SQL = """
SELECT w.id
FROM words w
WHERE w.merged_into_word_id IS NULL
  AND (w.active_content_id IS NOT NULL OR EXISTS (SELECT 1 FROM user_words uw WHERE uw.word_id = w.id))
ORDER BY w.learn_rank IS NULL, w.learn_rank, w.id
"""


def chinese_texts(conn: sqlite3.Connection) -> list[str]:
    """Every Chinese text a playlist can hand out — per word of the study path the ``gloss_zh`` and the ``sentence_zh`` of its
    :func:`listen_item`, derived by the same functions — distinct, in learning order: what ``wd audio-prewarm --accent zh-CN``
    synthesises ahead of time, so that 跟着听 never waits for the Chinese voice. Read-only."""
    texts: dict[str, None] = {}
    for (word_id,) in conn.execute(_SPOKEN_WORDS_SQL).fetchall():
        word = words.word_row(conn, int(word_id))
        if word is None:
            continue
        content = words.active_content(conn, word)
        _sentence_en, sentence_zh = pick_sentence(content)
        for text in (speakable_gloss(_card_meaning(content, word)), sentence_zh):
            if text is not None:
                texts.setdefault(text)
    return list(texts)


__all__ = ["GLOSS_MAX_CHARS", "bank_playlist", "chinese_texts", "listen_item", "listen_word", "pick_sentence", "playlist", "speakable_gloss", "spoken_headword"]

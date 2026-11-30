"""自由复习 — every word of the learner's 学习中 or 已认识 set as study cards, without a daily cap (API.md 130–132, DESIGN §6.7).

The daily list takes ``max_reviews`` due words a day and defers the rest; this walks the whole set, one card after another, and
every grade is recorded. Three calls: :func:`deck` (the ids of the set in walking order), :func:`cards` (the daily study's card
for up to :data:`CARDS_MAX` of them) and :func:`grade`.

**No stored position.** The order is derived from the rows: due words first (the words still in their 10-minute step ahead of
the others, then the most overdue first), then the words that are not due (longest unreviewed first), the words graded today
(the learner's local day) last. Every recorded grade writes ``user_words.last_graded_at``, so a graded word drops to the back
and the next visit — on any device — starts with the first word not yet walked today. A word a grade left in the step is not
walked: it stays in front until its re-check, the same day or the next.

**What a grade does** (:func:`grade`):

* a 学习中 word that is an open item of today's (or yesterday's still gradable) batch is graded THERE, through
  ``batches.grade_item`` — the daily list is completed by it and the word is graded once (``via: 'today'``);
* any other 学习中 word is graded outside a batch (``review_logs.context = 'bank'``, no batch, no item) by ``srs.grade_ahead``:
  the ordinary rule for a word that is due, the review-ahead rule for one that is not; 已掌握 is the bank page's own
  ``mastered`` mark;
* a 已认识 word graded 记住了 stays 已认识 — only ``last_graded_at``, a log row and the day's ``graded`` / ``good`` are written;
  graded 不熟悉 / 模糊 it enters study: the existing re-add (``readd`` log, content queued under the learner's quota), then the
  grade itself on the row the re-add left (10-minute step).

Nothing here writes ``push_items`` or ``times_pushed``, and the two reads queue no job.
"""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Any, Mapping, Sequence

from .. import db
from ..clock import day_start, local_date, to_iso
from ..errors import ApiError
from . import bank, batches, screen, srs, stats_core, words

DECK_STATES: tuple[str, ...] = ("learning", "known")
CARDS_MAX = 30  # ids one call of endpoint 131 takes
GRADES: tuple[str, ...] = ("again", "hard", "good", "master")
CONTEXT = "bank"  # review_logs.context of a grade outside a batch — with action again / hard / good it is this feature's alone
CLIENT_EVENT_REUSED_ZH = "该事件编号已用于另一个单词"  # details.fields.client_event_id

# DESIGN §6.7 order. Tier 1, the due words: first the words in their 10-minute step — graded today or not: a 不熟悉 leaves the
# word there and it is not walked before its re-check —, by the time the step ends (a step row without a due date first); then
# the words due and not graded today, most overdue first. Tier 2: not due, not graded today — never graded first, then longest
# unreviewed. Tier 3: graded today and out of the step, in the order they were graded. The step is tested BEFORE "graded today",
# and the step rows are ordered ahead of the rest of tier 1: by `due_at` alone they would come behind every midnight due date
_DECK_SQL = """
SELECT word_id, tier FROM (
    SELECT uw.id, uw.word_id, uw.step, uw.due_at, uw.last_graded_at, uw.added_at,
           CASE WHEN uw.state = 'learning' AND uw.step = 1 THEN 1
                WHEN uw.last_graded_at IS NOT NULL AND uw.last_graded_at >= :today_start THEN 3
                WHEN uw.state = 'learning' AND uw.due_at IS NOT NULL AND uw.due_at < :today_end THEN 1
                ELSE 2 END AS tier
    FROM user_words uw JOIN words w ON w.id = uw.word_id
    WHERE uw.user_id = :me AND uw.state = :state AND w.merged_into_word_id IS NULL
)
ORDER BY tier,
         CASE tier WHEN 1 THEN step = 0 END,
         CASE tier WHEN 1 THEN due_at END,
         CASE tier WHEN 2 THEN last_graded_at IS NOT NULL END,
         CASE tier WHEN 1 THEN NULL ELSE last_graded_at END,
         CASE tier WHEN 2 THEN added_at END,
         id
"""
# The word's LATEST study row in today's or yesterday's batch; the item is open iff that row has no result. Never "the latest
# ungraded row": yesterday's ungraded copy of a word today's batch re-selected is superseded and grade_item answers 409 for it
_STUDY_ROWS_SQL = (
    "FROM push_items pi JOIN push_batches pb ON pb.id = pi.batch_id "
    "WHERE pb.user_id = ? AND pb.local_date IN (?, ?) AND pi.kind IN ('review','new','extra')"
)
_LATEST_FIRST = "ORDER BY pb.local_date DESC, pi.id DESC"


def _uid(me: Mapping[str, Any] | int) -> int:
    return int(me["id"]) if isinstance(me, Mapping) else int(me)


def _dates(conn: sqlite3.Connection, user_id: int, now_dt: datetime) -> tuple[str, date, date]:
    """``(tz, today, yesterday)`` — the learner's local day at ``now``."""
    tz = bank.user_timezone(conn, user_id)
    today = local_date(now_dt, tz)
    return tz, today, today - timedelta(days=1)


def _open_item_id(conn: sqlite3.Connection, user_id: int, word_id: int, today: date, yesterday: date) -> int | None:
    row = conn.execute(
        f"SELECT pi.id, pi.result {_STUDY_ROWS_SQL} AND pi.word_id = ? {_LATEST_FIRST} LIMIT 1",
        (int(user_id), today.isoformat(), yesterday.isoformat(), int(word_id)),
    ).fetchone()
    return int(row[0]) if row is not None and row[1] is None else None


def _open_words(conn: sqlite3.Connection, user_id: int, today: date, yesterday: date) -> set[int]:
    """The words :func:`_open_item_id` finds an open item for, in one query (the previews of a page of cards)."""
    latest: dict[int, Any] = {}
    for word_id, result in conn.execute(f"SELECT pi.word_id, pi.result {_STUDY_ROWS_SQL} {_LATEST_FIRST}", (int(user_id), today.isoformat(), yesterday.isoformat())):
        latest.setdefault(int(word_id), result)
    return {word_id for word_id, result in latest.items() if result is None}


# --------------------------------------------------------------------------------------------- deck (130)
def deck(conn: sqlite3.Connection, user_id: int, state: str, *, now: datetime | str | None) -> dict[str, Any]:
    """API.md 130 ``BankStudyDeck``: the word ids of the user's ``state`` set in walking order. ``pending`` = the words not graded
    today plus the words still in their 10-minute step, a prefix of ``ids``; ``due`` = the due ones among them (the step words
    first), a prefix of that prefix. Merged words are left out. Read-only."""
    if state not in DECK_STATES:
        raise ValueError(f"unknown deck state {state!r}")
    now_dt, _ = bank.coerce_now(now)
    tz, today, _yesterday = _dates(conn, user_id, now_dt)
    rows = conn.execute(
        _DECK_SQL,
        {"me": int(user_id), "state": state, "today_start": to_iso(day_start(today, tz)), "today_end": to_iso(day_start(today + timedelta(days=1), tz))},
    ).fetchall()
    tiers = [int(r[1]) for r in rows]
    return {"state": state, "total": len(rows), "pending": sum(1 for t in tiers if t != 3), "due": tiers.count(1), "ids": [int(r[0]) for r in rows]}


# ------------------------------------------------------------------------------------------- cards (131)
def preview(uw: Mapping[str, Any], *, open_item: bool, now: datetime, tz: str, today: date) -> dict[str, str]:
    """What each grade would do to the ``user_words`` row ``uw``, as the ``next_due_zh`` it would answer (``BankStudyCard.preview``).

    学习中: again / hard / good by the rule that will apply — ``srs.grade`` when the word has an open item of the daily list
    (``open_item``), else ``srs.grade_ahead``. 已认识: 不熟悉 / 模糊 move the word into study, 记住了 leaves it where it is. The row
    right after a 已掌握: nothing is left to grade.
    """
    state = str(uw["state"])
    if state == "known":
        return {"again": srs.NEXT_DUE_TO_LEARNING, "hard": srs.NEXT_DUE_TO_LEARNING, "good": srs.NEXT_DUE_KNOWN, "master": srs.NEXT_DUE_KNOWN, "skip": srs.NEXT_DUE_SKIP}
    if state == "mastered":
        return dict.fromkeys((*GRADES, "skip"), srs.NEXT_DUE_MASTER)
    if state != "learning":
        raise ValueError(f"no preview for a {state!r} word")
    rule = srs.grade if open_item else srs.grade_ahead
    s = srs.SrsState.from_row(uw)
    out = {g: rule(int(uw["id"]), s, g, now, tz, today)[3] for g in srs.GRADES}
    out.update(master=srs.NEXT_DUE_MASTER, skip=srs.NEXT_DUE_SKIP)
    return out


def cards(conn: sqlite3.Connection, me: Mapping[str, Any] | int, ids: Sequence[int], *, now: datetime | str | None, cfg: Any = None) -> list[dict[str, Any]]:
    """API.md 131 ``BankStudyCard`` for each of ``ids``, in request order: the word-level part of the daily ``StudyItem``
    (``screen.study_card_dict``) plus ``preview``. An id whose word does not exist or was merged, or whose row is not mine or
    not in a deck state, is left out. Pure reads: no row written, no job queued."""
    now_dt, now_s = bank.coerce_now(now)
    uid = _uid(me)
    tz, today, yesterday = _dates(conn, uid, now_dt)
    open_words = _open_words(conn, uid, today, yesterday)
    out: list[dict[str, Any]] = []
    for word_id in ids:
        word = words.word_row(conn, int(word_id))
        if word is None or word.get("merged_into_word_id") is not None:
            continue
        uw = bank.my_row(conn, uid, int(word_id))
        if uw is None or str(uw["state"]) not in DECK_STATES:
            continue
        card = screen.study_card_dict(conn, uid, word, now=now_s, cfg=cfg)
        card["preview"] = preview(uw, open_item=int(word_id) in open_words, now=now_dt, tz=tz, today=today)
        out.append(card)
    return out


# ------------------------------------------------------------------------------------------- grade (132)
def _row_due_zh(uw: Mapping[str, Any], *, tz: str, today: date) -> str:
    """``next_due_zh`` read off a row instead of a grade (the answer to a duplicate event): the state's own word, the
    10-minute step, else the days that remain until the due date."""
    state = str(uw["state"])
    if state != "learning":
        return srs.NEXT_DUE_KNOWN if state == "known" else srs.NEXT_DUE_MASTER
    s = srs.SrsState.from_row(uw)
    if s.step == 1 or s.due_at is None:
        return srs.humanize(s)
    remaining = (local_date(s.due_at, tz) - today).days
    return srs.NEXT_DUE_TODAY if remaining <= 0 else srs.humanize(replace(s, interval_days=remaining))


def _not_in_deck(uw: Mapping[str, Any] | None, grade: str) -> ApiError:
    return ApiError("invalid_transition", details={"from": None if uw is None else uw["state"], "action": grade, "reason": "not_in_deck"})


def _response(conn: sqlite3.Connection, uid: int, word_id: int, *, next_due_zh: str | None, via: str, duplicate: bool, now_dt: datetime, tz: str, today: date, yesterday: date) -> dict[str, Any]:
    """``BankStudyGrade`` from the word's CURRENT row (``next_due_zh`` None: read off the row as well)."""
    uw = bank.my_row(conn, uid, word_id)
    assert uw is not None
    state = str(uw["state"])
    mine = words.user_word_dict(conn, uw, uid)
    # the step's due time as long as the row sits in the step — also when it is already past, which only the late retry of a
    # duplicate event meets (a fresh grade sets it 10 minutes ahead): the card is due for its re-check at once, not finished
    in_step = state == "learning" and int(uw["step"] or 0) == 1 and uw["due_at"]
    return {
        "word_id": int(word_id),
        "state": state,
        "mine": mine,
        "requeue_at": str(uw["due_at"]) if in_step else None,
        "next_due_zh": _row_due_zh(uw, tz=tz, today=today) if next_due_zh is None else next_due_zh,
        "mastery_suggested": state == "learning" and bool(mine["srs"]["mastery_suggested"]),
        "preview": preview(uw, open_item=state == "learning" and _open_item_id(conn, uid, word_id, today, yesterday) is not None, now=now_dt, tz=tz, today=today),
        "via": via,
        "duplicate": duplicate,
    }


def grade(
    conn: sqlite3.Connection,
    me: Mapping[str, Any] | int,
    word_id: int,
    grade: str,
    *,
    client_event_id: str,
    elapsed_ms: int | None,
    now: datetime | str | None,
    cfg: Any = None,
) -> dict[str, Any]:
    """API.md 132 ``BankStudyGrade`` for one ``again`` / ``hard`` / ``good`` / ``master`` on a 学习中 or 已认识 word; one transaction.

    Idempotent on ``client_event_id``, looked up first: an event already recorded for this word writes nothing and answers from
    the word's current row with ``duplicate: true`` (so the retry of a 已掌握 is 200, not 409); one recorded for another word is
    400 ``validation_error``. Then 404 ``word_not_found`` (unknown or invisible), 409 ``invalid_transition`` with ``reason:
    'not_in_deck'`` (a merged id, no row of mine, a row that is not 学习中 / 已认识), and the paths of the module docstring.
    Errors of a delegated ``batches.grade_item`` propagate. The response is always a function of the row after the grade.
    """
    if grade not in GRADES:
        raise ValueError(f"unknown grade {grade!r}")
    now_dt, now_s = bank.coerce_now(now)
    uid = _uid(me)
    wid = int(word_id)
    with db.maybe_tx(conn):
        tz, today, yesterday = _dates(conn, uid, now_dt)
        answer = dict(now_dt=now_dt, tz=tz, today=today, yesterday=yesterday)
        seen = conn.execute("SELECT word_id, push_item_id FROM review_logs WHERE user_id = ? AND client_event_id = ?", (uid, client_event_id)).fetchone()
        if seen is not None:
            if int(seen[0]) != wid:
                raise ApiError("validation_error", details={"fields": {"client_event_id": CLIENT_EVENT_REUSED_ZH}})
            current = bank.my_row(conn, uid, wid)
            # a row that has left for `new` / `removed` since (reset or removed on another page) has no answer of this shape: it
            # falls through to the checks below, which refuse it without writing
            if current is not None and str(current["state"]) in (*DECK_STATES, "mastered"):
                return _response(conn, uid, wid, next_due_zh=None, via="today" if seen[1] is not None else "bank", duplicate=True, **answer)

        word = bank.visible_word(conn, me, wid)
        uw = bank.my_row(conn, uid, wid)
        if int(word["id"]) != wid or uw is None or str(uw["state"]) not in DECK_STATES:
            raise _not_in_deck(uw, grade)

        today_s = today.isoformat()
        common = dict(context=CONTEXT, today=today_s, tz=tz, now_dt=now_dt, now_s=now_s, client_event_id=client_event_id, elapsed_ms=elapsed_ms)
        if str(uw["state"]) == "known":
            if grade in ("good", "master"):  # 记住了: the word stays 已认识 — never srs.grade on a known row
                conn.execute("UPDATE user_words SET last_graded_at = ?, updated_at = ? WHERE id = ?", (now_s, now_s, uw["id"]))
                bank.write_log(
                    conn,
                    user_id=uid,
                    word_id=wid,
                    action="good",
                    context=CONTEXT,
                    local_date=today_s,
                    now=now_s,
                    user_word_id=int(uw["id"]),
                    prev_row=uw,
                    new_row=uw,
                    prev_state="known",
                    new_state="known",
                    client_event_id=client_event_id,
                    elapsed_ms=elapsed_ms,
                )
                stats_core.on_action(conn, uid, today_s, action="good", context=CONTEXT, new_state="known", item_kind=None, elapsed_ms=elapsed_ms, prev_state="known")
                return _response(conn, uid, wid, next_due_zh=srs.NEXT_DUE_KNOWN, via="bank", duplicate=False, **answer)
            # 不熟悉 / 模糊: the word enters study — the re-add first (its `readd` log carries no event id), then the grade on the row
            # the re-add left (state new, SRS cleared), which is the log row that carries the event id
            bank.apply_action(conn, uid, wid, "unfamiliar", origin=bank.origin_for_context(CONTEXT), context=CONTEXT, now=now_dt, tz=tz)
            readded = bank.my_row(conn, uid, wid)
            assert readded is not None
            _row, _requeue, _suggested, next_due = batches.apply_srs_grade(conn, uid, readded, grade, ahead=True, **common)
            return _response(conn, uid, wid, next_due_zh=next_due, via="bank", duplicate=False, **answer)

        item_id = _open_item_id(conn, uid, wid, today, yesterday)
        if item_id is not None:  # an open item of the daily list: graded there, by the ordinary rule
            graded = batches.grade_item(conn, uid, item_id, grade, client_event_id=client_event_id, elapsed_ms=elapsed_ms, now=now_dt, cfg=cfg)
            return _response(conn, uid, wid, next_due_zh=str(graded["next_due_zh"]), via="today", duplicate=False, **answer)
        if grade == "master":  # the bank page's 已掌握: counts `mastered`, not `graded`; undone by mark:restore within 15 minutes
            bank.apply_action(conn, uid, wid, "mastered", origin=bank.origin_for_context(CONTEXT), context=CONTEXT, now=now_dt, tz=tz, client_event_id=client_event_id, elapsed_ms=elapsed_ms)
            return _response(conn, uid, wid, next_due_zh=srs.NEXT_DUE_MASTER, via="bank", duplicate=False, **answer)
        _row, _requeue, _suggested, next_due = batches.apply_srs_grade(conn, uid, uw, grade, ahead=True, **common)
        return _response(conn, uid, wid, next_due_zh=next_due, via="bank", duplicate=False, **answer)


__all__ = ["CARDS_MAX", "DECK_STATES", "GRADES", "cards", "deck", "grade", "preview"]

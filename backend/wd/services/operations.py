"""Read-only learning metrics for the administrator, from one SQLite snapshot.

Activity is a graded card, not a page view. Daily user statistics are in each
learner's timezone, so we regroup UTC events into Shanghai calendar days here.
All timestamps in review_logs are modern (UTC+08 year-round in Shanghai).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from itertools import groupby
import sqlite3
from typing import Any

from .. import db
from ..clock import day_start, local_date, parse_iso, to_iso
from . import batches
from .stats_core import STUDY_MS_CAP

ZONE = "Asia/Shanghai"
TREND_DAYS = 14
LEARNER_LIMIT = 50
WORDS_LIMIT = 10

# As in stats_core, a manual master mark outside a card does not count
# as a grade. A later restore cancels that card's master, even at midnight.
GRADED_LOG_SQL = """
    l.created_at <= :now
    AND (l.action IN ('again','hard','good') OR (
        l.action = 'master' AND l.push_item_id IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM review_logs undo
            WHERE undo.user_id = l.user_id AND undo.word_id = l.word_id
              AND undo.push_item_id = l.push_item_id AND undo.action = 'restore'
              AND undo.id > l.id AND undo.created_at <= :now
        )
    ))
"""

# One first assessment per learner, word and calendar day. A ten-minute
# retry contributes time but cannot turn a miss into a first-attempt hit.
_RECENT = f"""
    WITH attempts AS (
        SELECT l.user_id, l.word_id, date(l.created_at, '+8 hours') AS day,
               l.action, l.prev_state, l.id, l.created_at,
               min(:cap, max(0, coalesce(l.elapsed_ms, 0))) AS ms
        FROM review_logs l
        WHERE l.created_at >= :start AND {GRADED_LOG_SQL}
    ), ranked AS (
        SELECT *, row_number() OVER (per_word ORDER BY created_at, id) AS position,
               sum(ms) OVER per_word AS study_ms
        FROM attempts WINDOW per_word AS (PARTITION BY user_id, day, word_id)
    )
    SELECT r.user_id, r.day, r.word_id, r.prev_state, r.action, r.study_ms, w.display
    FROM ranked r
    LEFT JOIN words w ON w.id = r.word_id AND w.source = 'seed' AND w.is_public = 1
        AND w.is_valid_english = 1 AND w.safe_for_sharing = 1
        AND w.merged_into_word_id IS NULL AND w.created_by_user_id IS NULL
    WHERE r.position = 1
"""


def _completion(conn: sqlite3.Connection, day: str) -> dict[str, int]:
    """Batches labelled with this date, including manually built study lists.

    Use the actual visible results. A saved completed_at may precede a
    later 'more' request or an undo, and is only saved on session end.
    """
    rows = conn.execute(
        f"""SELECT pi.batch_id, pi.word_id, pi.kind, pi.result, w.merged_into_word_id,
                   uw.state AS uw_state, {batches._SUPERSEDED_SQL}
            FROM push_batches pb JOIN push_items pi ON pi.batch_id = pb.id
            JOIN words w ON w.id = pi.word_id
            LEFT JOIN user_words uw ON uw.user_id = pb.user_id AND uw.word_id = pi.word_id
            WHERE pb.local_date = ? AND pi.kind IN ('review','new','extra')
            ORDER BY pb.id""", (day,),
    )
    total = hits = 0
    for _, group in groupby(rows, key=lambda row: row["batch_id"]):
        items = list(group)
        visible = batches.hide_stale(items, {item["word_id"]: item["uw_state"] for item in items})
        if visible:
            total += 1
            hits += int(batches.goal_met(visible))
    return {"hits": hits, "total": total}


def _streak(days: set[date], today: date) -> int:
    end = today if today in days else today - timedelta(days=1)
    start = end
    while start in days:
        start -= timedelta(days=1)
    return (end - start).days


def _cohort(registrations: dict[int, date], days: dict[int, set[date]], today: date, offset: int) -> dict[str, int]:
    """Include only registrations for which the entire observation date has passed."""
    total = hits = 0
    for uid, signup in registrations.items():
        observed = signup + timedelta(days=offset)
        if observed < today:
            total += 1
            hits += int(observed in days[uid])
    return {"hits": hits, "total": total}


def build_report(conn: sqlite3.Connection, now: str) -> dict[str, Any]:
    """Aggregate all current accounts, including admins. No contact or private word data leaves this service."""
    instant = parse_iso(now)
    today = local_date(instant, ZONE)
    month_start = today - timedelta(days=29)
    params = {"now": to_iso(instant), "start": to_iso(day_start(month_start, ZONE)), "cap": STUDY_MS_CAP}
    trend = {}
    for offset in reversed(range(TREND_DAYS)):
        day = today - timedelta(days=offset)
        trend[day] = dict(date=day.isoformat(), signups=0, active=0, new_words=0, reviews=0, study_ms=0)

    first = {"hits": 0, "total": 0}
    review = {"hits": 0, "total": 0}
    words: dict[int, dict[str, Any]] = {}
    participants: dict[int, set[int]] = defaultdict(set)
    days: dict[int, set[date]] = defaultdict(set)

    with db.maybe_tx(conn, immediate=False):
        users = conn.execute(
            """SELECT id, username, created_at, last_login_at FROM users WHERE created_at <= :now
               ORDER BY coalesce(last_login_at, created_at) DESC, id DESC""", params,
        ).fetchall()
        registrations = {u["id"]: local_date(parse_iso(u["created_at"]), ZONE) for u in users}
        for signup in registrations.values():
            if signup in trend:
                trend[signup]["signups"] += 1

        # Old activity is only needed at user/day granularity for cohorts and streaks.
        for uid, stamp in conn.execute(
            f"""SELECT DISTINCT l.user_id, date(l.created_at, '+8 hours') FROM review_logs l
                WHERE l.created_at < :start AND {GRADED_LOG_SQL}""", params,
        ):
            days[uid].add(date.fromisoformat(stamp))
        for uid, stamp, wid, state, action, ms, display in conn.execute(_RECENT, params):
            day = date.fromisoformat(stamp)
            new = state == "new"
            hit = action in ("good", "master")
            if day in trend:
                row = trend[day]
                row["active"] += int(day not in days[uid])
                row["new_words" if new else "reviews"] += 1
                row["study_ms"] += ms
            days[uid].add(day)
            if day == today:
                ratio = first if new else review
                ratio["total"] += 1
                ratio["hits"] += int(hit)
            if display is not None:
                if wid not in words:
                    words[wid] = dict(word_id=wid, display=display, attempts=0, misses=0)
                words[wid]["attempts"] += 1
                words[wid]["misses"] += int(not hit)
                participants[wid].add(uid)
        completion = _completion(conn, today.isoformat())

    difficult = sorted(
        (w for w in words.values() if w["misses"]),
        key=lambda w: (-w["misses"], w["attempts"], w["word_id"]),
    )
    last_study = [max(d) for d in days.values() if d]
    return {
        "date": today.isoformat(),
        "registrations": len(users),
        "dau": trend[today]["active"],
        "wau": sum(day >= today - timedelta(days=6) for day in last_study),
        "mau": sum(day >= month_start for day in last_study),
        "activation": _cohort(registrations, days, today, 0),
        "retention": [
            {"day": n, **_cohort(registrations, days, today, n)} for n in (1, 7, 30)
        ],
        "trend": list(trend.values()),
        "first_recall": first,
        "review_recall": review,
        "completion": completion,
        "difficult": [
            {**w, "learners": len(participants[w["word_id"]])} for w in difficult[:WORDS_LIMIT]
        ],
        "learners": [
            {
                "user_id": u["id"], "username": u["username"], "last_login_at": u["last_login_at"],
                "study_days": len(days[u["id"]]), "streak_days": _streak(days[u["id"]], today),
            }
            for u in users[:LEARNER_LIMIT]
        ],
    }

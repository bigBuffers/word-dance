"""One learner's rolling seven-day comparison, using their own calendar days."""
from __future__ import annotations

from datetime import timedelta
import sqlite3
from typing import Any

from .. import db
from ..clock import local_date, parse_iso, to_iso
from . import bank, stats
from .operations import GRADED_LOG_SQL


def _summary(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "graded": sum(r["graded"] for r in rows),
        "new_words": sum(r["new_words"] for r in rows),
        "reviews": sum(r["reviews"] for r in rows),
        "study_days": sum(r["graded"] > 0 for r in rows),
        "study_ms": sum(r["study_ms"] for r in rows),
    }


def build_report(conn: sqlite3.Connection, user_id: int, now: str) -> dict[str, Any]:
    """The last seven dates include today. The previous seven are disjoint.

    Use daily_stats for the same counts and streak rule as the personal
    statistics page. Distinguish new words and reviews by the first grade
    on that date, preserving the historical timezone recorded by the app.
    """
    instant = parse_iso(now)
    with db.maybe_tx(conn, immediate=False):
        today = local_date(instant, bank.user_timezone(conn, user_id))
        streak, longest = stats.streak(conn, user_id, today)
        mastered = conn.execute(
            "SELECT COUNT(*) FROM user_words WHERE user_id = ? AND state = 'mastered'", (user_id,),
        ).fetchone()[0]
        days = {}
        for offset in reversed(range(14)):
            key = (today - timedelta(days=offset)).isoformat()
            days[key] = dict(date=key, graded=0, new_words=0, reviews=0, study_ms=0)
        params = dict(uid=user_id, start=next(iter(days)), end=today.isoformat(), now=to_iso(instant))
        for day, graded, ms in conn.execute(
            """SELECT local_date, graded, study_ms FROM daily_stats
               WHERE user_id = :uid AND local_date BETWEEN :start AND :end""", params,
        ):
            days[day].update(graded=graded, study_ms=ms)
        for day, new, total in conn.execute(
            f"""WITH first_grades AS (
                    SELECT l.local_date, l.prev_state, row_number() OVER (
                        PARTITION BY l.local_date, l.word_id ORDER BY l.created_at, l.id
                    ) AS position
                    FROM review_logs l
                    WHERE l.user_id = :uid AND l.local_date BETWEEN :start AND :end AND {GRADED_LOG_SQL}
                )
                SELECT local_date, count(CASE WHEN prev_state = 'new' THEN 1 END), count(*)
                FROM first_grades WHERE position = 1 GROUP BY local_date""", params,
        ):
            days[day].update(new_words=new, reviews=total - new)

    rows = list(days.values())
    return {
        "date": today.isoformat(), "streak_days": streak, "longest_streak": longest,
        "mastered": mastered, "current": _summary(rows[7:]), "previous": _summary(rows[:7]), "trend": rows[7:],
    }

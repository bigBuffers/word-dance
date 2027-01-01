"""Tiaotiao reports respect learner identity, local dates and grade semantics."""
from __future__ import annotations

from datetime import date, timedelta

from wd.services.companion import build_report

NOW = "2026-10-13T16:30:00Z"  # Oct 14 in Shanghai, Oct 13 in California.


def account(conn, uid, tz="Asia/Shanghai"):
    conn.execute("INSERT INTO users(id,username,password_hash) VALUES (?,?,'hidden')", (uid, f"user{uid}"))
    conn.execute("INSERT INTO user_settings(user_id,timezone) VALUES (?,?)", (uid, tz))


def active_day(conn, uid, stamp, count=1):
    conn.execute("INSERT INTO daily_stats(user_id,local_date,graded,study_ms) VALUES (?,?,?,?)",
                 (uid, stamp, count, 350 * count))


def test_empty_learner_and_timezone(conn):
    account(conn, 1, "America/Los_Angeles")
    account(conn, 2)
    active_day(conn, 2, "2026-10-13")
    conn.execute("PRAGMA query_only=ON")
    report = build_report(conn, 1, NOW)
    assert report["date"] == "2026-10-13"
    assert report["trend"][0]["date"] == "2026-10-07" and report["trend"][-1]["date"] == "2026-10-13"
    assert report["current"] == report["previous"] == dict(graded=0, study_days=0, study_ms=0, new_words=0, reviews=0)
    assert report["mastered"] == report["streak_days"] == report["longest_streak"] == 0


def test_week_boundaries_retries_and_only_own_progress(conn):
    account(conn, 1)
    account(conn, 2)
    active_day(conn, 1, "2026-09-30", 5)
    active_day(conn, 1, "2026-10-01")
    active_day(conn, 1, "2026-10-07")
    active_day(conn, 1, "2026-10-08", 2)
    active_day(conn, 1, "2026-10-14", 2)
    active_day(conn, 2, "2026-10-14", 200)
    conn.executemany(
        """INSERT INTO review_logs(user_id,word_id,action,prev_state,local_date,created_at,context,push_item_id)
           VALUES (?,?,?,?,?,?,'today',?)""",
        [
            (1,1,'good','new','2026-10-01','2026-10-01T01:00:00Z',1),
            (1,1,'good','learning','2026-10-07','2026-10-07T01:00:00Z',2),
            (1,2,'again','new','2026-10-08','2026-10-08T01:00:00Z',3),
            (1,2,'good','learning','2026-10-08','2026-10-08T01:10:00Z',3),
            (1,2,'good','learning','2026-10-14',NOW,4),
            (1,3,'master','new','2026-10-14',NOW,5),
            (1,4,'master','new','2026-10-14',NOW,6),
            (1,4,'restore','mastered','2026-10-14',NOW,6),
            (1,5,'master','new','2026-10-14',NOW,None),
            (2,5,'good','new','2026-10-14',NOW,7),
        ],
    )
    conn.execute("INSERT INTO words(id,lemma,display,source) VALUES (1,'book','book','seed'),(2,'dog','dog','seed')")
    conn.execute("""INSERT INTO user_words(user_id,word_id,state,origin) VALUES
                    (1,1,'known','screen'), (1,2,'mastered','push'), (2,1,'mastered','push')""")
    report = build_report(conn, 1, NOW)
    assert report["date"] == "2026-10-14"
    assert report["streak_days"] == 1 and report["longest_streak"] == 2
    assert report["mastered"] == 1
    assert report["previous"] == dict(graded=2, new_words=1, reviews=1, study_days=2, study_ms=700)
    assert report["current"] == dict(graded=4, new_words=2, reviews=1, study_days=2, study_ms=1400)
    assert len(report["trend"]) == 7
    assert report["trend"][-1] == dict(date="2026-10-14", graded=2, new_words=1, reviews=1, study_ms=700)


def test_longest_streak_survives_a_gap_and_current_run_can_end_yesterday(conn):
    account(conn, 1)
    for d in range(30):
        active_day(conn, 1, (date(2026, 8, 1) + timedelta(days=d)).isoformat())
    for d in range(7):
        active_day(conn, 1, (date(2026, 10, 7) + timedelta(days=d)).isoformat())
    report = build_report(conn, 1, NOW)
    assert report["longest_streak"] == 30 and report["streak_days"] == 7
    assert report["current"]["study_days"] == 6
    assert build_report(conn, 1, "2026-10-14T16:30:00Z")["streak_days"] == 0

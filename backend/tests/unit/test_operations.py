"""Campaign metrics with actual migrated SQLite tables and UTC event times."""
from __future__ import annotations

from wd.services.operations import build_report

NOW = "2026-10-14T00:00:00Z"


def user(conn, uid, at="2026-09-01T00:00:00Z"):
    conn.execute("INSERT INTO users(id, username, created_at, password_hash) VALUES (?, ?, ?, 'secret')",
                 (uid, f"user{uid}", at))


def grade(conn, uid, wid, at=NOW, *, action="good", state="new", ms=None, item=None):
    conn.execute(
        """INSERT INTO review_logs(user_id,word_id,created_at,action,context,prev_state,elapsed_ms,push_item_id,local_date)
           VALUES (?,?,?,?,'today',?,?,?,'2026-10-13')""",
        (uid, wid, at, action, state, ms, item),
    )


def test_zero_denominators_and_read_only_snapshot(conn):
    conn.execute("PRAGMA query_only=ON")
    report = build_report(conn, NOW)
    assert report["date"] == "2026-10-14"
    assert report["registrations"] == report["dau"] == report["wau"] == report["mau"] == 0
    assert report["learners"] == report["difficult"] == []
    assert report["activation"] == report["completion"] == {"hits": 0, "total": 0}
    assert report["first_recall"] == report["review_recall"] == {"hits": 0, "total": 0}
    assert len(report["trend"]) == 14 and report["trend"][0]["date"] == "2026-10-01"
    assert report["retention"] == [{"day": d, "hits": 0, "total": 0} for d in (1, 7, 30)]


def test_shanghai_activity_windows_and_whole_day_cohorts(conn):
    user(conn, 1, "2026-09-13T00:00:00Z")
    user(conn, 2, "2026-10-12T15:59:59Z")
    user(conn, 3, "2026-10-12T16:00:00Z")
    user(conn, 4, "2026-10-13T16:00:00Z")
    grade(conn, 1, 5, "2026-09-13T08:00:00Z")
    grade(conn, 1, 6, "2026-09-20T00:00:00Z")
    grade(conn, 1, 7, "2026-10-13T00:00:00Z")
    grade(conn, 2, 6, "2026-10-12T16:00:00Z")
    grade(conn, 3, 5, "2026-10-13T15:59:59Z")
    grade(conn, 3, 5, "2026-10-13T16:00:00Z")
    grade(conn, 4, 1, "2026-10-14T00:00:01Z")  # Future.
    report = build_report(conn, NOW)
    assert report["registrations"] == 4
    assert [d["signups"] for d in report["trend"][-3:]] == [1, 1, 1]
    assert [d["active"] for d in report["trend"][-3:]] == [0, 3, 1]
    assert report["activation"] == {"hits": 2, "total": 3}
    assert report["retention"] == [
        {"day": 1, "hits": 1, "total": 2},
        {"day": 7, "hits": 1, "total": 1},
        {"day": 30, "hits": 1, "total": 1},
    ]
    learners = {u["user_id"]: u for u in report["learners"]}
    assert learners[3]["streak_days"] == 2
    assert learners[1]["streak_days"] == 1 and learners[1]["study_days"] == 3
    assert "secret" not in str(report)


def test_window_edges_learner_list_limit_and_constant_queries(conn):
    for uid in range(1, 57):
        user(conn, uid)
    for uid, at in enumerate(("2026-10-07T16:00:00Z", "2026-10-07T15:59:59Z",
                              "2026-09-14T16:00:00Z", "2026-09-14T15:59:59Z"), 1):
        grade(conn, uid, 1, at)
    conn.execute("UPDATE users SET last_login_at=? WHERE id=1", (NOW,))
    trace = []
    conn.set_trace_callback(trace.append)
    try:
        report = build_report(conn, NOW)
    finally:
        conn.set_trace_callback(None)
    assert report["registrations"] == 56 and len(report["learners"]) == 50
    assert report["learners"][0]["last_login_at"] == NOW
    assert (report["dau"], report["wau"], report["mau"]) == (0, 1, 3)
    assert len(trace) <= 8


def test_retries_reversals_duration_and_private_words(conn):
    user(conn, 1)
    user(conn, 2)
    conn.execute("""INSERT INTO words(id,lemma,display,source,is_public,is_valid_english,safe_for_sharing) VALUES
        (1, 'book','book','seed',1,1,1), (2,'hidden','private text','user',0,1,0)""")
    grade(conn, 1, 1, action="again", ms=90000)
    grade(conn, 1, 1, state="learning", ms=1250)
    grade(conn, 2, 1, state="learning", ms=500)
    grade(conn, 2, 2, action="hard", state="known", ms=-20)
    grade(conn, 2, 3, action="master", item=7, ms=10)
    grade(conn, 2, 4, action="master", item=8, ms=30)
    grade(conn, 2, 4, action="restore", item=8)
    for action in ("master", "skip", "known", "import"):
        grade(conn, 1, 6, action=action, ms=4000)
    report = build_report(conn, NOW)
    assert report["trend"][-1] == {
        "date": "2026-10-14", "signups": 0, "active": 2, "new_words": 2, "reviews": 2, "study_ms": 61760,
    }
    assert report["first_recall"] == report["review_recall"] == {"hits": 1, "total": 2}
    assert report["difficult"] == [dict(word_id=1, display="book", attempts=2, misses=1, learners=2)]
    assert "private text" not in str(report)


def test_completion_uses_current_visible_study_cards_not_screening_or_stale_completion(conn):
    for uid in (1, 2, 3):
        user(conn, uid)
        conn.execute("""INSERT INTO push_batches(id,user_id,local_date,timezone,trigger,completed_at)
                        VALUES (?,?,'2026-10-14','Asia/Shanghai','manual',?)""", (uid, uid, NOW))
    conn.execute("INSERT INTO words(id,lemma,display,source) VALUES (1,'book','book','seed'),(2,'walk','walk','seed')")
    conn.execute("INSERT INTO user_words(user_id,word_id,state,origin) VALUES (2,2,'new','push')")
    conn.execute("""INSERT INTO push_items(batch_id,word_id,kind,position,result) VALUES
        (1,1,'new',1,'good'), (1,2,'review',2,NULL), (2,1,'review',1,'hard'),
        (2,2,'extra',2,NULL), (3,1,'screen',1,'known')""")
    assert build_report(conn, NOW)["completion"] == {"hits": 1, "total": 2}

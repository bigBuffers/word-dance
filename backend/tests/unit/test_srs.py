"""services/srs.py (WP4): the pinned trajectory of tests/fixtures/srs_trajectory.json (fuzz disabled), the lapse case,
the hard path, overdue credit, deterministic fuzz, ease bounds and the never-shortens / never-above-180 properties; the
review-ahead rule of 自由复习 (``grade_ahead``): growth by the time really elapsed, same-day repeats, what it leaves to ``grade``."""

from __future__ import annotations

import json
import random
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from wd.clock import day_start, local_date
from wd.services import srs

UTC = timezone.utc
TZ = "Asia/Shanghai"
FIXTURE = json.loads((Path(__file__).resolve().parents[1] / "fixtures" / "srs_trajectory.json").read_text(encoding="utf-8"))
START = datetime(2026, 10, 14, 1, 0, tzinfo=UTC)  # 09:00 Shanghai


def run(grades, *, state: srs.SrsState | None = None, now: datetime = START, fuzz: bool = False, uw_id: int = 1):
    """Apply ``grades`` when each one is due: 10 min later on the step, 09:00 local of the due day in review."""
    s = state or srs.SrsState()
    out = []
    for g in grades:
        today = local_date(now, TZ)
        s, requeue, suggested, zh = srs.grade(uw_id, s, g, now, TZ, today, fuzz_enabled=fuzz)
        out.append((s, requeue, suggested, zh))
        assert s.due_at is not None
        now = s.due_at if s.step == 1 else s.due_at + timedelta(hours=9)
    return out


# ------------------------------------------------------------------------------------------ fixture
def test_pinned_trajectory_exact():
    results = run(FIXTURE["grades"])
    assert [r[0].interval_days for r in results] == FIXTURE["intervals"]
    assert [r[0].ease for r in results] == FIXTURE["eases"]
    assert [r[0].step for r in results] == FIXTURE["steps"]
    assert [r[0].consecutive_good for r in results] == FIXTURE["consecutive_good"]
    assert [r[3] for r in results] == FIXTURE["next_due_zh"]
    assert [r[2] for r in results] == [i >= FIXTURE["mastery_suggested_from_step"] for i in range(len(results))]
    assert [r[1] for r in results] == [10, None, None, None, None, None, None, None]
    assert [r[0].repetitions for r in results] == list(range(1, 9))
    assert all(r[0].state == "learning" for r in results)
    assert results[0][0].due_at == START + timedelta(minutes=10)  # the 10-minute step
    assert results[1][0].due_at == day_start(date(2026, 10, 15), TZ)  # graduated: local midnight of tomorrow


def test_lapse_case():
    lapse = FIXTURE["lapse"]
    results = run(FIXTURE["grades"][: lapse["after_step"] + 1])
    s, _, _, _ = results[-1]
    before = lapse["state_before"]
    assert (s.state, s.ease, s.interval_days, s.step, s.repetitions, s.lapses, s.consecutive_good) == (
        before["state"],
        before["ease"],
        before["interval_days"],
        before["step"],
        before["repetitions"],
        before["lapses"],
        before["consecutive_good"],
    )
    due_day = s.due_at + timedelta(hours=9)
    after = run(lapse["grades"], state=s, now=due_day)
    assert [r[0].interval_days for r in after] == lapse["intervals"]
    assert [r[0].ease for r in after] == lapse["eases"]
    assert [r[0].step for r in after] == lapse["steps"]
    assert [r[0].lapses for r in after] == lapse["lapses"]
    assert [r[0].consecutive_good for r in after] == lapse["consecutive_good"]
    assert [r[3] for r in after] == lapse["next_due_zh"]
    assert [r[2] for r in after] == lapse["mastery_suggested"]
    assert after[0][1] == 10 and after[1][1] is None


@pytest.mark.parametrize("case", FIXTURE["humanize"]["cases"])
def test_humanize_cases(case):
    assert srs.humanize(srs.SrsState(step=case["step"], interval_days=case["interval_days"])) == case["zh"]


def test_humanize_constants_match_fixture():
    assert srs.NEXT_DUE_MASTER == FIXTURE["humanize"]["master"]
    assert srs.NEXT_DUE_SKIP == FIXTURE["humanize"]["skip"]
    assert srs.NEXT_DUE_TOMORROW == FIXTURE["humanize"]["screen_unfamiliar_no_study_row"]
    assert srs.EASE_START == FIXTURE["ease_start"]


# ---------------------------------------------------------------------------------------- hard path
def test_hard_on_a_new_card_and_on_the_step():
    (s1, requeue1, _, zh1), (s2, requeue2, _, zh2), (s3, requeue3, _, zh3) = run(["hard", "hard", "good"])
    assert (s1.step, requeue1, zh1, s1.interval_days, s1.ease) == (1, 10, "10 分钟后", 0, 2.5)  # repeats the step, no ease penalty
    assert (s2.step, requeue2, zh2) == (1, 10, "10 分钟后")
    assert (s3.step, requeue3, zh3, s3.interval_days) == (0, None, "明天", 1)  # good on the step graduates to 1 day


def test_hard_in_review_grows_slowly_and_costs_ease():
    s = srs.SrsState(state="learning", ease=2.5, interval_days=8, step=0, repetitions=4, consecutive_good=3, due_at=day_start(date(2026, 10, 14), TZ))
    (s2, requeue, suggested, zh), = run(["hard"], state=s, now=START)
    assert requeue is None and suggested is False
    assert s2.ease == 2.35 and s2.consecutive_good == 0
    assert s2.interval_days == max(8 + 1, srs.rnd(8 * 1.2)) == 10 and zh == "10 天后"
    assert s2.due_at == day_start(date(2026, 10, 24), TZ)


def test_overdue_credit_for_good_and_hard():
    due = day_start(date(2026, 10, 9), TZ)  # 5 days overdue on 2026-10-14
    s = srs.SrsState(state="learning", ease=2.5, interval_days=10, step=0, repetitions=5, consecutive_good=1, due_at=due)
    (good,) = run(["good"], state=s, now=START)
    assert good[0].interval_days == srs.rnd((10 + 5 / 2) * 2.5) == 31  # on time it would be 25
    (hard,) = run(["hard"], state=s, now=START)
    assert hard[0].interval_days == max(11, srs.rnd((10 + 5 / 4) * 1.2)) == 14
    on_time = srs.SrsState(state="learning", ease=2.5, interval_days=10, step=0, repetitions=5, consecutive_good=1, due_at=day_start(date(2026, 10, 14), TZ))
    assert run(["good"], state=on_time, now=START)[0][0].interval_days == 25
    early = srs.SrsState(state="learning", ease=2.5, interval_days=10, step=0, repetitions=5, consecutive_good=1, due_at=day_start(date(2026, 10, 20), TZ))
    assert run(["good"], state=early, now=START)[0][0].interval_days == 25  # delay never negative


def test_again_in_review_lapses_and_relearns_at_half():
    s = srs.SrsState(state="learning", ease=2.5, interval_days=51, step=0, repetitions=6, consecutive_good=5, due_at=day_start(date(2026, 10, 14), TZ))
    (a, b) = run(["again", "good"], state=s, now=START)
    assert (a[0].lapses, a[0].ease, a[0].consecutive_good, a[0].step, a[0].interval_days, a[1]) == (1, 2.3, 0, 1, 51, 10)
    assert (b[0].interval_days, b[0].step, b[1], b[3]) == (26, 0, None, "26 天后")  # max(1, rnd(51 × 0.5)) = 26


# --------------------------------------------------------------------------------------------- fuzz
def test_fuzz_is_deterministic_and_bounded():
    assert srs.fuzz(1, 0, 1) == 1 and srs.fuzz(1, 0, 2) == 2  # below 3 days: untouched
    for iv in (3, 10, 51, 133, 180):
        for uw_id in range(1, 40):
            for reps in range(0, 5):
                v = srs.fuzz(uw_id, reps, iv)
                assert srs.fuzz(uw_id, reps, iv) == v  # same key → same value
                assert abs(v - iv) <= srs.rnd(iv * srs.FUZZ_PCT) + 1
                assert v >= 1
    values = {srs.fuzz(uw_id, 0, 100) for uw_id in range(1, 300)}
    assert len(values) > 3 and min(values) >= 95 and max(values) <= 105


def test_grade_with_fuzz_enabled_stays_within_five_percent_of_the_pinned_value():
    pinned = run(FIXTURE["grades"], fuzz=False)
    fuzzy = run(FIXTURE["grades"], fuzz=True, uw_id=7)
    for (p, *_), (f, *_) in zip(pinned, fuzzy):
        if p.interval_days < srs.FUZZ_MIN_INTERVAL:
            assert f.interval_days == p.interval_days
        else:
            assert abs(f.interval_days - p.interval_days) <= max(1, srs.rnd(p.interval_days * 0.06))
        assert f.interval_days <= srs.MAX_INTERVAL


# ------------------------------------------------------------------------------------------- bounds
def test_ease_bounds():
    s = srs.SrsState(state="learning", ease=1.4, interval_days=5, step=0, repetitions=3, due_at=day_start(date(2026, 10, 14), TZ))
    results = run(["again", "good", "again", "good", "again", "good"], state=s, now=START)
    assert min(r[0].ease for r in results) == srs.EASE_MIN
    high = srs.SrsState(state="learning", ease=2.95, interval_days=20, step=0, repetitions=3, consecutive_good=2, due_at=day_start(date(2026, 10, 14), TZ))
    results = run(["good"] * 12, state=high, now=START)
    assert max(r[0].ease for r in results) == srs.EASE_MAX
    assert all(srs.EASE_MIN <= r[0].ease <= srs.EASE_MAX for r in results)
    assert srs.q2(5.0) == 3.0 and srs.q2(0.1) == 1.3 and srs.q2(2.555) == 2.56


def test_properties_random_sequences():
    rng = random.Random(20261014)
    for trial in range(60):
        grades = [rng.choice(["again", "hard", "good", "good", "good"]) for _ in range(25)]
        prev_interval = 0
        prev_step = 0
        for s, requeue, _suggested, zh in run(grades, fuzz=True, uw_id=trial + 1):
            assert 0 <= s.interval_days <= srs.MAX_INTERVAL
            assert srs.EASE_MIN <= s.ease <= srs.EASE_MAX
            assert s.step in (0, 1) and (requeue == 10) == (s.step == 1)
            assert zh == srs.humanize(s)
            prev_interval, prev_step = s.interval_days, s.step


def test_good_in_review_never_shortens_and_caps_at_180():
    for ease in (1.3, 2.0, 2.5, 3.0):
        for iv in range(1, 181):
            s = srs.SrsState(state="learning", ease=ease, interval_days=iv, step=0, repetitions=3, consecutive_good=1, due_at=day_start(date(2026, 10, 14), TZ))
            (res,) = run(["good"], state=s, now=START, fuzz=True, uw_id=iv)
            assert res[0].interval_days >= min(iv, srs.MAX_INTERVAL)
            assert res[0].interval_days <= srs.MAX_INTERVAL
            assert res[0].due_at == day_start(date(2026, 10, 14) + timedelta(days=res[0].interval_days), TZ)


def test_mastery_suggested_rule():
    assert srs.mastery_suggested(srs.SrsState(step=0, interval_days=30, consecutive_good=3))
    assert not srs.mastery_suggested(srs.SrsState(step=1, interval_days=30, consecutive_good=3))
    assert not srs.mastery_suggested(srs.SrsState(step=0, interval_days=29, consecutive_good=3))
    assert not srs.mastery_suggested(srs.SrsState(step=0, interval_days=30, consecutive_good=2))


def test_grade_is_pure_and_validates_input():
    s = srs.SrsState()
    s2, *_ = srs.grade(1, s, "good", START, TZ, date(2026, 10, 14))
    assert s.step == 0 and s.repetitions == 0 and s2.step == 1  # the input is not mutated
    with pytest.raises(ValueError):
        srs.grade(1, s, "master", START, TZ, date(2026, 10, 14))
    row = {"state": "learning", "ease": 2.6, "interval_days": 3, "step": 0, "repetitions": 2, "lapses": 0, "consecutive_good": 2, "due_at": "2026-10-14T16:00:00Z", "last_graded_at": None}
    st = srs.SrsState.from_row(row)
    assert st.due_at == datetime(2026, 10, 14, 16, 0, tzinfo=UTC) and st.to_row()["due_at"] == "2026-10-14T16:00:00Z"
    assert srs.rnd(2.5) == 3 and srs.rnd(0.5) == 1 and srs.rnd(7.49) == 7 and srs.clamp(400) == 180 and srs.clamp(0) == 1


# ------------------------------------------------------------------- review ahead (自由复习, grade_ahead)
TODAY = date(2026, 10, 14)  # the local date of START


def early(interval: int, due_in: int, **fields) -> srs.SrsState:
    """A word in the review phase whose due date lies ``due_in`` days after TODAY."""
    fields = {"ease": 2.5, "repetitions": 5, "consecutive_good": 1, **fields}
    return srs.SrsState(state="learning", interval_days=interval, step=0, due_at=day_start(TODAY + timedelta(days=due_in), TZ), **fields)


def ahead(s: srs.SrsState, g: str, *, now: datetime = START, fuzz: bool = False, uw_id: int = 1):
    return srs.grade_ahead(uw_id, s, g, now, TZ, local_date(now, TZ), fuzz_enabled=fuzz)


def due_in(s: srs.SrsState, now: datetime = START) -> int:
    assert s.due_at is not None
    return (local_date(s.due_at, TZ) - local_date(now, TZ)).days


@pytest.mark.parametrize(
    ("interval", "days_left", "new_interval", "new_days_left", "zh"),
    [
        (8, 7, 8, 7, "7 天后"),  # one day elapsed: rnd(1 × 2.5) = 3 is no growth — nothing moves, the label is what remains
        (8, 5, 8, 5, "5 天后"),  # rnd(3 × 2.5) = 8 is not more than 8
        (8, 4, 10, 10, "10 天后"),  # rnd(4 × 2.5) = 10: grows by the time really elapsed (on time it would be 20)
        (8, 1, 18, 18, "18 天后"),  # due tomorrow: rnd(7 × 2.5) = 18, still below the on-time 20
        (20, 1, 48, 48, "48 天后"),
        (60, 30, 75, 75, "约 3 个月后"),
        (1, 1, 1, 1, "明天"),  # graduated today
        (5, 100, 5, 100, "约 3 个月后"),  # an imported row due further away than its interval: elapsed clamps to 0
        (150, 2, 180, 180, "约 6 个月后"),  # the cap
        (180, 90, 180, 180, "约 6 个月后"),  # at the cap the interval stays and the due date still moves on, never back
    ],
)
def test_an_early_good_grows_by_the_time_elapsed_and_never_brings_the_due_date_forward(interval, days_left, new_interval, new_days_left, zh):
    s = early(interval, days_left, consecutive_good=2)
    s2, requeue, suggested, label = ahead(s, "good")
    assert (s2.interval_days, due_in(s2), label) == (new_interval, new_days_left, zh)
    assert s2.due_at is not None and s.due_at is not None and s2.due_at >= s.due_at
    if new_days_left != days_left:  # a moved due date is local midnight of today + interval, as grade() writes it
        assert s2.due_at == day_start(TODAY + timedelta(days=new_interval), TZ) and label == srs.humanize(s2)
    assert requeue is None and suggested is False  # always final; an early 记住了 is never the third consecutive one
    assert (s2.ease, s2.consecutive_good, s2.lapses, s2.step, s2.state) == (2.5, 2, 0, 0, "learning")
    assert (s2.repetitions, s2.last_graded_at) == (6, START)
    assert s.repetitions == 5 and s.last_graded_at is None  # the input is not mutated
    on_time = srs.grade(1, replace(s, due_at=day_start(TODAY, TZ)), "good", START, TZ, TODAY, fuzz_enabled=False)[0]
    assert s2.interval_days <= on_time.interval_days  # reviewing ahead never pays more than waiting for the due date


def test_an_early_good_counts_nothing_towards_the_mastery_suggestion():
    s = early(60, 30, consecutive_good=2)
    by_grade = srs.grade(1, s, "good", START, TZ, TODAY, fuzz_enabled=False)  # what the daily rule would make of it
    assert (by_grade[0].interval_days, by_grade[0].consecutive_good, by_grade[0].ease, by_grade[2]) == (153, 3, 2.55, True)  # rnd(60 × 2.55)
    s2, _, suggested, _ = ahead(s, "good")
    assert (s2.interval_days, s2.consecutive_good, s2.ease, suggested) == (75, 2, 2.5, False)


def test_a_second_good_or_hard_the_same_day_changes_nothing_but_the_counters():
    first, *_ = ahead(early(8, 1), "good")
    assert (first.interval_days, due_in(first)) == (18, 18)
    again_today = first
    for n in range(1, 4):
        again_today, requeue, _, zh = ahead(again_today, "good", now=START + timedelta(hours=n))
        assert (again_today.interval_days, again_today.due_at, again_today.ease, again_today.consecutive_good) == (18, first.due_at, 2.5, 1)
        assert (again_today.repetitions, requeue, zh) == (6 + n, None, "18 天后")
    # a word the daily list graded on time this morning is early in the afternoon: nothing to grow from
    on_time, *_ = srs.grade(1, early(8, 0), "good", START, TZ, TODAY, fuzz_enabled=False)
    later, _, _, zh = ahead(on_time, "good", now=START + timedelta(hours=5))
    assert (later.interval_days, later.due_at, later.consecutive_good, zh) == (20, on_time.due_at, on_time.consecutive_good, "20 天后")
    # 模糊 costs its ease once a day
    hard, *_ = ahead(early(20, 18, consecutive_good=2), "hard")
    assert (hard.ease, hard.consecutive_good) == (2.35, 0)
    for n in range(1, 10):
        hard, *_ = ahead(hard, "hard", now=START + timedelta(minutes=n))
        assert (hard.ease, hard.interval_days, due_in(hard), hard.repetitions) == (2.35, 20, 18, 6 + n)
    hard, *_ = ahead(hard, "hard", now=START + timedelta(days=1))  # the next day it costs again
    assert hard.ease == 2.2


def test_an_early_hard_keeps_interval_and_due_date_and_goes_by_the_local_day():
    s = early(20, 12, consecutive_good=4)
    s2, requeue, suggested, zh = ahead(s, "hard")
    assert (s2.ease, s2.consecutive_good, s2.interval_days, s2.due_at) == (2.35, 0, 20, s.due_at)
    assert (requeue, suggested, zh, s2.repetitions, s2.last_graded_at, s2.lapses) == (None, False, "12 天后", 6, START, 0)
    assert ahead(early(20, 1), "hard")[3] == "明天"
    # 01:00 Shanghai today (17:00 UTC of the 13th) is today, 23:00 Shanghai (15:00 UTC) was yesterday
    today_local = replace(s, last_graded_at=datetime(2026, 10, 13, 17, 0, tzinfo=UTC))
    yesterday_local = replace(s, last_graded_at=datetime(2026, 10, 13, 15, 0, tzinfo=UTC))
    assert (ahead(today_local, "hard")[0].ease, ahead(today_local, "hard")[0].consecutive_good) == (2.5, 4)
    assert (ahead(yesterday_local, "hard")[0].ease, ahead(yesterday_local, "hard")[0].consecutive_good) == (2.35, 0)
    assert ahead(early(20, 12, ease=1.3), "hard")[0].ease == srs.EASE_MIN


@pytest.mark.parametrize(("every", "interval", "after_a_year"), [(1, 3, 65), (3, 8, 113), (7, 20, 158), (14, 50, 180)])
def test_walking_the_deck_regularly_does_not_freeze_the_intervals(every, interval, after_a_year):
    """Re-anchoring the due date on every early grade would pin a word walked every N days at about N × ease for ever."""
    s = early(interval, interval)
    for day in range(every, 365, every):
        now = START + timedelta(days=day)
        s2, *_ = ahead(s, "good", now=now)
        assert s2.interval_days >= s.interval_days and s2.due_at is not None and s.due_at is not None and s2.due_at >= s.due_at
        s = s2
    assert s.interval_days == after_a_year > interval


def test_what_is_not_early_and_every_again_is_the_ordinary_grade():
    not_early = {
        "due today": early(8, 0),
        "overdue": early(10, -5),
        "relearning step": replace(early(20, 0), step=1, due_at=START + timedelta(minutes=10)),
        "never graded": srs.SrsState(),
        "interval 0": early(0, 30),  # an imported learning row: step 0, no interval yet
        "no due date": replace(early(5, 3), due_at=None),
        "known": replace(early(5, 3), state="known"),  # the service never passes one; the rule itself leaves it to grade()
    }
    for name, s in not_early.items():
        for g in srs.GRADES:
            for fuzz in (False, True):
                assert srs.grade_ahead(7, s, g, START, TZ, TODAY, fuzz_enabled=fuzz) == srs.grade(7, s, g, START, TZ, TODAY, fuzz_enabled=fuzz), (name, g, fuzz)
    for s in (early(8, 4), early(150, 100), early(1, 1)):  # an early 不熟悉 is the ordinary lapse
        assert srs.grade_ahead(7, s, "again", START, TZ, TODAY) == srs.grade(7, s, "again", START, TZ, TODAY)
        lapsed = srs.grade_ahead(7, s, "again", START, TZ, TODAY)
        assert (lapsed[0].lapses, lapsed[0].step, lapsed[0].ease, lapsed[1], lapsed[3]) == (1, 1, 2.3, 10, "10 分钟后")
    assert ahead(early(8, 4), "good")[0] != srs.grade(1, early(8, 4), "good", START, TZ, TODAY, fuzz_enabled=False)[0]  # … and an early 记住了 is not
    with pytest.raises(ValueError):
        srs.grade_ahead(1, early(8, 4), "master", START, TZ, TODAY)
    with pytest.raises(ValueError):
        srs.grade_ahead(1, srs.SrsState(), "skip", START, TZ, TODAY)


def test_grade_ahead_jitters_like_grade_and_never_below_the_interval_it_had():
    for uw_id in range(1, 60):
        s = early(20, 1, repetitions=uw_id % 7)
        fuzzy, *_ = ahead(s, "good", fuzz=True, uw_id=uw_id)
        assert fuzzy == ahead(s, "good", fuzz=True, uw_id=uw_id)[0]  # same row, same count of grades → same value
        assert fuzzy.interval_days == srs.fuzz(uw_id, s.repetitions, 48) and 45 <= fuzzy.interval_days <= 51
        assert fuzzy.due_at == day_start(TODAY + timedelta(days=fuzzy.interval_days), TZ)
        assert ahead(s, "good", fuzz=False, uw_id=uw_id)[0].interval_days == 48
        # rnd(17 × 1.3) = 22 is growth over 21, its jitter may fall back to 21 or below: the interval never shrinks
        tight, *_ = ahead(early(21, 4, ease=1.3, repetitions=uw_id % 7), "good", fuzz=True, uw_id=uw_id)
        assert 21 <= tight.interval_days <= 23 and due_in(tight) == tight.interval_days
        capped, *_ = ahead(early(120, 3), "good", fuzz=True, uw_id=uw_id)
        assert capped.interval_days == srs.MAX_INTERVAL

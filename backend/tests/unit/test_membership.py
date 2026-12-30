"""wd/membership.py (会员; API.md 135–141, §9.1 ``Membership`` / ``locked``; migration 0023): the code spellings ``normalise_code``
reads and ``create_codes``; the standing matrix (own / inherited / admin, the ``now == until`` boundary, a deactivated guardian, an
emancipated child); ``grant`` (stacking, a lapsed membership restarts at now, the end-of-local-day rounding, calendar days across
a clock change, deductions, the cap); ``redeem`` and ``void_code`` (one consumer per code); ``may_redeem``; ``selling_warnings``; ``status_dto``; and the 磨耳朵
gate — ``cut`` (the only producer of ``locked``: the whole list, the plain first N, assigned items never withheld, a preview of
0, a list shorter than the preview, the payload left as it was) and ``listen_preview`` (off = no query at all, the source rule,
members get the whole list)."""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from wd import db, membership, schemas, security
from wd.clock import day_start, parse_iso, to_iso, zone
from wd.errors import ApiError

UTC = timezone.utc
NOW = datetime(2026, 12, 2, 1, 0, tzinfo=UTC)  # 09:00 in Shanghai, the default timezone of an account
DAY = timedelta(days=1)


# ------------------------------------------------------------------------------------------- helpers
def bank_payload(n: int) -> dict:
    """A ``listen.bank_playlist`` answer with ``n`` words: bank items carry no ``assigned`` key."""
    words = [dict(word_id=i, display=f"w{i}", phonetic=None, spoken_en=f"w{i}", meaning_zh="", gloss_zh=None, sentence_en=None, sentence_zh=None) for i in range(1, n + 1)]
    return {"state": "learning", "total": n, "items": words}


def today_payload(assigned: str) -> dict:
    """A ``listen.playlist`` answer, one item per character of ``assigned``: ``a`` = an assigned item, ``-`` = an ordinary one."""
    items = [
        dict(item_id=100 + i, word_id=i, kind="new", assigned=flag == "a", done=False, display=f"w{i}", phonetic=None, spoken_en=f"w{i}", meaning_zh="", gloss_zh=None, sentence_en=None, sentence_zh=None)
        for i, flag in enumerate(assigned, start=1)
    ]
    return {"batch_id": 7, "local_date": "2026-12-02", "items": items}


def ids(payload: dict) -> list[int]:
    return [item["word_id"] for item in payload["items"]]


class NoDatabase:
    """A connection that must not be touched: any use of it is an error."""

    def __getattr__(self, name: str):
        raise AssertionError(f"the database was used ({name})")


def account(conn: sqlite3.Connection, username: str, role: str = "user", *, guardian: int | None = None, age_band: str | None = None, tz: str | None = None) -> dict:
    """A ``users`` row (and, with ``tz``, its ``user_settings`` row) as the dict the rules read: id, role, guardian_user_id, age_band."""
    cur = conn.execute("INSERT INTO users(username, password_hash, onboarding_state, role, guardian_user_id, age_band) VALUES (?, 'x', 'done', ?, ?, ?)", (username, role, guardian, age_band))
    uid = int(cur.lastrowid)
    if tz is not None:
        conn.execute("INSERT INTO user_settings(user_id, timezone) VALUES (?, ?)", (uid, tz))
    return {"id": uid, "role": role, "guardian_user_id": guardian, "age_band": age_band}


def member_until(conn: sqlite3.Connection, user: dict, until: datetime) -> None:
    """Give the account its own ``memberships`` row ending at ``until`` (written directly: the standing tests need exact ends)."""
    conn.execute("INSERT INTO memberships(user_id, member_until, created_at, updated_at) VALUES (?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET member_until = excluded.member_until", (user["id"], to_iso(until), to_iso(NOW), to_iso(NOW)))


def events(conn: sqlite3.Connection, user: dict) -> list[dict]:
    return [db.row_to_dict(r) for r in conn.execute("SELECT * FROM member_events WHERE user_id = ? ORDER BY id", (user["id"],))]


def own(conn: sqlite3.Connection, user: dict) -> str | None:
    row = conn.execute("SELECT member_until FROM memberships WHERE user_id = ?", (user["id"],)).fetchone()
    return row[0] if row else None


# ----------------------------------------------------------------------------------------------- cut
def test_cut_without_a_limit_keeps_the_whole_list_and_says_locked_0():
    bank, today = bank_payload(45), today_payload("a--")
    for payload, model, keys in ((bank, schemas.BankPlaylist, ["state", "total", "items", "locked"]), (today, schemas.ListenPlaylist, ["batch_id", "local_date", "items", "locked"])):
        before = {**payload, "items": list(payload["items"])}
        out = membership.cut(payload, None)
        assert list(out) == keys and out["locked"] == 0 and out["items"] == payload["items"]  # `locked` is the last key on the wire
        model.model_validate(out)  # exactly the fields of API.md §9
        assert payload == before and "locked" not in payload  # the service's answer is left as it was
    assert membership.cut(bank_payload(0), None) == {"state": "learning", "total": 0, "items": [], "locked": 0}


def test_cut_of_a_bank_list_is_the_plain_first_n_and_total_stays_the_whole_set():
    payload = bank_payload(45)
    out = membership.cut(payload, 20)
    assert list(out) == ["state", "total", "items", "locked"] and schemas.BankPlaylist.model_validate(out)
    assert (out["total"], len(out["items"]), out["locked"]) == (45, 20, 25) and ids(out) == list(range(1, 21))
    assert len(out["items"]) + out["locked"] == out["total"]
    assert len(payload["items"]) == 45 and "locked" not in payload
    # a list no longer than the preview is whole: nothing is locked
    for n, limit in ((20, 20), (3, 20), (0, 20), (0, 0)):
        whole = membership.cut(bank_payload(n), limit)
        assert (len(whole["items"]), whole["locked"], whole["total"]) == (n, 0, n), (n, limit)
    assert (membership.cut(bank_payload(21), 20)["locked"], ids(membership.cut(bank_payload(21), 20))[-1]) == (1, 20)
    # a preview of 0: no word at all, the whole set locked
    none = membership.cut(bank_payload(45), 0)
    assert (none["items"], none["locked"], none["total"]) == ([], 45, 45)


def test_cut_never_withholds_an_assigned_item_and_it_does_not_use_up_the_preview():
    # 布置词汇 come first in today's list (services/listen.playlist); the rule does not depend on that order
    out = membership.cut(today_payload("aa----"), 2)
    assert schemas.ListenPlaylist.model_validate(out) and list(out) == ["batch_id", "local_date", "items", "locked"]
    assert ids(out) == [1, 2, 3, 4] and out["locked"] == 2  # both assigned words, then the first two of the others
    assert (ids(membership.cut(today_payload("-a--a-"), 2)), membership.cut(today_payload("-a--a-"), 2)["locked"]) == ([1, 2, 3, 5], 2)
    # a preview of 0 still plays what was assigned
    zero = membership.cut(today_payload("a--a"), 0)
    assert ids(zero) == [1, 4] and zero["locked"] == 2 and all(item["assigned"] for item in zero["items"])
    assert (ids(membership.cut(today_payload("aaa"), 0)), membership.cut(today_payload("aaa"), 0)["locked"]) == ([1, 2, 3], 0)
    assert (ids(membership.cut(today_payload("---"), 0)), membership.cut(today_payload("---"), 0)["locked"]) == ([], 3)
    assert membership.cut(today_payload("a--"), 20)["locked"] == 0


# ------------------------------------------------------------------------------------ listen_preview
def test_listen_preview_is_none_without_a_query_while_the_feature_is_off(settings):
    assert settings.membership_enabled is False  # the default, and every existing test
    user = {"id": 1, "role": "user", "guardian_user_id": None, "age_band": None}
    for source in ("today", "learning", "known"):
        assert membership.listen_preview(NoDatabase(), settings, user, source, NOW) is None
    # … whatever the other settings say
    cfg = replace(settings, member_listen_sources=("today", "learning", "known"), member_listen_preview=0)
    assert membership.listen_preview(NoDatabase(), cfg, user, "today", NOW) is None


def test_listen_preview_follows_the_sources_and_an_admin_is_a_member(conn: sqlite3.Connection, settings):
    on = replace(settings, membership_enabled=True)
    learner, admin = account(conn, "alice"), account(conn, "root", role="admin")
    # the default sources: the two bank sets; today's list stays free — decided before the account is looked at
    assert membership.listen_preview(NoDatabase(), on, learner, "today", NOW) is None
    assert membership.listen_preview(conn, on, learner, "learning", NOW) == 20 == on.member_listen_preview
    assert membership.listen_preview(conn, on, learner, "known", NOW) == 20
    assert membership.listen_preview(conn, on, admin, "learning", NOW) is None and membership.listen_preview(conn, on, admin, "known", NOW) is None
    # the configured sources and preview are the ones applied
    cfg = replace(on, member_listen_sources=("today",), member_listen_preview=0)
    assert membership.listen_preview(conn, cfg, learner, "today", NOW) == 0  # a preview of 0 is a number, not "the whole list"
    assert membership.listen_preview(NoDatabase(), cfg, learner, "learning", NOW) is None
    assert membership.listen_preview(conn, cfg, admin, "today", NOW) is None


def test_listen_preview_gives_a_member_the_whole_list(conn: sqlite3.Connection, settings):
    on = replace(settings, membership_enabled=True)
    alice, mum = account(conn, "alice"), account(conn, "mum")
    kid = account(conn, "kid", guardian=mum["id"])
    assert [membership.listen_preview(conn, on, who, "learning", NOW) for who in (alice, mum, kid)] == [20, 20, 20]
    member_until(conn, alice, NOW + DAY)
    member_until(conn, mum, NOW + DAY)
    assert [membership.listen_preview(conn, on, who, "known", NOW) for who in (alice, mum, kid)] == [None, None, None]  # the child through its guardian
    # the instant the membership ends the preview is back — for the child too
    assert [membership.listen_preview(conn, on, who, "known", NOW + DAY) for who in (alice, mum, kid)] == [20, 20, 20]


# --------------------------------------------------------------------------------------------- codes
CODE = "ABCD-EFGH-JKMN-PQ23"


def test_normalise_code_reads_every_spelling_of_a_code_and_nothing_else():
    spellings = (
        CODE,
        "abcd-efgh-jkmn-pq23",  # lower case
        "ABCDEFGHJKMNPQ23",  # no dashes
        "abcd efgh jkmn pq23",  # spaces
        "  ABCD-EFGH-JKMN-PQ23\n",
        "ＡＢＣＤ－ＥＦＧＨ－ＪＫＭＮ－ＰＱ２３",  # full-width letters, digits and dashes
        "ａｂｃｄ　ｅｆｇｈ　ｊｋｍｎ　ｐｑ２３",  # full-width lower case with ideographic spaces
        "ABCD—EFGH—JKMN—PQ23",  # a dash the keyboard made longer
    )
    for typed in spellings:
        assert membership.normalise_code(typed) == CODE, typed
        assert security.hash_invite_code(membership.normalise_code(typed)) == security.hash_invite_code(CODE)
    for typed in ("", "   ", "----", "ABCD-EFGH-JKMN-PQ2", "ABCD-EFGH-JKMN-PQ234", "ABCD-EFGH-JKMN-PQ2O", "ABCD-EFGH-JKMN-PQ21", "0000-0000-0000-0000", "兑换码兑换码兑换码兑换码兑换码兑", None, 1234, ["ABCD"]):
        assert membership.normalise_code(typed) == "", typed  # 15 or 17 characters, O / 1 / 0 (not in the alphabet), not a string
    assert membership.normalise_code(security.generate_invite_code()) != ""  # every generated code is its own canonical spelling
    code = security.generate_invite_code()
    assert membership.normalise_code(code) == code == membership.normalise_code(code.lower().replace("-", ""))


def test_create_codes_stores_only_hashes_and_draws_again_on_a_collision(conn: sqlite3.Connection, monkeypatch):
    root = account(conn, "root", role="admin")
    made = membership.create_codes(conn, count=3, days=30, note="  朋友  ", expires_in_days=None, created_by=root["id"], now=NOW)
    assert len(made) == 3 and len({code for _, code in made}) == 3
    rows = [db.row_to_dict(r) for r in conn.execute("SELECT * FROM member_codes ORDER BY id")]
    for (code_id, code), row in zip(made, rows, strict=True):
        assert membership.normalise_code(code) == code
        assert (row["id"], row["code_hash"], row["tail"], row["days"], row["note"], row["created_by"], row["created_at"]) == (code_id, security.hash_invite_code(code), code[-4:], 30, "朋友", root["id"], to_iso(NOW))
        assert (row["expires_at"], row["redeemed_by"], row["redeemed_at"], row["voided_at"]) == (None, None, None, None)
        assert len(row["code_hash"]) == 64 and not any(code in str(v) for v in row.values())  # the plaintext is stored nowhere
    # a code whose hash is already there is thrown away and drawn again
    draws = iter([made[0][1], made[1][1], "AAAA-BBBB-CCCC-DDDD"])
    monkeypatch.setattr(security, "generate_invite_code", lambda: next(draws))
    again = membership.create_codes(conn, count=1, days=7, note=None, expires_in_days=10, created_by=None, now=NOW)
    assert [code for _, code in again] == ["AAAA-BBBB-CCCC-DDDD"]
    row = db.row_to_dict(conn.execute("SELECT * FROM member_codes WHERE id = ?", (again[0][0],)).fetchone())
    assert (row["days"], row["note"], row["created_by"], row["expires_at"]) == (7, "", None, to_iso(NOW + 10 * DAY)) == (7, "", None, membership.code_expiry(NOW, 10))
    assert membership.code_expiry(NOW, None) is None
    for count, days in ((0, 30), (101, 30), (1, 0), (1, 3661)):
        with pytest.raises(ValueError):
            membership.create_codes(conn, count=count, days=days, note=None, expires_in_days=None, created_by=None, now=NOW)
    assert conn.execute("SELECT COUNT(*) FROM member_codes").fetchone()[0] == 4


def test_code_status_precedence_is_redeemed_voided_expired_unused():
    now = to_iso(NOW)
    past, future = to_iso(NOW - DAY), to_iso(NOW + DAY)

    def status(redeemed_at=None, voided_at=None, expires_at=None) -> str:
        return membership.code_status({"redeemed_at": redeemed_at, "voided_at": voided_at, "expires_at": expires_at}, now)

    assert status() == "unused" and status(expires_at=future) == "unused"
    assert status(expires_at=past) == "expired" and status(expires_at=now) == "expired"  # expires_at is the first instant it no longer redeems
    assert status(voided_at=past) == "voided" and status(voided_at=past, expires_at=past) == "voided"
    assert status(redeemed_at=past) == "redeemed" and status(redeemed_at=past, expires_at=past) == "redeemed" and status(redeemed_at=past, voided_at=past, expires_at=past) == "redeemed"
    assert set(membership.CODE_STATUS_SQL) == {"all", "unused", "redeemed", "voided", "expired"}


# ------------------------------------------------------------------------------------------ standing
def test_standing_of_an_account_on_its_own(conn: sqlite3.Connection):
    Standing = membership.Standing
    alice = account(conn, "alice")
    assert membership.standing(conn, alice, NOW) == Standing(False, None, None)  # never had one
    end = NOW + 30 * DAY
    member_until(conn, alice, end)
    assert membership.standing(conn, alice, NOW) == Standing(True, end, "self")
    assert membership.standing(conn, alice, end - timedelta(seconds=1)) == Standing(True, end, "self")
    assert membership.standing(conn, alice, end) == Standing(False, end, None)  # in force means now < until: at the end itself it is over
    assert membership.standing(conn, alice, end + DAY) == Standing(False, end, None)  # expired: `until` says when it ran out
    # an admin is always a member, without an end — whatever its own row says
    root = account(conn, "root", role="admin")
    assert membership.standing(conn, root, NOW) == Standing(True, None, "admin")
    member_until(conn, root, NOW - DAY)
    assert membership.standing(conn, root, NOW) == Standing(True, None, "admin")


def test_a_child_is_a_member_whenever_its_guardian_is(conn: sqlite3.Connection):
    Standing = membership.Standing
    mum = account(conn, "mum", age_band="adult")
    kid = account(conn, "kid", guardian=mum["id"], age_band="u14")
    assert membership.standing(conn, kid, NOW) == Standing(False, None, None)
    end = NOW + 30 * DAY
    member_until(conn, mum, end)
    assert membership.standing(conn, mum, NOW) == Standing(True, end, "self")
    assert membership.standing(conn, kid, NOW) == Standing(True, end, "guardian")
    assert membership.standing(conn, kid, end) == Standing(False, None, None)  # the guardian's end is not the child's own
    assert conn.execute("SELECT COUNT(*) FROM memberships").fetchone()[0] == 1  # inherited at read time, never copied
    # the child's own membership next to the inherited one: the later end is reported
    member_until(conn, kid, NOW + 60 * DAY)
    assert membership.standing(conn, kid, NOW) == Standing(True, NOW + 60 * DAY, "self")
    assert membership.standing(conn, kid, NOW + 40 * DAY) == Standing(True, NOW + 60 * DAY, "self")  # the guardian's has run out
    member_until(conn, kid, NOW + 10 * DAY)
    assert membership.standing(conn, kid, NOW) == Standing(True, end, "guardian")
    assert membership.standing(conn, kid, NOW + 20 * DAY) == Standing(True, end, "guardian")  # its own has run out
    member_until(conn, kid, end)
    assert membership.standing(conn, kid, NOW) == Standing(True, end, "self")  # the same end: its own ends no earlier
    assert membership.standing(conn, kid, end + DAY) == Standing(False, end, None)  # both over: `until` is the child's OWN end
    # a deactivated guardian's time still covers the child — paid time is paid time
    member_until(conn, kid, NOW - DAY)
    conn.execute("UPDATE users SET is_active = 0 WHERE id = ?", (mum["id"],))
    assert membership.standing(conn, kid, NOW) == Standing(True, end, "guardian")
    # an emancipated child (guardian_user_id cleared) loses it with the next read
    conn.execute("UPDATE users SET guardian_user_id = NULL WHERE id = ?", (kid["id"],))
    assert membership.standing(conn, {**kid, "guardian_user_id": None}, NOW) == Standing(False, NOW - DAY, None)


def test_the_child_of_an_admin_has_no_end(conn: sqlite3.Connection):
    Standing = membership.Standing
    root = account(conn, "root", role="admin")
    kid = account(conn, "kid", guardian=root["id"], age_band="u14")
    assert membership.standing(conn, kid, NOW) == Standing(True, None, "guardian")
    member_until(conn, kid, NOW + 30 * DAY)  # its own in force: the inherited one has no end, so that is what is reported
    assert membership.standing(conn, kid, NOW) == Standing(True, None, "guardian")
    conn.execute("UPDATE users SET role = 'user' WHERE id = ?", (root["id"],))  # the guardian is demoted: the child's own row is what is left
    assert membership.standing(conn, kid, NOW) == Standing(True, NOW + 30 * DAY, "self")


# --------------------------------------------------------------------------------------------- grant
def test_grant_stacks_days_and_a_lapsed_membership_restarts_at_now(conn: sqlite3.Connection):
    alice = account(conn, "alice", tz="Asia/Shanghai")
    end = membership.grant(conn, alice["id"], 30, kind="admin", now=NOW)
    assert to_iso(end) == "2027-01-01T16:00:00Z" == own(conn, alice)  # 09:00 on 12-02 + 30 d = 09:00 on 01-01 → the end of 01-01 in Shanghai: 「有效期至 1 月 1 日（含当天）」
    assert end - NOW >= 30 * DAY  # a first grant lasts through today + 30: never less than the days given
    stacked = membership.grant(conn, alice["id"], 30, kind="admin", now=NOW + 5 * DAY, actor_user_id=None, note="  续  ")
    assert to_iso(stacked) == "2027-01-31T16:00:00Z"  # exactly 30 calendar days onto the end, whenever it is granted — an end that is the start of a local day stays one
    later = datetime(2027, 3, 1, 1, 0, tzinfo=UTC)  # a month after it ran out
    restarted = membership.grant(conn, alice["id"], 7, kind="admin", now=later)
    assert to_iso(restarted) == "2027-03-08T16:00:00Z"  # from now, not from the old end
    rows = events(conn, alice)
    assert [(e["kind"], e["days"], e["until_before"], e["until_after"], e["created_at"]) for e in rows] == [
        ("admin", 30, None, "2027-01-01T16:00:00Z", to_iso(NOW)),
        ("admin", 30, "2027-01-01T16:00:00Z", "2027-01-31T16:00:00Z", to_iso(NOW + 5 * DAY)),
        ("admin", 7, "2027-01-31T16:00:00Z", "2027-03-08T16:00:00Z", to_iso(later)),
    ]
    assert [(e["code_id"], e["actor_user_id"], e["adult_declared"], e["declaration"], e["ip"], e["note"]) for e in rows] == [(None, None, 0, "", None, ""), (None, None, 0, "", None, "续"), (None, None, 0, "", None, "")]
    assert tuple(conn.execute("SELECT member_until, created_at, updated_at FROM memberships WHERE user_id = ?", (alice["id"],)).fetchone()) == ("2027-03-08T16:00:00Z", to_iso(NOW), to_iso(later))
    with pytest.raises(ValueError):
        membership.grant(conn, alice["id"], 0, kind="admin", now=NOW)


@pytest.mark.parametrize(
    "tz, now, end",
    [
        ("Asia/Shanghai", "2026-12-01T15:59:59Z", "2026-12-02T16:00:00Z"),  # 23:59:59 on 12-01: + 1 d falls in 12-02, whose end it becomes
        ("Asia/Shanghai", "2026-12-01T16:00:00Z", "2026-12-02T16:00:00Z"),  # the boundary — local midnight exactly: + 1 d is the end of 12-02 already, kept
        ("Asia/Shanghai", "2026-12-01T16:00:01Z", "2026-12-03T16:00:00Z"),  # one second into 12-02: + 1 d falls in 12-03
        ("America/Los_Angeles", "2026-12-02T01:00:00Z", "2026-12-03T08:00:00Z"),  # 17:00 on 12-01 in Los Angeles → the end of 12-02 there
        ("UTC", "2026-12-02T01:00:00Z", "2026-12-04T00:00:00Z"),
        (None, "2026-12-02T01:00:00Z", "2026-12-03T16:00:00Z"),  # no settings row: the default timezone (Shanghai)
        ("Mars/Olympus", "2026-12-02T01:00:00Z", "2026-12-03T16:00:00Z"),  # an unknown name: the default too
    ],
)
def test_grant_rounds_the_end_up_to_the_end_of_the_local_day(conn: sqlite3.Connection, tz, now, end):
    alice = account(conn, "alice", tz=tz)
    when = parse_iso(now)
    got = membership.grant(conn, alice["id"], 1, kind="admin", now=when)
    assert to_iso(got) == end == own(conn, alice)
    assert DAY <= got - when <= 2 * DAY  # never less than the day given, never a whole extra day on top of the rounding


@pytest.mark.parametrize(
    "tz, now, days, ends, last_days",
    [
        # New York springs forward on 2027-03-14 (02:00 → 03:00): three 30-day codes redeemed at 10:00 on 02-01
        ("America/New_York", "2027-02-01T15:00:00Z", 30, ["2027-03-04T05:00:00Z", "2027-04-03T04:00:00Z", "2027-05-03T04:00:00Z"], ["2027-03-03", "2027-04-02", "2027-05-02"]),
        # Cairo switches at local midnight: 2027-04-30 starts at 01:00, so the first end is no 00:00 on the clock there
        ("Africa/Cairo", "2027-04-19T10:00:00Z", 10, ["2027-04-29T22:00:00Z", "2027-05-09T21:00:00Z", "2027-05-19T21:00:00Z"], ["2027-04-29", "2027-05-09", "2027-05-19"]),
    ],
)
def test_grant_adds_calendar_days_in_the_account_timezone_across_a_clock_change(conn: sqlite3.Connection, tz, now, days, ends, last_days):
    alice = account(conn, "alice", tz=tz)
    got = [membership.grant(conn, alice["id"], days, kind="admin", now=parse_iso(now)) for _ in ends]
    assert [to_iso(end) for end in got] == ends
    assert [(end - timedelta(seconds=1)).astimezone(zone(tz)).date().isoformat() for end in got] == last_days  # 「有效期至 X（含当天）」: N dates on, each time
    assert got[1] - got[0] == days * DAY - timedelta(hours=1)  # calendar days, not N × 24 h: the one stacked across the spring-forward is an hour short
    assert got[2] - got[1] == days * DAY
    assert all(end == day_start(end.astimezone(zone(tz)).date(), tz) == membership.end_of_local_day(end, tz) for end in got)  # every end is the start of a local day, and is read as one


def test_grant_takes_days_back_without_rounding_and_never_before_now(conn: sqlite3.Connection):
    alice = account(conn, "alice", tz="Asia/Shanghai")
    with pytest.raises(ApiError) as e:
        membership.grant(conn, alice["id"], -5, kind="admin", now=NOW)  # nothing to take from
    assert (e.value.code, e.value.status) == ("invalid_transition", 409) and own(conn, alice) is None and events(conn, alice) == []
    membership.grant(conn, alice["id"], 30, kind="admin", now=NOW)  # until 2027-01-01T16:00:00Z
    end = membership.grant(conn, alice["id"], -10, kind="admin", now=NOW + DAY, actor_user_id=None, note="refund")
    assert to_iso(end) == "2026-12-22T16:00:00Z" == own(conn, alice)  # exactly ten days back
    cut_short = membership.grant(conn, alice["id"], -9, kind="admin", now=NOW + DAY + timedelta(hours=1))
    assert to_iso(cut_short) == "2026-12-13T16:00:00Z"
    floor = membership.grant(conn, alice["id"], -3660, kind="admin", now=NOW + 2 * DAY)
    assert floor == NOW + 2 * DAY and own(conn, alice) == to_iso(NOW + 2 * DAY)  # never before now: it ends this instant
    assert membership.standing(conn, alice, NOW + 2 * DAY) == membership.Standing(False, NOW + 2 * DAY, None)
    with pytest.raises(ApiError) as e:
        membership.grant(conn, alice["id"], -1, kind="admin", now=NOW + 2 * DAY)  # a lapsed membership has nothing to take either
    assert e.value.code == "invalid_transition"
    assert [(row["days"], row["until_before"], row["until_after"], row["note"]) for row in events(conn, alice)] == [
        (30, None, "2027-01-01T16:00:00Z", ""),
        (-10, "2027-01-01T16:00:00Z", "2026-12-22T16:00:00Z", "refund"),
        (-9, "2026-12-22T16:00:00Z", "2026-12-13T16:00:00Z", ""),
        (-3660, "2026-12-13T16:00:00Z", to_iso(NOW + 2 * DAY), ""),
    ]


def test_grant_refuses_an_end_more_than_3660_days_ahead_and_writes_nothing(conn: sqlite3.Connection):
    alice, bob = account(conn, "alice", tz="Asia/Shanghai"), account(conn, "bob", tz="Asia/Shanghai")
    end = membership.grant(conn, alice["id"], 3660, kind="admin", now=NOW)  # the largest code redeems on a fresh account (the cap is counted before the rounding)
    assert NOW + 3660 * DAY <= end < NOW + 3661 * DAY
    with pytest.raises(ApiError) as e:
        membership.grant(conn, alice["id"], 1, kind="admin", now=NOW)
    assert (e.value.code, e.value.status, e.value.details) == ("validation_error", 400, {"fields": {"days": membership.MEMBER_CAP_ZH}})
    assert own(conn, alice) == to_iso(end) and len(events(conn, alice)) == 1  # nothing written
    assert membership.grant(conn, alice["id"], 1, kind="admin", now=NOW + 2 * DAY) == end + DAY  # two days later there is room for one
    membership.grant(conn, bob["id"], 3000, kind="admin", now=NOW)
    with pytest.raises(ApiError):
        membership.grant(conn, bob["id"], 661, kind="admin", now=NOW)
    assert len(events(conn, bob)) == 1
    membership.grant(conn, bob["id"], 659, kind="admin", now=NOW)
    assert len(events(conn, bob)) == 2


# ------------------------------------------------------------------------------------ redeem and void
def system_events(conn: sqlite3.Connection, kind: str) -> list[dict]:
    import json

    return [json.loads(r[0]) for r in conn.execute("SELECT detail_json FROM system_events WHERE kind = ? ORDER BY id", (kind,))]


def test_redeem_consumes_a_code_once_and_keeps_the_consent_record(conn: sqlite3.Connection):
    alice, bob = account(conn, "alice", age_band="adult", tz="Asia/Shanghai"), account(conn, "bob", age_band="adult")
    [(code_id, code)] = membership.create_codes(conn, count=1, days=30, note=None, expires_in_days=None, created_by=None, now=NOW)
    with db.tx(conn):
        end = membership.redeem(conn, alice["id"], code, ip="203.0.113.9", now=NOW)
    assert to_iso(end) == "2027-01-01T16:00:00Z" == own(conn, alice)
    assert tuple(conn.execute("SELECT redeemed_by, redeemed_at, voided_at FROM member_codes WHERE id = ?", (code_id,)).fetchone()) == (alice["id"], to_iso(NOW), None)
    [event] = events(conn, alice)
    assert (event["kind"], event["days"], event["code_id"], event["actor_user_id"], event["adult_declared"], event["declaration"], event["ip"]) == ("code", 30, code_id, None, 1, "adult-guardian-v1", "203.0.113.9")
    assert system_events(conn, "member_redeemed") == [{"user_id": alice["id"], "code_id": code_id, "days": 30}]  # ids only: no code, no address
    # used: nobody redeems it again — the same None as for a code that never existed
    for who in (bob, alice):
        with db.tx(conn):
            assert membership.redeem(conn, who["id"], code, ip=None, now=NOW + DAY) is None
    with db.tx(conn):
        assert membership.redeem(conn, bob["id"], "ZZZZ-ZZZZ-ZZZZ-ZZZZ", ip=None, now=NOW) is None
    assert own(conn, bob) is None and len(events(conn, alice)) == 1 and len(system_events(conn, "member_redeemed")) == 1


def test_a_voided_or_expired_code_does_not_redeem(conn: sqlite3.Connection):
    bob = account(conn, "bob", age_band="adult", tz="Asia/Shanghai")
    (void_id, voided), (_, expiring) = membership.create_codes(conn, count=2, days=7, note=None, expires_in_days=1, created_by=None, now=NOW)
    with db.tx(conn):
        assert membership.void_code(conn, void_id, NOW)["status"] == "voided"
    for code, when in ((voided, NOW), (expiring, NOW + DAY), (expiring, NOW + 2 * DAY)):  # expires_at itself is already too late
        with db.tx(conn):
            assert membership.redeem(conn, bob["id"], code, ip=None, now=when) is None
    assert own(conn, bob) is None
    with db.tx(conn):
        assert membership.redeem(conn, bob["id"], expiring, ip=None, now=NOW + DAY - timedelta(seconds=1)) is not None  # the last second it is good for


def test_void_code_takes_back_an_unused_code_only(conn: sqlite3.Connection):
    alice = account(conn, "alice", age_band="adult")
    (a, _), (b, b_code), (c, _) = membership.create_codes(conn, count=3, days=7, note="x", expires_in_days=1, created_by=None, now=NOW)
    with db.tx(conn):
        out = membership.void_code(conn, a, NOW)
    assert schemas.AdminMemberCode.model_validate(out) and (out["id"], out["status"], out["voided_at"], out["redeemed_at"], out["redeemed_username"]) == (a, "voided", to_iso(NOW), None, None)

    def refused(code_id: int, when: datetime) -> ApiError:
        with pytest.raises(ApiError) as e:
            with db.tx(conn):
                membership.void_code(conn, code_id, when)
        return e.value

    again = refused(a, NOW + DAY)
    assert (again.code, again.details) == ("invalid_transition", {"reason": "voided"})
    assert conn.execute("SELECT voided_at FROM member_codes WHERE id = ?", (a,)).fetchone()[0] == to_iso(NOW)  # the first void's stamp stays
    with db.tx(conn):
        assert membership.redeem(conn, alice["id"], b_code, ip=None, now=NOW) is not None
    used = refused(b, NOW)
    assert (used.code, used.status, used.details) == ("invalid_transition", 409, {"reason": "redeemed"})
    missing = refused(999, NOW)
    assert (missing.code, missing.status) == ("not_found", 404)
    with db.tx(conn):
        late = membership.void_code(conn, c, NOW + 2 * DAY)  # an expired unused code may still be voided
    assert late["status"] == "voided" and late["expires_at"] == to_iso(NOW + DAY)


def test_redeem_refuses_an_account_that_became_a_child_and_keeps_the_code(conn: sqlite3.Connection):
    mum, alice = account(conn, "mum", age_band="adult"), account(conn, "alice", age_band="adult")
    [(code_id, code)] = membership.create_codes(conn, count=1, days=30, note=None, expires_in_days=None, created_by=None, now=NOW)
    conn.execute("UPDATE users SET guardian_user_id = ? WHERE id = ?", (mum["id"], alice["id"]))  # a claim landed between the route's check and the transaction
    with pytest.raises(ApiError) as e:
        with db.tx(conn):
            membership.redeem(conn, alice["id"], code, ip=None, now=NOW)
    assert (e.value.code, e.value.status) == ("guardian_required", 403)
    assert conn.execute("SELECT redeemed_at FROM member_codes WHERE id = ?", (code_id,)).fetchone()[0] is None and own(conn, alice) is None
    with db.tx(conn):
        assert membership.redeem(conn, mum["id"], code, ip=None, now=NOW) is not None  # the code is still good


def test_a_redemption_refused_by_the_cap_leaves_the_code_unused(conn: sqlite3.Connection):
    alice = account(conn, "alice", age_band="adult")
    end = membership.grant(conn, alice["id"], 3660, kind="admin", now=NOW)
    [(code_id, code)] = membership.create_codes(conn, count=1, days=30, note=None, expires_in_days=None, created_by=None, now=NOW)
    with pytest.raises(ApiError) as e:
        with db.tx(conn):
            membership.redeem(conn, alice["id"], code, ip="203.0.113.9", now=NOW)
    assert e.value.code == "validation_error" and e.value.details == {"fields": {"days": membership.MEMBER_CAP_ZH}}
    assert tuple(conn.execute("SELECT redeemed_by, redeemed_at FROM member_codes WHERE id = ?", (code_id,)).fetchone()) == (None, None)  # rolled back with the transaction
    assert own(conn, alice) == to_iso(end) and len(events(conn, alice)) == 1 and system_events(conn, "member_redeemed") == []


# ---------------------------------------------------------------------------------------- may_redeem
def test_only_a_declared_adult_that_is_no_child_and_no_admin_may_redeem():
    def who(role: str = "user", guardian: int | None = None, age_band: str | None = None) -> dict:
        return {"id": 1, "role": role, "guardian_user_id": guardian, "age_band": age_band}

    assert membership.may_redeem(who(age_band="adult")) is None
    assert membership.may_redeem(who()) == "undeclared"  # every password registration starts with age_band NULL: NULL is not "adult"
    assert membership.may_redeem(who(age_band="u14")) == "minor" and membership.may_redeem(who(age_band="14plus")) == "minor"
    for band in (None, "u14", "14plus", "adult"):
        assert membership.may_redeem(who(guardian=7, age_band=band)) == "child"  # a child account whatever its band says
        assert membership.may_redeem(who(role="admin", age_band=band)) == "admin"  # always a member: a code would be wasted
    assert membership.may_redeem(who(role="admin", guardian=7, age_band="adult")) == "admin"


# ----------------------------------------------------------------------------------- selling_warnings
def test_selling_warnings_only_when_the_feature_is_on_and_a_price_is_set(settings):
    selling = replace(settings, membership_enabled=True, member_plans=("30:15",), member_contact="微信 wd-admin")
    fallback = dict(ai_provider="split", ai_fallback_kind="openai_http", ai_fallback_base_url="https://llm.example/v1", ai_fallback_model="free-flash", ai_fallback_api_key="k")
    assert settings.audio_provider_effective == "off" and membership.selling_warnings(selling) == []  # no server voice, the CLI alone: nothing to license
    # the pronunciation voice: only the licensed cloud voice (or none) may speak for a paid service
    for provider, warned in (("say", True), ("cache", True), ("youdao", True), ("bailian", False), ("off", False)):
        assert membership.selling_warnings(replace(selling, audio_provider=provider)) == (["audio_licence"] if warned else []), provider
    # the learner-side model: the fallback in use without a price above 0 is a free tier
    assert replace(selling, **fallback).fallback_configured
    for price, warned in (("", True), ("{}", True), ('{"input": 0, "output": 0}', True), ('{"input": 0.2, "output": 0.8}', False)):
        assert membership.selling_warnings(replace(selling, **fallback, ai_fallback_price_json=price)) == (["model_licence"] if warned else []), price
    for mode in ("auto", "openai_http"):
        assert membership.selling_warnings(replace(selling, **{**fallback, "ai_provider": mode})) == ["model_licence"]
    assert membership.selling_warnings(replace(selling, **{**fallback, "ai_provider": "claude_cli"})) == []  # configured but not in use
    both = replace(selling, **fallback, audio_provider="say")
    assert membership.selling_warnings(both) == ["audio_licence", "model_licence"] == membership.selling_gaps(both)  # the order of schemas.MemberWarning
    # without a price the codes are gifts, and with the feature off nothing is offered: no warning — the gaps stay visible to `wd check membership`
    assert membership.selling_warnings(replace(both, member_plans=())) == [] and membership.selling_warnings(replace(both, membership_enabled=False)) == []
    assert membership.selling_gaps(replace(both, member_plans=())) == ["audio_licence", "model_licence"]


# ---------------------------------------------------------------------------------------- status_dto
NEUTRAL = {"enabled": False, "member": False, "until": None, "via": None, "can_redeem": False, "blocked": None, "listen_sources": [], "listen_preview": 0, "plans": [], "contact": "", "events": [], "warnings": []}


def test_status_dto_is_neutral_without_a_query_while_the_feature_is_off(settings):
    cfg = replace(settings, member_plans=("30:15",), member_contact="x", member_listen_preview=5)  # whatever the other settings say
    for user in ({"id": 1, "role": "user", "guardian_user_id": None, "age_band": "adult"}, {"id": 2, "role": "admin", "guardian_user_id": None, "age_band": None}):
        out = membership.status_dto(NoDatabase(), cfg, user, NOW)
        assert out == NEUTRAL and list(out) == list(schemas.Membership.model_fields) and schemas.Membership.model_validate(out)
        out["events"].append("mine")  # every answer has its own lists
    assert membership.status_dto(NoDatabase(), cfg, user, NOW) == NEUTRAL


def test_status_dto_shows_a_price_only_to_an_account_that_may_redeem_and_to_an_admin(conn: sqlite3.Connection, settings):
    on = replace(settings, membership_enabled=True, member_plans=("30:15", "90:38"), member_contact="微信 wd-admin", audio_provider="say")
    plans = [{"days": 30, "price": "15"}, {"days": 90, "price": "38"}]
    mum = account(conn, "mum", age_band="adult")
    viewers = {
        "adult": (mum, True, None),
        "undeclared": (account(conn, "new"), False, "undeclared"),
        "minor": (account(conn, "teen", age_band="14plus"), False, "minor"),
        "child": (account(conn, "kid", guardian=mum["id"], age_band="u14"), False, "child"),
    }
    for name, (user, can_redeem, blocked) in viewers.items():
        out = membership.status_dto(conn, on, user, NOW)
        assert schemas.Membership.model_validate(out) and list(out) == list(schemas.Membership.model_fields), name
        assert (out["enabled"], out["member"], out["until"], out["via"], out["can_redeem"], out["blocked"]) == (True, False, None, None, can_redeem, blocked), name
        assert (out["listen_sources"], out["listen_preview"], out["events"], out["warnings"]) == (["learning", "known"], 20, [], []), name
        assert (out["plans"], out["contact"]) == ((plans, "微信 wd-admin") if can_redeem else ([], "")), name  # no price for a child, a minor or an undeclared account
    root = account(conn, "root", role="admin")
    out = membership.status_dto(conn, on, root, NOW)
    assert (out["member"], out["until"], out["via"], out["can_redeem"], out["blocked"]) == (True, None, "admin", False, "admin")
    assert (out["plans"], out["contact"], out["warnings"]) == (plans, "微信 wd-admin", ["audio_licence"])  # the admin sees the offer and what it still needs
    # the guardian becomes a member: the child reads the guardian's end, still without a price; the record is the account's own
    membership.grant(conn, mum["id"], 30, kind="code", now=NOW)
    membership.grant(conn, mum["id"], -3, kind="admin", now=NOW + DAY)
    conn.execute("INSERT INTO member_events(user_id, kind, days, until_before, until_after, created_at) VALUES (?, 'order', 90, NULL, '2027-06-01T16:00:00Z', ?)", (mum["id"], to_iso(NOW + 2 * DAY)))
    own_view, kid_view = membership.status_dto(conn, on, mum, NOW + 2 * DAY), membership.status_dto(conn, on, viewers["child"][0], NOW + 2 * DAY)
    assert (own_view["member"], own_view["until"], own_view["via"]) == (True, "2026-12-29T16:00:00Z", "self")
    assert [(e["kind"], e["days"], e["until"], e["at"]) for e in own_view["events"]] == [
        ("admin", 90, "2027-06-01T16:00:00Z", to_iso(NOW + 2 * DAY)),  # a kind this build does not know reads `admin`; newest first
        ("admin", -3, "2026-12-29T16:00:00Z", to_iso(NOW + DAY)),
        ("code", 30, "2027-01-01T16:00:00Z", to_iso(NOW)),
    ]
    assert (kid_view["member"], kid_view["until"], kid_view["via"], kid_view["plans"], kid_view["contact"], kid_view["events"]) == (True, "2026-12-29T16:00:00Z", "guardian", [], "", [])
    lapsed = membership.status_dto(conn, on, mum, NOW + 60 * DAY)
    assert (lapsed["member"], lapsed["until"], lapsed["via"], lapsed["can_redeem"]) == (False, "2026-12-29T16:00:00Z", None, True)  # when its own ran out
    # at most 50 rows of the record travel
    for i in range(55):
        conn.execute("INSERT INTO member_events(user_id, kind, days, until_after, created_at) VALUES (?, 'admin', 1, 'x', 'y')", (root["id"],))
    assert len(membership.status_dto(conn, on, root, NOW)["events"]) == 50 == membership.EVENTS_SHOWN

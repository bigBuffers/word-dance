"""`wd member-codes` / `wd member-grant` (wd/membership.py, DEPLOY §9) and `wd check membership` (wd/diag.py): ownership and
options, the codes alone on stdout, the notes on stderr while the feature is off, the gift warning, the refusals, and the
missing-migration guard (one line, exit 1, no traceback — the learn-order / images-import precedent)."""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from wd import cli, db, diag, membership, security
from wd.clock import parse_iso
from wd.config import Settings

REPO = Path(__file__).resolve().parents[3]


def options(parser, command: str) -> set[str]:
    sub = parser._subparsers._group_actions[0].choices[command]  # type: ignore[union-attr]
    return {o for o in sub._option_string_actions if o.startswith("--") and o != "--help"}


def migrated(settings) -> None:
    assert cli.main(["migrate"]) == 0


def rows(settings, sql: str, params=()) -> list[dict]:
    c = db.connect(settings.db_path)
    try:
        return [db.row_to_dict(r) for r in c.execute(sql, params)]
    finally:
        c.close()


def add_user(settings, username: str, role: str = "user") -> int:
    c = db.connect(settings.db_path)
    try:
        return int(c.execute("INSERT INTO users(username, password_hash, onboarding_state, role) VALUES (?, 'x', 'done', ?)", (username, role)).lastrowid)
    finally:
        c.close()


def test_member_commands_are_owned_and_registered_by_the_membership_module(settings):
    """DEPLOY §9: `wd member-codes --days D [--count N] [--note S] [--expires-in-days X]` and `wd member-grant USERNAME --days D [--note S]`
    under wd.membership — exactly the options DEPLOY §9 lists."""
    assert cli.COMMAND_OWNERS["wd.membership"] == ("member-codes", "member-grant") and "wd.membership" in cli.CLI_MODULES
    parser = cli.build_parser()
    args = parser.parse_args(["member-codes", "--days", "30", "--count", "5", "--note", "friends", "--expires-in-days", "14"])
    assert args.func is membership.cmd_member_codes and (args.days, args.count, args.note, args.expires_in_days) == (30, 5, "friends", 14)
    defaults = parser.parse_args(["member-codes", "--days", "30"])
    assert (defaults.count, defaults.note, defaults.expires_in_days) == (1, "", None)
    assert options(parser, "member-codes") == {"--days", "--count", "--note", "--expires-in-days"}
    args = parser.parse_args(["member-grant", "alice", "--days", "-7", "--note", "refund"])
    assert args.func is membership.cmd_member_grant and (args.username, args.days, args.note) == ("alice", -7, "refund")
    assert options(parser, "member-grant") == {"--days", "--note"}
    for argv in (["member-codes"], ["member-grant", "alice"], ["member-grant", "--days", "3"], ["member-codes", "--days", "x"]):  # --days and the username are required
        with pytest.raises(SystemExit) as e:
            parser.parse_args(argv)
        assert e.value.code == 2
    # DEPLOY §9 names both commands under their owner with exactly these options, and `check` with its new target; ops.md §11 uses them
    cli_ref = (REPO / "docs" / "DEPLOY.md").read_text(encoding="utf-8")
    cli_ref = cli_ref[cli_ref.index("## 9. CLI reference") : cli_ref.index("## 10. Upgrade and rollback")]
    for command in ("member-codes", "member-grant"):
        usage = re.search(rf"`{command} ([^`]*)`", cli_ref)
        assert usage and set(re.findall(r"--[a-z][a-z-]*", usage.group(1))) == options(parser, command), command
    assert "[`wd.membership`]" in cli_ref and "`check [" + "|".join(diag.CHECK_TARGETS) + "]`" in cli_ref
    runbook = (REPO / "docs" / "ops.md").read_text(encoding="utf-8")
    runbook = runbook[runbook.index("## 11. 会员 (membership)") :]
    assert all(text in runbook for text in ("wd member-codes --days", "wd member-grant <username> --days", "wd check membership", "WD_TRUST_PROXY", "member_redeemed", "--note refund"))


def test_member_codes_prints_the_codes_alone_and_they_redeem(settings, capsys):
    migrated(settings)
    capsys.readouterr()
    assert cli.main(["member-codes", "--days", "30", "--count", "3", "--note", " friends ", "--expires-in-days", "14"]) == 0
    captured = capsys.readouterr()
    codes = captured.out.splitlines()
    assert len(codes) == 3 == len(set(codes)) and all(membership.normalise_code(c) == c for c in codes)  # stdout carries the codes and nothing else
    assert "3 code(s) created: 30 days each, expires 20" in captured.err
    assert "WD_MEMBERSHIP_ENABLED=0" in captured.err and "cannot be redeemed until the feature is switched on" in captured.err  # works with the feature off, and says so
    assert "只用于赠送" not in captured.err and not any(c in captured.err for c in codes)
    stored = rows(settings, "SELECT * FROM member_codes ORDER BY id")
    assert [(r["code_hash"], r["tail"], r["days"], r["note"], r["created_by"]) for r in stored] == [(security.hash_invite_code(c), c[-4:], 30, "friends", None) for c in codes]
    assert all(parse_iso(r["expires_at"]) - parse_iso(r["created_at"]) == timedelta(days=14) for r in stored)
    [event] = rows(settings, "SELECT detail_json FROM system_events WHERE kind = 'member_codes_created'")
    assert json.loads(event["detail_json"]) == {"by": None, "code_ids": [r["id"] for r in stored], "count": 3, "days": 30}  # ids only
    # a code made on the command line is an ordinary code
    uid = add_user(settings, "alice")
    c = db.connect(settings.db_path)
    try:
        with db.tx(c):
            assert membership.redeem(c, uid, codes[0], ip=None, now=parse_iso(stored[0]["created_at"])) is not None
    finally:
        c.close()


def test_member_codes_warns_above_the_longest_priced_period_and_refuses_bad_numbers(settings, capsys, monkeypatch):
    migrated(settings)
    monkeypatch.setenv("WD_MEMBERSHIP_ENABLED", "1")
    capsys.readouterr()
    assert cli.main(["member-codes", "--days", "93"]) == 0
    quiet = capsys.readouterr()
    assert "只用于赠送" not in quiet.err and "WD_MEMBERSHIP_ENABLED" not in quiet.err and len(quiet.out.splitlines()) == 1 and "expires never" in quiet.err
    assert cli.main(["member-codes", "--days", "94"]) == 0
    assert "超过 93 天的码只用于赠送，不要出售" in capsys.readouterr().err  # WD_MEMBER_PLAN_MAX_DAYS, 93 by default
    monkeypatch.setenv("WD_MEMBER_PLAN_MAX_DAYS", "31")
    assert cli.main(["member-codes", "--days", "32"]) == 0
    assert "超过 31 天的码只用于赠送，不要出售" in capsys.readouterr().err
    before = len(rows(settings, "SELECT id FROM member_codes"))
    for argv in (["--days", "0"], ["--days", "3661"], ["--days", "30", "--count", "0"], ["--days", "30", "--count", "101"], ["--days", "30", "--expires-in-days", "0"], ["--days", "30", "--note", "x" * 101]):
        assert cli.main(["member-codes", *argv]) == 2, argv
        captured = capsys.readouterr()
        assert captured.out == "" and captured.err.startswith("wd member-codes: --")
    assert len(rows(settings, "SELECT id FROM member_codes")) == before == 3


def test_member_grant_prints_the_new_end_and_says_when_the_days_start_counting(settings, capsys, monkeypatch):
    migrated(settings)
    uid = add_user(settings, "Alice")
    capsys.readouterr()
    assert cli.main(["member-grant", "alice", "--days", "30", "--note", "tester"]) == 0  # usernames are matched without case
    captured = capsys.readouterr()
    [end] = captured.out.splitlines()
    [own] = rows(settings, "SELECT member_until FROM memberships WHERE user_id = ?", (uid,))
    assert end == own["member_until"] and parse_iso(end) - security.SYSTEM_CLOCK.now_utc() >= timedelta(days=30) - timedelta(minutes=1)
    assert f"Alice: +30 days, membership until {end}" in captured.err
    assert "WD_MEMBERSHIP_ENABLED=0" in captured.err and "start counting at once" in captured.err and "hand out codes instead" in captured.err
    [event] = rows(settings, "SELECT kind, days, actor_user_id, note, adult_declared, ip FROM member_events WHERE user_id = ?", (uid,))
    assert event == {"kind": "admin", "days": 30, "actor_user_id": None, "note": "tester", "adult_declared": 0, "ip": None}
    assert [json.loads(r["detail_json"]) for r in rows(settings, "SELECT detail_json FROM system_events WHERE kind = 'member_adjusted'")] == [{"by": None, "days": 30, "user_id": uid}]
    # with the feature on there is nothing to warn about; a deduction moves the end back
    monkeypatch.setenv("WD_MEMBERSHIP_ENABLED", "1")
    assert cli.main(["member-grant", "alice", "--days", "-10", "--note", "refund"]) == 0
    captured = capsys.readouterr()
    assert parse_iso(captured.out.strip()) == parse_iso(end) - timedelta(days=10) and "WD_MEMBERSHIP_ENABLED" not in captured.err and "-10 days" in captured.err
    # refusals: one line, exit 1, nothing written
    add_user(settings, "bob")
    for argv, hint in ((["nobody", "--days", "5"], "no such user 'nobody'"), (["bob", "--days", "-5"], "refused (invalid_transition)"), (["alice", "--days", "3660"], "refused (validation_error)")):
        assert cli.main(["member-grant", *argv]) == 1, argv
        captured = capsys.readouterr()
        assert captured.out == "" and hint in captured.err and "Traceback" not in captured.err
    for argv in (["alice", "--days", "0"], ["alice", "--days", "3661"], ["alice", "--days", "-3661"], ["alice", "--days", "5", "--note", "x" * 201]):
        assert cli.main(["member-grant", *argv]) == 2, argv
        assert capsys.readouterr().err.startswith("wd member-grant: --")
    assert len(rows(settings, "SELECT id FROM member_events")) == 2


def test_member_commands_refuse_a_database_behind_schema_23_or_missing(settings, capsys, tmp_path, monkeypatch):
    """The learn-order precedent: one line, exit 1, no traceback — the operator's next step is `wd migrate` either way."""
    for argv in (["member-codes", "--days", "30"], ["member-grant", "alice", "--days", "30"]):
        assert cli.main(argv) == 1
        captured = capsys.readouterr()
        assert captured.out == "" and f"wd {argv[0]}: database {settings.db_path} does not exist (run `wd migrate`)" in captured.err
    old = tmp_path / "migrations"
    old.mkdir()
    for f in db.list_migration_files():
        if f.version <= 22:
            shutil.copy(f.path, old / f.path.name)
    behind = settings.data_dir / "behind.db"
    c = db.connect(behind)
    try:
        db.run_migrations(c, migrations_dir=old)
        assert db.current_version(c) == 22
        c.execute("INSERT INTO users(username, password_hash) VALUES ('alice', 'x')")
    finally:
        c.close()
    monkeypatch.setenv("WD_DB_PATH", str(behind))
    for argv in (["member-codes", "--days", "30"], ["member-grant", "alice", "--days", "30"]):
        assert cli.main(argv) == 1
        captured = capsys.readouterr()
        assert captured.out == "" and "Traceback" not in captured.err
        assert captured.err.strip() == f"wd {argv[0]}: schema version 22 has no memberships (migration 0023) — run `wd migrate` first"
    c = db.connect(behind)
    try:
        assert "memberships" not in db.table_names(c) and db.current_version(c) == 22  # nothing written, nothing migrated behind the operator's back
    finally:
        c.close()
    assert membership.MEMBERSHIP_FROM_VERSION == 23 == next(f.version for f in db.list_migration_files() if f.name == "membership")


# ------------------------------------------------------------------------------- wd check membership
def test_check_membership_prints_the_configuration_and_fails_on_a_selling_warning(settings, test_env, capsys):
    """`wd check membership` (part of `all`): the switch, the sources, the preview and the plans; FAIL with one line per
    membership.selling_warnings entry, OK otherwise — it needs no database."""
    assert "membership" in diag.CHECK_TARGETS and diag.CHECK_TARGETS[-1] == "all"
    off = diag.check_membership(settings)
    assert off.ok and off.name == "membership"
    assert off.lines[0] == "WD_MEMBERSHIP_ENABLED: 0 (off: nothing is gated, no 会员 page)"
    assert off.lines[1] == "磨耳朵 sources that need membership: learning, known (WD_MEMBER_LISTEN_SOURCES); preview: 20 words (WD_MEMBER_LISTEN_PREVIEW)"
    assert off.lines[2] == "plans: none — no price is shown, 兑换码 are gifts (WD_MEMBER_PLANS empty)" and off.lines[3] == "contact: - (WD_MEMBER_CONTACT)" and len(off.lines) == 4
    assert cli.main(["check", "membership"]) == 0
    assert capsys.readouterr().out.startswith("[ok] membership\n    WD_MEMBERSHIP_ENABLED: 0")
    assert [r.name for r in diag.run_checks(settings, "all")] == ["db", "claude", "smtp", "providers", "membership"]

    env = {**test_env, "WD_MEMBERSHIP_ENABLED": "1", "WD_MEMBER_LISTEN_SOURCES": "today,known", "WD_MEMBER_LISTEN_PREVIEW": "5", "WD_AUDIO_PROVIDER": "say"}
    gifts = diag.check_membership(Settings.from_env(env))
    assert gifts.ok and gifts.lines[0] == "WD_MEMBERSHIP_ENABLED: 1" and "today, known" in gifts.lines[1] and "preview: 5 words" in gifts.lines[1]
    assert gifts.lines[4].startswith("before a price is set (informational): audio_licence: the pronunciation provider is say")  # what a price would still need

    selling = Settings.from_env({**env, "WD_MEMBER_PLANS": "90:38,30:15", "WD_MEMBER_CONTACT": "微信 wd-admin"})
    failed = diag.check_membership(selling)
    assert not failed.ok and failed.lines[2] == "plans: 30 days ¥15, 90 days ¥38 (WD_MEMBER_PLANS; a price may be shown for at most 93 days, WD_MEMBER_PLAN_MAX_DAYS)"
    assert failed.lines[3] == "contact: set (WD_MEMBER_CONTACT)" and "微信" not in "\n".join(failed.lines)
    assert [line.split(":")[0] for line in failed.lines[4:]] == ["audio_licence"] == membership.selling_warnings(selling)
    both = replace(selling, ai_provider="split", ai_fallback_kind="openai_http", ai_fallback_base_url="https://llm.example/v1", ai_fallback_model="free-flash", ai_fallback_api_key="k")
    failed = diag.check_membership(both)
    assert not failed.ok and [line.split(":")[0] for line in failed.lines[4:]] == ["audio_licence", "model_licence"] and "free-flash" in failed.lines[5]
    assert diag.check_membership(replace(both, audio_provider="bailian", ai_fallback_price_json='{"input": 0.2, "output": 0.8}')).ok  # licensed voice, paid model
    # a price with the feature still off: not an offer yet, so no failure — but the check says what switching on would do
    dark = diag.check_membership(replace(selling, membership_enabled=False))
    assert dark.ok and dark.lines[4].startswith("once WD_MEMBERSHIP_ENABLED=1 this check FAILS (informational): audio_licence")

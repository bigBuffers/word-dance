"""0023_membership.sql (会员, wd/membership.py): three tables and their indexes, nothing else — additive like 0022, statement shape
pinned; existing rows of every other table are untouched, the one CHECK holds, `kind` has no CHECK list and the ON DELETE rules
leave only the code row of these tables behind a deleted account (redeemed_by NULL; the ``system_events`` audit rows stay too —
tests/integration/test_membership_api.py)."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import pytest

from wd import db

ALLOWED_PREFIXES = ("CREATE TABLE ", "CREATE INDEX ")
TABLES_0023 = {"memberships", "member_codes", "member_events"}
INDEXES_0023 = {"ix_member_codes_created", "ix_member_codes_created_by", "ix_member_codes_redeemed_by", "ix_member_events_user", "ix_member_events_code", "ix_member_events_actor"}
COLUMNS_0023 = {
    "memberships": ["user_id", "member_until", "created_at", "updated_at"],
    "member_codes": ["id", "code_hash", "tail", "days", "note", "created_by", "created_at", "expires_at", "redeemed_by", "redeemed_at", "voided_at"],
    "member_events": ["id", "user_id", "kind", "days", "until_before", "until_after", "code_id", "actor_user_id", "adult_declared", "declaration", "ip", "note", "created_at"],
}
T0, T1 = "2026-12-02T01:00:00Z", "2026-12-02T02:00:00Z"


def test_0023_is_additive_and_only_creates_tables_and_indexes():
    file = next(f for f in db.list_migration_files() if f.version == 23)
    assert file.path.name == "0023_membership.sql"
    text = file.path.read_text(encoding="utf-8")
    body = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("--"))
    assert "--" not in body  # the column notes live in the header: no inline comment in the body
    statements = [" ".join(s.split()) for s in body.split(";") if s.strip()]
    assert len(statements) == 9 and all(s.startswith(ALLOWED_PREFIXES) for s in statements)
    assert sum(s.startswith("CREATE TABLE ") for s in statements) == 3
    assert "CHECK (kind" not in body and body.count("CHECK") == 1  # member_events.kind takes 'order' later without a rebuild (0018's lesson)


def test_0023_adds_three_tables_keeps_rows_and_cascades(settings, tmp_path: Path):
    older = tmp_path / "older"
    older.mkdir()
    for f in db.list_migration_files():
        if f.version < 23:
            shutil.copy(f.path, older / f.path.name)
    c = db.connect(settings.db_path)
    try:
        assert db.run_migrations(c, migrations_dir=older).applied[-1][0] == 22
        with db.tx(c):
            c.execute("INSERT INTO users(id, username, password_hash) VALUES (1, 'root', 'x'), (2, 'mum', 'x'), (3, 'kid', 'x')")
            c.execute("UPDATE users SET role = 'admin' WHERE id = 1")
            c.execute("UPDATE users SET guardian_user_id = 2 WHERE id = 3")
            c.execute("INSERT INTO user_settings(user_id) VALUES (2)")
        before_tables = set(db.table_names(c))
        before = {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("users", "user_settings", "sessions", "invite_codes", "system_events")}
        assert db.run_migrations(c).applied[0] == (23, "membership")  # a later additive file rides along
        assert set(db.table_names(c)) >= before_tables | TABLES_0023 and db.view_names(c) == ["v_bank"]
        assert before == {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in before}
        for table, columns in COLUMNS_0023.items():
            assert [r["name"] for r in c.execute(f"PRAGMA table_info({table})")] == columns, table
            assert c.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0  # no data step
        assert {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name IN ('memberships', 'member_codes', 'member_events') AND name NOT LIKE 'sqlite_%'")} == INDEXES_0023

        with db.tx(c):
            c.execute("INSERT INTO member_codes(id, code_hash, tail, days, created_by, created_at) VALUES (1, 'h1', 'AAAA', 30, 1, ?)", (T0,))
            c.execute("INSERT INTO member_codes(id, code_hash, tail, days, created_by, created_at, redeemed_by, redeemed_at) VALUES (2, 'h2', 'BBBB', 3660, 1, ?, 2, ?)", (T0, T1))
            c.execute("INSERT INTO memberships(user_id, member_until, created_at, updated_at) VALUES (2, '2027-01-01T16:00:00Z', ?, ?)", (T1, T1))
            c.execute(
                "INSERT INTO member_events(id, user_id, kind, days, until_before, until_after, code_id, adult_declared, declaration, ip, created_at) "
                "VALUES (1, 2, 'code', 3660, NULL, '2027-01-01T16:00:00Z', 2, 1, 'adult-guardian-v1', '203.0.113.9', ?)",
                (T1,),
            )
            # `kind` has no CHECK list: tomorrow's 'order' is storable today; a negative admin adjustment too
            c.execute("INSERT INTO member_events(id, user_id, kind, days, until_before, until_after, actor_user_id, created_at) VALUES (2, 2, 'order', -5, '2027-01-01T16:00:00Z', '2026-12-27T16:00:00Z', 1, ?)", (T1,))
        defaults = c.execute("SELECT note, expires_at, redeemed_by, redeemed_at, voided_at FROM member_codes WHERE id = 1").fetchone()
        assert tuple(defaults) == ("", None, None, None, None)
        assert tuple(c.execute("SELECT adult_declared, declaration, ip, note, code_id FROM member_events WHERE id = 2").fetchone()) == (0, "", None, "", None)
        for bad in (
            "INSERT INTO member_codes(code_hash, tail, days, created_at) VALUES ('h3', 'CCCC', 0, 'x')",  # days 1..3660
            "INSERT INTO member_codes(code_hash, tail, days, created_at) VALUES ('h3', 'CCCC', 3661, 'x')",
            "INSERT INTO member_codes(code_hash, tail, days, created_at) VALUES ('h1', 'CCCC', 30, 'x')",  # code_hash UNIQUE
            "INSERT INTO member_codes(code_hash, tail, days, created_at, created_by) VALUES ('h3', 'CCCC', 30, 'x', 99)",  # FK
            "INSERT INTO memberships(user_id, member_until, created_at, updated_at) VALUES (2, 'x', 'x', 'x')",  # one row per account
            "INSERT INTO memberships(user_id, member_until, created_at, updated_at) VALUES (99, 'x', 'x', 'x')",
            "INSERT INTO member_events(user_id, kind, days, until_after, created_at) VALUES (99, 'admin', 1, 'x', 'x')",
            "INSERT INTO member_events(user_id, kind, days, until_after, created_at, code_id) VALUES (2, 'code', 1, 'x', 'x', 99)",
            "INSERT INTO member_events(user_id, kind, days, created_at) VALUES (2, 'admin', 1, 'x')",  # until_after NOT NULL
        ):
            with pytest.raises(sqlite3.IntegrityError):
                c.execute(bad)

        # the redeemer's account is deleted: the membership and its record go with it, the code stays consumed (redeemed_at) without a name
        with db.tx(c):
            c.execute("UPDATE users SET guardian_user_id = NULL WHERE id = 3")  # users.guardian_user_id is ON DELETE RESTRICT (0018)
            c.execute("DELETE FROM users WHERE id = 2")
        assert c.execute("SELECT COUNT(*) FROM memberships").fetchone()[0] == 0 and c.execute("SELECT COUNT(*) FROM member_events").fetchone()[0] == 0
        assert tuple(c.execute("SELECT redeemed_by, redeemed_at, created_by FROM member_codes WHERE id = 2").fetchone()) == (None, T1, 1)
        # the admin who made the codes is deleted: the codes stay, without their maker
        with db.tx(c):
            c.execute("INSERT INTO memberships(user_id, member_until, created_at, updated_at) VALUES (3, '2027-01-01T16:00:00Z', ?, ?)", (T1, T1))
            c.execute("INSERT INTO member_events(id, user_id, kind, days, until_after, code_id, actor_user_id, created_at) VALUES (3, 3, 'admin', 30, '2027-01-01T16:00:00Z', 1, 1, ?)", (T1,))
            c.execute("DELETE FROM users WHERE id = 1")
        assert [tuple(r) for r in c.execute("SELECT id, created_by FROM member_codes ORDER BY id")] == [(1, None), (2, None)]
        assert tuple(c.execute("SELECT actor_user_id, code_id FROM member_events WHERE id = 3").fetchone()) == (None, 1)
        # a deleted code leaves the record without its code
        with db.tx(c):
            c.execute("DELETE FROM member_codes WHERE id = 1")
        assert c.execute("SELECT code_id FROM member_events WHERE id = 3").fetchone()[0] is None
        assert db.run_migrations(c).applied == []  # idempotent: a second run has nothing to do
    finally:
        c.close()

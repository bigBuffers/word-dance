-- 0023_membership.sql — 会员 (wd/membership.py, API.md 135–141; dark until WD_MEMBERSHIP_ENABLED=1): an account is a member until a
-- UTC instant; a 兑换码 (made by the admin, single use, a number of days) or an admin adjustment extends it.
--
-- memberships    one row per account that ever had a membership of its OWN (a child inherits its guardian's at read time and has
--                no row for that; an admin needs none). member_until = UTC ISO (clock.to_iso), in force while now < member_until.
--                membership.grant is the only writer.
-- member_codes   one 兑换码. code_hash = sha256 of the canonical dashed code XXXX-XXXX-XXXX-XXXX (the invite_codes scheme, 80-bit
--                codes — the plaintext is shown once and stored nowhere); tail = its last 4 characters, for the admin list.
--                redeemed_at (not redeemed_by) is the consumption marker: redeemed_by goes NULL when the redeemer's account is
--                deleted and the code stays consumed. voided_at = taken back by the admin before it was used. expires_at NULL =
--                never expires.
-- member_events  the record (开通记录) of every change to a memberships row, one row per grant. kind = 'code' | 'admin' today and
--                'order' later — NO CHECK list on purpose (0018's lesson: a new value would need a table rebuild). days is negative
--                for an admin deduction; until_before NULL = the account had no row. adult_declared + declaration (a wording
--                version tag, 'adult-guardian-v1') + ip (the source address as the server saw the request — the proxy's when one
--                is in front) are the consent record of a redemption.
--
-- Additive only (the 0015 / 0021 / 0022 precedent): three CREATE TABLEs and their indexes, no existing table touched, no data
-- step — safe under a plain restart. ON DELETE: memberships and member_events go with the account (CASCADE); what stays is the
-- code row (redeemed_at, days, note — created_by / redeemed_by / code_id / actor_user_id SET NULL) and, outside these tables, the
-- system_events audit rows member_redeemed / member_adjusted (account id, code id, days, time: never pruned, and a later account
-- can reuse the id). Rollback = `git checkout` alone: the old code never reads the tables.
CREATE TABLE memberships (
  user_id      INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  member_until TEXT    NOT NULL,
  created_at   TEXT    NOT NULL,
  updated_at   TEXT    NOT NULL
);

CREATE TABLE member_codes (
  id          INTEGER PRIMARY KEY,
  code_hash   TEXT    NOT NULL UNIQUE,
  tail        TEXT    NOT NULL,
  days        INTEGER NOT NULL CHECK (days BETWEEN 1 AND 3660),
  note        TEXT    NOT NULL DEFAULT '',
  created_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
  created_at  TEXT    NOT NULL,
  expires_at  TEXT,
  redeemed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
  redeemed_at TEXT,
  voided_at   TEXT
);
CREATE INDEX ix_member_codes_created     ON member_codes(created_at DESC, id DESC);
CREATE INDEX ix_member_codes_created_by  ON member_codes(created_by);
CREATE INDEX ix_member_codes_redeemed_by ON member_codes(redeemed_by);

CREATE TABLE member_events (
  id             INTEGER PRIMARY KEY,
  user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  kind           TEXT    NOT NULL,
  days           INTEGER NOT NULL,
  until_before   TEXT,
  until_after    TEXT    NOT NULL,
  code_id        INTEGER REFERENCES member_codes(id) ON DELETE SET NULL,
  actor_user_id  INTEGER REFERENCES users(id) ON DELETE SET NULL,
  adult_declared INTEGER NOT NULL DEFAULT 0,
  declaration    TEXT    NOT NULL DEFAULT '',
  ip             TEXT,
  note           TEXT    NOT NULL DEFAULT '',
  created_at     TEXT    NOT NULL
);
CREATE INDEX ix_member_events_user  ON member_events(user_id, id DESC);
CREATE INDEX ix_member_events_code  ON member_events(code_id);
CREATE INDEX ix_member_events_actor ON member_events(actor_user_id);

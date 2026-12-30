"""会员 (membership) — the single owner of the entitlement rules (slice M-1; API.md 135–141, §9.1 ``Membership`` / ``locked``;
DEPLOY §4 ``WD_MEMBERSHIP_ENABLED`` / ``WD_MEMBER_*``; migration 0023).

An account is a **member** until a UTC instant. Membership is extended by redeeming a 兑换码 (made by the admin, single use, a
number of days) or by an admin adjustment; a child account (``users.guardian_user_id``) is a member whenever its guardian is, and
an admin always is. Everything ships dark: with ``WD_MEMBERSHIP_ENABLED=0`` (the default) nothing a learner sees changes.

* **Standing** — :func:`standing` answers "is this account a member now, until when, through what": the admin role, the account's
  own ``memberships`` row, or — for a child — its guardian's, read at call time from ``users.guardian_user_id`` (never from the
  session actor, never copied: a claim or an emancipation takes effect with the next request). One membership covers the guardian
  and every child of it (at most ``family.MAX_CHILDREN``); that is the intended family meaning. In force means ``now < until``.
* **Grants** — :func:`grant` is the ONLY writer of ``memberships`` and appends the ``member_events`` row of every change (开通记录,
  and for a redemption the consent record: the adult / guardian declaration, its wording version and the source address). Days
  are calendar days in the account's timezone, counted from the end of the local day that holds the later of now and the
  account's own end, so an end is always the start of a local day and the page can say 「有效期至 X（含当天）」. Payment adapters
  will call the same function later (the seam).
* **兑换码** — ``XXXX-XXXX-XXXX-XXXX`` over ``security.INVITE_ALPHABET`` (80 bits), stored as the sha256 of the canonical dashed
  spelling (the ``invite_codes`` scheme) with the last four characters for the admin list; :func:`normalise_code` reads lower case,
  missing dashes, spaces and full-width characters. :func:`redeem` consumes a code and grants its days in one transaction — a
  single ``UPDATE … RETURNING`` decides a race, ``redeemed_at`` is the consumption marker; :func:`void_code` takes an unused one
  back. :func:`may_redeem` says who may redeem at all: a declared adult that is neither a child account nor an admin.
* **The 磨耳朵 gate** — the first feature behind membership, and the only enforcement point (``GET /media/audio`` cannot tell 磨耳朵
  from a study card): the two playlist routes (API.md 123 ``GET /api/today/playlist``, 133 ``GET /api/bank/playlist``) answer
  ``cut(payload, listen_preview(conn, cfg, me, source, now))``. :func:`listen_preview` says how many words of a source this viewer
  gets (None = the whole list: the feature is off, the source is not in ``WD_MEMBER_LISTEN_SOURCES``, or the viewer is a member)
  and :func:`cut` applies it — it is the ONLY producer of the ``locked`` key of ``ListenPlaylist`` / ``BankPlaylist``, which is
  required in both models, so a route that forgets it fails response validation. The services (``services/listen.py``) know
  nothing of membership. It is a product gate, not data secrecy: the same words stay readable through ``GET /api/bank``.
* **Selling** — a price in ``WD_MEMBER_PLANS`` is an offer for sale; :func:`selling_warnings` names what is not in place for one
  (the licence of the pronunciation voice, the terms of the learner-side model) — shown to the admin (``Membership.warnings``) and
  by ``wd check membership``.
* **CLI** — ``wd member-codes`` and ``wd member-grant`` (DEPLOY §9, ops.md), both usable while the feature is off.

Codes never reach a log line or a ``system_events`` detail (ids only). This module never imports a router module.
"""

from __future__ import annotations

import argparse
import logging
import sqlite3
import sys
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Mapping

from . import db, security
from .ai.common import system_event
from .clock import SYSTEM_CLOCK, day_start, is_valid_timezone, parse_iso, to_iso, zone
from .config import ConfigError, Settings
from .errors import ApiError

log = logging.getLogger("wd.membership")

MEMBERSHIP_FROM_VERSION = 23  # schema version carrying memberships / member_codes / member_events (0023_membership.sql)
CODE_LEN = security.INVITE_GROUPS * security.INVITE_GROUP_LEN  # 16 characters of security.INVITE_ALPHABET, written 4-4-4-4
MAX_DAYS = 3660  # one code, one adjustment (member_codes.days CHECK) — and how far ahead of now a membership may end
MAX_CODES_PER_CALL = 100  # endpoint 138, `wd member-codes --count`
CODE_NOTE_MAX_CHARS = 100  # member_codes.note (schemas.AdminMemberCodesCreateRequest)
EVENT_NOTE_MAX_CHARS = 200  # member_events.note (schemas.AdminMemberAdjustRequest)
EVENTS_SHOWN = 50  # Membership.events: the newest rows of the account's own record
DECLARATION = "adult-guardian-v1"  # the wording a redeemer ticks: 「我已年满 18 周岁；为孩子开通的，我是孩子的监护人」 (member_events.declaration)
REDEEM_FAIL_LIMIT, REDEEM_FAIL_WINDOW_S = 10, 3600  # endpoint 136, failures only: member_redeem:user:<id>
MEMBER_CAP_ZH = f"会员有效期最多到 {MAX_DAYS} 天以后"  # details.fields.days when a grant would end later than that
GIFT_ONLY_ZH = "超过 {days} 天的码只用于赠送，不要出售"  # `wd member-codes --days` above WD_MEMBER_PLAN_MAX_DAYS (stderr)

NEUTRAL: dict[str, Any] = {  # the Membership DTO while the feature is off (API.md 135)
    "enabled": False,
    "member": False,
    "until": None,
    "via": None,
    "can_redeem": False,
    "blocked": None,
    "listen_sources": [],
    "listen_preview": 0,
    "plans": [],
    "contact": "",
    "events": [],
    "warnings": [],
}


# --------------------------------------------------------------------------------------------- codes
def normalise_code(raw: Any) -> str:
    """The canonical spelling ``XXXX-XXXX-XXXX-XXXX`` of a 兑换码 as typed, or ``''`` when it cannot be one: NFKC (full-width letters,
    digits and dashes), upper case, only the characters of ``security.INVITE_ALPHABET`` kept (dashes, spaces and anything else
    drop out), exactly 16 of them left. So lower case, no dashes, spaces in between and full-width input all redeem."""
    if not isinstance(raw, str):
        return ""
    kept = "".join(ch for ch in unicodedata.normalize("NFKC", raw).upper() if ch in security.INVITE_ALPHABET)
    if len(kept) != CODE_LEN:
        return ""
    return "-".join(kept[i : i + security.INVITE_GROUP_LEN] for i in range(0, CODE_LEN, security.INVITE_GROUP_LEN))


def code_expiry(now: datetime, expires_in_days: int | None) -> str | None:
    """``member_codes.expires_at`` of a code made at ``now``: None = it never expires."""
    return to_iso(now + timedelta(days=expires_in_days)) if expires_in_days else None


def create_codes(conn: sqlite3.Connection, *, count: int, days: int, note: str | None, expires_in_days: int | None, created_by: int | None, now: datetime) -> list[tuple[int, str]]:
    """Make ``count`` single-use codes worth ``days`` days each; returns ``(id, code)`` pairs in creation order. The plaintext is
    returned this once: only its hash and its last four characters are stored, and it must never be logged. A code whose hash is
    already in the table is thrown away and drawn again. Runs in the caller's transaction."""
    if not 1 <= count <= MAX_CODES_PER_CALL or not 1 <= days <= MAX_DAYS:
        raise ValueError(f"create_codes: count 1..{MAX_CODES_PER_CALL} and days 1..{MAX_DAYS}, got {count} / {days}")
    now_iso = to_iso(now)
    expires_at = code_expiry(now, expires_in_days)
    made: list[tuple[int, str]] = []
    with db.maybe_tx(conn):
        while len(made) < count:
            code = security.generate_invite_code()
            code_hash = security.hash_invite_code(code)
            if conn.execute("SELECT 1 FROM member_codes WHERE code_hash = ?", (code_hash,)).fetchone() is not None:
                continue
            cur = conn.execute(
                "INSERT INTO member_codes(code_hash, tail, days, note, created_by, created_at, expires_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (code_hash, code[-4:], days, (note or "").strip(), created_by, now_iso, expires_at),
            )
            made.append((int(cur.lastrowid), code))
    return made


def code_status(row: Mapping[str, Any], now_iso: str) -> str:
    """``schemas.MemberCodeStatus`` of a ``member_codes`` row: redeemed > voided > expired > unused."""
    if row["redeemed_at"] is not None:
        return "redeemed"
    if row["voided_at"] is not None:
        return "voided"
    if row["expires_at"] is not None and str(row["expires_at"]) <= now_iso:
        return "expired"
    return "unused"


CODE_SQL = "SELECT c.*, u.username AS redeemed_username FROM member_codes c LEFT JOIN users u ON u.id = c.redeemed_by"
# the WHERE clause of each status of endpoint 137, in the precedence of code_status (`:now` = the ISO instant)
CODE_STATUS_SQL: dict[str, str] = {
    "all": "1=1",
    "redeemed": "c.redeemed_at IS NOT NULL",
    "voided": "c.redeemed_at IS NULL AND c.voided_at IS NOT NULL",
    "expired": "c.redeemed_at IS NULL AND c.voided_at IS NULL AND c.expires_at IS NOT NULL AND c.expires_at <= :now",
    "unused": "c.redeemed_at IS NULL AND c.voided_at IS NULL AND (c.expires_at IS NULL OR c.expires_at > :now)",
}


def code_dto(row: Mapping[str, Any], now_iso: str) -> dict[str, Any]:
    """API.md §9 ``AdminMemberCode`` from a :data:`CODE_SQL` row — never the code itself, which is not stored."""
    return {
        "id": int(row["id"]),
        "tail": row["tail"],
        "days": int(row["days"]),
        "note": row["note"] or "",
        "status": code_status(row, now_iso),
        "created_at": row["created_at"],
        "expires_at": row["expires_at"],
        "redeemed_at": row["redeemed_at"],
        "redeemed_by": int(row["redeemed_by"]) if row["redeemed_by"] is not None else None,
        "redeemed_username": row["redeemed_username"],
        "voided_at": row["voided_at"],
    }


def list_codes(conn: sqlite3.Connection, *, status: str, page: int, page_size: int, now: datetime) -> dict[str, Any]:
    """Endpoint 137: a page of codes, newest first, optionally of one status."""
    where = CODE_STATUS_SQL[status]
    params = {"now": to_iso(now), "limit": page_size, "offset": (page - 1) * page_size}
    total = int(conn.execute(f"SELECT COUNT(*) FROM member_codes c WHERE {where}", params).fetchone()[0])  # named parameters: the ones a clause does not use are ignored
    rows = conn.execute(f"{CODE_SQL} WHERE {where} ORDER BY c.created_at DESC, c.id DESC LIMIT :limit OFFSET :offset", params).fetchall()
    return {"items": [code_dto(r, params["now"]) for r in rows], "page": page, "page_size": page_size, "total": total}


def void_code(conn: sqlite3.Connection, code_id: int, now: datetime) -> dict[str, Any]:
    """Endpoint 139, inside the caller's transaction: take an unused code back (an expired unused one too) and return its
    ``AdminMemberCode``. 404 ``not_found`` for an unknown id, 409 ``invalid_transition`` for a redeemed or already voided one. The
    single guarded UPDATE is what decides a race with a redemption: exactly one of the two changes the row."""
    now_iso = to_iso(now)
    # RETURNING: always fetch every row and never read rowcount (0 before the fetch; an unfetched cursor makes the COMMIT fail)
    changed = conn.execute("UPDATE member_codes SET voided_at = ? WHERE id = ? AND redeemed_at IS NULL AND voided_at IS NULL RETURNING id", (now_iso, code_id)).fetchall()
    row = conn.execute(f"{CODE_SQL} WHERE c.id = ?", (code_id,)).fetchone()
    if row is None:
        raise ApiError("not_found", details={"code_id": code_id})
    if not changed:
        raise ApiError("invalid_transition", details={"reason": "redeemed" if row["redeemed_at"] is not None else "voided"})
    return code_dto(row, now_iso)


# ------------------------------------------------------------------------------------------ standing
@dataclass(frozen=True)
class Standing:
    """Whether an account is a member at an instant. ``member`` true: ``until`` is the end (None = no end: an admin, the child of
    an admin) and ``via`` where it comes from — ``self`` / ``guardian`` / ``admin`` (``schemas.MemberVia``). ``member`` false:
    ``until`` is when the account's OWN membership ran out (None = it never had one) and ``via`` is None."""

    member: bool
    until: datetime | None
    via: str | None


def own_until(conn: sqlite3.Connection, user_id: int) -> datetime | None:
    """``memberships.member_until`` of the account's own row, or None without one."""
    row = conn.execute("SELECT member_until FROM memberships WHERE user_id = ?", (user_id,)).fetchone()
    return parse_iso(str(row[0])) if row is not None else None


def standing(conn: sqlite3.Connection, user: Mapping[str, Any], now: datetime) -> Standing:
    """The standing of ``user`` (a ``users`` row: ``id``, ``role``, ``guardian_user_id``) at ``now``.

    An admin is always a member. Otherwise the account's own membership and — for a child account — the inherited one count: the
    guardian's own ``member_until``, or "no end" when the guardian is an admin. The guardian's ``is_active`` is NOT looked at (paid
    time is paid time). In force means ``now < until``; with both in force the later end is reported, ``via`` ``self`` when the own
    one ends no earlier than the inherited one."""
    if user["role"] == "admin":
        return Standing(True, None, "admin")
    own = own_until(conn, int(user["id"]))
    own_on = own is not None and now < own
    inherited: datetime | None = None
    endless = False
    guardian_id = user.get("guardian_user_id")
    if guardian_id is not None:
        row = conn.execute("SELECT u.role, m.member_until FROM users u LEFT JOIN memberships m ON m.user_id = u.id WHERE u.id = ?", (int(guardian_id),)).fetchone()
        if row is not None:
            endless = row["role"] == "admin"
            inherited = parse_iso(str(row["member_until"])) if row["member_until"] is not None else None
    if endless:
        return Standing(True, None, "guardian")
    inherited_on = inherited is not None and now < inherited
    if own_on and (not inherited_on or own >= inherited):
        return Standing(True, own, "self")
    if inherited_on:
        return Standing(True, inherited, "guardian")
    return Standing(False, own, None)


def account_timezone(conn: sqlite3.Connection, user_id: int) -> str:
    """``user_settings.timezone`` of the account, the default zone when it has no settings row or an unknown name."""
    row = conn.execute("SELECT timezone FROM user_settings WHERE user_id = ?", (user_id,)).fetchone()
    tz = str(row[0]) if row is not None and row[0] else security.DEFAULT_TIMEZONE
    return tz if is_valid_timezone(tz) else security.DEFAULT_TIMEZONE


def end_of_local_day(instant: datetime, tz: str) -> datetime:
    """``instant`` rounded UP to the end of its calendar day in ``tz`` — the UTC instant the next local day starts. An instant
    at which a local day starts is the end of the day before and is kept, so stacking N days onto such an end adds N calendar
    days. The boundary is ``clock.day_start`` of the instant's local date, not a clock reading of 00:00: in a zone that switches
    to summer time at local midnight (Africa/Cairo) that day starts at 01:00."""
    local = instant.astimezone(zone(tz))
    if instant == day_start(local.date(), tz):
        return instant
    return day_start(local.date() + timedelta(days=1), tz)


def grant(
    conn: sqlite3.Connection,
    user_id: int,
    days: int,
    *,
    kind: str,
    now: datetime,
    code_id: int | None = None,
    actor_user_id: int | None = None,
    adult_declared: bool = False,
    declaration: str = "",
    ip: str | None = None,
    note: str = "",
) -> datetime:
    """Add ``days`` to — or, negative, take them from — the account's OWN membership and return its new end. The only writer of
    ``memberships``; appends one ``member_events`` row; runs in the caller's transaction. Role and guardian play no part: an admin
    and a child can be adjusted (the row then waits behind what they have anyway).

    ``days > 0``: the days are CALENDAR days in the account's ``user_settings.timezone``. They start at the end of the local day
    (:func:`end_of_local_day`) that holds the later of ``now`` and the current end, and the new end is the start of the local day
    ``days`` dates later: a first grant on day D lasts through D + ``days``, and one stacked onto an end adds exactly ``days``
    calendar days in every zone (N × 24 h − 1 h across a spring-forward, + 1 h across the autumn change). The page shows the day
    before the local date of the end as 「有效期至 X（含当天）」. ``days < 0`` (an admin adjustment): the own membership must be in force,
    else 409 ``invalid_transition``; the end moves back, never before ``now``, and is not rounded. A grant that would end more than
    :data:`MAX_DAYS` days after ``now`` (counted as N × 24 h, before the rounding) is 400 ``validation_error``
    (``details.fields.days``) and writes nothing — raised inside the caller's transaction, so a code being redeemed is not consumed."""
    if days == 0:
        raise ValueError("grant: days must not be 0")
    now_iso = to_iso(now)
    with db.maybe_tx(conn):
        current = own_until(conn, user_id)
        if days > 0:
            base = max(now, current) if current is not None else now
            if base + timedelta(days=days) > now + timedelta(days=MAX_DAYS):
                raise ApiError("validation_error", message_zh=MEMBER_CAP_ZH, details={"fields": {"days": MEMBER_CAP_ZH}})
            tz = account_timezone(conn, user_id)
            anchor = end_of_local_day(base, tz)  # the end of today, or the current end as it stands
            after = day_start(anchor.astimezone(zone(tz)).date() + timedelta(days=days), tz)  # calendar days, not N × 24 h
        else:
            if current is None or not now < current:
                raise ApiError("invalid_transition", details={"reason": "not_member"})
            after = max(now, current + timedelta(days=days))
        before_iso = to_iso(current) if current is not None else None
        after_iso = to_iso(after)
        conn.execute(
            "INSERT INTO memberships(user_id, member_until, created_at, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET member_until = excluded.member_until, updated_at = excluded.updated_at",
            (user_id, after_iso, now_iso, now_iso),
        )
        conn.execute(
            "INSERT INTO member_events(user_id, kind, days, until_before, until_after, code_id, actor_user_id, adult_declared, declaration, ip, note, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, kind, days, before_iso, after_iso, code_id, actor_user_id, 1 if adult_declared else 0, declaration, ip, (note or "").strip(), now_iso),
        )
    return after


def redeem(conn: sqlite3.Connection, user_id: int, canonical_code: str, *, ip: str | None, now: datetime) -> datetime | None:
    """Consume the code ``canonical_code`` (:func:`normalise_code`) for the account and grant its days: the new end, or None when no
    such code can be used — unknown, already redeemed, voided or expired, all the same answer. Must run inside the caller's
    ``db.tx``; it does NOT raise on a miss, so the caller can count the failure after the transaction is over (a count made inside
    would be rolled back with it).

    The ``users`` row is read again first: an account that became a child meanwhile (a concurrent claim) gets 403
    ``guardian_required`` and nothing is consumed. The one guarded UPDATE decides every race — two accounts on one code, a
    redemption against a void: exactly one statement changes the row. A grant refused by the cap raises out of the transaction,
    which rolls the consumption back. Writes the ``member_redeemed`` event (ids only, no address)."""
    row = security.load_user(conn, user_id)
    if row is None:
        raise ApiError("unauthorized")
    if row["guardian_user_id"] is not None:
        raise ApiError("guardian_required")
    now_iso = to_iso(now)
    # RETURNING: always fetch every row and never read rowcount (0 before the fetch; an unfetched cursor makes the COMMIT fail)
    rows = conn.execute(
        "UPDATE member_codes SET redeemed_by = ?, redeemed_at = ? WHERE code_hash = ? AND redeemed_at IS NULL AND voided_at IS NULL "
        "AND (expires_at IS NULL OR expires_at > ?) RETURNING id, days",
        (user_id, now_iso, security.hash_invite_code(canonical_code), now_iso),
    ).fetchall()
    if len(rows) != 1:
        return None
    code_id, days = int(rows[0]["id"]), int(rows[0]["days"])
    end = grant(conn, user_id, days, kind="code", now=now, code_id=code_id, adult_declared=True, declaration=DECLARATION, ip=ip)
    system_event(conn, "member_redeemed", {"user_id": user_id, "code_id": code_id, "days": days}, now=now_iso)
    return end


def may_redeem(user: Mapping[str, Any]) -> str | None:
    """Why the account cannot redeem a code (``schemas.MemberBlocked``), or None when it can — only a declared adult that is
    neither an admin nor a child account: ``admin`` (always a member, a code would be wasted), ``child`` (``guardian_user_id``
    set: its guardian's membership covers it), ``minor`` (``age_band`` ``u14`` / ``14plus``), ``undeclared`` (``age_band`` NULL —
    every password registration starts there, so NULL is not "adult")."""
    if user["role"] == "admin":
        return "admin"
    if user.get("guardian_user_id") is not None:
        return "child"
    band = user.get("age_band")
    if band in ("u14", "14plus"):
        return "minor"
    return None if band == "adult" else "undeclared"


# --------------------------------------------------------------------------------------- the 会员 page
def selling_warnings(cfg: Settings) -> list[str]:
    """What is not in place for selling (``schemas.MemberWarning``), in that order. Non-empty only when the feature is on AND
    ``WD_MEMBER_PLANS`` names a price — a price is an offer for sale; while it is empty the codes are gifts and nothing is asked.

    * ``audio_licence`` — ``Settings.audio_provider_effective`` is anything but ``bailian`` / ``off``: the macOS ``say`` voices are
      licensed for personal, non-commercial use, a ``cache`` host mirrors clips made with them, and the terms of ``youdao`` are
      not published — none of them may speak for a paid service.
    * ``model_licence`` — the learner-side fallback model is in use without a price: ``ai_provider`` is not ``claude_cli`` (in
      ``auto`` / ``split`` / ``openai_http`` learner-triggered jobs can run on the fallback), ``fallback_configured`` holds and
      ``ai_fallback_price_json`` carries no price above 0 (empty, ``{}`` or all zeros = the vendor's free tier, whose terms allow
      non-commercial use only)."""
    if not cfg.membership_enabled or not cfg.member_plans:
        return []
    return selling_gaps(cfg)


def selling_gaps(cfg: Settings) -> list[str]:
    """The two conditions of :func:`selling_warnings` whatever the switch and the price list say — what WOULD be missing if a
    price were set (``wd check membership`` prints it ahead of the decision)."""
    out: list[str] = []
    if cfg.audio_provider_effective not in ("bailian", "off"):
        out.append("audio_licence")
    if cfg.ai_provider != "claude_cli" and cfg.fallback_configured and not _fallback_priced(cfg):
        out.append("model_licence")
    return out


def _fallback_priced(cfg: Settings) -> bool:
    """True when ``WD_AI_FALLBACK_PRICE_JSON`` names a price above 0 (``openai_http.price_table``; late import — the adapter pulls httpx)."""
    from .ai.providers.openai_http import price_table

    return any(v > 0 for v in price_table(cfg).values())


def event_dto(row: Mapping[str, Any]) -> dict[str, Any]:
    """API.md §9 ``MemberEvent`` from a ``member_events`` row; a kind this build does not know (``order`` later) reads ``admin``."""
    kind = str(row["kind"])
    return {"id": int(row["id"]), "at": row["created_at"], "kind": kind if kind in ("code", "admin") else "admin", "days": int(row["days"]), "until": row["until_after"]}


def status_dto(conn: sqlite3.Connection, cfg: Settings, user: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    """API.md §9 ``Membership`` for ``user`` (endpoints 135 / 136). With the feature off: the neutral answer, without a query on
    the membership tables. ``plans`` and ``contact`` go only to an account that can redeem and to an admin — a child, a minor or
    an undeclared account never receives a price; ``warnings`` only to an admin."""
    if not cfg.membership_enabled:
        return {**NEUTRAL, "listen_sources": [], "plans": [], "events": [], "warnings": []}
    st = standing(conn, user, now)
    blocked = may_redeem(user)
    admin = user["role"] == "admin"
    offer = blocked is None or admin
    rows = conn.execute("SELECT id, kind, days, until_after, created_at FROM member_events WHERE user_id = ? ORDER BY id DESC LIMIT ?", (int(user["id"]), EVENTS_SHOWN)).fetchall()
    return {
        "enabled": True,
        "member": st.member,
        "until": to_iso(st.until) if st.until is not None else None,
        "via": st.via,
        "can_redeem": blocked is None,
        "blocked": blocked,
        "listen_sources": list(cfg.member_listen_sources),
        "listen_preview": cfg.member_listen_preview,
        "plans": [{"days": days, "price": price} for days, price in cfg.member_plan_list] if offer else [],
        "contact": cfg.member_contact if offer else "",
        "events": [event_dto(r) for r in rows],
        "warnings": selling_warnings(cfg) if admin else [],
    }


MEMBER_SQL = "SELECT m.user_id, u.username, u.display_name, m.member_until, m.updated_at FROM memberships m JOIN users u ON u.id = m.user_id"


def member_dto(row: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    """API.md §9 ``AdminMember`` from a :data:`MEMBER_SQL` row: the account's own membership, not what it inherits."""
    return {
        "user_id": int(row["user_id"]),
        "username": row["username"],
        "display_name": row["display_name"],
        "member": now < parse_iso(str(row["member_until"])),
        "until": row["member_until"],
        "updated_at": row["updated_at"],
    }


def list_members(conn: sqlite3.Connection, *, page: int, page_size: int, now: datetime) -> dict[str, Any]:
    """Endpoint 140: the accounts with a ``memberships`` row, latest end first."""
    total = int(conn.execute("SELECT COUNT(*) FROM memberships").fetchone()[0])
    rows = conn.execute(f"{MEMBER_SQL} ORDER BY m.member_until DESC, m.user_id LIMIT ? OFFSET ?", (page_size, (page - 1) * page_size)).fetchall()
    return {"items": [member_dto(r, now) for r in rows], "page": page, "page_size": page_size, "total": total}


def member_of(conn: sqlite3.Connection, user_id: int, now: datetime) -> dict[str, Any]:
    """The ``AdminMember`` of one account that has a ``memberships`` row (endpoint 141, after its grant)."""
    row = conn.execute(f"{MEMBER_SQL} WHERE m.user_id = ?", (user_id,)).fetchone()
    if row is None:
        raise ApiError("not_found", details={"user_id": user_id})
    return member_dto(row, now)


# ------------------------------------------------------------------------------------ the 磨耳朵 gate
def listen_preview(conn: sqlite3.Connection, cfg: Settings, user: Mapping[str, Any], source: str, now: datetime) -> int | None:
    """How many words of the 磨耳朵 list ``source`` (``today`` / ``learning`` / ``known`` — ``schemas.ListenSource``) the account
    ``user`` (the ``current_user`` row) gets at ``now``: None = the whole list, else ``WD_MEMBER_LISTEN_PREVIEW``.

    None when the feature is off — decided before anything else, without a query —, when the source is not one of
    ``WD_MEMBER_LISTEN_SOURCES`` (today's list by default), or when the account is a member (:func:`standing`)."""
    if not cfg.membership_enabled:
        return None
    if source not in cfg.member_listen_sources:
        return None
    if standing(conn, user, now).member:
        return None
    return cfg.member_listen_preview


def cut(payload: dict[str, Any], limit: int | None) -> dict[str, Any]:
    """A playlist payload (``listen.playlist`` / ``listen.bank_playlist``) with its ``locked`` key — the number of items withheld —
    as the last one; the payload itself is left as it was. The ONLY producer of ``locked``.

    ``limit`` None (:func:`listen_preview`: the whole list) → every item, ``locked`` 0. Otherwise the items are walked in order: one
    with a truthy ``assigned`` key is always kept and does not use up the preview — words a teacher or guardian assigned are never
    withheld (布置词汇; only today's list has them) — and the others are kept while fewer than ``limit`` of them have been; ``locked``
    is the number dropped. Bank items have no ``assigned`` key, so there it is the plain first ``limit``; ``total`` is not touched
    (``len(items) + locked == total``)."""
    if limit is None:
        return {**payload, "locked": 0}
    items = payload["items"]
    kept: list[Any] = []
    used = 0
    for item in items:
        if item.get("assigned"):
            kept.append(item)
        elif used < limit:
            kept.append(item)
            used += 1
    return {**payload, "items": kept, "locked": len(items) - len(kept)}


# ----------------------------------------------------------------------------------------------- CLI
def _cli_open(command: str) -> tuple[Settings, sqlite3.Connection] | int:
    """The settings and a connection for ``wd <command>``, or the exit code: 2 for a configuration error, 1 — one line, no
    traceback, the learn-order / images-import precedent — when the database is missing or older than migration 0023."""
    try:
        cfg = Settings.from_env()
    except ConfigError as e:
        print(f"wd: configuration error: {e}", file=sys.stderr)
        return 2
    if not cfg.db_path.is_file():
        print(f"wd {command}: database {cfg.db_path} does not exist (run `wd migrate`)", file=sys.stderr)
        return 1
    conn = db.connect(cfg.db_path)
    version = db.current_version(conn)
    if version < MEMBERSHIP_FROM_VERSION:
        conn.close()
        print(f"wd {command}: schema version {version} has no memberships (migration {MEMBERSHIP_FROM_VERSION:04d}) — run `wd migrate` first", file=sys.stderr)
        return 1
    return cfg, conn


def cmd_member_codes(args: argparse.Namespace) -> int:
    """``wd member-codes --days D [--count N] [--note S] [--expires-in-days X]``: make 兑换码 and print them alone on stdout, one per
    line — they are shown this once; everything else goes to stderr. Works while the feature is off (codes can be prepared
    ahead: a code starts counting when it is redeemed). Exit 0 made, 1 the database is not ready, 2 usage."""
    if not 1 <= args.days <= MAX_DAYS:
        print(f"wd member-codes: --days must be between 1 and {MAX_DAYS}", file=sys.stderr)
        return 2
    if not 1 <= args.count <= MAX_CODES_PER_CALL:
        print(f"wd member-codes: --count must be between 1 and {MAX_CODES_PER_CALL}", file=sys.stderr)
        return 2
    if args.expires_in_days is not None and not 1 <= args.expires_in_days <= MAX_DAYS:
        print(f"wd member-codes: --expires-in-days must be between 1 and {MAX_DAYS}", file=sys.stderr)
        return 2
    note = (args.note or "").strip()
    if len(note) > CODE_NOTE_MAX_CHARS:
        print(f"wd member-codes: --note takes at most {CODE_NOTE_MAX_CHARS} characters", file=sys.stderr)
        return 2
    opened = _cli_open("member-codes")
    if isinstance(opened, int):
        return opened
    cfg, conn = opened
    try:
        now = SYSTEM_CLOCK.now_utc()
        with db.tx(conn):
            made = create_codes(conn, count=args.count, days=args.days, note=note, expires_in_days=args.expires_in_days, created_by=None, now=now)
            system_event(conn, "member_codes_created", {"count": len(made), "days": args.days, "code_ids": [code_id for code_id, _ in made], "by": None}, now=to_iso(now))
        for _, code in made:
            print(code)  # stdout carries only the codes (shown once); metadata goes to stderr
        print(f"{len(made)} code(s) created: {args.days} days each, expires {code_expiry(now, args.expires_in_days) or 'never'}", file=sys.stderr)
        if args.days > cfg.member_plan_max_days:
            print(GIFT_ONLY_ZH.format(days=cfg.member_plan_max_days), file=sys.stderr)
        if not cfg.membership_enabled:
            print("note: WD_MEMBERSHIP_ENABLED=0 — the codes cannot be redeemed until the feature is switched on", file=sys.stderr)
        return 0
    finally:
        conn.close()


def cmd_member_grant(args: argparse.Namespace) -> int:
    """``wd member-grant USERNAME --days D [--note S]``: add D days to — or, negative, take them from — the account's own
    membership (the admin adjustment of endpoint 141, without an actor) and print the new end. Works while the feature is off, but
    the days start counting at once. Exit 0 done, 1 no such user / the database is not ready / the grant was refused, 2 usage."""
    if args.days == 0 or not -MAX_DAYS <= args.days <= MAX_DAYS:
        print(f"wd member-grant: --days must be between -{MAX_DAYS} and {MAX_DAYS} and not 0", file=sys.stderr)
        return 2
    note = (args.note or "").strip()
    if len(note) > EVENT_NOTE_MAX_CHARS:
        print(f"wd member-grant: --note takes at most {EVENT_NOTE_MAX_CHARS} characters", file=sys.stderr)
        return 2
    opened = _cli_open("member-grant")
    if isinstance(opened, int):
        return opened
    cfg, conn = opened
    try:
        user = security.load_user_by_name(conn, args.username)
        if user is None:
            print(f"wd member-grant: no such user {args.username!r}", file=sys.stderr)
            return 1
        now = SYSTEM_CLOCK.now_utc()
        try:
            with db.tx(conn):
                end = grant(conn, int(user["id"]), args.days, kind="admin", now=now, note=note)
                system_event(conn, "member_adjusted", {"user_id": int(user["id"]), "days": args.days, "by": None}, now=to_iso(now))
        except ApiError as e:
            reason = "the account has no membership in force to take days from" if e.code == "invalid_transition" else f"the membership would end more than {MAX_DAYS} days from now"
            print(f"wd member-grant: refused ({e.code}): {reason}", file=sys.stderr)
            return 1
        print(to_iso(end))
        print(f"{user['username']}: {args.days:+d} days, membership until {to_iso(end)}", file=sys.stderr)
        if not cfg.membership_enabled:
            print("note: WD_MEMBERSHIP_ENABLED=0 — granted days start counting at once, before anything is gated; hand out codes instead (`wd member-codes`): a code starts counting when it is redeemed", file=sys.stderr)
        return 0
    finally:
        conn.close()


def register_cli(sub: argparse._SubParsersAction) -> None:
    """``wd member-codes | member-grant`` (DEPLOY §9, owner ``wd.membership``)."""
    p = sub.add_parser("member-codes", help="create 兑换码 for the 会员 feature (printed once, one per line)")
    p.add_argument("--days", type=int, required=True, help=f"days of membership each code is worth (1–{MAX_DAYS})")
    p.add_argument("--count", type=int, default=1, help=f"how many codes (1–{MAX_CODES_PER_CALL}, default 1)")
    p.add_argument("--note", default="", help="free-text note shown in the admin page")
    p.add_argument("--expires-in-days", type=int, default=None, metavar="X", help="unused codes expire after X days (default: never)")
    p.set_defaults(func=cmd_member_codes)

    p = sub.add_parser("member-grant", help="add days to (or, negative, take days from) an account's own membership")
    p.add_argument("username")
    p.add_argument("--days", type=int, required=True, help=f"days to add; negative takes days away (-{MAX_DAYS}…{MAX_DAYS}, not 0)")
    p.add_argument("--note", default="", help="free-text note kept in the membership record (e.g. refund)")
    p.set_defaults(func=cmd_member_grant)

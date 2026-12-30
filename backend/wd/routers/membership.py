"""会员 routes (API.md 135–141; rules in ``wd/membership.py``): the viewer's standing and the 兑换码 redemption (135, 136 — ``U``), and
the admin's tools — codes (137–139), member accounts (140) and the adjustment of one account (141).

The refusals that do not depend on the body are **dependencies**, because a check written in a handler body runs after the body
is validated: :func:`member_on` (409 ``membership_disabled`` while ``WD_MEMBERSHIP_ENABLED=0``), :func:`redeemer` on top of it
(who may redeem: 403 ``guardian_required`` for a child account, 403 ``adult_required`` for a minor or an undeclared account, 409
``invalid_transition`` for an admin) and :func:`member_admin` (``require_admin`` first, then the switch — a non-admin gets 403
``forbidden`` whatever the switch says). The resulting order is 401 → 403 ``forbidden`` (137–141) → 409 ``membership_disabled`` →
the 403 / 409 of :func:`redeemer` → 400 ``validation_error`` → 429 → 400 ``invalid_member_code``. 135 never fails on the switch.

136 counts **failures only** (``member_redeem:user:<id>``, 10 per hour): the window is read before the lookup and spent after the
transaction is over — a count made inside it would be rolled back with it — and never by a success or by a malformed code (the
format is public). There is no per-IP window: behind the relay, an untrusted proxy or carrier NAT it would lock the whole site,
and the codes are 80 bits. Unknown, used, voided and expired codes get one answer. Every write leaves a ``system_events`` row
(``member_codes_created`` / ``member_code_voided`` / ``member_redeemed`` / ``member_adjusted``, ids only) inside its transaction;
a code never reaches a log line.
"""

from __future__ import annotations

import logging
import sqlite3
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Request

from .. import db, membership, schemas, security
from ..ai.common import system_event
from ..clock import Clock, to_iso
from ..config import Settings
from ..deps import client_ip, current_user, get_clock, get_db, get_settings, require_admin
from ..errors import ApiError

log = logging.getLogger("wd.routers.membership")

router = APIRouter()

# a path id outside SQLite's INTEGER is 400 `validation_error`, not an OverflowError at the bind (500); inside it 0 and -1 stay 404
RowId = Annotated[int, Path(ge=-(2**63), le=2**63 - 1)]


# --------------------------------------------------------------------------------------- dependencies
def member_on(request: Request, user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
    """A logged-in user while the feature is on, else 409 ``membership_disabled``."""
    if not request.app.state.settings.membership_enabled:
        raise ApiError("membership_disabled")
    return user


def redeemer(user: dict[str, Any] = Depends(member_on)) -> dict[str, Any]:
    """An account that may redeem a code (``membership.may_redeem``): a declared adult that is neither a child account nor an admin."""
    blocked = membership.may_redeem(user)
    if blocked == "child":
        raise ApiError("guardian_required")
    if blocked in ("minor", "undeclared"):
        raise ApiError("adult_required", details={"reason": blocked})
    if blocked == "admin":
        raise ApiError("invalid_transition", details={"reason": "admin"})
    return user


def member_admin(request: Request, admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    """An admin while the feature is on: 403 ``forbidden`` for a non-admin first, then 409 ``membership_disabled``."""
    if not request.app.state.settings.membership_enabled:
        raise ApiError("membership_disabled")
    return admin


# ------------------------------------------------------------------------------------------------ 135
@router.get("/api/membership", response_model=schemas.Membership)
def my_membership(me: dict[str, Any] = Depends(current_user), conn: sqlite3.Connection = Depends(get_db), clock: Clock = Depends(get_clock), cfg: Settings = Depends(get_settings)) -> dict[str, Any]:
    return membership.status_dto(conn, cfg, me, clock.now_utc())


# ------------------------------------------------------------------------------------------------ 136
@router.post("/api/membership/redeem", response_model=schemas.Membership)
def redeem(
    body: schemas.MemberRedeemRequest,
    request: Request,
    me: dict[str, Any] = Depends(redeemer),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
) -> dict[str, Any]:
    now = clock.now_utc()
    uid = int(me["id"])
    canonical = membership.normalise_code(body.code)
    if not canonical:
        raise ApiError("invalid_member_code")  # not a code at all: no lookup and not counted — the format is public
    key = f"member_redeem:user:{uid}"
    retry = security.throttle_check(conn, key, limit=membership.REDEEM_FAIL_LIMIT, window_s=membership.REDEEM_FAIL_WINDOW_S, now=now)  # failures only: read here, counted below
    if retry is not None:
        raise ApiError("rate_limited", details={"retry_after_s": retry})
    with db.tx(conn):
        end = membership.redeem(conn, uid, canonical, ip=client_ip(request), now=now)
    if end is None:
        security.throttle_hit(conn, key, limit=membership.REDEEM_FAIL_LIMIT, window_s=membership.REDEEM_FAIL_WINDOW_S, now=now)  # the miss spends the window, after the transaction
        raise ApiError("invalid_member_code")  # unknown, used, voided or expired: one answer
    log.info("membership code redeemed", extra={"event": "member_redeemed", "user_id": uid})
    return membership.status_dto(conn, cfg, me, now)


# ------------------------------------------------------------------------------------------ 137–139
@router.get("/api/admin/member-codes", response_model=schemas.Page[schemas.AdminMemberCode])
def list_codes(q: Annotated[schemas.AdminMemberCodesQuery, Query()], admin: dict[str, Any] = Depends(member_admin), conn: sqlite3.Connection = Depends(get_db), clock: Clock = Depends(get_clock)) -> dict[str, Any]:
    return membership.list_codes(conn, status=q.status, page=q.page, page_size=q.page_size, now=clock.now_utc())


@router.post("/api/admin/member-codes", status_code=201, response_model=schemas.AdminMemberCodesCreated)
def create_codes(body: schemas.AdminMemberCodesCreateRequest, admin: dict[str, Any] = Depends(member_admin), conn: sqlite3.Connection = Depends(get_db), clock: Clock = Depends(get_clock)) -> dict[str, Any]:
    now = clock.now_utc()
    by = int(admin["id"])
    with db.tx(conn):
        made = membership.create_codes(conn, count=body.count, days=body.days, note=body.note, expires_in_days=body.expires_in_days, created_by=by, now=now)
        system_event(conn, "member_codes_created", {"count": len(made), "days": body.days, "code_ids": [code_id for code_id, _ in made], "by": by}, now=to_iso(now))
    log.info("membership codes created", extra={"event": "member_codes_created", "user_id": by})
    return {"codes": [code for _, code in made], "days": body.days, "expires_at": membership.code_expiry(now, body.expires_in_days)}


@router.post("/api/admin/member-codes/{code_id}/void", response_model=schemas.AdminMemberCode)
def void_code(code_id: RowId, admin: dict[str, Any] = Depends(member_admin), conn: sqlite3.Connection = Depends(get_db), clock: Clock = Depends(get_clock)) -> dict[str, Any]:
    now = clock.now_utc()
    by = int(admin["id"])
    with db.tx(conn):
        out = membership.void_code(conn, code_id, now)
        system_event(conn, "member_code_voided", {"code_id": code_id, "by": by}, now=to_iso(now))
    log.info("membership code voided", extra={"event": "member_code_voided", "user_id": by})
    return out


# ------------------------------------------------------------------------------------------ 140–141
@router.get("/api/admin/members", response_model=schemas.Page[schemas.AdminMember])
def list_members(q: Annotated[schemas.AdminMembersQuery, Query()], admin: dict[str, Any] = Depends(member_admin), conn: sqlite3.Connection = Depends(get_db), clock: Clock = Depends(get_clock)) -> dict[str, Any]:
    return membership.list_members(conn, page=q.page, page_size=q.page_size, now=clock.now_utc())


@router.post("/api/admin/users/{user_id}/membership", response_model=schemas.AdminMember)
def adjust_membership(user_id: RowId, body: schemas.AdminMemberAdjustRequest, admin: dict[str, Any] = Depends(member_admin), conn: sqlite3.Connection = Depends(get_db), clock: Clock = Depends(get_clock)) -> dict[str, Any]:
    now = clock.now_utc()
    by = int(admin["id"])
    with db.tx(conn):
        if security.load_user(conn, user_id) is None:
            raise ApiError("not_found", details={"user_id": user_id})
        membership.grant(conn, user_id, body.days, kind="admin", now=now, actor_user_id=by, note=body.note or "")
        system_event(conn, "member_adjusted", {"user_id": user_id, "days": body.days, "by": by}, now=to_iso(now))
        out = membership.member_of(conn, user_id, now)
    log.info("membership adjusted", extra={"event": "member_adjusted", "user_id": by})
    return out

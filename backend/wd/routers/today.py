"""Today routes (WP4): ``/api/today*`` (API.md 43–47, 123, 142). All are ``O`` endpoints (409 ``onboarding_required`` before onboarding).

``GET /api/today`` never builds; ``POST /api/today/build`` is idempotent (``UNIQUE(user_id, local_date)``); grades go
through ``services.batches.grade_item`` (final vs intermediate grades, DESIGN §7); ``/more`` answers 409
``batch_not_ready`` only when no batch exists yet for the user's current local date. ``GET /api/today/playlist`` (123, 磨耳朵) is
today's words as ``services.listen`` prepares them for a voice — read-only like ``GET /api/today``, it never builds either; its
``locked`` comes from ``membership.cut`` (会员: 0 unless 今日词汇 is made a member source).
"""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Request

from .. import membership, schemas
from ..clock import Clock, local_date
from ..config import Settings
from ..deps import current_user, get_clock, get_db, get_settings, require_onboarded
from ..errors import ApiError
from ..services import bank, batches, listen

router = APIRouter()


@router.get("/api/today", response_model=schemas.TodayResponse)
def today(
    me: dict[str, Any] = Depends(require_onboarded),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
) -> dict[str, Any]:
    return batches.today_response(conn, int(me["id"]), clock.now_utc(), cfg=cfg)


@router.get("/api/today/summary", response_model=schemas.TodaySummaryResponse)
def summary(
    me: dict[str, Any] = Depends(require_onboarded),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
) -> dict[str, Any]:
    return batches.today_response(conn, int(me["id"]), clock.now_utc(), cfg=cfg, summary=True)


@router.get("/api/today/playlist", response_model=schemas.ListenPlaylist)
def playlist(
    me: dict[str, Any] = Depends(require_onboarded),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
) -> dict[str, Any]:
    now = clock.now_utc()
    out = listen.playlist(conn, int(me["id"]), now, cfg=cfg)
    return membership.cut(out, membership.listen_preview(conn, cfg, me, "today", now))  # 会员: `locked` is made here only


@router.post("/api/today/build", response_model=schemas.TodayResponse)
def build(
    me: dict[str, Any] = Depends(require_onboarded),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
) -> dict[str, Any]:
    uid = int(me["id"])
    now = clock.now_utc()
    today_s = local_date(now, bank.user_timezone(conn, uid)).isoformat()
    batches.build_batch(conn, uid, today_s, "manual", now)
    return batches.today_response(conn, uid, now, cfg=cfg)


@router.post("/api/today/items/{item_id}/grade", response_model=schemas.GradeResponse)
def grade(
    request: Request,
    item_id: int,
    body: schemas.GradeRequest,
    me: dict[str, Any] = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
) -> dict[str, Any]:
    # A different tab may have switched the shared cookie while a grade was queued.
    # Always derive the acting user from the session, including for duplicate events.
    owners = request.headers.getlist("X-WD-Grade-Owner")
    created = request.headers.getlist("X-WD-Grade-Created-At")
    if (owners and owners != [str(me["id"])]) or (created and created != [me["created_at"]]):
        raise ApiError("forbidden", details={"reason": "grade_owner_changed"})
    require_onboarded(me)
    return batches.grade_item(
        conn,
        int(me["id"]),
        item_id,
        body.grade,
        client_event_id=body.client_event_id,
        elapsed_ms=body.elapsed_ms,
        expected=body.expected.model_dump() if body.expected is not None else None,
        now=clock.now_utc(),
        cfg=cfg,
    )


@router.post("/api/today/more", response_model=schemas.TodayResponse)
def more(
    body: schemas.MoreRequest,
    me: dict[str, Any] = Depends(require_onboarded),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
) -> dict[str, Any]:
    uid = int(me["id"])
    now = clock.now_utc()
    today_s = local_date(now, bank.user_timezone(conn, uid)).isoformat()
    batch = bank.today_batch(conn, uid, today_s)
    if batch is None:
        raise ApiError("batch_not_ready", details={"local_date": today_s})
    result = batches.add_more(conn, uid, int(batch["id"]), body.source, body.count, now)
    return batches.today_response(conn, uid, now, cfg=cfg, added=result.added)


@router.post("/api/today/complete", response_model=schemas.CompleteResponse)
def complete(
    me: dict[str, Any] = Depends(require_onboarded),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
) -> dict[str, Any]:
    return {"summary": batches.complete_session(conn, int(me["id"]), clock.now_utc(), cfg=cfg)}

"""Admin content reports (API.md endpoints 70–71, WP6).

* ``GET /api/admin/reports?status=open|resolved|dismissed&page&page_size`` → ``Page<Report>``
* ``GET /api/admin/reports/image-ranking`` → unresolved feedback about each currently active picture.
* ``POST /api/admin/reports/{id} {status, regenerate?, refetch_image?}`` → ``Report``. A refetch keeps the reported
  picture visible until a replacement is ready. A resolution without either option changes only the report.
"""

from __future__ import annotations

import sqlite3
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from .. import db
from ..clock import Clock, now_iso
from ..config import Settings
from ..deps import get_clock, get_db, get_settings, require_admin
from ..errors import ApiError
from ..images import admin_refetch
from ..jobs import queue
from ..schemas import AdminReportsQuery, ImageRankingQuery, ImageReportRanking, Page, Report, ReportResolveRequest, read_report_reason
from ..services.words import word_brief, word_briefs

router = APIRouter()


def _report_dto(conn: sqlite3.Connection, report_row: sqlite3.Row, admin: dict[str, Any]) -> dict[str, Any]:
    word_row = conn.execute("SELECT * FROM words WHERE id = ?", (report_row["word_id"],)).fetchone()
    user_row = conn.execute("SELECT id, username FROM users WHERE id = ?", (report_row["user_id"],)).fetchone()
    if word_row is None or user_row is None:
        raise ApiError("not_found")
    reason, note = read_report_reason(report_row["target"], report_row["reason"], report_row["note"])
    return {
        "id": int(report_row["id"]),
        "user": {"id": int(user_row["id"]), "username": user_row["username"]},
        "word": word_brief(conn, word_row, int(admin["id"])),
        "target": report_row["target"],
        "image_id": report_row["image_id"],
        "image_current": report_row["image_id"] == word_row["active_image_id"],
        "reason": reason,
        "note": note,
        "status": report_row["status"],
        "resolution": report_row["resolution"],
        "created_at": report_row["created_at"],
        "resolved_at": report_row["resolved_at"],
    }


def _enqueue_regenerate(conn: sqlite3.Connection, word_id: int, now: str) -> int | None:
    """``generate_content {word_id, force:true}`` on ``content:<id>:r<n>`` (priority 10); None for an unvalidated word."""
    row = conn.execute("SELECT is_valid_english FROM words WHERE id = ?", (int(word_id),)).fetchone()
    if row is None or row[0] != 1:
        return None
    n = 1 + int(conn.execute("SELECT COUNT(*) FROM jobs WHERE dedupe_key LIKE ?", (f"content:{int(word_id)}:r%",)).fetchone()[0])
    return queue.enqueue(conn, "generate_content", {"word_id": int(word_id), "force": True}, dedupe_key=f"content:{int(word_id)}:r{n}", priority=10, now=now)


@router.get("/api/admin/reports", response_model=Page[Report])
def list_reports(
    q: Annotated[AdminReportsQuery, Query()],
    admin: dict[str, Any] = Depends(require_admin),
    conn: sqlite3.Connection = Depends(get_db),
):
    filters: dict[str, str | int] = {"status": q.status}
    if q.word_id is not None:
        filters["word_id"] = q.word_id
    if q.image_id is not None:
        filters.update(image_id=q.image_id, target="image")
    if q.target is not None:
        filters["target"] = q.target
    where = " AND ".join(f"{key} = :{key}" for key in filters)
    with db.tx(conn, immediate=False):
        total = int(conn.execute(f"SELECT COUNT(*) FROM content_reports WHERE {where}", filters).fetchone()[0])
        rows = conn.execute(
            f"SELECT * FROM content_reports WHERE {where} ORDER BY created_at DESC, id DESC LIMIT :size OFFSET :offset",
            {**filters, "size": q.page_size, "offset": (q.page - 1) * q.page_size},
        ).fetchall()
        items = [_report_dto(conn, r, admin) for r in rows]
    return {"items": items, "page": q.page, "page_size": q.page_size, "total": total}


# Unbound reports from old clients, template reports and superseded pictures remain reviewable in the
# queue, but must not count against a new picture. Filtering by both IDs also isolates reused files.
_CURRENT_IMAGES = """
    FROM content_reports r
    JOIN words w ON w.id = r.word_id AND w.active_image_id = r.image_id
    JOIN word_images i ON i.id = r.image_id AND i.word_id = w.id AND i.status = 'active'
    WHERE r.status = 'open' AND r.target = 'image'
"""


@router.get("/api/admin/reports/image-ranking", response_model=Page[ImageReportRanking])
def image_ranking(
    q: Annotated[ImageRankingQuery, Query()],
    admin: dict[str, Any] = Depends(require_admin),
    conn: sqlite3.Connection = Depends(get_db),
):
    # No exposure tracking. Reference population = distinct accounts with this word in their
    # history OR a pending report. A learner can report from the dictionary before adding the word.
    with db.tx(conn, immediate=False):
        total = int(conn.execute(f"SELECT COUNT(DISTINCT r.word_id) {_CURRENT_IMAGES}").fetchone()[0])
        rows = conn.execute(
            f"""
            WITH pending AS (
                SELECT r.word_id, r.image_id, i.file_path, COUNT(*) AS report_count,
                       COUNT(DISTINCT r.user_id) AS reporter_count, MAX(r.created_at) AS latest_at,
                       COUNT(DISTINCT CASE WHEN NOT EXISTS (
                           SELECT 1 FROM user_words uw WHERE uw.word_id = r.word_id AND uw.user_id = r.user_id
                       ) THEN r.user_id END) AS outside_count
                {_CURRENT_IMAGES}
                GROUP BY r.word_id, r.image_id, i.file_path
            ), counts AS (
                SELECT pending.*, outside_count + (
                    SELECT COUNT(*) FROM user_words uw WHERE uw.word_id = pending.word_id
                ) AS audience_count
                FROM pending
            )
            SELECT w.*, c.*, 1.0 * c.reporter_count / c.audience_count AS reporter_rate
            FROM counts c JOIN words w ON w.id = c.word_id
            ORDER BY reporter_count DESC, reporter_rate DESC, latest_at DESC, w.id
            LIMIT ? OFFSET ?
            """,
            (q.page_size, (q.page - 1) * q.page_size),
        ).fetchall()
        words = word_briefs(conn, rows, int(admin["id"]))
    items = [
        {
            "word": word,
            "image_id": row["image_id"],
            "image_url": f"/media/images/{row['file_path']}",
            "report_count": row["report_count"],
            "reporter_count": row["reporter_count"],
            "audience_count": row["audience_count"],
            "reporter_rate": row["reporter_rate"],
            "latest_at": row["latest_at"],
        }
        for row, word in zip(rows, words, strict=True)
    ]
    return {"items": items, "page": q.page, "page_size": q.page_size, "total": total}


@router.post("/api/admin/reports/{report_id}", response_model=Report)
def resolve_report(
    report_id: int,
    body: ReportResolveRequest,
    admin: dict[str, Any] = Depends(require_admin),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    cfg: Settings = Depends(get_settings),
):
    now = now_iso(clock)
    with db.tx(conn):
        row = conn.execute("SELECT * FROM content_reports WHERE id = ?", (report_id,)).fetchone()
        if row is None:
            raise ApiError("not_found")
        if row["status"] != "open":
            raise ApiError("invalid_transition", details={"reason": "report_closed"})
        actions: list[str] = []
        if body.status == "resolved":
            if body.refetch_image:
                # Compare and enqueue under one write lock. An unbound report can only fill a missing image.
                word = conn.execute("SELECT active_image_id FROM words WHERE id = ?", (row["word_id"],)).fetchone()
                if word is None or row["image_id"] != word["active_image_id"]:
                    raise ApiError("invalid_transition", details={"reason": "image_changed"})
                if not cfg.images_enabled:
                    raise ApiError("invalid_transition", details={"reason": "images_disabled"})
            if body.regenerate and _enqueue_regenerate(conn, int(row["word_id"]), now) is not None:
                actions.append("regenerated")
            if body.refetch_image:
                admin_refetch(conn, int(row["word_id"]), now=now, refresh_guard={"image_id": row["image_id"]})
                actions.append("image_refresh_queued")
            resolution = "+".join(actions) if actions else "resolved"
        else:
            resolution = "dismissed"
        conn.execute(
            "UPDATE content_reports SET status = ?, resolution = ?, resolved_at = ? WHERE id = ?",
            (body.status, resolution, now, report_id),
        )
    updated = conn.execute("SELECT * FROM content_reports WHERE id = ?", (report_id,)).fetchone()
    return _report_dto(conn, updated, admin)

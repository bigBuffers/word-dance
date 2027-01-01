"""Daily feature totals, with no per-visit timeline or device identifiers.

Keep one bucket per account and Shanghai date in the existing kv table.
The value's registration stamp distinguishes reused integer account IDs.
"""
from __future__ import annotations

from datetime import timedelta
import json
import sqlite3
from typing import Any, Mapping

from .. import db
from ..clock import day_start, local_date, parse_iso, to_iso

PREFIX = "usage:v1:"
ZONE = "Asia/Shanghai"
KEEP_DAYS = 30
REPORT_DAYS = 7


def _read(value: str | None, created_at: str) -> dict[str, Any]:
    if value:
        try:
            row = json.loads(value)
        except ValueError:
            row = None
        if isinstance(row, dict) and row.get("created_at") == created_at:
            return row
    return {"created_at": created_at, "listening_seconds": 0, "downloads": 0}


def record(
    conn: sqlite3.Connection, me: Mapping[str, Any], now: str, *,
    listening_seconds: int = 0, large_words: bool | None = None, standalone: bool | None = None,
    download: bool = False,
) -> None:
    """Update one account-day under the same writer lock used for the read."""
    if type(listening_seconds) is not int or not 0 <= listening_seconds <= 60:
        raise ValueError("listening seconds must be an integer in [0, 60]")
    if type(download) is not bool or any(v is not None and type(v) is not bool for v in (large_words, standalone)):
        raise ValueError("expected boolean feature states")
    uid, created = int(me["id"]), me["created_at"]
    day = local_date(parse_iso(now), ZONE)
    key = f"{PREFIX}{day}:{uid}"
    with db.maybe_tx(conn):
        # A response can complete after its owner has deleted the account.
        if not conn.execute("SELECT 1 FROM users WHERE id = ? AND created_at = ?", (uid, created)).fetchone():
            return
        cutoff = day - timedelta(days=KEEP_DAYS - 1)
        conn.execute("DELETE FROM kv WHERE key >= ? AND key < ?", (PREFIX, f"{PREFIX}{cutoff}:"))
        bucket = _read(db.kv_get(conn, key), created)
        if large_words is not None:
            bucket["large_words"] = large_words
        if standalone is not None:
            bucket["standalone"] = standalone or bucket.get("standalone", False)
        bucket["listening_seconds"] = min(86400, bucket["listening_seconds"] + listening_seconds)
        bucket["downloads"] += int(download)
        # Only the day is recorded, including in the generic kv timestamp.
        db.kv_set(conn, key, json.dumps(bucket, separators=(",", ":")), now=to_iso(day_start(day, ZONE)))


def forget(conn: sqlite3.Connection, uid: int) -> None:
    """Run in the account removal transaction before SQLite can reuse its ID."""
    conn.execute("DELETE FROM kv WHERE key GLOB ?", (f"{PREFIX}????-??-??:{int(uid)}",))
    conn.execute("DELETE FROM auth_throttle WHERE key = ?", (f"usage:{int(uid)}",))


def report(conn: sqlite3.Connection, now: str) -> dict[str, int]:
    """Latest large-word selection, any standalone use and playback estimates over seven dates."""
    today = local_date(parse_iso(now), ZONE)
    first = today - timedelta(days=REPORT_DAYS - 1)
    end = today + timedelta(days=1)
    observed: set[int] = set()
    large: dict[int, bool] = {}
    standalone: set[int] = set()
    listeners: set[int] = set()
    seconds = downloads = 0
    with db.maybe_tx(conn, immediate=False):
        # The indexed date range restricts the scan. Join live accounts by
        # the last field of each key so deletions are immediately invisible.
        rows = conn.execute(
            """SELECT u.id, u.created_at, k.value FROM kv k
               JOIN users u ON u.id = substr(k.key, ?)
               WHERE k.key >= ? AND k.key < ? ORDER BY k.key""",
            (len(PREFIX) + len("YYYY-MM-DD:") + 1, f"{PREFIX}{first}:", f"{PREFIX}{end}:"),
        )
        for uid, created, value in rows:
            bucket = _read(value, created)
            if "large_words" in bucket or "standalone" in bucket or bucket["listening_seconds"]:
                observed.add(uid)
            if "large_words" in bucket:
                large[uid] = bucket["large_words"]
            if bucket.get("standalone"):
                standalone.add(uid)
            if bucket["listening_seconds"]:
                listeners.add(uid)
                seconds += bucket["listening_seconds"]
            downloads += bucket["downloads"]
        dance_total, dance_enabled = conn.execute(
            "SELECT count(*), count(CASE WHEN dance_mode != 'off' THEN 1 END) FROM user_settings"
        ).fetchone()
    return {
        "observed": len(observed), "large_words": sum(large.values()), "standalone": len(standalone),
        "listeners": len(listeners), "listening_seconds": seconds, "downloads": downloads,
        "dance_enabled": dance_enabled, "dance_total": dance_total,
    }

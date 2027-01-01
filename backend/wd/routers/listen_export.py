"""Short-lived personal downloads. The single app process owns the encoder and the files."""

from __future__ import annotations

import asyncio
import logging
import secrets
import sqlite3
import threading
from contextlib import closing
from dataclasses import dataclass
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from .. import db, membership, personal_audio, schemas, security, voice_library
from ..clock import to_iso
from ..config import Settings
from ..deps import current_user, get_db, require_onboarded
from ..errors import ApiError
from ..services import listen, listen_audio, usage

router = APIRouter(prefix="/api/listen/export")
log = logging.getLogger(__name__)
KEEP_SECONDS = 600
MAX_FILES = 3


@dataclass
class Job:
    info: schemas.ListenExport
    preview: int | None
    voice: tuple[str, str, bool]
    owner_created_at: str
    data: bytes = b""


def _voice(cfg: Settings) -> tuple[str, str, bool]:
    """A previous revision must never be downloadable after reassignment or revocation."""
    return cfg.audio_provider_effective, str(personal_audio.directory(cfg) or cfg.polly_engine), personal_audio.trial(cfg)


def _visible(job: Job | None, cfg: Settings, me: dict) -> bool:
    if job is None or job.owner_created_at != me["created_at"] or job.voice != _voice(cfg):
        return False
    if job.info.options.source == "library":
        return voice_library.complete(cfg)
    return job.info.options.source != "sample" or personal_audio.allowed_trial(cfg, me)


class Cancelled(Exception):
    pass


class Exports:
    """One current export per learner, at most one active conversion on this server."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.jobs: dict[int, Job] = {}
        self.busy = False

    def forget_users(self, *user_ids: int) -> None:
        """Account deletion also cancels an in-flight encoder at its next progress callback."""
        with self.lock:
            for uid in user_ids:
                self.jobs.pop(uid, None)

    def remove(self, uid: int, job_id: str) -> None:
        with self.lock:
            job = self.jobs.get(uid)
            if job and job.info.id == job_id:
                del self.jobs[uid]

    async def encode(self, uid: int, job: Job, cfg: Settings, items: list[dict], accent: str) -> None:
        # No request connection, cookies or account credentials enter the converter.
        opts = job.info.options

        def progress(count: int, seconds: float) -> None:
            with self.lock:
                if self.jobs.get(uid) is not job:
                    raise Cancelled
                job.info.count = count
                job.info.seconds = round(seconds)

        try:
            result = await run_in_threadpool(
                listen_audio.render, cfg, items, accent, minutes=opts.minutes, zh=opts.zh,
                sentence=opts.sentence, loop=opts.loop, progress=progress,
            )
            with self.lock:
                job.data = result.data
                job.info.count = result.count
                job.info.seconds = result.seconds
                job.info.size = len(result.data)
                job.info.state = "ready"
        except Cancelled:
            pass
        except listen_audio.MissingClip as exc:
            with self.lock:
                job.info.missing_at = (opts.start + exc.index - 2) % len(items) + 1 if opts.loop else opts.start + exc.index - 1
        except Exception:
            log.exception("Offline listening export failed")
        finally:
            with self.lock:
                self.busy = False
                if job.info.state == "running":
                    job.info.state = "failed"
            # Schedule by id only, so replacing a download releases its bytes immediately.
            asyncio.get_running_loop().call_later(KEEP_SECONDS, self.remove, uid, job.info.id)


@router.get("/access", response_model=schemas.VoiceAccess)
def access(request: Request, me: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)):
    cfg = request.app.state.settings
    manager = personal_audio.manager_pack(cfg, me)
    names = personal_audio.recipients(conn, cfg, manager) if manager else []
    return schemas.VoiceAccess(can_manage=manager is not None, users=[schemas.VoiceRecipient(username=n) for n in names])


@router.put("/access", response_model=schemas.VoiceAccess)
def update_access(
    body: schemas.VoiceAccessUpdate, request: Request,
    me: dict = Depends(current_user), conn: sqlite3.Connection = Depends(get_db),
):
    cfg = request.app.state.settings
    if personal_audio.manager_pack(cfg, me) is None:
        raise ApiError("forbidden")
    if body.enabled and not body.rights_confirmed:
        raise ApiError("validation_error", details={"fields": {"rights_confirmed": "请先确认录音使用权限。"}})
    security.rate_limit(conn, f"voice-access:{me['id']}", limit=20, window_s=60, now=request.app.state.clock.now_utc())
    with db.tx(conn):
        manager = personal_audio.manager_pack(cfg, me)
        if manager is None:
            raise ApiError("forbidden")
        target = conn.execute("SELECT id, username, created_at, is_active FROM users WHERE username=?",
                              (body.username,)).fetchone()
        if target is None:
            raise ApiError("not_found")
        personal_audio.change_access(conn, cfg, manager, target, body.enabled)
    log.info("personal voice access changed", extra={
        "event": "voice_access", "user_id": me["id"], "target_user_id": target["id"], "enabled": body.enabled,
    })
    return access(request, me, conn)


@router.get("/library", response_model=list[schemas.ListenWord] | schemas.ListenLibraryGroup)
def library(
    request: Request, me: dict = Depends(require_onboarded), conn: sqlite3.Connection = Depends(get_db),
    group: int | None = Query(None, ge=0, le=1_000_000),
):
    cfg = personal_audio.resolve(request.app.state.settings, me)
    if not voice_library.complete(cfg):
        raise ApiError("forbidden")
    if group is not None:
        return voice_library.playlist_group(conn, cfg, group)
    return voice_library.playlist(conn, cfg)


@router.get("/sample", response_model=list[schemas.ListenWord])
def sample(request: Request, me: dict = Depends(require_onboarded), conn: sqlite3.Connection = Depends(get_db)):
    cfg = personal_audio.resolve(request.app.state.settings, me)
    if not personal_audio.allowed_trial(cfg, me):
        raise ApiError("forbidden")
    return listen.sample_playlist(conn, cfg)


@router.get("", response_model=schemas.ListenExportStatus)
def status(request: Request, me: dict = Depends(require_onboarded)):
    cfg = personal_audio.resolve(request.app.state.settings, me)
    enabled = not personal_audio.trial(cfg) or personal_audio.allowed_trial(cfg, me)
    exports: Exports = request.app.state.listen_exports
    with exports.lock:
        job = exports.jobs.get(me["id"])
        return schemas.ListenExportStatus(
            available=enabled and listen_audio.available(cfg),
            job=job.info.model_copy() if job and _visible(job, cfg, me) else None,
        )


@router.post("", response_model=schemas.ListenExport, status_code=202)
def start(
    body: schemas.ListenExportOptions, request: Request, background: BackgroundTasks,
    me: dict = Depends(require_onboarded), conn: sqlite3.Connection = Depends(get_db),
):
    app = request.app.state
    cfg = personal_audio.resolve(app.settings, me)
    if body.source == "library" and not voice_library.complete(cfg):
        raise ApiError("forbidden")
    if personal_audio.trial(cfg) and body.source != "sample":
        raise ApiError("audio_unavailable", details={"reason": "off"})
    if not listen_audio.available(cfg):
        raise ApiError("audio_unavailable", details={"reason": "off"})
    if body.assigned_only and body.source != "today":
        raise ApiError("validation_error")
    uid = me["id"]
    now = app.clock.now_utc()
    security.rate_limit(conn, f"listen-export:{uid}", limit=6, window_s=60, now=now)
    # Only trust server-derived words. Apply the same preview as the player BEFORE any slicing.
    if body.source in ("sample", "library"):
        if body.source == "sample" and not personal_audio.allowed_trial(cfg, me):
            raise ApiError("forbidden")
        items = (voice_library.playlist(conn, cfg) if body.source == "library"
                 else listen.sample_playlist(conn, cfg))
        if not items:
            raise ApiError("not_found")
        preview = None
        accent = "en-US"
    else:
        raw = (listen.playlist(conn, uid, now, cfg=cfg) if body.source == "today"
               else listen.bank_playlist(conn, uid, body.source))
        preview = membership.listen_preview(conn, cfg, me, body.source, now)
        items = membership.cut(raw, preview)["items"]
        accent = conn.execute("SELECT accent FROM user_settings WHERE user_id=?", (uid,)).fetchone()[0]
        # The public MP3 library contains US headwords and seed glosses. AI glosses can
        # differ from the printed dictionary even when the headword is identical.
        # Keep order, membership preview, assignments and starting IDs from this user.
        if personal_audio.directory(cfg) is None and voice_library.complete(cfg):
            recorded = {row["word_id"]: row for row in voice_library.playlist(conn, cfg)}
            items = [{**row, **recorded.get(row["word_id"], {})} for row in items]
            accent = "en-US"
            body = body.model_copy(update={"sentence": False})
    if body.source in ("sample", "library") and body.sentence:
        body = body.model_copy(update={"sentence": False})
    if body.assigned_only:
        items = [item for item in items if item["assigned"]]
    offset = body.start - 1
    if offset >= len(items) or items[offset]["word_id"] != body.start_word_id:
        raise ApiError("invalid_transition", details={"reason": "list_changed"})
    items = items[offset:] + (items[:offset] if body.loop else [])
    info = schemas.ListenExport(
        id=secrets.token_hex(16), options=body, state="running", count=0, seconds=0, size=0, missing_at=None,
    )
    job = Job(info, preview, _voice(cfg), me["created_at"])
    exports: Exports = app.listen_exports
    # Serialize job publication with account deletion. An old request may
    # have been preparing a playlist while the account was being removed.
    with db.maybe_tx(conn), exports.lock:
        if not conn.execute("SELECT 1 FROM sessions WHERE user_id=? AND token_hash=?",
                            (uid, me["session_token_hash"])).fetchone():
            raise ApiError("unauthorized")
        if exports.busy:
            raise ApiError("audio_unavailable", details={"reason": "busy"})
        exports.jobs.pop(uid, None)
        if len(exports.jobs) >= MAX_FILES:
            del exports.jobs[next(iter(exports.jobs))]
        exports.jobs[uid] = job
        exports.busy = True
    background.add_task(exports.encode, uid, job, cfg, items, accent)
    return info


@router.delete("/{job_id}", status_code=204)
def cancel(job_id: str, request: Request, me: dict = Depends(require_onboarded)) -> Response:
    request.app.state.listen_exports.remove(me["id"], job_id)
    return Response(status_code=204)


def _count_download(cfg: Settings, uid: int, created_at: str, now: str) -> None:
    """Count only after the response body is sent, independently of the request connection."""
    try:
        with closing(db.connect(cfg.db_path)) as conn:
            usage.record(conn, {"id": uid, "created_at": created_at}, now, download=True)
    except Exception:
        log.warning("Download statistics unavailable")


@router.get("/{job_id}", response_class=Response)
def download(
    job_id: str, request: Request, me: dict = Depends(require_onboarded), conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    app = request.app.state
    exports: Exports = app.listen_exports
    with exports.lock:
        job = exports.jobs.get(me["id"])
        if job is None or job.info.id != job_id or job.info.state != "ready":
            raise ApiError("not_found")
    opts = job.info.options
    cfg = personal_audio.resolve(app.settings, me)
    if not _visible(job, cfg, me):
        raise ApiError("not_found")
    if opts.source == "sample" and not listen.sample_playlist(conn, cfg):
        raise ApiError("not_found")
    limit = membership.listen_preview(conn, app.settings, me, opts.source, app.clock.now_utc())
    if limit is not None and (job.preview is None or limit < job.preview):
        raise ApiError("forbidden")
    label = {"today": "今日", "learning": "学习中", "known": "已认识", "sample": "试音", "library": "基础词库"}[opts.source]
    minutes, seconds = divmod(job.info.seconds, 60)
    name = f"磨耳朵-{label}-第{opts.start}词起-{minutes}分{seconds:02}秒-{job_id[:6]}.m4a"
    counted = BackgroundTask(_count_download, app.settings, me["id"], me["created_at"], to_iso(app.clock.now_utc()))
    return Response(job.data, media_type="audio/mp4", background=counted, headers={
        "Content-Disposition": f"attachment; filename=\"word-dance-{job_id[:6]}.m4a\"; filename*=UTF-8''{quote(name)}",
    })

"""``GET /media/audio`` — API.md endpoint 76: one pronunciation clip (``wd.audio``). Under ``/media/`` like the other cached
files: the ``/api/*`` middleware stamps ``Cache-Control: no-store`` on every API answer, and a clip must be cacheable.

Query ``text`` (≤ 300 chars: Latin letters, digits, the punctuation of an English sentence — ``wd.audio.TEXT_RE``) and
``accent`` (``en-US`` default | ``en-GB`` | ``zh-CN`` — the Chinese gloss and translated sentence 磨耳朵 reads out, endpoint 123:
the text then follows ``wd.audio.ZH_TEXT_RE`` and needs a Han character, and without a Chinese voice — any provider but ``say`` and ``polly``, or
a Mac that has none — the answer is 503 ``failed`` / ``missing`` before any budget is spent). Session cookie required — any
logged-in user, the 推荐词 of the welcome screening speak too. A cache hit costs nothing; a miss counts against ``audio:user:<id>`` (``SYNTH_PER_MINUTE``) and synthesises through
the configured provider — except under the read-only ``cache`` and ``polly`` providers, where a miss is 503 ``missing`` at once (event
``audio_clip_missing`` at INFO, nothing to protect). Answers ``audio/mp4`` (``say``) or ``audio/mpeg`` (``youdao``, ``bailian``, ``polly``) with ``Cache-Control: private,
max-age=604800`` (the clip for a text changes only when the operator switches provider or voice; a week bounds how long a
browser keeps the old one), ``Accept-Ranges`` (the client plays the URL in an ``<audio>`` element) and ``nosniff``; 400
``validation_error`` (``details.fields.text`` / ``.accent``); 503 ``audio_unavailable`` ``{reason: "off" | "busy" | "failed" | "missing"}``
— ``off`` tells the client to stop asking for the rest of its session, ``missing`` (a read-only provider has no clip for
this text) to use its own voice for this one. The learner's text is logged at DEBUG only (DESIGN §10).

An optional ``X-WD-Preload: 1`` marks a speculative read. It requires the current full library key in ``v``,
never synthesises a miss and returns 403 on a provider or grant change. Personal packs always use ``private, no-store``.
"""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse

from .. import audio, personal_audio, security, voice_library
from ..deps import current_user, get_db
from ..errors import ApiError

log = logging.getLogger("wd.routers.audio")

router = APIRouter()

SYNTH_PER_MINUTE = 60  # cache misses per user and minute: a study session plays a few new words a minute, a scraper hundreds
CACHE_CONTROL = "private, max-age=604800"


@router.get("/media/audio", include_in_schema=False)
def pronunciation(
    request: Request,
    text: str = Query(..., min_length=1, max_length=400),
    accent: str = Query("en-US"),
    user: dict[str, Any] = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
):
    cfg = personal_audio.resolve(request.app.state.settings, user)
    trial = personal_audio.trial(cfg)
    if trial and not personal_audio.allowed_trial(cfg, user):
        raise ApiError("forbidden")
    provider = audio.provider_for(cfg)
    preload = "x-wd-preload" in request.headers
    if preload:
        # /me may predate a grant change or a switch to a billable provider.
        # Only the current account's complete, pre-recorded pack is eligible.
        key = request.query_params.get("v", "")
        if provider not in ("personal", "polly") or not key.startswith(f"{provider}-full-") or key != audio.voice_key(cfg):
            raise ApiError("forbidden")
    if accent not in audio.LANGS:
        raise ApiError("validation_error", details={"fields": {"accent": "只支持 en-US、en-GB 或 zh-CN"}})
    spoken = audio.normalize_text(text, accent)
    if spoken is None:
        hint = f"1–{audio.MAX_TEXT_CHARS} 个字符，需含汉字" if accent == audio.ZH else f"1–{audio.MAX_TEXT_CHARS} 个英文字母、数字或常见标点"
        raise ApiError("validation_error", details={"fields": {"text": hint}})
    if provider == "off":
        raise ApiError("audio_unavailable", details={"reason": "off"})
    served_accent = accent
    try:
        clip = audio.lookup(cfg, accent, spoken)
        if clip is None and accent != audio.ZH and provider in ("personal", "polly"):
            from ..services.listen import spoken_headword
            expanded = spoken_headword(spoken)
            if expanded and expanded != spoken:
                clip = audio.lookup(cfg, accent, expanded)
            # Full libraries ship US headwords. Keep both lookups inside the
            # resolved pack and always prefer an available British recording.
            if clip is None and accent == "en-GB" and voice_library.complete(cfg):
                clip = audio.lookup(cfg, "en-US", spoken)
                if clip is None and expanded and expanded != spoken:
                    clip = audio.lookup(cfg, "en-US", expanded)
                if clip is not None:
                    served_accent = "en-US"
        if clip is None:
            if preload:
                raise ApiError("audio_unavailable", details={"reason": "missing"})
            if provider not in ("cache", "polly", "personal"):  # no synthesis budget for read-only providers
                security.rate_limit(conn, f"audio:user:{user['id']}", limit=SYNTH_PER_MINUTE, window_s=60, now=request.app.state.clock.now_utc())
            clip = audio.synthesize(cfg, accent, spoken)
    except audio.AudioError as e:
        if e.reason == "missing":  # not a fault: the mirror has not been synced since this text appeared (ops.md §5)
            log.info("no mirrored clip for a %d-char %s text", len(spoken), accent, extra={"event": "audio_clip_missing"})
        else:
            log.warning("pronunciation unavailable (%s) for a %d-char %s text: %s", e.reason, len(spoken), accent, e.detail or "-", extra={"event": "audio_unavailable"})
        log.debug("pronunciation unavailable for %r", spoken)
        raise ApiError("audio_unavailable", details={"reason": e.reason}) from None
    # A future British recording must immediately win at the same URL.
    cache = "private, no-store" if trial or personal_audio.directory(cfg) or served_accent != accent else CACHE_CONTROL
    return FileResponse(clip.path, media_type=clip.media_type, headers={
        "Cache-Control": cache, "Content-Language": served_accent, "X-Content-Type-Options": "nosniff",
    })

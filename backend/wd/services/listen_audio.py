"""Join a permitted slice of a 跟着听 playlist into a personal offline M4A.

The caller selects the account, applies the membership preview and slices at the start
word before rendering. Only existing recordings are used, at their original speed.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import wave
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from itertools import cycle, groupby
from pathlib import Path

from .. import audio
from ..config import Settings

RATE = 24000
MAX_CLIP_SECONDS = 120  # One headword, gloss or sentence (at most 300 characters).
DECODE_BATCH = 32
# Mono, signed 16-bit PCM. Match the pauses in frontend/src/listen/player.ts.
BETWEEN_PARTS = bytes(2 * RATE * 350 // 1000)
BETWEEN_WORDS = bytes(2 * RATE * 900 // 1000)


@dataclass(frozen=True)
class Rendered:
    data: bytes = field(repr=False)
    count: int
    seconds: int


@dataclass(frozen=True)
class _Part:
    index: int
    key: str
    path: Path


class MissingClip(Exception):
    """A missing headword or unusable recording. Index is one-based within the supplied slice."""

    def __init__(self, index: int, part: str | None = None):
        self.index = index
        self.part = part
        super().__init__(f"missing recording at word {index}")


def available(cfg: Settings) -> bool:
    provider = audio.provider_for(cfg)
    if provider in ("polly", "personal"):
        return shutil.which("ffmpeg") is not None
    return provider == "say" and os.path.isfile(audio.AFCONVERT_BIN) and os.access(audio.AFCONVERT_BIN, os.X_OK)


def _convert(source: Path, dest: Path, *options: str) -> None:
    subprocess.run(
        [audio.AFCONVERT_BIN, *options, str(source), str(dest)],
        check=True, timeout=180, stdin=subprocess.DEVNULL, capture_output=True,
    )


def _clips(cfg: Settings, item: dict, accent: str, index: int, *, zh: bool, sentence: bool) -> list[_Part]:
    if not item.get("spoken_en"):
        raise MissingClip(index)
    keys = ["spoken_en"]
    if zh and item.get("gloss_zh"):
        keys.append("gloss_zh")
    if sentence and item.get("sentence_en"):
        keys.append("sentence_en")
        if zh and item.get("sentence_zh"):
            keys.append("sentence_zh")

    clips = []
    for key in keys:
        lang = audio.ZH if key.endswith("_zh") else accent
        try:
            if audio.provider_for(cfg) in ("polly", "personal"):
                clip = audio.lookup(cfg, lang, item[key])  # Validates the read-only cache.
                if clip is None:
                    raise MissingClip(index, key)
            else:
                # On the Mac, lookup() would update mtime and change the cache's eviction order.
                clip, _, _ = audio.locate(cfg, lang, item[key])
                if not clip.path.is_file():
                    raise MissingClip(index, key)
        except (audio.AudioError, OSError) as exc:
            raise MissingClip(index, key) from exc
        clips.append(_Part(index, key, clip.path))
    return clips


def _say_word(clips: list[_Part], scratch: Path) -> bytes:
    parts = []
    for clip in clips:
        _convert(clip.path, scratch, "-f", "WAVE", "-d", f"LEI16@{RATE}", "-c", "1")
        with wave.open(str(scratch), "rb") as wav:
            if wav.getparams()[:3] != (1, 2, RATE) or not wav.getnframes():
                raise ValueError(f"第 {clip.index} 词的录音格式异常。")
            frames = wav.readframes(wav.getnframes())
            if len(frames) != wav.getnframes() * 2:
                raise ValueError(f"第 {clip.index} 词的录音不完整。")
            parts.append(frames)
    return BETWEEN_PARTS.join(parts)


def _decode_recordings(ffmpeg: str, scratch: Path, clips: list[_Part]) -> Iterator[bytes]:
    """One process per batch, one bounded raw file per clip for sample-accurate gaps."""
    args = [ffmpeg, "-nostdin", "-loglevel", "warning", "-xerror", "-y", "-filter_threads", "1"]
    for clip in clips:
        fmt = "mov" if clip.path.suffix == ".m4a" else "mp3"
        args.extend(["-protocol_whitelist", "file", "-f", fmt, "-err_detect", "explode",
                     "-threads", "1", "-i", str(clip.path)])
    outputs = [scratch / f"{n}.pcm" for n in range(len(clips))]
    for n, dest in enumerate(outputs):
        args.extend(["-map", f"{n}:a:0", "-ac", "1", "-ar", str(RATE), "-f", "s16le",
                     "-t", str(MAX_CLIP_SECONDS + 1), str(dest)])
    with tempfile.TemporaryFile(dir=scratch) as log:
        result = subprocess.run(args, timeout=30, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=log, env={})
        # A truncated MP3 with a Xing size can trigger only a warning, even with -xerror.
        log.seek(0)
        truncated = b"filesize and duration do not match" in log.read(65536)
    if result.returncode or truncated:
        # Isolate a corrupt file without rejecting earlier words that already fill the duration.
        if len(clips) == 1:
            raise MissingClip(clips[0].index, clips[0].key)
        mid = len(clips) // 2
        yield from _decode_recordings(ffmpeg, scratch, clips[:mid])
        yield from _decode_recordings(ffmpeg, scratch, clips[mid:])
        return
    for clip, dest in zip(clips, outputs):
        size = dest.stat().st_size
        if not 0 < size <= 2 * RATE * MAX_CLIP_SECONDS or size % 2:
            raise MissingClip(clip.index, clip.key)
        yield dest.read_bytes()


def _recordings(
    cfg: Settings, items: list[dict], accent: str, scratch: Path, ffmpeg: str | None, *, zh: bool, sentence: bool,
) -> Iterator[bytes]:
    batch: list[_Part] = []

    def decode() -> Iterator[bytes]:
        if ffmpeg and batch:
            frames = _decode_recordings(ffmpeg, scratch, batch)
            for _, parts in groupby(batch, key=lambda clip: clip.index):
                yield BETWEEN_PARTS.join(next(frames) for _ in parts)
            batch.clear()

    for index, item in enumerate(items, 1):
        try:
            clips = _clips(cfg, item, accent, index, zh=zh, sentence=sentence)
        except MissingClip:
            # A later missing clip in the look-ahead may fall beyond the requested duration.
            yield from decode()
            raise
        if ffmpeg:
            batch.extend(clips)
            if len(batch) >= DECODE_BATCH:
                yield from decode()
        else:
            yield _say_word(clips, scratch / "clip.wav")
    yield from decode()


def _encode_m4a(
    ffmpeg: str, pcm: Path, output: Path, progress: Callable[[int, float], None] | None, count: int, elapsed: float,
) -> None:
    args = [ffmpeg, "-nostdin", "-loglevel", "error", "-xerror", "-protocol_whitelist", "file",
            "-f", "wav", "-i", str(pcm), "-c:a", "aac", "-b:a", "56000", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, env={}) as process:
        try:
            # Keep accepting cancellations while encoding a long playlist.
            for _ in range(180):
                try:
                    status = process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    if progress is not None:
                        progress(count, elapsed)
                    continue
                if status:
                    raise ValueError("未能将录音编码为 M4A。")
                return
            raise ValueError("生成音频超时。")
        finally:
            if process.poll() is None:
                process.kill()


def render(
    cfg: Settings,
    items: list[dict],
    accent: str,
    *,
    minutes: int | None,
    zh: bool,
    sentence: bool,
    loop: bool = False,
    progress: Callable[[int, float], None] | None = None,
) -> Rendered:
    """Finish the word crossing the requested duration. A progress callback may raise to cancel.

    Without a duration the list plays once. Count and progress include repetitions.
    FFmpeg may report the final count again while encoding, so cancellation stays responsive.
    """
    if audio.provider_for(cfg) in ("polly", "personal"):
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise ValueError("导出预生成录音需要安装 FFmpeg。")
    elif not available(cfg):
        raise ValueError("仅支持这台 Mac 上已有的系统语音录音。")
    else:
        ffmpeg = None
    if not items:
        raise ValueError("暂无可听的单词。")
    if minutes is not None and minutes <= 0:
        raise ValueError("时长必须大于零。")

    repeating = loop and minutes is not None
    words = range(len(items))
    replay: list[tuple[int, int]] = []
    with tempfile.TemporaryDirectory(prefix="wd-listen-") as temp:
        scratch = Path(temp)
        pcm = Path(temp) / "all.wav"
        output = Path(temp) / "listen.m4a"
        recordings = _recordings(cfg, items, accent, scratch, ffmpeg, zh=zh, sentence=sentence)
        with pcm.open("w+b") as track, wave.open(track, "wb") as wav:
            wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            for count, index in enumerate(cycle(words) if repeating else words, 1):
                if index < len(replay):
                    # Read the first pass back from the same file. No re-decoding or in-memory playlist.
                    offset, size = replay[index]
                    track.seek(offset)
                    word = track.read(size)
                    track.seek(0, os.SEEK_END)
                else:
                    word = next(recordings)
                if count > 1:
                    wav.writeframesraw(BETWEEN_WORDS)
                wav.writeframesraw(word)
                if repeating and count <= len(items):
                    replay.append((track.tell() - len(word), len(word)))
                elapsed = wav.getnframes() / RATE
                if progress is not None:
                    progress(count, elapsed)
                if minutes is not None and elapsed >= minutes * 60:
                    break
        if ffmpeg:
            _encode_m4a(ffmpeg, pcm, output, progress, count, elapsed)
        else:
            _convert(pcm, output, "-f", "m4af", "-d", "aac", "-b", "56000")
        data = output.read_bytes()
        if not data:
            raise ValueError("未能生成音频。")
        return Rendered(data=data, count=count, seconds=round(elapsed))

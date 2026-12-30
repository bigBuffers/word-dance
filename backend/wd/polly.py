"""Shared layout of pre-generated MP3s. No cloud client or credentials on the web host."""

from __future__ import annotations

import hashlib
from pathlib import Path

VOICES = {"en-US": "Joanna", "en-GB": "Emma", "zh-CN": "Zhiyu"}
ENGINES = ("neural", "standard")
MIN_BYTES = 256
MAX_BYTES = 4 * 1024 * 1024


def clip_path(root: Path, engine: str, lang: str, text: str) -> Path:
    """Both the batch writer and the web reader pass the same normalized player text."""
    if engine not in ENGINES or lang not in VOICES:
        raise ValueError("Unsupported Polly engine or language")
    key = f"polly\n{engine}\n{VOICES[lang]}\n{lang}\n{text}"
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return root / engine / lang / digest[:2] / f"{digest}.mp3"


def check_clip(path: Path) -> bool:
    """Absent is a cache miss. Do not follow a replaced shard or publish an unusable file."""
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents[:4]):
        raise ValueError("录音路径包含符号链接。")
    if not path.exists():
        return False
    if not path.is_file() or not MIN_BYTES <= path.stat().st_size <= MAX_BYTES:
        raise ValueError("录音文件异常，请移出损坏文件后重试。")
    return True

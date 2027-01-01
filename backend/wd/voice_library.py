"""A bilingual dictionary built strictly from the release seed, independent of learner content."""
from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache
import hashlib
from itertools import islice
import json
from pathlib import Path
import sqlite3
import zlib

from .config import Settings


@lru_cache(maxsize=2)
def catalogue(seed_path: Path) -> dict[str, dict]:
    """Pure dictionary DTOs. Return fresh copies at the API boundary to attach site-local word IDs."""
    from . import seed
    from .services.listen import listen_word

    words = {}
    for record in seed.iter_records(seed_path):
        row = seed.seed_row(record, now="")
        if not row:
            continue
        item = listen_word(dict(row, id=0), None)
        if row["lemma"] in words or not item["spoken_en"] or not item["gloss_zh"]:
            raise ValueError("词库有重复词头或缺失的中英文读音文本。")
        words[row["lemma"]] = item
    if not words:
        raise ValueError("基础词库为空。")
    return words


@lru_cache(maxsize=2)
def segments(seed_path: Path) -> tuple[tuple[str, str], ...]:
    return tuple(dict.fromkeys(
        (lang, word[field]) for word in catalogue(seed_path).values()
        for lang, field in (("en-US", "spoken_en"), ("zh-CN", "gloss_zh"))
    ))


@lru_cache(maxsize=2)
def fingerprint(seed_path: Path) -> str:
    data = json.dumps(sorted(segments(seed_path)), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def _has_marker(proof: Path) -> bool:
    return not proof.is_symlink() and proof.is_file() and proof.stat().st_size == 64


def warm_up(cfg: Settings) -> None:
    """Build the shared seed index before serving concurrent requests for a full pack.

    A marker only hints that the index will be useful. Never cache a grant or
    the result of checking a pack against the index.
    """
    if cfg.audio_provider_effective != "polly":
        return
    public = cfg.data_dir / "polly" / cfg.polly_engine / "library.sha256"
    private = cfg.data_dir / "personal-audio"
    if _has_marker(public) or (not private.is_symlink() and any(_has_marker(p) for p in private.glob("*/*/library.sha256"))):
        fingerprint(cfg.seed_path)


def complete(cfg: Settings) -> bool:
    from .personal_audio import directory

    if cfg.audio_provider_effective != "polly":
        return False
    root = directory(cfg) or cfg.data_dir / "polly" / cfg.polly_engine
    proof = root / "library.sha256"
    try:
        return _has_marker(proof) and proof.read_text(encoding="ascii") == fingerprint(cfg.seed_path)
    except (OSError, ValueError, EOFError, zlib.error):
        return False


def _ordered(conn: sqlite3.Connection, words: dict[str, dict]) -> Iterator[tuple[int, str]]:
    """Filter out site additions before slicing, in the same order as an offline export."""
    rows = conn.execute(
        "SELECT id, lemma FROM words WHERE merged_into_word_id IS NULL "
        "ORDER BY stage_min IS NULL, stage_min, learn_rank IS NULL, learn_rank, lemma"
    )
    return ((uid, lemma) for uid, lemma in rows if lemma in words)


def playlist(conn: sqlite3.Connection, cfg: Settings) -> list[dict]:
    """The seed list follows the site's learning order. Never add records to the learner's bank."""
    if not complete(cfg):
        return []
    words = catalogue(cfg.seed_path)
    return [dict(words[lemma], word_id=uid) for uid, lemma in _ordered(conn, words)]


def playlist_group(conn: sqlite3.Connection, cfg: Settings, group: int) -> dict:
    """On the first page include the ID index for group selection and offline downloads.
    Only construct DTOs for the requested group (frontend listen/groups.ts)."""
    if not complete(cfg):
        return {"word_ids": [] if group == 0 else None, "items": []}
    words = catalogue(cfg.seed_path)
    rows = _ordered(conn, words)
    size = 20
    page = [dict(words[lemma], word_id=uid) for uid, lemma in islice(rows, group * size, (group + 1) * size)]
    ids = None
    if group == 0:
        ids = [item["word_id"] for item in page]
        ids.extend(uid for uid, _ in rows)
    return {"word_ids": ids, "items": page}

"""Audit the public seed's learning audio and package only verified Mac cache additions.

Use the project virtual environment. By default this prints counts only. Supply --output
to create learning-main.zip and learning-extra.zip. Each archive contains relative M4A
paths and SHA256SUMS only. Install into a private copy of the matching base directory.
Optionally include offline Serena headwords from a separate tree using --serena.
No synthesis, cloud access, credentials, learner records or cache touches.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from functools import partial
import hashlib
from itertools import batched
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import zipfile

from wd import audio, personal_audio, polly, voice_library
from wd.config import DEFAULT_SEED_PATH
from wd.services import listen

QUERY = """
SELECT w.id, w.lemma, w.display, w.translation, w.pos, wc.content_json
FROM words AS w LEFT JOIN word_contents AS wc
  ON wc.word_id=w.id AND wc.id=w.active_content_id AND wc.status='active'
WHERE w.source='seed' AND w.is_public=1 AND w.is_valid_english=1
  AND w.safe_for_sharing=1 AND w.merged_into_word_id IS NULL
ORDER BY w.lemma
"""
NAME = re.compile(r"([0-9a-f]{2})/\1[0-9a-f]{62}\.m4a")
BATCH = 48


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_clip(root: Path, name: str) -> bytes:
    path = root / name
    if not NAME.fullmatch(name) or path.parent.is_symlink():
        raise ValueError("录音路径异常。")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as src:
        st = os.fstat(src.fileno())
        if not stat.S_ISREG(st.st_mode) or not polly.MIN_BYTES <= st.st_size <= polly.MAX_BYTES:
            raise ValueError(f"文件格式或长度异常：{name}")
        data = src.read(polly.MAX_BYTES + 1)
        if len(data) != st.st_size or data[4:8] != b"ftyp":
            raise ValueError(f"M4A 文件异常：{name}")
        return data


def key(lang: str, text: str) -> str:
    return personal_audio.clip_path(Path(), lang, text).as_posix()


def public_rows(db: Path) -> list[sqlite3.Row]:
    # immutable=1 never creates WAL sidecars. Only use it on a stable, checkpointed file.
    def state():
        for suffix in ("-wal", "-journal"):
            path = Path(str(db) + suffix)
            if path.exists() and path.stat().st_size:
                raise ValueError("源库正在写入，请使用已完成的独立备份或稍后重试。")
        st = db.stat()
        return st.st_ino, st.st_size, st.st_mtime_ns

    before = state()
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)) as conn:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.row_factory = sqlite3.Row
        rows = conn.execute(QUERY).fetchall()
    if before != state():
        raise ValueError("源库在读取时发生变更，请重试。")
    return rows


def candidates(db: Path) -> tuple[dict[str, str], dict[str, str]]:
    words = voice_library.catalogue(DEFAULT_SEED_PATH)
    main, extra = {}, {}
    totals = Counter()

    def add(group: dict[str, str], lang: str, text: str | None, category: str):
        if text:
            name = key(lang, text)
            # A sentence can be an extra on one card and the first example on another.
            if name not in group or group[name].endswith("/other"):
                group[name] = category

    for row in public_rows(db):
        word = dict(row)
        raw = word.pop("content_json")
        base = words.get(word["lemma"])
        if not base or base["display"] != word["display"]:
            raise ValueError("源词条与本版本基础词库不匹配。")
        content = json.loads(raw) if raw is not None else None
        item = listen.listen_word(word, content) if content else base
        totals["seed"] += 1
        totals["active"] += int(bool(content))
        for target, lang in ((main, "en-US"), (extra, "en-GB")):
            add(target, lang, item["spoken_en"], lang + "/word")
            add(target, lang, audio.normalize_text(word["display"]), lang + "/word")
            add(target, lang, item["sentence_en"], lang + "/selected")
        add(main, "zh-CN", item["gloss_zh"], "zh-CN/gloss")
        add(main, "zh-CN", item["sentence_zh"], "zh-CN/selected")
        for ex in (content or {}).get("examples", []):
            en = audio.normalize_text(ex.get("en") or "")
            zh = audio.normalize_text(ex.get("zh") or "", "zh-CN")
            totals["examples"] += 1
            totals["invalid_en"] += int(not en)
            totals["invalid_zh"] += int(not zh)
            for lang in ("en-US", "en-GB"):
                add(extra, lang, en, lang + "/other")
            add(extra, "zh-CN", zh, "zh-CN/other")
    if not totals["active"]:
        raise ValueError("未找到公开基础词条的有效学习内容。")
    for name in main:
        extra.pop(name, None)
    print("公开基础词条及例句统计", dict(totals), flush=True)
    return main, extra


def serena_headwords(directory: Path) -> dict[str, Path]:
    """Only accept the two forms of a seed headword used by the display and listen player."""
    allowed = {
        key("en-GB", text) for word in voice_library.catalogue(DEFAULT_SEED_PATH).values()
        for text in (audio.normalize_text(word["display"]), word["spoken_en"]) if text
    }
    sources = {}
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise ValueError("补充录音目录含有链接。")
        if path.is_dir():
            continue
        name = path.relative_to(directory).as_posix()
        if not path.is_file() or name not in allowed:
            raise ValueError("补充录音必须是基础词库的英音词头。")
        read_clip(directory, name)
        sources[name] = directory
    if not sources:
        raise ValueError("补充录音目录为空。")
    return sources


def plan(db: Path, cache: Path, base: Path, supplements: dict[str, Path] | None = None) -> tuple[list[str], list[str]]:
    main, extra = candidates(db)
    approved = {key(lang, text) for lang, text in voice_library.segments(DEFAULT_SEED_PATH)}
    existing = {f"{d.name}/{f.name}" for d in os.scandir(cache) if d.is_dir(follow_symlinks=False)
                for f in os.scandir(d.path) if f.is_file(follow_symlinks=False) and f.name.endswith(".m4a")}
    print(f"运行缓存 {len(existing)}，不在本次公开文本范围内 {len(existing - main.keys() - extra.keys())}。", flush=True)
    if supplements:
        if any(n in existing or n in approved or extra.get(n) != "en-GB/word" for n in supplements):
            raise ValueError("补充录音不是缺失的公开英音词头。")
        print(f"另外使用 {len(supplements)} 段已离线制备的英音词头。", flush=True)
        existing.update(supplements)
    for name in sorted(approved):
        if not (base / name).is_file() or (base / name).is_symlink() or (base / name).parent.is_symlink():
            raise ValueError("个人版基础包不完整或含链接。")
    shared = approved & existing
    for name in sorted(shared):
        if digest(read_clip(cache, name)) != digest(read_clip(base, name)):
            raise ValueError(f"运行缓存和基础包同名录音内容冲突：{name}")
    print(f"保留基础包 {len(approved)}，其中 {len(shared)} 个同路径 SHA256 一致，不重复打包。", flush=True)

    def additions(label: str, group: dict[str, str]) -> list[str]:
        new = sorted((group.keys() & existing) - approved)
        missing = group.keys() - approved - existing
        print(label, "新增", len(new), dict(Counter(group[k] for k in new)),
              "没有缓存", dict(Counter(group[k] for k in missing)), flush=True)
        if any((base / k).exists() or (base / k).is_symlink() for k in new):
            raise ValueError("增量包与基础目录内的其他文件冲突。")
        return new

    return additions("main", main), additions("extra", extra)


def decode(names: tuple[str, ...], *, cache: Path, ffmpeg: str, work: Path,
           supplements: dict[str, Path] | None = None) -> list[tuple[str, bytes]]:
    # Decode the exact bytes entering the ZIP, in isolated bounded batches. Require output per track.
    sources = supplements or {}
    data = [(name, read_clip(sources.get(name, cache), name)) for name in names]
    with tempfile.TemporaryDirectory(dir=work) as folder:
        cmd = [ffmpeg, "-nostdin", "-v", "error", "-xerror", "-abort_on", "empty_output_stream",
               "-filter_threads", "1"]
        for i, (_, clip) in enumerate(data):
            path = Path(folder) / f"{i}.m4a"
            path.write_bytes(clip)
            cmd.extend(["-protocol_whitelist", "file", "-f", "mov", "-err_detect", "explode",
                        "-threads", "1", "-i", str(path)])
        for i in range(len(data)):
            cmd.extend(["-map", f"{i}:a:0"])
        cmd.extend(["-c:a", "pcm_s16le", "-f", "null", "-"])
        result = subprocess.run(cmd, timeout=90, env={}, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode:
        raise ValueError(f"FFmpeg 解码失败，批次首文件 {names[0]}。")
    return data


def make_zip(label: str, names: list[str], output: Path, cache: Path, ffmpeg: str, jobs: int,
             supplements: dict[str, Path] | None = None) -> None:
    if not names:
        return
    final = output / f"learning-{label}.zip"
    if final.exists() or final.is_symlink():
        raise ValueError(f"已存在 {final.name}，不会覆盖。")
    hashes = {}
    with tempfile.TemporaryDirectory(prefix=".verify-", dir=output) as tmp:
        work = Path(tmp)
        partial_zip = work / final.name
        check = partial(decode, cache=cache, ffmpeg=ffmpeg, work=work, supplements=supplements)
        with zipfile.ZipFile(partial_zip, "x", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
            with ThreadPoolExecutor(max_workers=jobs) as pool:
                for i, group in enumerate(batched(batched(names, BATCH), jobs)):
                    for records in pool.map(check, group):
                        for name, data in records:
                            hashes[name] = digest(data)
                            archive.writestr(name, data)
                    if i % 12 == 0 or len(hashes) == len(names):
                        print(f"{label} 已解码 {len(hashes)}/{len(names)}", flush=True)
            manifest = "".join(f"{sha}  {n}\n" for n, sha in hashes.items()).encode("ascii")
            archive.writestr("SHA256SUMS", manifest)
        with zipfile.ZipFile(partial_zip) as archive:
            if archive.namelist() != names + ["SHA256SUMS"] or archive.read("SHA256SUMS") != manifest:
                raise ValueError("归档清单不匹配。")
            if any(digest(archive.read(name)) != hashes[name] for name in names):
                raise ValueError("归档录音校验失败。")
        with partial_zip.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        os.link(partial_zip, final)
    print(f"{final}  {final.stat().st_size} bytes  SHA256 {sha}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--db", type=Path, required=True, help="只读、无未合并 WAL 的 Mac 数据库")
    p.add_argument("--cache", type=Path, required=True, help="运行时 audio 目录")
    p.add_argument("--base", type=Path, required=True, help="个人版-Mac/audio 目录")
    p.add_argument("--serena", type=Path, help="可选，仅含缺失英音词头的独立离线录音目录")
    p.add_argument("--output", type=Path, help="项目以外的现有私有目录，省略时仅核查")
    p.add_argument("--part", choices=("main", "extra", "both"), default="both")
    p.add_argument("--ffmpeg", default="ffmpeg")
    p.add_argument("--jobs", type=int, choices=range(1, 9), default=4)
    args = p.parse_args()
    os.umask(0o077)
    sources = [path for path in (args.cache, args.base, args.serena) if path]
    if args.db.is_symlink() or not args.db.is_file() or any(
            root.is_symlink() or not root.is_dir() for root in sources):
        p.error("输入路径应为真实本地文件或目录。")
    if args.output:
        if (not args.output.is_dir() or args.output.is_symlink() or args.output.stat().st_mode & 0o077
                or any(args.output.resolve().is_relative_to(path.resolve()) for path in (
                    Path(__file__).parents[1], *sources))):
            p.error("输出目录需要 0700 权限，并位于项目、缓存及基础音频之外。")
        ffmpeg = shutil.which(args.ffmpeg)
        if not ffmpeg:
            p.error("需要 --ffmpeg 指定本机 FFmpeg 可执行文件。")
    supplements = serena_headwords(args.serena.absolute()) if args.serena else {}
    first, rest = plan(args.db.absolute(), args.cache.absolute(), args.base.absolute(), supplements)
    if args.output:
        for label, names in (("main", first), ("extra", rest)):
            if args.part in (label, "both"):
                make_zip(label, names, args.output.resolve(), args.cache.absolute(),
                         os.path.abspath(ffmpeg), args.jobs, supplements)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, sqlite3.Error, OSError, zipfile.BadZipFile, subprocess.TimeoutExpired) as exc:
        sys.exit(f"未完成。{exc}")

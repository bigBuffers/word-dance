r"""Extend one existing full personal recording library on a local Linux filesystem.

Use the site's Python 3.12+ venv as the service user, with pack_learning_audio.py
beside this script. Supply a stable, checkpointed copy of the site's database after
card import. Obtain the archive hashes separately from the trusted packer. Pause
other grant or library changes while installing.

    python -BI install_learning_audio.py --data-dir DATA --username USER --db SNAPSHOT \
        --main learning-main.zip --main-sha256 HASH [--extra learning-extra.zip --extra-sha256 HASH]

Add --check for a read-only preflight, --verify for read-only acceptance. To add
extra later, pass both archives. An identical installation leaves active unchanged.
Revisions share immutable recordings via hard links. Each has its own marker files.
"""
from __future__ import annotations

import argparse
from contextlib import closing, contextmanager, redirect_stdout
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import stat
import sys
import zipfile

from wd import personal_audio, polly, voice_library
from wd.config import DEFAULT_SEED_PATH, Settings


# -I deliberately keeps the script directory off sys.path. Load exactly our sibling.
def load_packer():
    path = Path(__file__).resolve().with_name("pack_learning_audio.py")
    spec = importlib.util.spec_from_file_location("pack_learning_audio", path)
    if spec is None or not spec.loader or path.is_symlink() or not path.is_file():
        raise ValueError("请将 pack_learning_audio.py 与本脚本放在同一目录。")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(condition, message):
    if not condition:
        raise ValueError(message)


def signature(path: Path):
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode), "文件不是普通文件或为符号链接。")
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def snapshot(db: Path):
    for suffix in ("-wal", "-journal"):
        side = Path(str(db) + suffix)
        require(not side.is_symlink() and (not side.exists() or not side.stat().st_size),
                "数据库有未合并的写入，请使用独立的一致性副本。")
    return signature(db)


def recipient(cfg, username, pack):
    with closing(sqlite3.connect(cfg.db_path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA temp_store=MEMORY")
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT id,username,created_at FROM users WHERE username=? COLLATE BINARY AND is_active=1",
                          (username,)).fetchall()
        require(len(rows) == 1, "找不到唯一的已启用账号。")
        n = len(voice_library.catalogue(cfg.seed_path))
        counts = db.execute(f"SELECT count(*),count(DISTINCT lemma) FROM ({pack.QUERY})").fetchone()
        require(tuple(counts) == (n, n), "副本的公开基础词库不完整。")
    return rows[0]


def full_library(cfg, user):
    bound = personal_audio.resolve(cfg, user)
    root = personal_audio.directory(bound)
    require(root is not None and voice_library.complete(bound), "账号尚未授权完整个人基础包或词库版本不匹配。")
    return root


@contextmanager
def lock_account(account: Path, writing: bool):
    # Directory locks serialize copies of this tool without creating a lock file.
    fd = os.open(account, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, (fcntl.LOCK_EX if writing else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def inventory(root: Path, pack):
    recordings, markers = set(), {}
    for entry in root.iterdir():
        require(not entry.is_symlink(), "当前版本含符号链接。")
        if not entry.is_dir():
            require(not entry.name.endswith(".m4a"), "录音不在预期子目录中。")
            markers[entry.name] = signature(entry)
            continue
        require(re.fullmatch("[0-9a-f]{2}", entry.name), "当前版本的录音目录名异常。")
        for clip in entry.iterdir():
            name = f"{entry.name}/{clip.name}"
            require(pack.NAME.fullmatch(name), "当前版本的录音文件名异常。")
            pack.read_clip(root, name)  # O_NOFOLLOW, regular file, bounded size and M4A header
            recordings.add(name)
    return recordings, markers


def manifest(archive, allowed, pack):
    entries = archive.infolist()
    require(2 <= len(entries) <= len(allowed) + 1 and entries[-1].filename == "SHA256SUMS",
            "压缩包为空、清单缺失或录音数超出范围。")
    for info in entries:
        mode = info.external_attr >> 16
        require(info.orig_filename == info.filename and not info.is_dir()
                and stat.S_IFMT(mode) in (0, stat.S_IFREG) and not info.flag_bits & 1
                and info.compress_type == zipfile.ZIP_STORED and info.compress_size == info.file_size,
                "仅接受打包工具生成的未压缩普通文件。")
    names = [i.filename for i in entries[:-1]]
    require(len(set(names)) == len(names) and all(pack.NAME.fullmatch(n) and n in allowed for n in names),
            "存在重复路径或超出本包公开教学内容范围的录音。")
    require(all(polly.MIN_BYTES <= i.file_size <= polly.MAX_BYTES for i in entries[:-1]), "录音长度超出范围。")
    require(entries[-1].file_size == sum(64 + 2 + len(n) + 1 for n in names), "清单大小异常。")
    lines = archive.read(entries[-1]).decode("ascii").splitlines(keepends=True)
    require(len(lines) == len(names), "清单数量不一致。")
    hashes = {}
    for name, line in zip(names, lines, strict=True):
        require(line[64:] == f"  {name}\n" and re.fullmatch("[0-9a-f]{64}", line[:64]), "清单路径或摘要异常。")
        hashes[name] = line[:64]
    return hashes


def clips(path, expected, allowed, pack):
    require(re.fullmatch("[0-9a-fA-F]{64}", expected), "请提供完整 SHA256。")
    before = signature(path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == expected.lower(), "压缩包 SHA256 不匹配。")
        f.seek(0)
        with zipfile.ZipFile(f) as archive:
            for name, sha in manifest(archive, allowed, pack).items():
                data = archive.read(name)
                require(data[4:8] == b"ftyp" and pack.digest(data) == sha, "录音格式或 SHA256 不匹配。")
                yield name, sha, data
    require(before == signature(path), "压缩包在核查时发生变化。")


def clone(root, new, existing, markers):
    # The player never edits these files. Never open an existing recording for writing.
    for name in markers:
        shutil.copy2(root / name, new / name, follow_symlinks=False)
        require(not (new / name).is_symlink(), "标记发生变化。")
        with (new / name).open("rb") as marker:
            os.fsync(marker.fileno())
    for prefix in {n[:2] for n in existing}:
        (new / prefix).mkdir(mode=0o700)
    for name in existing:
        os.link(root / name, new / name, follow_symlinks=False)


def publish(new, root, cfg, user, initial, markers, db_state):
    active = root.parent / "active"
    tmp = new.with_suffix(".tmp")
    # Persist the tree before the active pointer can refer to it.
    for folder in [p for p in new.iterdir() if p.is_dir()] + [new, new.parent]:
        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    pointer = tmp.open("xb")
    try:
        with pointer:
            pointer.write(new.name.encode("ascii"))
            pointer.flush()
            os.fsync(pointer.fileno())
        require(snapshot(cfg.db_path) == db_state, "数据库副本发生变化。")
        require(signature(active) == initial and full_library(cfg, user) == root, "账号授权已变化。")
        current = {p.name: signature(p) for p in root.iterdir() if not p.is_dir() or p.is_symlink()}
        require(current == markers, "授权或试音标记已变化。")
        os.replace(tmp, active)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def extend(args, pack, cfg, user, root, db_state):
    writing = not (args.check or args.verify)
    active = root.parent / "active"
    initial = signature(active)
    existing, markers = inventory(root, pack)
    base = {pack.key(lang, text) for lang, text in voice_library.segments(cfg.seed_path)}
    require(base <= existing, "当前版本缺少基础录音。")
    with redirect_stdout(sys.stderr):
        main, extra = pack.candidates(cfg.db_path)
    parts = [("main", args.main, args.main_sha256, main)]
    if args.extra is not None:
        parts.append(("extra", args.extra, args.extra_sha256, extra))
    result = {"base": len(base), "before": len(existing), "added": 0, "changed": False}
    new = None
    try:
        for label, path, expected, allowed in parts:
            matching = missing = 0
            for name, sha, data in clips(path, expected, allowed, pack):
                if name in existing:
                    require(pack.digest(pack.read_clip(root, name)) == sha, "已有同名录音的摘要不一致，保留原版。")
                    matching += 1
                    continue
                missing += 1
                if not writing:
                    continue
                if new is None:
                    revision = root.parent / secrets.token_hex(16)
                    revision.mkdir(mode=0o700)
                    new = revision
                    clone(root, new, existing, markers)
                dst = new / name
                dst.parent.mkdir(mode=0o700, exist_ok=True)
                with dst.open("xb") as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                require(pack.digest(pack.read_clip(new, name)) == sha, "落盘校验失败。")
            result[label] = {"matches": matching, "missing_before": missing}
            result["added"] += missing
        require(snapshot(cfg.db_path) == db_state, "核查期间数据库副本发生变化。")
        require(signature(active) == initial and full_library(cfg, user) == root, "核查期间账号授权发生变化。")
        if args.verify:
            require(not result["added"], f"当前版本还缺 {result['added']} 段录音。")
        if new is not None:
            publish(new, root, cfg, user, initial, markers, db_state)
            result["changed"] = True
        result["after"] = len(existing) + (result["added"] if writing else 0)
        if args.check:
            result["planned"] = result.pop("added")
        return result
    except BaseException:
        # A signal can arrive after the atomic rename. Never remove a published revision.
        if new is not None and active.read_bytes() != new.name.encode("ascii"):
            shutil.rmtree(new, ignore_errors=True)
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                allow_abbrev=False)
    p.add_argument("--data-dir", type=Path, required=True)
    p.add_argument("--username", required=True)
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--main", type=Path, required=True)
    p.add_argument("--main-sha256", required=True)
    p.add_argument("--extra", type=Path)
    p.add_argument("--extra-sha256")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只读预检，可查看待新增数量")
    mode.add_argument("--verify", action="store_true", help="只读核验，缺少任何包内录音均失败")
    args = p.parse_args()
    if (args.extra is None) != (args.extra_sha256 is None):
        p.error("--extra 和 --extra-sha256 需同时给出。")
    os.umask(0o077)
    require(not args.data_dir.is_symlink() and args.data_dir.is_dir(), "数据目录异常。")
    pack = load_packer()
    cfg = Settings(data_dir=args.data_dir.resolve(), db_path=args.db.absolute(), audio_provider="polly")
    db_state = snapshot(cfg.db_path)
    user = recipient(cfg, args.username, pack)
    root = full_library(cfg, user)
    with lock_account(root.parent, not (args.check or args.verify)):
        require(full_library(cfg, user) == root, "账号授权发生变化，请重新检查。")
        result = extend(args, pack, cfg, user, root, db_state)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, sqlite3.Error, OSError, zipfile.BadZipFile, KeyError, TypeError, EOFError) as exc:
        sys.exit(f"录音核查或安装未完成。{exc}")

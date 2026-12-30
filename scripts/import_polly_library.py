"""Offline import of the CloudShell increment and the original 20-word Polly folder.

.venv/bin/python scripts/import_polly_library.py --zip worddance-polly-full.zip \
    --demo /path/to/original/polly --output /path/to/new-directory

Requires FFmpeg on PATH or --ffmpeg /path/to/ffmpeg. Never reads a learner database.
The destination must not exist. Only a verified directory is published.
"""
from __future__ import annotations

import argparse
import ctypes
from itertools import batched
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import zipfile

from cloudshell_polly import Stop, check_mp3
from polly_manifest import DEMO
from wd import polly, voice_library
from wd.config import DEFAULT_SEED_PATH
from wd.services import listen_audio

MAX_ZIP_BYTES = 1024 * 1024 * 1024
END = struct.Struct("<4s4H2IH")  # CloudShell writes a single ZIP32 archive without comments.


def regular(path: Path, limit: int):
    """Reject links, special files and oversized inputs before reading."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"需要常规文件，不能使用符号链接：{path.name}")
    stream = os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb")
    info = os.fstat(stream.fileno())
    if stat.S_ISREG(info.st_mode) and 0 < info.st_size <= limit:
        return stream
    stream.close()
    raise ValueError(f"文件类型或长度异常：{path.name}")


def layout(demo: Path) -> tuple[bytes, set[Path], set[Path]]:
    if demo.is_symlink() or not demo.is_dir():
        raise ValueError("--demo 应指向包含 sample.txt 和 neural 的原始 polly 目录。")
    with regular(demo / "sample.txt", 4096) as stream:
        marker = stream.read(4097)
    if marker.decode("utf-8").splitlines() != DEMO:
        raise ValueError("sample.txt 不匹配原始 20 词试音包。")

    def name(lang: str, text: str) -> Path:
        return polly.clip_path(Path("polly"), "neural", lang, text)

    words = voice_library.catalogue(DEFAULT_SEED_PATH)
    if not set(DEMO) <= words.keys():
        raise ValueError("试音词与当前基础词库不匹配。")
    originals = {name(lang, words[word][key]) for word in DEMO
                 for lang, key in (("en-US", "spoken_en"), ("zh-CN", "gloss_zh"))}
    segments = voice_library.segments(DEFAULT_SEED_PATH)
    all_names = {name(lang, text) for lang, text in segments}
    if len(originals) != 2 * len(DEMO) or not originals <= all_names or len(all_names) != len(segments):
        raise ValueError("基础词库录音索引异常。")
    for entry in originals:
        if not polly.check_clip(demo / entry.relative_to("polly")):
            raise ValueError(f"试音录音缺失：{entry.name}")
    return marker, originals, all_names - originals


def check_directory(stream, names: set[Path]) -> None:
    """Bound the central directory before zipfile allocates metadata from an untrusted upload."""
    size = os.fstat(stream.fileno()).st_size
    if size < END.size:
        raise ValueError("ZIP 不完整。")
    stream.seek(-END.size, os.SEEK_END)
    magic, disk, start, here, count, length, offset, comment = END.unpack(stream.read(END.size))
    if (magic != b"PK\x05\x06" or disk or start or comment or here != count or count != len(names)
            or length > count * 512 or offset + length + END.size != size):
        raise ValueError(f"需要 CloudShell 原始增量 ZIP，应包含 {len(names)} 个文件。")
    stream.seek(0)


def validate_entries(archive: zipfile.ZipFile, names: set[Path]) -> int:
    remaining = {path.as_posix() for path in names}
    total = 0
    for entry in archive.infolist():
        if (entry.orig_filename != entry.filename or entry.filename not in remaining
                or entry.flag_bits or entry.compress_type != zipfile.ZIP_STORED
                or entry.external_attr & 0x10
                or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG)
                or entry.compress_size != entry.file_size
                or not polly.MIN_BYTES <= entry.file_size <= polly.MAX_BYTES):
            raise ValueError("ZIP 含未预期、重复、非普通文件或格式异常的条目。")
        remaining.remove(entry.filename)
        total += entry.file_size
    if remaining or total > MAX_ZIP_BYTES:
        raise ValueError("ZIP 中的录音不完整或总长度异常。")
    return total


def write_clip(path: Path, data: bytes) -> None:
    try:
        check_mp3(data)
    except Stop as exc:
        raise ValueError(f"{path.name} {exc}") from None
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def verify_audio(ffmpeg: str, scratch: Path, paths: list[Path]) -> None:
    """Use the same file-only, duration-bounded FFmpeg decoder as listening exports."""
    clips = (listen_audio._Part(n, "mp3", p) for n, p in enumerate(paths, 1))
    try:
        for batch in batched(clips, listen_audio.DECODE_BATCH):
            frames = listen_audio._decode_recordings(ffmpeg, scratch, list(batch))
            for clip, pcm in zip(batch, frames, strict=True):
                if not pcm.strip(b"\0"):
                    raise ValueError(f"录音静音：{clip.path.name}")
            done = batch[-1].index
            if done % 1024 == 0 or done == len(paths):
                print(f"FFmpeg 已解码 {done}/{len(paths)} 段。", flush=True)
    except listen_audio.MissingClip as exc:
        raise ValueError(f"录音解码失败：{paths[exc.index - 1].name}") from None


def publish(source: Path, dest: Path) -> None:
    """A normal rename can overwrite an existing empty directory, even after an existence check."""
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(source), os.fsencode(dest)
    if sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        result = libc.renamex_np(src, dst, 4)  # RENAME_EXCL
    elif sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, src, -100, dst, 1)  # AT_FDCWD, RENAME_NOREPLACE
    else:
        raise ValueError("当前系统不支持禁止覆盖的目录发布，请在 macOS 或 Linux 上执行。")
    if result:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), dest)


def import_library(source: Path, demo: Path, output: Path, ffmpeg: str) -> None:
    if output.exists() or output.is_symlink():
        raise ValueError("输出路径已存在，请指定一个全新的目录。")
    dest = output.parent.resolve(strict=True) / output.name
    if dest.is_relative_to(demo.resolve()) or dest.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("请在项目和试音包以外新建私有输出目录。")
    marker, originals, increment = layout(demo)
    with tempfile.TemporaryDirectory(prefix=".wd-polly-", dir=dest.parent) as work:
        scratch = Path(work)
        stage = scratch / "library"
        stage.mkdir(mode=0o700)
        with regular(source, MAX_ZIP_BYTES) as stream:
            check_directory(stream, increment)
            with zipfile.ZipFile(stream, "r") as archive:
                total = validate_entries(archive, increment)
                if shutil.disk_usage(scratch).free < total + 320 * 1024 * 1024:
                    raise ValueError("磁盘空间不足，需为录音和解码临时文件预留空间。")
                print(f"增量 {len(increment)} 段，原试音 {len(originals)} 段。正在校验。", flush=True)
                # Write only paths computed from the local seed. Never extract paths supplied by a ZIP.
                for path in sorted(originals):
                    with regular(demo / path.relative_to("polly"), polly.MAX_BYTES) as clip:
                        write_clip(stage / path, clip.read(polly.MAX_BYTES + 1))
                for path in sorted(increment):
                    write_clip(stage / path, archive.read(path.as_posix()))  # zipfile checks CRC on read.
        verify_audio(ffmpeg, scratch, [stage / p for p in sorted(originals | increment)])
        (stage / "polly" / "sample.txt").write_bytes(marker)
        (stage / "polly" / "neural" / "library.sha256").write_text(
            voice_library.fingerprint(DEFAULT_SEED_PATH), encoding="ascii")
        publish(stage, dest)
    print(f"校验通过，私有目录已生成：{dest / 'polly'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", type=Path, required=True, help="CloudShell 下载的 worddance-polly-full.zip")
    parser.add_argument("--demo", type=Path, required=True, help="原始试音 polly 目录，含 sample.txt 和 neural")
    parser.add_argument("--output", type=Path, required=True, help="尚不存在的目录，父目录必须存在")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg 可执行文件，默认在 PATH 中查找")
    args = parser.parse_args()
    os.umask(0o077)
    ffmpeg = shutil.which(args.ffmpeg)
    if not ffmpeg:
        parser.error("未找到 FFmpeg，请用 --ffmpeg 指定本机可执行文件。")
    import_library(args.zip.expanduser(), args.demo.expanduser(), args.output.expanduser(), os.path.abspath(ffmpeg))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, zipfile.BadZipFile, subprocess.TimeoutExpired) as exc:
        sys.exit(f"导入失败：{exc}")
    except KeyboardInterrupt:
        sys.exit("导入已取消。")

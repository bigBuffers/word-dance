"""Word-Dance 基础词库增量包，适用于普通 AWS CloudShell 的 Python 3.9+。

python3 cloudshell_polly.py
python3 cloudshell_polly.py --synthesize --max-chars 163512

默认仅离线预估。付费运行前请审阅同目录 pending.jsonl 并核对费用与区域。
可以加 --batch-size 3000 分批，或按 Ctrl+C 暂停。每次都在同一账号、同一
CloudShell 区域执行原命令续跑。--region 仅改变 Polly 服务区域。请勿删除缓存。
ZIP 只含本次新增的录音，最后在本地与原有的 20 词试音包合并并做解码检查。
"""
import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import closing, contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import sys
import time
from typing import NamedTuple
import zipfile


MANIFEST_SHA256 = "8347a732e1732377cd7a01c99749be46f2e24f9042582eaf946f6eb393f7172f"
TOTAL, CHARACTERS = 19033, 163512
NAME = "worddance-polly-full.zip"
VOICES = {"en-US": ("Joanna", "en-US"), "zh-CN": ("Zhiyu", "cmn-CN")}
MAX_BYTES = 4 * 1024 * 1024
MIB = 1024 * 1024
INTERVAL = 0.17  # Throttle new requests even when responses arrive together.
WORKERS = 3


class Stop(Exception):
    """A message that can be shown without disclosing SDK details or text."""


class Task(NamedTuple):
    name: str
    voice: str
    code: str
    text: str


def plan(source):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise Stop("pending.jsonl 与制备包不匹配，请重新解压原包。")
    tasks = {}
    for line in raw.decode("utf-8").splitlines():
        row = json.loads(line)
        lang, text = row["lang"], row["text"]
        if (set(row) != {"lang", "text"} or lang not in VOICES or
                not text or " ".join(text.split()) != text):
            raise Stop("清单包含无效条目。")
        voice, code = VOICES[lang]
        tag = f"polly\nneural\n{voice}\n{lang}\n{text}"
        key = hashlib.sha256(tag.encode()).hexdigest()
        name = f"polly/neural/{lang}/{key[:2]}/{key}.mp3"
        if name in tasks:
            raise Stop("清单含重复录音。")
        tasks[name] = Task(name, voice, code, text)
    if len(tasks) != TOTAL or sum(len(t.text) for t in tasks.values()) != CHARACTERS:
        raise Stop("清单数量或字符数不符。")
    return tasks


def check_mp3(data):
    """Check ID3v2 and every MPEG-2 Layer III frame boundary at 24 kHz. Not a decoder."""
    offset = 0
    if data.startswith(b"ID3"):
        if len(data) < 10 or any(x & 0x80 for x in data[6:10]):
            raise Stop("MP3 标签损坏。")
        size = 0
        for byte in data[6:10]:
            size = size * 128 + byte
        offset = 10 + size + (10 if data[3] == 4 and data[5] & 0x10 else 0)
    rates = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0)
    frames = 0
    while offset + 4 <= len(data):
        a, b, c = data[offset:offset + 3]
        rate = rates[c >> 4]
        if a != 0xFF or b & 0xFE != 0xF2 or c & 0x0C != 0x04 or not rate:
            raise Stop("MP3 帧头或采样率异常。")
        offset += 3 * rate + ((c >> 1) & 1)  # 72000 * kbps / 24000 + padding
        frames += 1
    if not (256 <= len(data) <= MAX_BYTES and frames >= 2 and offset == len(data)):
        raise Stop("MP3 长度或帧边界异常。")


def speak(client, task):
    response = client.synthesize_speech(
        Engine="neural", VoiceId=task.voice, LanguageCode=task.code, TextType="text",
        Text=task.text, OutputFormat="mp3", SampleRate="24000",
    )
    with closing(response["AudioStream"]) as stream:
        data = stream.read(MAX_BYTES + 1)
        if (response.get("ContentType") != "audio/mpeg" or
                response.get("RequestCharacters") != len(task.text) or stream.read(1)):
            raise Stop("Polly 响应类型、长度或字符数不符。")
    check_mp3(data)
    return data


def aws_client(region):
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        raise Stop("付费合成需要 boto3，请使用带 AWS SDK 的普通 CloudShell。") from None
    cfg = Config(connect_timeout=6, read_timeout=30, retries={"mode": "standard", "total_max_attempts": 1})
    return boto3.client("polly", region_name=region, endpoint_url=f"https://polly.{region}.amazonaws.com", config=cfg)


@contextmanager
def cache(directory, writing):
    """One persistent database per exact manifest. A NULL clip records a possibly billed request."""
    if directory.is_symlink():
        raise Stop("缓存目录不能是符号链接。")
    if writing:
        directory.mkdir(mode=0o700, exist_ok=True)
    if not directory.exists():
        yield None
        return
    # An exclusive directory lock on a read-only descriptor fails on some network homes.
    lock = directory / "run.lock"
    if not writing and not lock.exists():
        if (directory / "progress.sqlite3").exists():
            raise Stop("缺少进度锁文件，请确认缓存目录完整。")
        yield None
        return
    flags = os.O_RDWR | os.O_CREAT if writing else os.O_RDONLY
    fd = os.open(lock, flags | os.O_NOFOLLOW, 0o600)
    try:
        try:
            mode = fcntl.LOCK_EX if writing else fcntl.LOCK_SH
            fcntl.flock(fd, mode | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("同一目录已有制备任务，请等待。") from None
        path = directory / "progress.sqlite3"
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise Stop("进度文件路径异常。")
        if not writing and not path.exists():
            yield None
            return
        uri = path.as_uri() + ("?mode=rwc" if writing else "?mode=ro")
        with closing(sqlite3.connect(uri, uri=True)) as db:
            if writing:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("CREATE TABLE IF NOT EXISTS clips(name TEXT PRIMARY KEY, sha BLOB, data BLOB)")
            yield db
    finally:
        os.close(fd)


def scan(db, tasks):
    pending = dict(tasks)
    uncertain = set()
    size = 0
    if db is not None:
        for name, digest, data in db.execute("SELECT name, sha, data FROM clips"):
            if name not in tasks:
                raise Stop("缓存和本次清单不匹配。")
            if data is None and digest is None:
                uncertain.add(name)
                continue
            if not data or hashlib.sha256(data).digest() != digest:
                raise Stop("已有缓存校验失败，未自动重新合成。")
            check_mp3(data)
            size += len(data)
            del pending[name]
    return list(pending.values()), uncertain, size


def check_space(home, size, remaining):
    # A local ZIP and the persistent cache coexist. Include SQLite page and ZIP overhead.
    need = size + 32 * 1024 * remaining + 32 * MIB
    if shutil.disk_usage(home).free < need:
        raise Stop(f"家目录空间不足，建议至少再留出 {need // MIB + 1} MiB 可用空间。请保留进度缓存。")


def generate(db, tasks, region, home, size, remaining):
    stopping = False

    def pause(*_):
        nonlocal stopping
        stopping = True

    # Drain successful in-flight replies on a normal pause. A forced kill leaves NULL markers.
    client = aws_client(region)
    previous = {sig: signal.signal(sig, pause) for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    sent = done = attempted = 0
    active = {}
    failure = None
    next_start = 0.0
    started = time.monotonic()
    try:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            while active or (not stopping and sent < len(tasks)):
                submit = not stopping and sent < len(tasks) and len(active) < WORKERS
                delay = max(0, next_start - time.monotonic()) if submit else None
                if active:
                    finished, _ = wait(active, timeout=delay, return_when=FIRST_COMPLETED)
                    for future in finished:
                        task = active.pop(future)
                        try:
                            data = future.result()
                            with db:
                                db.execute("UPDATE clips SET sha=?, data=? WHERE name=?",
                                           (hashlib.sha256(data).digest(), data, task.name))
                            size += len(data)
                            done += 1
                            if done % 100 == 0 or done == len(tasks):
                                seconds = time.monotonic() - started
                                print(f"本批 {done}/{len(tasks)} 段，已用 {seconds / 60:.1f} 分钟，"
                                      f"本批预计还需 {seconds * (len(tasks) - done) / done / 60:.1f} 分钟。", flush=True)
                                check_space(home, size, remaining - done)
                        except Exception as exc:
                            failure = failure or exc
                            stopping = True
                    if finished:
                        continue
                elif delay:
                    time.sleep(delay)
                if not submit or stopping:
                    continue
                task = tasks[sent]
                # Commit before dispatch. Even an interrupted response is never retried silently.
                with db:
                    db.execute("INSERT OR IGNORE INTO clips(name) VALUES (?)", (task.name,))
                active[pool.submit(speak, client, task)] = task
                next_start = time.monotonic() + INTERVAL
                sent += 1
                attempted += len(task.text)
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
        print(f"本次已保存 {done} 段，尝试合成 {attempted} 字符。", flush=True)
        if hasattr(client, "close"):
            client.close()
    if failure is not None:
        raise failure
    if stopping:
        raise Stop("已暂停。回到同一 CloudShell 区域，执行原命令续跑。")


def verify_zip(path, tasks):
    with zipfile.ZipFile(path) as archive:
        if archive.namelist() != list(tasks):
            raise Stop("同名 ZIP 的条目与清单不符，未覆盖。")
        for info in archive.infolist():
            if info.compress_type != zipfile.ZIP_STORED or not 256 <= info.file_size <= MAX_BYTES:
                raise Stop("ZIP 条目类型或长度异常。")
            check_mp3(archive.read(info))  # Also checks CRC.


def clear_partial_export(directory):
    tmp = directory / "export.part"
    if tmp.is_symlink():
        raise Stop("ZIP 临时路径异常。")
    tmp.unlink(missing_ok=True)  # A prior interrupted export. Verified source clips stay in SQLite.


def pack(db, tasks, dest, directory):
    tmp = directory / "export.part"
    try:
        with tmp.open("xb") as fp:
            with zipfile.ZipFile(fp, "w", compression=zipfile.ZIP_STORED) as archive:
                for name in tasks:
                    digest, data = db.execute("SELECT sha, data FROM clips WHERE name=?", (name,)).fetchone()
                    if not data or hashlib.sha256(data).digest() != digest:
                        raise Stop("缓存不完整，无法打包。")
                    archive.writestr(name, data)
            fp.flush()
            os.fsync(fp.fileno())
        verify_zip(tmp, tasks)
        os.link(tmp, dest)  # Publish only a complete archive, without replacing a previous download.
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="仅离线估价（默认）")
    mode.add_argument("--synthesize", action="store_true", help="确认上传本批文字至 Polly 并付费合成")
    parser.add_argument("--region", default="ap-southeast-1", help="Polly 区域，默认新加坡 ap-southeast-1")
    parser.add_argument("--max-chars", type=int, help="本次最多发送多少字符，合成时必填")
    parser.add_argument("--batch-size", type=int, default=TOTAL, help="本次最多生成多少段，默认全部")
    parser.add_argument("--retry-uncertain", action="store_true", help="明确同意重发状态不明的请求，可能重复计费")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z]{2}-[a-z]+-[1-9][0-9]?", args.region) or args.region.startswith("cn-"):
        parser.error("请指定国际区域，例如 ap-southeast-1。")
    if not 1 <= args.batch_size <= TOTAL or (args.max_chars is not None and args.max_chars <= 0):
        parser.error("请检查批次大小和字符上限。")
    if args.synthesize and args.max_chars is None:
        parser.error("付费合成需要 --synthesize 和 --max-chars。")
    if args.retry_uncertain and not args.synthesize:
        parser.error("--retry-uncertain 只能与 --synthesize 一起使用。")

    os.umask(0o077)
    tasks = plan(Path(__file__).resolve().with_name("pending.jsonl"))
    home = Path.home()
    directory = home / (".worddance-polly-" + MANIFEST_SHA256[:12])
    dest = home / NAME
    print(f"区域 {args.region}，Joanna 美音和 Zhiyu 普通话。清单共 {TOTAL} 段、{CHARACTERS} 字符，已扣除 20 词试音包。")
    if dest.is_symlink() or (dest.exists() and not dest.is_file()):
        raise Stop("同名 ZIP 路径异常。")
    if dest.exists():
        verify_zip(dest, tasks)
        print(f"ZIP 已完成，未调用 Polly。\n{dest}")
        return
    with cache(directory, args.synthesize) as db:
        pending, uncertain, size = scan(db, tasks)
        batch = pending[:args.batch_size]
        chars = sum(len(t.text) for t in batch)
        print(f"尚缺 {len(pending)} 段、{sum(len(t.text) for t in pending)} 字符。"
              f"本批 {len(batch)} 段、{chars} 字符。")
        print(f"按每百万字符 16 美元估计，本批 {chars * 16 / 1_000_000:.6f} 美元，未计税费和抵扣。"
              f"按限速至少约 {len(batch) * INTERVAL / 60:.1f} 分钟。", flush=True)
        if uncertain:
            print(f"有 {len(uncertain)} 段、{sum(len(tasks[n].text) for n in uncertain)} 字符状态不明，"
                  "可能已计费。请先核对用量，接受可能重复计费后再加 --retry-uncertain。")
        if not args.synthesize:
            print("仅离线预估，未发送请求。")
            return
        if uncertain and not args.retry_uncertain:
            raise Stop("未重发状态不明的请求。")
        if chars > args.max_chars:
            raise Stop("本批超出 --max-chars，未调用 Polly。可用 --batch-size 减小批次。")
        clear_partial_export(directory)
        check_space(home, size, len(pending))
        if batch:
            generate(db, batch, args.region, home, size, len(pending))
        if len(batch) < len(pending):
            print(f"还剩 {len(pending) - len(batch)} 段，执行同一命令继续。完成全部后才输出 ZIP。")
            return
        print("正在校验并打包，期间请勿关闭 CloudShell。", flush=True)
        pack(db, tasks, dest, directory)
    print(f"在 CloudShell 中选择 Actions → Download file，填写完整路径：\n{dest}")


if __name__ == "__main__":
    try:
        main()
    except Stop as exc:
        sys.exit(f"停止。{exc}")
    except KeyboardInterrupt:
        sys.exit("操作已停止，已发出的请求可能已计费。")
    except Exception as exc:
        # Never print SDK diagnostics, credentials or raw responses.
        code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
        reason = code if re.fullmatch(r"[A-Za-z0-9]{1,64}", str(code)) else type(exc).__name__
        sys.exit(f"停止，错误类型 {reason}。请检查区域、权限、空间和用量，保留进度并先重新离线估价。")

"""Prepare a read-only Polly cache from reviewed UTF-8 JSONL, one {"lang":"en-US","text":"apple"} per line.

    .venv/bin/python scripts/prepare_polly.py --input reviewed.jsonl --output /tmp/polly

The default only plans. Add --verify to decode every existing clip locally.
Only --synthesize --confirm-upload sends text to AWS. The character limit applies
to all missing clips together per invocation, including a resumed invocation.
No application database, .env or AWS credentials are needed for either local mode.
"""

from __future__ import annotations

import argparse
from contextlib import closing
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import NamedTuple

from wd import audio, polly

# https://aws.amazon.com/polly/pricing/ — list USD, excluding taxes, credits and delivery.
USD_PER_MILLION = {"neural": 16, "standard": 4}


class PreparationError(Exception):
    """A message safe to print without exposing input text or SDK diagnostics."""


class Task(NamedTuple):
    line: int
    lang: str
    text: str
    path: Path


def reviewed_row(pairs: list[tuple[str, object]]) -> dict:
    # Check the pairs before dict() would silently discard a duplicate key.
    if len(pairs) != 2 or {key for key, _ in pairs} != {"lang", "text"}:
        raise ValueError
    return dict(pairs)


def read_tasks(source: Path, root: Path, engine: str) -> list[Task]:
    tasks = {}
    with source.open("rb") as rows:
        for line, raw in enumerate(rows, 1):
            try:
                row = json.loads(raw.decode("utf-8"), object_pairs_hook=reviewed_row)
                if not isinstance(row, dict) or not isinstance(row["lang"], str) or not isinstance(row["text"], str):
                    raise ValueError
                lang = row["lang"]
                text = audio.normalize_text(row["text"], lang)
                if lang not in polly.VOICES or not text:
                    raise ValueError
            except (ValueError, RecursionError):
                raise PreparationError(f"第 {line} 行无效。每行只允许 lang、text 两个字符串，语言和文本须符合朗读规则。") from None
            if (lang, text) not in tasks:
                tasks[lang, text] = Task(line, lang, text, polly.clip_path(root, engine, lang, text))
    if not tasks:
        raise PreparationError("清单为空。")
    return list(tasks.values())


def check_mp3(data: bytes, line: int) -> None:
    # Decode bytes through stdin, never a filename or network URL from the manifest.
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-abort_on", "empty_output",
         "-f", "mp3", "-i", "pipe:0", "-map", "0:a:0", "-f", "null", "-"],
        input=data, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
    )
    if result.returncode:
        raise PreparationError(f"第 {line} 行录音未通过 ffmpeg 解码检查。")


def cached(task: Task, verify: bool = False) -> bool:
    path = task.path
    try:
        if not polly.check_clip(path):
            return False
    except ValueError as exc:
        raise PreparationError(f"第 {task.line} 行{exc}") from exc
    if verify:
        check_mp3(path.read_bytes(), task.line)
    return True


def aws_client(region: str):
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        raise PreparationError("合成需要在制备环境安装 boto3。") from None
    # A timed-out request can already have been billed. Never retry it automatically.
    return boto3.client(
        "polly", region_name=region, endpoint_url=f"https://polly.{region}.amazonaws.com",
        config=Config(connect_timeout=5, read_timeout=30, retries={"mode": "standard", "total_max_attempts": 1}),
    )


def synthesize(client, task: Task, engine: str) -> None:
    response = client.synthesize_speech(
        Engine=engine, VoiceId=polly.VOICES[task.lang],
        LanguageCode="cmn-CN" if task.lang == audio.ZH else task.lang,
        TextType="text", Text=task.text, OutputFormat="mp3", SampleRate="24000",
    )
    with closing(response["AudioStream"]) as stream:
        data = stream.read(polly.MAX_BYTES + 1)
        if response["ContentType"] != "audio/mpeg" or not polly.MIN_BYTES <= len(data) <= polly.MAX_BYTES or stream.read(1):
            raise PreparationError(f"第 {task.line} 行返回的录音类型或长度异常。")
    if response["RequestCharacters"] != len(task.text):
        raise PreparationError(f"第 {task.line} 行 AWS 返回的字符数与预算不一致，停止合成。")
    check_mp3(data, task.line)
    with tempfile.NamedTemporaryFile(dir=task.path.parent, prefix=".polly-") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
        os.link(output.name, task.path)  # Publish the complete 0600 file without replacing an existing clip.


def generate(args: argparse.Namespace, missing: list[Task]) -> None:
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory = os.open(args.output, os.O_RDONLY | os.O_DIRECTORY)
    sent = made = 0
    try:
        try:
            fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise PreparationError("另一个制备任务正在使用输出目录。") from None
        with closing(aws_client(args.region)) as client:
            next_request = 0.0
            for task in missing:
                if cached(task):  # another preparation may have finished since the dry-run checks
                    continue
                task.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                if sent + len(task.text) > args.max_chars:
                    raise PreparationError("本次合成将超出字符上限。")
                time.sleep(max(0, next_request - time.monotonic()))
                next_request = time.monotonic() + (0.15 if args.engine == "neural" else 0.025)
                sent += len(task.text)
                try:
                    synthesize(client, task, args.engine)
                except PreparationError:
                    raise
                except Exception as exc:
                    raise PreparationError(f"第 {task.line} 行合成或写入失败，错误类型 {type(exc).__name__}。") from None
                made += 1
                if made % 100 == 0:
                    print(f"已写入 {made} 段。", flush=True)
    finally:
        os.close(directory)
        print(f"本次写入 {made} 段，已尝试合成 {sent} 字符。中断后可重新估价，已完成的文件会跳过。")


def main() -> int:
    parser = argparse.ArgumentParser(description="从人工审定的 JSONL 清单制备 Polly 录音，默认仅离线估价。", allow_abbrev=False)
    parser.add_argument("--input", type=Path, required=True, help="每行仅含 lang 和 text 的 UTF-8 JSON 对象")
    parser.add_argument("--output", type=Path, required=True, help="录音专用目录，例如 /var/lib/word-dance/polly")
    parser.add_argument("--engine", choices=polly.ENGINES, default="neural")
    parser.add_argument("--region", choices=("ap-southeast-1", "ap-northeast-1"), default="ap-southeast-1")
    parser.add_argument("--max-chars", type=int, default=5000, help="本次最多发送的字符数，默认 5000。超额时整批拒绝。")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="仅离线估价（默认）")
    mode.add_argument("--verify", action="store_true", help="用 ffmpeg 离线解码校验，缺失或异常时返回非零")
    mode.add_argument("--synthesize", action="store_true", help="通过 boto3 调用 AWS 付费合成，使用默认凭证链")
    parser.add_argument("--confirm-upload", action="store_true", help="确认已审核清单并同意将文字发往所选 AWS 区域")
    args = parser.parse_args()
    if args.synthesize != args.confirm_upload:
        parser.error("付费合成需同时指定 --synthesize 和 --confirm-upload。")
    if args.max_chars < 1:
        parser.error("--max-chars 必须为正整数。")
    try:
        if args.output.exists() and not args.output.is_dir():
            raise PreparationError("--output 必须为录音目录。")
        tasks = read_tasks(args.input, args.output, args.engine)
        missing = [task for task in tasks if not cached(task, args.verify)]
        chars = sum(len(task.text) for task in missing)
        cost = chars * USD_PER_MILLION[args.engine] / 1_000_000
        print(f"{args.region} / {args.engine}，去重后共 {len(tasks)} 段，缺 {len(missing)} 段，待合成 {chars} 字符。")
        print(f"按公开单价估算合成费 {cost:.6f} 美元，本次上限 {args.max_chars} 字符。", flush=True)
        if args.verify:
            return 1 if missing else 0
        if not args.synthesize or not missing:
            return 0
        if chars > args.max_chars:
            raise PreparationError("待合成字符数超出上限，未发送请求。")
        if not shutil.which("ffmpeg"):
            raise PreparationError("合成前请安装 ffmpeg，用于校验每段录音。")
        generate(args, missing)
        return 0
    except PreparationError as exc:
        print(f"制备失败。{exc}", file=sys.stderr)
    except Exception as exc:
        # SDK errors can echo content or credential details.
        print(f"制备失败。{type(exc).__name__}，请检查文件权限、ffmpeg 或 AWS 配置。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())

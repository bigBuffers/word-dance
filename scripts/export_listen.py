"""Export a personal 跟着听 playlist on the home Mac, using only existing local recordings.

    .venv/bin/python scripts/export_listen.py --source learning --minutes 30
    .venv/bin/python scripts/export_listen.py --source today

The local macOS short name must match the learner's username. No server or login session
is needed. The M4A plays at the original voices' speed in any offline AAC player.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import pwd
import sqlite3
import subprocess
import sys
import tempfile
import wave

from dotenv import dotenv_values

from wd import audio, membership
from wd.config import ConfigError, Settings
from wd.services import listen, listen_audio

SOURCES = {"learning": "学习中", "today": "今日", "known": "已认识"}


def playlist(cfg: Settings, source: str) -> tuple[list[dict], str]:
    username = pwd.getpwuid(os.getuid()).pw_name
    now = datetime.now(timezone.utc)
    with closing(sqlite3.connect(cfg.db_path.as_uri() + "?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN")
        row = conn.execute(
            """SELECT u.id, u.role, u.guardian_user_id, s.accent
               FROM users u JOIN user_settings s ON s.user_id = u.id
               WHERE u.username = ? AND u.is_active = 1""",
            (username,),
        ).fetchone()
        if row is None:
            raise ValueError("没有找到和当前 Mac 用户同名的已启用学习账号。")
        raw = (listen.playlist(conn, row["id"], now) if source == "today"
               else listen.bank_playlist(conn, row["id"], source))
        limit = membership.listen_preview(conn, cfg, dict(row), source, now)
        result = membership.cut(raw, limit)
        if result["locked"]:
            print(f"当前账号仅导出可听部分，共 {len(result['items'])} 词。")
        return result["items"], row["accent"]


def report_progress(count: int, seconds: float) -> None:
    if count % 40 == 0:
        print(f"已拼接 {count} 词，约 {seconds / 60:.1f} 分钟。", flush=True)


def export(cfg: Settings, source: str, start: int, minutes: int | None, dest: Path) -> Path:
    items, accent = playlist(cfg, source)
    if not items:
        raise ValueError(f"「{SOURCES[source]}」暂无可听的单词。")
    if not 1 <= start <= len(items):
        raise ValueError(f"起始序号应在 1 到 {len(items)} 之间。")
    dest.mkdir(parents=True, exist_ok=True)
    print(f"正在导出「{SOURCES[source]}」，从第 {start} 词开始，口音 {accent}。", flush=True)
    try:
        result = listen_audio.render(
            cfg, items[start - 1:], accent, minutes=minutes, zh=True, sentence=True, progress=report_progress,
        )
    except listen_audio.MissingClip as exc:
        index = start + exc.index - 1
        if exc.part is None:
            raise ValueError(f"第 {index} 词没有可朗读的词头。请更换起点。") from exc
        raise ValueError(f"第 {index} 词缺少 {exc.part} 录音，请先在家用网页听完这个词再导出。") from exc
    index = start + result.count - 1
    mm, ss = divmod(result.seconds, 60)
    label = f"磨耳朵-{SOURCES[source]}-{start}至{index}词-{mm}分{ss:02}秒-{datetime.now():%Y%m%d-%H%M%S}"
    path = dest / f"{label}.m4a"
    # Publish a complete 0600 file atomically, even if the destination is on another volume than /tmp.
    with tempfile.NamedTemporaryFile(dir=dest, prefix=".wd-listen-") as output:
        output.write(result.data)
        output.flush()
        os.link(output.name, path)
    if index < len(items):
        print(f"本次导出到第 {index} 词。词序不变时下次可从第 {index + 1} 词开始。")
    else:
        print("已到当前可听列表末尾。")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="把 Mac 上的磨耳朵录音合成一条离线 M4A，供自己听。")
    parser.add_argument("--source", choices=SOURCES, default="learning")
    parser.add_argument("--start", type=int, default=1, help="从第几个词开始，默认 1")
    parser.add_argument("--minutes", type=int, help="目标分钟数，默认 30 分钟，今日默认整份")
    parser.add_argument("--output-dir", type=Path, default=Path.home() / "Downloads")
    args = parser.parse_args()
    if args.minutes is None and args.source != "today":
        args.minutes = 30
    if args.minutes is not None and not 1 <= args.minutes <= 180:
        parser.error("时长应为 1 到 180 分钟。")
    data = Path(os.environ.get("WD_DATA_DIR") or Path.home() / "word-dance-data").expanduser().resolve()
    if not (data / ".env").is_file():
        parser.error("请在家中运行 word-dance 的 Mac 上操作，并检查 WD_DATA_DIR 下的 .env。")
    try:
        cfg = Settings.from_env({**dotenv_values(data / ".env"), "WD_DATA_DIR": str(data)})
        if not listen_audio.available(cfg):
            parser.error("仅支持在家用 Mac 上导出系统语音录音，请检查语音来源和 afconvert。")
        path = export(cfg, args.source, args.start, args.minutes, args.output_dir.expanduser())
    except (ConfigError, ValueError, OSError, sqlite3.Error, audio.AudioError, wave.Error, subprocess.SubprocessError) as exc:
        sys.exit(f"导出失败，未发布音频。{exc}")
    print(f"已保存到 {path}")


if __name__ == "__main__":
    main()

"""Build a local review file for the signed-in OS user's own listening playlist. No network."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from dotenv import dotenv_values

from export_listen import SOURCES, playlist
from wd import audio, seed, voice_library
from wd.config import ConfigError, DEFAULT_SEED_PATH, Settings
from wd.services.listen import listen_word

DEMO = "apple book tree water flower window morning music friend school garden rain river sky cloud mountain road walk run smile".split()


def demo_items() -> list[dict]:
    """A new trial database only has dictionary glosses. Never open the live database for this case."""
    items = {}
    for entry in seed.iter_records(DEFAULT_SEED_PATH):
        if entry.get("lemma") in DEMO and (word := seed.seed_row(entry, now="")):
            items[word["lemma"]] = listen_word({**word, "id": 0}, None)
    if any(key not in items or not items[key]["gloss_zh"] for key in DEMO):
        raise ValueError("示例词或中文释义缺失，请检查随包词库。")
    return [items[key] for key in DEMO]


def main() -> None:
    parser = argparse.ArgumentParser(description="只读本人可听词表，导出供人工审阅的中英文 JSONL，不调用云服务。")
    parser.add_argument("--source", choices=("demo", "library", *SOURCES), default="demo", help="demo 试音及 library 完整词库均不读取个人数据库")
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--limit", type=int, help="最多取几个词，library 默认全部，其他来源默认 20")
    parser.add_argument("--both-accents", action="store_true", help="同时准备美音和英音，默认使用账号口音")
    parser.add_argument("--output", type=Path, required=True, help="新文件，请保存在项目目录以外")
    args = parser.parse_args()
    if args.start < 1 or (args.limit is not None and args.limit < 1):
        parser.error("起点和词数必须大于零。")
    data = Path(os.environ.get("WD_DATA_DIR") or Path.home() / "word-dance-data").expanduser().resolve()
    dest = args.output.expanduser().resolve()
    if dest.is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("请在项目以外保存清单，防止将个人词表加入发布包或版本库。")
    try:
        if args.source == "demo":
            items, accent = demo_items(), "en-US"
        elif args.source == "library":
            items, accent = list(voice_library.catalogue(DEFAULT_SEED_PATH).values()), "en-US"
        else:
            if not (data / ".env").is_file():
                parser.error("请检查 WD_DATA_DIR 和 .env。")
            cfg = Settings.from_env({**dotenv_values(data / ".env"), "WD_DATA_DIR": str(data)})
            items, accent = playlist(cfg, args.source)
        limit = args.limit or (len(items) if args.source == "library" else 20)
        selected = items[args.start - 1:args.start - 1 + limit]
        if not selected:
            parser.error("这个起点没有可听的词。")
        segments: dict[tuple[str, str], None] = {}
        for index, item in enumerate(selected, args.start):
            if not item["spoken_en"]:
                parser.error(f"第 {index} 词缺少可朗读的词头，请检查词表。")
            for key in ("spoken_en", "gloss_zh", "sentence_en", "sentence_zh"):
                if not item[key]:
                    continue
                languages = (audio.ZH,) if key.endswith("_zh") else (audio.ACCENTS if args.both_accents else (accent,))
                for lang in languages:
                    segments[lang, item[key]] = None
        with tempfile.NamedTemporaryFile(dir=dest.parent, mode="w", encoding="utf-8") as out:
            for lang, text in segments:
                print(json.dumps({"lang": lang, "text": text}, ensure_ascii=False), file=out)
            out.flush()
            os.link(out.name, dest)  # refuse to overwrite an already reviewed manifest
        print(f"{len(selected)} 词，{len(segments)} 段，{sum(len(text) for _, text in segments)} 字符。仅已写入本地，请逐行审阅。")
    except FileExistsError:
        parser.error("输出文件已存在，请换一个新文件名。")
    except (OSError, ConfigError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

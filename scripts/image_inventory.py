"""Check public seed images on an explicit data copy. No account, history or private word joins."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_release as release

QUERY = """
SELECT w.lemma, w.stage_min, w.active_image_id, w.image_state,
       c.content_json, i.id, i.file_bytes, i.file_path, i.sha256, i.provider, i.prompt_version, i.mime
FROM words w
LEFT JOIN word_contents c ON c.id=w.active_content_id AND c.word_id=w.id AND c.status='active'
LEFT JOIN word_images i ON i.id=w.active_image_id AND i.word_id=w.id AND i.status='active'
WHERE w.source='seed' AND w.is_public=1 AND w.is_valid_english=1 AND w.merged_into_word_id IS NULL
AND w.safe_for_sharing=1 AND w.created_by_user_id IS NULL
ORDER BY w.stage_min IS NULL, w.stage_min, w.learn_rank, w.lemma
"""
STAGES = {1: "小学", 2: "初中", 3: "高中", 4: "四级", 5: "六级", None: "课标外"}


def line(writer, *fields):
    def safe(value):
        s = "" if value is None else str(value)
        return "'" + s if s.lstrip().startswith(("=", "-", "+", "@")) or s.startswith(("\t", "\r", "\n")) else s
    writer.writerow([safe(value) for value in fields])


def inspect(row, cfg):
    if row["active_image_id"] is None:
        return "无图"
    if row["id"] is None:
        return "指针异常"
    try:
        release.snapshot(cfg, row)
    except (ValueError, OSError):
        return "图片文件异常"
    if release.memo.is_memo(row):
        return "记忆图卡"
    if row["mime"] == "image/svg+xml":
        return "矢量插图"
    return "图库照片"


def run(args, dest):
    cfg = release.target(args.data_dir)
    reviews = json.loads(args.shared.read_text(encoding="utf-8")) if args.shared else {}
    groups = defaultdict(list)
    counts = Counter()
    with closing(sqlite3.connect(release.connection_uri(cfg.db_path, False), uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN")
        with (dest / "全词库配图盘点.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            line(writer, "单词", "最早学段", "当前配图", "状态", "英文首句", "首句中文", "图片摘要")
            for row in conn.execute(QUERY):
                kind = inspect(row, cfg)
                counts[kind] += 1
                examples = json.loads(row["content_json"] or "{}").get("examples") or [{}]
                eg = examples[0]
                line(writer, row["lemma"], STAGES[row["stage_min"]], kind, row["image_state"],
                     eg.get("en"), eg.get("zh"), row["sha256"])
                if row["sha256"]:
                    groups[row["sha256"]].append((row["lemma"], eg.get("zh") or ""))
    repeated = {h: pairs for h, pairs in groups.items() if len(pairs) > 1}
    verdicts = Counter()
    with (dest / "重复配图复核.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        line(writer, "共用单词", "词数", "建议", "区分方法", "例句对照", "图片摘要")
        for h, pairs in sorted(repeated.items()):
            words = sorted(w for w, _ in pairs)
            note = reviews.get(h, {})
            if words != note.get("lemmas"):
                note = {}
            action = note.get("action", "待复核")
            verdicts[action] += 1
            line(writer, " / ".join(words), len(words), action, note.get("comment"),
                 "　".join(f"{w} — {zh}" for w, zh in sorted(pairs)), h)
    print(json.dumps(dict(total=counts.total(), images=counts, shared_groups=len(repeated),
                          shared_words=sum(map(len, repeated.values())), actions=verdicts), ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--shared", type=Path, help="人工复核过的共图记录")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        release.require(not args.out.exists(), "请选择新的输出目录")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            dest = Path(tmp) / "tables"
            dest.mkdir()
            run(args, dest)
            dest.rename(args.out)
    except (ValueError, OSError, sqlite3.Error, KeyError, TypeError) as exc:
        sys.exit(f"图片盘点失败，{exc}")


if __name__ == "__main__":
    main()

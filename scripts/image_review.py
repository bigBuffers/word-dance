"""Build local, self-contained review and recall pages. Only explicit decisions become a release."""
from __future__ import annotations

import argparse
import base64
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_release as release
from image_release import require, sha, unique

TEMPLATES = release.ROOT / "studio" / "review"


def encode(data: bytes, mime="image/svg+xml") -> str:
    return "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")


def fill(template, marker, data):
    html = (TEMPLATES / template).read_text(encoding="utf-8")
    require(html.count(marker) == 1, f"{template} 中缺少唯一数据入口")
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    return html.replace(marker, payload)


def decisions(args, data, digest):
    answers = json.loads(args.decisions.read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(answers["manifest_sha256"] == digest, "清单已变动，须按新版重新复核")
    chosen = answers["decisions"]
    require(isinstance(chosen, dict) and set(chosen) <= set(data["cards"]), "审核记录含未知候选词")
    files, selected = {}, {}
    for word, answer in chosen.items():
        entry = data["cards"][word]
        require(answer["sha256"] == entry["sha256"] and answer["action"] in ("approve", "revise", "skip"),
                f"{word} 审核记录与候选图不匹配")
        if answer["action"] != "approve":
            continue
        path = release.handler.card_file(args.manifest.parent / "cards", word)
        raw = release.read_file(path, release.memo.MAX_BYTES)
        require(sha(raw) == entry["sha256"], f"{word} 在审核后有改动")
        files[path.name] = raw
        selected[word] = dict(entry, approved=True)
    require(selected, "没有逐词选中的新图")
    identifier = data["release_id"][:55] + "-" + sha(release.canonical(selected).encode())[:16]
    manifest = dict(data, release_id=identifier, cards=selected)
    return manifest, files


def build_pages(args, data, digest):
    cfg = release.target(args.data_dir)
    audit = json.loads(args.audit.read_text(encoding="utf-8"), object_pairs_hook=unique) if args.audit else {}
    require(isinstance(audit, dict), "复核说明须按词头列出")
    cards, originals, practice = [], {}, []
    with closing(sqlite3.connect(release.connection_uri(cfg.db_path, False), uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN")
        for lemma in dict.fromkeys([*data["cards"], *audit]):
            entry = data["cards"].get(lemma)
            notes = audit.get(lemma, {})
            basis = entry or notes
            _, row, meaning = release.inspect(conn, cfg, lemma, basis, None, False)
            previous = basis["expected_old_sha256"]
            if notes:
                require(notes["expected_old_sha256"] == previous and notes["first_example"] == basis["first_example"],
                        f"{lemma} 复核依据有变动")
            source = None
            if row:
                ext = "svg" if row["mime"] == "image/svg+xml" else "jpg"
                original = release.image_path(cfg, previous, ext).read_bytes()
                require(sha(original) == previous, f"{lemma} 旧图已变动")
                originals[previous] = encode(original, row["mime"])
                source = {key: row[key] for key in ("title", "creator", "landing_url", "license", "license_url", "provider")}
            info = dict(lemma=lemma, display=basis["display"], first_example=basis["first_example"], meaning=meaning,
                        original=previous, source=source, audit=notes)
            if entry:
                card = release.prepare(args.manifest.parent / "cards", lemma, entry, data["model"])
                plain = release.memo.strip_word_layer(card.svg)
                require(plain, f"{lemma} 缺少无字版本")
                info.update(entry, full=encode(card.svg.encode()), plain=encode(plain.encode()))
                exercise = {k: info[k] for k in ("lemma", "display", "sense_zh", "first_example", "hook_zh", "note_zh", "plain")}
                practice.append(dict(exercise, previous=originals.get(previous), source=source, batch_sha256=digest))
            cards.append(info)
    packet = dict(manifest_sha256=digest, items=cards, originals=originals)
    return {"看图想词.html": fill("recall.html", "__CARDS_JSON__", practice),
            "配图复核.html": fill("review.html", "__REVIEW_JSON__", packet)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--manifest", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True, help="新建的输出目录")
    select = cli.add_mutually_exclusive_group(required=True)
    select.add_argument("--data-dir", type=Path, help="只读的验收数据库和图片副本")
    select.add_argument("--decisions", type=Path, help="复核页导出的决定，仅打包逐词选中的新图")
    cli.add_argument("--audit", type=Path)
    args = cli.parse_args()
    args.action, args.confirm_sha256 = "preview", None
    os.umask(0o077)
    try:
        data, digest = release.load(args)
        require(not args.out.exists(), "输出目录已存在，请选择新目录")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            dest = Path(tmp) / "result"
            dest.mkdir()
            if args.decisions:
                manifest, files = decisions(args, data, digest)
                (dest / "cards").mkdir()
                for filename, raw in files.items():
                    (dest / "cards" / filename).write_bytes(raw)
                (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                print("已打包", len(files), "张候选图，未发布")
            else:
                for filename, page in build_pages(args, data, digest).items():
                    (dest / filename).write_text(page, encoding="utf-8")
            dest.rename(args.out)
        print(args.out)
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError, KeyError, IndexError, TypeError) as exc:
        sys.exit(f"图卡复核失败，{exc}")


if __name__ == "__main__":
    main()

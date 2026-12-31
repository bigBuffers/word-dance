"""Preview, publish or roll back a reviewed memo-1 image batch on an explicit local copy.

    .venv/bin/python -IB scripts/image_release.py preview --data-dir DATA --manifest BATCH/manifest.json
    # After reviewing every card and setting its approved flag, preview again.
    # For publish or rollback add --confirm-sha256 HASH using that final manifest's digest.

Only BATCH/cards/<lemma>.svg files and the named DATA/word-dance.db and DATA/images
participate. No dotenv, migrations, image jobs or network calls. Do not run image pruning
or external file maintenance concurrently. Keep the approved manifest for rollback.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile

from defusedxml import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from wd import db
from wd.clock import now_iso
from wd.config import Settings
from wd.images import handler, memo, sanitize_svg, store


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "JSON 中有重复字段或重复单词")
    return result


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def text(value, limit):
    return isinstance(value, str) and 0 < len(value) <= limit and value.isprintable() and value == " ".join(value.split())


def read_file(path, limit):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= limit, f"文件缺失、链接或过大：{path}")
    return path.read_bytes()


def load(args):
    raw = read_file(args.manifest, 8 * 1024**2)
    digest = sha(raw)
    if args.action != "preview" or args.confirm_sha256:
        require(args.confirm_sha256 == digest, "--confirm-sha256 必须匹配已审核的清单文件")
    data = json.loads(raw.decode(), object_pairs_hook=unique)
    require(isinstance(data, dict) and set(data) == {"release_id", "prompt_version", "model", "cards"}
            and text(data["release_id"], 80) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", data["release_id"])
            and data["prompt_version"] == "memo-1" and text(data["model"], store.MODEL_MAX_CHARS)
            and isinstance(data["cards"], dict) and data["cards"], "清单格式或制图版本错误")
    canonical(data).encode()  # refuse lone surrogates before opening the target
    fields = {"display", "first_example", "expected_old_sha256", "sha256", "approved", "license",
              "alt_zh", "hook_zh", "note_zh", "sense_zh", "composition"}
    for lemma, entry in data["cards"].items():
        require(lemma == handler.normalise_lemma(lemma) and handler.card_file(Path(), lemma) and "_" not in lemma
                and isinstance(entry, dict) and set(entry) == fields, f"{lemma}: 词头或清单字段不正确")
        example = entry["first_example"]
        require(text(entry["display"], 200) and isinstance(example, dict) and set(example) == {"en", "zh"}
                and all(isinstance(s, str) and s.strip() for s in example.values())
                and valid_hash(entry["sha256"])
                and (entry["expected_old_sha256"] is None or valid_hash(entry["expected_old_sha256"]))
                and entry["license"] == "generated" and entry["composition"] == "contain"
                and text(entry["sense_zh"], 200) and text(entry["alt_zh"], store.ALT_MAX_CHARS)
                and text(entry["hook_zh"], store.HOOK_MAX_CHARS)
                and (entry["note_zh"] in (None, "") or text(entry["note_zh"], store.NOTE_MAX_CHARS))
                and type(entry["approved"]) is bool, f"{lemma}: 摘要、例句、许可或图卡元数据不正确")
        require(args.action == "preview" or entry["approved"], f"{lemma}: 尚未逐词批准")
    return data, digest


def prepare(directory, lemma, entry, model):
    require(not directory.is_symlink(), "cards 不能是符号链接")
    raw = read_file(handler.card_file(directory, lemma), memo.MAX_BYTES)
    require(sha(raw) == entry["sha256"], f"{lemma}: SVG 原文件摘要不符")
    card = store.prepare_memo(raw.decode(), entry["display"], model=model, prompt_version="memo-1",
                              **{k: entry[k] for k in ("alt_zh", "hook_zh", "note_zh")})
    aspect = ElementTree.fromstring(card.svg).get("preserveAspectRatio", "xMidYMid")
    require(aspect in {"xMidYMid", "xMidYMid meet"}, f"{lemma}: 图卡须居中完整显示")
    # Run the studio's stronger glyph check against the exact same input bytes.
    # Never pass its cleaned output to prepare_memo: sanitization is not idempotent.
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "card.svg"
        copy.write_bytes(raw)
        proc = subprocess.run([ROOT / "studio/.venv/bin/python", "-IB", ROOT / "studio/tools/check.py",
                               copy, "--word", entry["display"], "--out-dir", tmp, "--no-render"],
                              stdout=subprocess.PIPE, timeout=30)
        report = json.loads(proc.stdout)
        require(proc.returncode == 0 and report["ok"], f"{lemma}: 图卡校验失败 {report.get('errors')}")
        for warning in report["warnings"]:
            print(f"{lemma}: {warning}", file=sys.stderr)
    return card


def target(directory):
    require(not directory.is_symlink() and directory.is_dir(), "数据目录不存在或为链接")
    root = directory.resolve(strict=True)
    database = root / "word-dance.db"
    require(root.stat().st_uid == os.getuid() and not (root.stat().st_mode & 0o022)
            and database.is_file() and not (root / "images").is_symlink(), "数据目录须归当前用户所有且不可共享写入，并有独立数据库")
    for suffix in ("", "-wal", "-shm", "-journal"):
        file = root / (database.name + suffix)
        require(not file.is_symlink() and (not file.exists() or
                (file.is_file() and file.stat().st_nlink == 1 and file.stat().st_uid == os.getuid())),
                "请使用独立的本地数据副本，不能共享数据库文件")
    return Settings(data_dir=root, db_path=database)


def connection_uri(database, writing):
    if writing:
        return database.as_uri() + "?mode=rw"
    # A normal read-only open of a standalone WAL-mode copy creates -wal and
    # -shm files. Never use immutable on a database with uncheckpointed pages.
    wal = database.with_name(database.name + "-wal")
    journal = database.with_name(database.name + "-journal")
    require(not journal.exists() or not journal.stat().st_size, "请使用没有待恢复事务的数据副本")
    if wal.exists() and wal.stat().st_size:
        require(database.with_name(database.name + "-shm").is_file(), "请先将 WAL 合并到独立副本")
        return database.as_uri() + "?mode=ro"
    return database.as_uri() + "?mode=ro&immutable=1"


def image_path(cfg, digest, ext):
    path = cfg.images_dir / store.rel_path(digest, ext)
    require(path.resolve() == path and not path.is_symlink() and not path.parent.is_symlink(),
            "媒体目录或文件不允许指向其他位置")
    return path


def snapshot(cfg, row):
    """Pin the exact row and all of its metadata, excluding only the activation flag."""
    if row is None:
        return None
    digest = row["sha256"]
    require(valid_hash(digest), "原有图像摘要错误")
    ext = "svg" if row["mime"] == "image/svg+xml" else "jpg"
    path = image_path(cfg, digest, ext)
    require(row["file_path"] == store.rel_path(digest, ext) and path.is_file()
            and path.stat().st_size == row["file_bytes"] > 0, f"图像路径错误、缺失或长度不符：{digest}")
    with path.open("rb") as handle:
        require(hashlib.file_digest(handle, "sha256").hexdigest() == digest, f"图像损坏：{digest}")
    meta = {k: row[k] for k in row.keys() if k != "status"}
    return {"id": row["id"], "sha256": digest, "row_sha256": sha(canonical(meta).encode())}


def inspect(conn, cfg, lemma, entry, record, published):
    word = conn.execute("""
        SELECT w.id,w.display,w.active_image_id,w.image_state,c.content_json
        FROM words w JOIN word_contents c ON c.id=w.active_content_id AND c.word_id=w.id AND c.status='active'
        WHERE w.lemma=? AND w.source='seed' AND w.is_public=1 AND w.safe_for_sharing=1
        AND w.is_valid_english=1 AND w.created_by_user_id IS NULL AND w.merged_into_word_id IS NULL
    """, (lemma,)).fetchone()
    require(word and word["display"] == entry["display"], f"{lemma}: 缺少有效公共词条、当前内容或词形不符")
    content = json.loads(word["content_json"], object_pairs_hook=unique)
    require(content["word"] == word["display"] and content["valid"] is True
            and content["examples"] and content["examples"][0] == entry["first_example"],
            f"{lemma}: 当前首句或词形与审批依据不同")
    wid = word["id"]
    active = conn.execute("SELECT * FROM word_images WHERE word_id=? AND status='active'", (wid,)).fetchone()
    require(word["active_image_id"] == (active["id"] if active else None)
            and word["image_state"] in (("ready",) if active else ("none", "failed")),
            f"{lemma}: 图片状态不一致或处理中")
    current = snapshot(cfg, active)
    if record is None:
        require((current and current["sha256"]) == entry["expected_old_sha256"], f"{lemma}: 当前图不符合预期旧图")
        record = {"word_id": wid, "old": current, "old_state": word["image_state"]}
    else:
        require((record["old"] and record["old"]["sha256"]) == entry["expected_old_sha256"],
                f"{lemma}: 批次旧图记录与审批清单不符")
        require(record["word_id"] == wid and current == record["new" if published else "old"]
                and word["image_state"] == ("ready" if published else record["old_state"]),
                f"{lemma}: 已有更新或图卡元数据变更，拒绝覆盖")
        previous = record["old" if published else "new"]
        if previous:
            row = conn.execute("SELECT * FROM word_images WHERE word_id=? AND id=? AND status='superseded'",
                               (wid, previous["id"])).fetchone()
            require(snapshot(cfg, row) == previous, f"{lemma}: 原图记录已变更或撤销，拒绝回退")
    return record, active, content["meaning_zh"]


def restore(conn, record, now):
    # undo_memo intentionally skips older memo cards. Here the exact predecessor
    # can itself be a memo card, or the template with state 'none' or 'failed'.
    conn.execute("UPDATE word_images SET status='superseded' WHERE id=?", (record["new"]["id"],))
    old_id = record["old"] and record["old"]["id"]
    if old_id is not None:
        conn.execute("UPDATE word_images SET status='active' WHERE id=?", (old_id,))
    conn.execute("UPDATE words SET active_image_id=?,image_state=?,updated_at=? WHERE id=?",
                 (old_id, record["old_state"], now, record["word_id"]))


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish(conn, cfg, cards, records, now):
    # Stage in the same filesystem. A failed batch cannot leave a partially active
    # release. Publish immutable bytes without overwriting any pre-existing path.
    with tempfile.TemporaryDirectory(dir=cfg.data_dir, prefix=".image-release-") as tmp:
        staged = Settings(data_dir=Path(tmp), db_path=cfg.db_path)
        for lemma, card in cards.items():
            rec = records[lemma]
            image_id = store.store_memo(conn, staged, rec["word_id"], card, now=now)
            row = conn.execute("SELECT * FROM word_images WHERE id=?", (image_id,)).fetchone()
            rec["new"] = snapshot(staged, row)
        folders = set()
        for rec in records.values():
            digest = rec["new"]["sha256"]
            source, dest = (image_path(c, digest, "svg") for c in (staged, cfg))
            dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not dest.exists():
                os.link(source, dest)
            folders.add(dest.parent)
        # Flush directory entries before committing pointers. A crash before
        # COMMIT can leave only unreferenced immutable files, safe to reuse.
        for folder in (*folders, cfg.images_dir, cfg.data_dir):
            sync_directory(folder)


def run(args):
    manifest, digest = load(args)
    cfg = target(args.data_dir)
    release = manifest["release_id"]
    key = "image_release:" + release
    entries = manifest["cards"]
    cards = {} if args.action == "rollback" else {
        lemma: prepare(args.manifest.parent / "cards", lemma, entry, manifest["model"])
        for lemma, entry in entries.items()}
    writing = args.action != "preview"
    uri = connection_uri(cfg.db_path, writing)
    initial = cfg.db_path.stat()
    with closing(sqlite3.connect(uri, uri=True, autocommit=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA synchronous=FULL")
        with db.tx(conn, immediate=writing):
            now = now_iso()
            saved = db.kv_get(conn, key)
            receipt = json.loads(saved, object_pairs_hook=unique) if saved is not None else None
            if receipt is not None:
                require(receipt["manifest_sha256"] == digest and set(receipt["cards"]) == set(entries)
                        and receipt["state"] in ("published", "rolled_back"), "批次编号已使用，原清单与本次不一致")
            state = receipt["state"] if receipt is not None else "pending"
            require(args.action != "rollback" or receipt is not None, "此库没有该批发布记录")
            require(args.action != "publish" or state != "rolled_back", "此批次已回退，请另建批次重新审核")
            records, review = {}, {}
            for lemma, entry in entries.items():
                prior = receipt["cards"][lemma] if receipt is not None else None
                rec, active, meaning = inspect(conn, cfg, lemma, entry, prior, state == "published")
                if receipt is None:
                    card = cards[lemma]
                    require(not store.memo_unchanged(active, card), f"{lemma}: 此图已生效，请从差量清单移除")
                    require(store.retired_memo(conn, rec["word_id"], card) is None, f"{lemma}: 该图已被管理员撤下")
                    labelled = sanitize_svg.with_label(card.svg, store.aigc_label(card.model, now)).encode()
                    dest = image_path(cfg, sha(labelled), "svg")
                    require(not dest.exists() or read_file(dest, len(labelled)) == labelled,
                            f"{lemma}: 目标缓存文件与新图不符")
                records[lemma] = rec
                review[lemma] = dict(entry, meaning_zh=meaning)

            if args.action == "publish" and state == "pending":
                publish(conn, cfg, cards, records, now)
                state = "published"
                receipt = {"manifest_sha256": digest, "published_at": now, "cards": records}
            elif args.action == "rollback" and state == "published":
                for rec in records.values():
                    restore(conn, rec, now)
                state = "rolled_back"
                receipt["rolled_back_at"] = now
            if receipt is not None:
                for lemma, rec in records.items():
                    inspect(conn, cfg, lemma, entries[lemma], rec, state == "published")
                    review[lemma]["stored_sha256"] = rec["new"]["sha256"]
                if writing and receipt.get("state") != state:
                    receipt["state"] = state
                    db.kv_set(conn, key, canonical(receipt), now=now)
            if "immutable=1" in uri:
                final = cfg.db_path.stat()
                require(os.path.samestat(initial, final) and initial.st_mtime_ns == final.st_mtime_ns
                        and uri == connection_uri(cfg.db_path, False), "预览时数据库已变动，请重新核对")
    return {"action": args.action, "state": state, "data_dir": str(cfg.data_dir), "release_id": release,
            "manifest_sha256": digest, "model": manifest["model"], "cards": review}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("preview", "publish", "rollback"))
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--confirm-sha256")
    os.umask(0o077)
    try:
        print(json.dumps(run(parser.parse_args()), ensure_ascii=False, indent=2))
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError, KeyError, TypeError, IndexError) as exc:
        sys.exit(f"图卡操作失败：{exc}")


if __name__ == "__main__":
    main()

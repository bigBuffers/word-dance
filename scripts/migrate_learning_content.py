#!/usr/bin/env python3
"""Move active teaching material between matching word-Dance seed databases (stdlib only).

    python3 -I migrate_learning_content.py export --db SOURCE --bundle cards.json.gz
    python3 -I migrate_learning_content.py check  --db TARGET --bundle cards.json.gz --sha256 HASH
    python3 -I migrate_learning_content.py import --db TARGET --bundle cards.json.gz --sha256 HASH
    python3 -I migrate_learning_content.py verify --db TARGET --bundle cards.json.gz --sha256 HASH

Pass the file hash from export over a trusted channel. Back up TARGET and pause
workers before import. Only import opens a database writable. A conflict aborts
the whole operation. Local IDs, source jobs, accounts, AI calls and costs never
travel. Existing history, images and target-only words stay in place.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path


FORMAT = "word-dance-learning-content-v1"
MIGRATIONS = (1, *range(8, 24))
MAX_BYTES = 96 * 1024 * 1024
# wd.seed.SEED_COLUMNS plus lemma. Exclude numeric IDs, mutable annotations and ranks.
SEED_FIELDS = """lemma display kind phonetic translation definition pos collins oxford
    exam_tags bnc frq exchange_json stage_xs stage_zk stage_gk stage_cet4 stage_cet6
    stage_min cet6_star sources ecdict_id""".split()
PUBLIC = """w.source='seed' AND w.is_public=1 AND w.is_valid_english=1
    AND w.safe_for_sharing=1 AND w.merged_into_word_id IS NULL AND w.created_by_user_id IS NULL"""
FIELDS = {
    "content": ("version", "prompt_version", "model", "content_json", "created_at"),
    "dance": ("spec_json", "model", "prompt_version", "reason", "created_at", "corrected"),
}
CONTENT_KEYS = set("""word valid meaning_zh meaning_en examples collocations mnemonic_zh
    image_keywords image_alt_zh difficulty version prompt_version model created_at""".split())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def obj_keys(value, keys):
    return type(value) is dict and set(value) == set(keys)


def strings(value):
    return type(value) is list and all(isinstance(s, str) for s in value)


def validate_content(item, display):
    require(obj_keys(item, (*FIELDS["content"], "difficulty")), "invalid content columns")
    c = json.loads(item["content_json"], object_pairs_hook=unique_keys)
    require(obj_keys(c, CONTENT_KEYS) and c["word"] == display and c["valid"] is True,
            "content word or schema mismatch")
    require(type(item["version"]) is int and item["version"] > 0
            and type(item["difficulty"]) is int and 1 <= item["difficulty"] <= 5
            and all(c[k] == item[k] for k in ("version", "prompt_version", "model", "created_at", "difficulty"))
            and all(isinstance(c[k], str) for k in CONTENT_KEYS - {
                "valid", "examples", "collocations", "image_keywords", "version", "difficulty"
            }), "inconsistent content metadata")
    require(strings(c["collocations"]) and strings(c["image_keywords"])
            and type(c["examples"]) is list and len(c["examples"]) >= 2
            and all(obj_keys(x, ("en", "zh")) and all(isinstance(t, str) and t.strip() for t in x.values())
                    for x in c["examples"]), "invalid content examples or lists")
    return len(c["examples"])


def validate_dance(item, display):
    require(obj_keys(item, FIELDS["dance"]) and item["corrected"] in (0, 1, None)
            and all(item[k] is None or isinstance(item[k], str) for k in ("model", "prompt_version", "reason"))
            and isinstance(item["created_at"], str), "invalid dance columns")
    d = json.loads(item["spec_json"], object_pairs_hook=unique_keys)
    require(obj_keys(d, ("version", "letters", "stress", "marks", "semantic", "source"))
            and d["version"] == 1 and d["source"] == "claude" and strings(d["letters"])
            and "".join(d["letters"]) == display and obj_keys(d["marks"], ("double", "silent")),
            "dance word or schema mismatch")
    semantic = d["semantic"]
    require(semantic is None or (obj_keys(semantic, ("params", "primitive"))
            and type(semantic["params"]) is dict and set(semantic["params"]) <= {"n", "color"}),
            "invalid dance semantic")


def integrity(db):
    require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "SQLite quick_check failed")
    require(db.execute("PRAGMA foreign_key_check").fetchone() is None, "SQLite foreign key violation")


def catalogue(db):
    versions = tuple(r[0] for r in db.execute("SELECT version FROM schema_migrations ORDER BY version"))
    require(versions == MIGRATIONS, "expected word-Dance schema 23 and its complete migration history")
    require(not db.execute("SELECT 1 FROM sqlite_schema WHERE type='trigger' AND tbl_name IN "
                           "('words','word_contents','word_dances','jobs')").fetchone(), "unexpected trigger")
    version = db.execute("SELECT value FROM kv WHERE key='seed_version'").fetchone()
    require(version and re.fullmatch("[0-9a-f]{64}", version[0]), "invalid or absent seed_version")
    words = {}
    fingerprint = hashlib.sha256()
    for row in db.execute(f"SELECT id,difficulty,{','.join(SEED_FIELDS)} FROM words w WHERE {PUBLIC} ORDER BY lemma"):
        wid, difficulty, lemma, display = row[:4]
        require(lemma and lemma not in words and display, "duplicate or empty seed word")
        words[lemma] = (wid, display, difficulty)
        fingerprint.update(canonical(row[2:]) + b"\n")
    require(words and len(words) == db.execute("SELECT count(*) FROM words WHERE source='seed'").fetchone()[0],
            "seed contains non-public, merged, untrusted or user-owned records")
    return words, {"version": version[0], "count": len(words), "sha256": fingerprint.hexdigest()}


def active_rows(db, kind):
    # Check BOTH ends. An inner join on the pointer alone would hide a stale or misdirected link.
    columns = ",".join("a." + name for name in FIELDS[kind])
    query = f"""
        SELECT w.lemma,w.active_{kind}_id,w.{kind}_state,a.id,w.difficulty,{columns}
        FROM words w LEFT JOIN word_{kind}s a ON a.word_id=w.id AND a.status='active'
        WHERE {PUBLIC}
    """
    rows = {}
    for lemma, pointer, state, active, difficulty, *values in db.execute(query):
        require(pointer == active and (active is not None) == (state == "ready") and lemma not in rows,
                f"inconsistent active {kind} pointer or state")
        if active is not None:
            item = dict(zip(FIELDS[kind], values))
            if kind == "content":
                item["difficulty"] = difficulty
            rows[lemma] = item
    return rows


def summarize(words, contents, dances):
    examples = 0
    for kind, rows in (("content", contents), ("dance", dances)):
        require(type(rows) is dict and rows.keys() <= words.keys(), f"{kind} contains non-seed words")
        for lemma, item in rows.items():
            display = words[lemma][1]
            if kind == "content":
                examples += validate_content(item, display)
            else:
                validate_dance(item, display)
    return {
        "contents": len(contents), "dances": len(dances), "examples": examples,
        "dance_only": len(dances.keys() - contents.keys()),
        "contents_sha256": digest(canonical(contents)), "dances_sha256": digest(canonical(dances)),
    }


def check_counts(args, seed, summary):
    for key, actual in (("seed", seed["count"]), ("contents", summary["contents"]), ("dances", summary["dances"])):
        expected = getattr(args, "expect_" + key)
        require(expected is None or actual == expected, f"expected {expected} {key}, found {actual}")


def write_bundle(path, bundle):
    raw = canonical(bundle)
    require(len(raw) <= MAX_BYTES, "bundle exceeds limit")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        with temp_path.open("wb") as out:
            with gzip.GzipFile(filename="", fileobj=out, mode="wb", compresslevel=6, mtime=0) as gz:
                gz.write(raw)
            out.flush()
            os.fsync(out.fileno())
        sha = digest(temp_path.read_bytes())
        # Publish only complete files. Never truncate a previous export or a mis-specified database.
        if path.exists():
            require(not path.is_symlink() and path.is_file() and path.stat().st_size <= MAX_BYTES
                    and digest(path.read_bytes()) == sha, "bundle path exists with different contents")
        else:
            os.link(temp_path, path)
        return sha
    finally:
        temp_path.unlink(missing_ok=True)


def read_bundle(args):
    with args.bundle.open("rb") as f:
        compressed = f.read(MAX_BYTES + 1)
    require(len(compressed) <= MAX_BYTES, "compressed bundle exceeds limit")
    sha = digest(compressed)
    require(not args.sha256 or args.sha256.lower() == sha, "bundle SHA-256 mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as f:
        raw = f.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "expanded bundle exceeds limit")
    bundle = json.loads(raw, object_pairs_hook=unique_keys)
    require(obj_keys(bundle, ("format", "schema", "seed", "summary", "contents", "dances"))
            and bundle["format"] == FORMAT and bundle["schema"] == MIGRATIONS[-1], "unsupported bundle format")
    return bundle, sha


def missing_rows(db, words, kind, incoming):
    current = active_rows(db, kind)
    missing = {}
    for lemma, item in incoming.items():
        if lemma in current:
            require(current[lemma] == item, f"conflicting target {kind} for seed word {lemma!r}")
            continue
        wid, _, difficulty = words[lemma]
        if kind == "content":
            require(difficulty in (None, item["difficulty"]), f"target difficulty conflicts for seed word {lemma!r}")
        require(not db.execute(f"SELECT 1 FROM word_{kind}s WHERE word_id=? LIMIT 1", (wid,)).fetchone(),
                f"refusing to reactivate historical {kind} for seed word {lemma!r}")
        missing[wid] = item
    return missing


def pending(db, words, bundle):
    wanted = {kind: {words[k][0] for k in bundle[kind + "s"]} for kind in FIELDS}
    todo = []
    query = """SELECT id,type,status,dedupe_key,payload_json FROM jobs
               WHERE type IN ('generate_content','generate_dance') AND status IN ('queued','running')"""
    for job_id, job_type, status, key, raw in db.execute(query):
        kind = job_type.removeprefix("generate_")
        data = json.loads(raw)
        wid = data.get("word_id") if isinstance(data, dict) else None
        if type(wid) is not int or wid not in wanted[kind]:
            continue
        # Explicit regeneration and operator requests have independent intent.
        if key != f"{kind}:{wid}" or data.get("force") or data.get("operator"):
            continue
        require(status == "queued", f"matching {kind} job running, pause workers before importing")
        todo.append(job_id)
    return todo


def apply_rows(db, missing, jobs):
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for kind, rows in missing.items():
        fields = FIELDS[kind]
        insert = f"INSERT INTO word_{kind}s(word_id,{','.join(fields)}) VALUES (?{',?' * len(fields)})"
        difficulty = ",difficulty=?" if kind == "content" else ""
        update = (f"UPDATE words SET active_{kind}_id=?,{kind}_state='ready',updated_at=?{difficulty} "
                  f"WHERE id=? AND active_{kind}_id IS NULL")
        for wid, item in rows.items():
            new_id = db.execute(insert, (wid, *(item[k] for k in fields))).lastrowid
            args = (new_id, now, item["difficulty"], wid) if difficulty else (new_id, now, wid)
            require(db.execute(update, args).rowcount == 1, f"failed to update {kind} pointer")
    result = db.executemany(
        """UPDATE jobs SET status='done',result_json='{"skipped":"imported_learning_content"}',
           finished_at=?,updated_at=?,locked_at=NULL,locked_by=NULL WHERE id=? AND status='queued'""",
        [(now, now, job_id) for job_id in jobs],
    )
    require(result.rowcount == len(jobs), "job count changed")


def plan(db, words, bundle):
    missing = {kind: missing_rows(db, words, kind, bundle[kind + "s"]) for kind in FIELDS}
    return missing, pending(db, words, bundle)


def run(args):
    writing = args.command == "import"
    exporting = args.command == "export"
    if not exporting:
        bundle, sha = read_bundle(args)
    uri = args.db.resolve(strict=True).as_uri() + ("?mode=rw" if writing else "?mode=ro")
    with closing(sqlite3.connect(uri, uri=True, isolation_level=None, timeout=10)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        if not writing:
            db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN IMMEDIATE" if writing else "BEGIN")
        try:
            integrity(db)
            words, seed = catalogue(db)
            if exporting:
                contents, dances = active_rows(db, "content"), active_rows(db, "dance")
                summary = summarize(words, contents, dances)
                check_counts(args, seed, summary)
                bundle = dict(format=FORMAT, schema=MIGRATIONS[-1], seed=seed, summary=summary,
                              contents=contents, dances=dances)
                sha = write_bundle(args.bundle, bundle)
                changes = {}
            else:
                require(bundle["seed"] == seed, "source and target seed version, count or dictionary digest differ")
                summary = summarize(words, bundle["contents"], bundle["dances"])
                require(summary == bundle["summary"], "invalid bundle counts or content digests")
                check_counts(args, seed, summary)
                missing, jobs = plan(db, words, bundle)
                changes = {"contents": len(missing["content"]), "dances": len(missing["dance"]), "jobs": len(jobs)}
                if writing:
                    apply_rows(db, missing, jobs)
                    integrity(db)
                    words, after = catalogue(db)
                    require(after == seed, "seed changed during import")
                    missing, jobs = plan(db, words, bundle)
                if args.command in ("import", "verify"):
                    require(not any(missing.values()) and not jobs, "missing rows or matching queued jobs remain")
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
    return dict(command=args.command, schema=MIGRATIONS[-1], seed=seed, summary=summary, sha256=sha,
                **({"planned" if args.command == "check" else "changed": changes} if changes else {}))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("export", "check", "import", "verify"))
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--sha256", help="expected SHA-256 of the compressed bundle (from export)")
    for name in ("seed", "contents", "dances"):
        parser.add_argument("--expect-" + name, type=int)
    args = parser.parse_args()
    if args.command == "export" and args.sha256 is not None:
        parser.error("--sha256 only applies when reading a bundle")
    try:
        print(json.dumps(run(args), sort_keys=True))
    except (sqlite3.Error, OSError, EOFError, ValueError, TypeError, KeyError, RecursionError) as exc:
        sys.exit(f"learning content migration failed: {exc}")


if __name__ == "__main__":
    main()

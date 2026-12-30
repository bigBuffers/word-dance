#!/usr/bin/env python3
"""Compare the active public library and an optional learner with a private reference.

Run with the project virtualenv and scripts/migrate_learning_content.py next to this
file. The reference contains counts and digests only. Protect it as a private backup.
Read-only SQLite access. A smoke export uses a temporary directory and no TTS calls.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import migrate_learning_content as material
from wd import audio, personal_audio, polly, schemas, voice_library
from wd.config import DEFAULT_SEED_PATH, Settings
from wd.routers import demo
from wd.services import listen, listen_audio


def need(ok, message):
    if not ok:
        raise ValueError(message)


def file_sha(path):
    need(path.is_file() and not path.is_symlink(), "missing or linked file")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def signature(rows):
    state = hashlib.sha256()
    count = 0
    for row in rows:
        state.update(material.canonical(tuple(row)) + b"\n")
        count += 1
    return {"count": count, "sha256": state.hexdigest()}


def verify_program(root):
    seen = set()
    manifest = root / "SHA256SUMS"
    for line in manifest.read_text().splitlines():
        expected, name = line.split("  ", 1)
        path = root / name
        need(name not in seen and path.resolve().is_relative_to(root), "invalid program manifest")
        need(file_sha(path) == expected, "release file mismatch")
        seen.add(name)
    need({"frontend/dist/index.html", "backend/wd/main.py", "data/seed/vocab.jsonl.gz"} <= seen,
         "incomplete program manifest")
    return file_sha(manifest)


def artwork(db, directory):
    query = f"""SELECT w.lemma,w.active_image_id,w.image_state,i.id,
                       i.file_path,i.sha256,i.file_bytes,i.mime,i.provider,i.provider_ref,
                       i.source_url,i.landing_url,i.title,i.creator,i.creator_url,i.license,
                       i.license_url,i.attribution_text,i.alt_zh,i.hook_zh,i.note_zh,
                       i.width,i.height,i.text_free,i.prompt_version,i.model
                FROM words w LEFT JOIN word_images i ON i.word_id=w.id AND i.status='active'
                WHERE {material.PUBLIC} ORDER BY w.lemma"""
    for lemma, pointer, state, active, name, sha, size, *meta in db.execute(query):
        need(pointer == active and (active is not None) == (state == "ready"), "invalid image link")
        if active is not None:
            path = directory / name
            need(path.resolve().is_relative_to(directory) and path.stat().st_size == size
                 and file_sha(path) == sha, "image bytes differ")
            yield lemma, name, sha, size, *meta


def learner(db, user, baseline):
    # Stable attributes only. Progress is allowed to advance on the receiving site.
    uid = user["id"]
    keys = signature(db.execute(
        """SELECT w.lemma FROM user_words u JOIN words w ON w.id=u.word_id
           WHERE u.user_id=? ORDER BY u.id LIMIT ?""",
        (uid, baseline["words"]["count"] if baseline else -1)))
    # Compare the transferred prefix even after new reviews have been recorded.
    limit = baseline["logs"]["count"] if baseline else -1
    logs = signature(db.execute(
        """SELECT w.lemma,l.action,l.context,l.created_at,l.local_date,l.client_event_id
           FROM review_logs l LEFT JOIN words w ON w.id=l.word_id WHERE l.user_id=?
           ORDER BY l.created_at,1,2,3,5,6 LIMIT ?""", (uid, limit)))
    return {"logs": logs, "words": keys}


def base_clips(seed, personal_root, public_root):
    for lang, text in voice_library.segments(seed):
        private = personal_audio.clip_path(personal_root, lang, text)
        public = polly.clip_path(public_root, "neural", lang, text)
        need(polly.check_clip(private) and polly.check_clip(public), "missing basic recording")
        yield private.name, file_sha(private), public.name, file_sha(public)


def verify_lessons(db, settings, user, contents, all_english, smoke):
    bound = personal_audio.resolve(settings, user)
    need(personal_audio.directory(bound) and voice_library.complete(bound)
         and voice_library.complete(settings), "no complete personal or public voice pack")
    clips = set()
    for item in map(dict, db.execute(f"SELECT w.* FROM words w WHERE {material.PUBLIC} ORDER BY w.lemma")):
        data = contents.get(item["lemma"])
        content = json.loads(data["content_json"]) if data else None
        spoken = listen.listen_word(item, content)
        for key in ("gloss_zh", "sentence_zh"):
            if spoken[key]:
                clips.add(("zh-CN", spoken[key]))
        for lang in (("en-US", "en-GB") if all_english else ("en-US",)):
            for key in ("spoken_en", "sentence_en"):
                if spoken[key]:
                    clips.add((lang, spoken[key]))
            if all_english and content:
                for example in content["examples"]:
                    if text := audio.normalize_text(example["en"]):
                        clips.add((lang, text))
    missing = sum(audio.lookup(bound, lang, text) is None for lang, text in clips)
    need(not missing, f"missing {missing} lesson clips")
    print("Lesson audio verified", len(clips))
    if smoke:
        demo_cards = schemas.DemoResponse.model_validate(
            demo.demo(SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(settings=settings))), db))
        need(len(demo_cards.items) == len(demo.DEMO_LEMMAS) and
             all(x.content and x.content.examples and x.dance and x.image.kind == "svg" for x in demo_cards.items),
             "incomplete public demo")
        items = listen.playlist(db, user["id"], None, cfg=bound)["items"]
        need(items and any(x["sentence_en"] and x["sentence_zh"] for x in items), "no bilingual lesson today")
        catalog = {x["word_id"]: x for x in voice_library.playlist(db, settings)}
        for cfg, group, sentences in ((bound, items, True), (settings, [catalog[x["word_id"]] for x in items], False)):
            result = listen_audio.render(cfg, group, "en-US", minutes=30, zh=True, sentence=sentences, loop=True)
            need(1799 <= result.seconds <= 1920 and result.data[4:8] == b"ftyp", "invalid 30-minute export")
            subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", "pipe:0", "-f", "null", "-"],
                           input=result.data, timeout=180, check=True)
            print("Decoded 30-minute export", audio.provider_for(cfg), result.seconds)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--db", type=Path)
    parser.add_argument("--username")
    parser.add_argument("--app", type=Path, help="extracted release with SHA256SUMS")
    parser.add_argument("--personal-root", type=Path, help="source directory of the basic M4A pack")
    parser.add_argument("--polly-root", type=Path, help="source polly directory containing neural/")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--record", type=Path)
    mode.add_argument("--compare", type=Path)
    parser.add_argument("--all-english", action="store_true", help="require both accents and every readable English sentence")
    parser.add_argument("--smoke", action="store_true", help="test demo and render today's playlists in both versions")
    args = parser.parse_args()
    os.umask(0o077)
    root = args.data_dir.resolve(strict=True)
    path = (args.db or root / "word-dance.db").resolve(strict=True)
    seed = args.app.resolve() / "data/seed/vocab.jsonl.gz" if args.app else DEFAULT_SEED_PATH
    cfg = Settings(data_dir=root, db_path=path, seed_path=seed, audio_provider="polly", polly_engine="neural")
    expected = json.loads(args.compare.read_text()) if args.compare else None
    if (args.smoke or args.all_english) and not (args.compare and args.username):
        parser.error("audio verification requires --compare and --username")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("BEGIN")
        material.integrity(db)
        words, seed_info = material.catalogue(db)
        contents = material.active_rows(db, "content")
        dances = material.active_rows(db, "dance")
        summary = material.summarize(words, contents, dances)
        actual = {"seed": seed_info, "vocab": file_sha(seed), "summary": summary,
                  "images": signature(artwork(db, root / "images")),
                  "order": signature(db.execute(f"SELECT lemma,learn_rank FROM words w WHERE {material.PUBLIC} ORDER BY 1")),
                  "forms": signature(db.execute(f"""SELECT w.lemma,f.form,f.kind FROM words w JOIN word_forms f
                                                    ON f.word_id=w.id WHERE {material.PUBLIC} ORDER BY 1,2,3"""))}
        if args.app:
            actual["release"] = verify_program(args.app.resolve(strict=True))
        if args.username:
            db.row_factory = sqlite3.Row
            user = db.execute("SELECT id,username,created_at FROM users WHERE username=? AND is_active=1",
                              (args.username,)).fetchone()
            need(user is not None, "active learner missing")
            actual["learner"] = learner(db, user, expected.get("learner") if expected else None)
            if args.record:
                need(args.personal_root and args.polly_root, "record requires both audio roots")
                private, public = args.personal_root.resolve(), args.polly_root.resolve()
            else:
                private = personal_audio.directory(personal_audio.resolve(cfg, user))
                public = root / "polly"
                need(private is not None, "private voice grant missing")
            actual["voices"] = signature(base_clips(seed, private, public))
        if args.record:
            with args.record.open("x") as file:
                json.dump(actual, file, sort_keys=True)
        else:
            diff = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
            need(not diff, "mismatch: " + ", ".join(diff))
            if args.username:
                verify_lessons(db, cfg, user, contents, args.all_english, args.smoke)
        print("OK", seed_info["count"], "words,", summary["examples"], "examples,",
              summary["dances"], "dances,", actual["images"]["count"], "image links")


if __name__ == "__main__":
    main()

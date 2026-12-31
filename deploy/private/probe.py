"""Offline Ubuntu rehearsal. Run with the candidate's .venv/bin/python -IB, inside
PrivateNetwork=yes + ProtectSystem=strict, with only the marked snapshot tree writable.
No live passwords, environment files, log payloads or account settings are used.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import uuid

DB = "word-dance.db"
EXPORT = "/api/listen/export"
STAGE = "preflight"


class Failure(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Failure(why)


def preflight(program: Path, data: Path):
    require(re.fullmatch(r"/var/tmp/wd-rehearse-[\w.-]+/data", str(data)) and
            data.resolve(strict=True) == data and data.is_dir(), "not a rehearsal directory")
    marker = data / ".wd-rehearsal"
    require(not marker.is_symlink() and marker.is_file() and marker.stat().st_nlink == 1
            and marker.read_bytes() == os.fsencode(data), "bad rehearsal marker")
    snapshot = data / DB
    require(not snapshot.is_symlink() and snapshot.is_file() and snapshot.stat().st_nlink == 1
            and not any(os.path.lexists(data / n) for n in (".env", DB + "-wal", DB + "-journal", DB + "-shm")),
            "require a standalone snapshot without sidecars or .env")
    require(program.is_absolute() and program.is_relative_to("/opt") and program.resolve(strict=True) == program
            and (program / "backend/wd/__init__.py").is_file()
            and Path(sys.prefix) == program / ".venv", "use the candidate interpreter and absolute /opt release")
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and os.geteuid() != 0
            and {name for _, name in socket.if_nameindex()} == {"lo"}, "require -IB and non-root private network")
    for media in ("images", "personal-audio", "polly"):
        p = data / media
        require(p.is_symlink() and p.is_dir(), "missing media link")


def copy_sample(source, relative, destination):
    src = source / relative
    require(src.resolve(strict=True) == src and src.is_file() and 0 < src.stat().st_size <= 8_000_000,
            "unsafe, missing or oversized sample")
    dst = destination / relative
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copyfile(src, dst)


def fingerprints(database, synthetic=()):
    """Stream the actual work database in one read transaction, including committed WAL rows.

    Keep only in-memory digests. Never print row values or checksums of account data.
    Startup may backfill word_dances.corrected, a derived flag, without changing a dance.
    """
    checks = {}
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as conn:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("BEGIN")

        def collect(name, query, params=()):
            digest = hashlib.sha256()
            count = 0
            for row in conn.execute(query, params):
                digest.update(json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode())
                digest.update(b"\n")
                count += 1
            checks[name] = count, digest.digest()

        # Include the active pointers on words, the full version histories and the
        # image paths, file hashes and captions. Changed links must fail, too.
        collect("words", "SELECT * FROM words WHERE is_public=1 ORDER BY id")
        for name, columns in (
            ("word_contents", "t.*"),
            ("word_dances", "t.id,t.word_id,t.status,t.spec_json,t.model,t.prompt_version,t.reason,t.created_at"),
            ("word_images", "t.*"),
        ):
            collect(name, f"SELECT {columns} FROM {name} t JOIN words w ON w.id=t.word_id WHERE w.is_public=1 ORDER BY t.id")
        for name, key in (("users", "id"), ("user_words", "user_id"), ("review_logs", "user_id")):
            # Exclude only the exact IDs we created, never a username prefix or a row-count cutoff.
            where = f"WHERE {key} NOT IN ({','.join('?' for _ in synthetic)})" if synthetic else ""
            collect(name, f"SELECT * FROM {name} {where} ORDER BY id", synthetic)
    return checks


def verify_retained(database, baseline, synthetic=()):
    current = fingerprints(database, synthetic)
    for name, value in baseline.items():
        require(current[name] == value, f"original {name} records changed in working database")


def manager_source(conn, cfg, personal_root, proof):
    from wd import personal_audio

    # Match a full installation to an active account in the snapshot. Never log the mapping.
    for row in conn.execute("SELECT id, username, created_at FROM users WHERE is_active=1"):
        owner = personal_root / personal_audio._account(cfg, row).name
        active = owner / "active"
        if owner.is_symlink() or active.is_symlink() or not active.is_file() or active.stat().st_size != 32:
            continue
        revision = active.read_text(encoding="ascii")
        if not re.fullmatch("[0-9a-f]{32}", revision):
            continue
        root = owner / revision
        marker = root / "library.sha256"
        if not root.is_symlink() and not marker.is_symlink() and marker.is_file() and marker.read_bytes() == proof:
            return root
    raise Failure("no matching active full personal pack")


def fixtures(cfg, data):
    from wd import db, personal_audio, polly, security, voice_library
    from wd.clock import SYSTEM_CLOCK, to_iso
    from wd.services import listen

    root = cfg.data_dir
    catalogue = voice_library.catalogue(cfg.seed_path)
    proof = voice_library.fingerprint(cfg.seed_path).encode("ascii")
    public = (data / "polly").resolve(strict=True)
    copy_sample(public, Path("neural/library.sha256"), root / "polly")
    require((root / "polly/neural/library.sha256").read_bytes() == proof, "public library revision mismatch")
    with closing(db.connect(cfg.db_path)) as conn:
        require(conn.execute("PRAGMA quick_check").fetchall()[0][0] == "ok"
                and not conn.execute("PRAGMA foreign_key_check").fetchone(), "snapshot integrity failed")
        source = manager_source(conn, cfg, (data / "personal-audio").resolve(strict=True), proof)
        now = SYSTEM_CLOCK.now_utc()
        logins = []
        synthetic = []
        for _ in range(2):
            login = {"username": "probe" + secrets.token_hex(7), "password": secrets.token_urlsafe(24)}
            uid = security.create_user(conn, username=login["username"], password_hash=security.hash_password(login["password"]),
                                       now=now, password_set_at=to_iso(now))
            logins.append(login)
            synthetic.append(uid)
            if len(logins) == 1:
                account = personal_audio._account(cfg, dict(id=uid, username=login["username"], created_at=to_iso(now)))
        # The active pointer and all probe audio are new files in the disposable workspace.
        private = account / secrets.token_hex(16)
        copy_sample(source, Path("library.sha256"), private)
        pointer = account / "active"
        pointer.write_text(private.name, encoding="ascii")
        rows = conn.execute("""
            SELECT w.id,w.lemma,w.display,w.pos,w.translation,c.content_json,i.file_path,i.sha256
            FROM words w JOIN word_contents c ON c.id=w.active_content_id AND c.word_id=w.id AND c.status='active'
            JOIN word_images i ON i.id=w.active_image_id AND i.word_id=w.id AND i.status='active'
            WHERE w.source='seed' AND w.is_public=1 AND w.safe_for_sharing=1 AND w.is_valid_english=1
                AND w.merged_into_word_id IS NULL ORDER BY w.learn_rank IS NULL,w.learn_rank,w.id LIMIT 64
        """)
        items = []
        for row in rows:
            base = catalogue.get(row["lemma"])
            item = listen.listen_word(dict(row), json.loads(row["content_json"]))
            if not base or not all(item[k] for k in ("spoken_en", "gloss_zh", "sentence_en", "sentence_zh")):
                continue
            for key in ("spoken_en", "gloss_zh", "sentence_en", "sentence_zh"):
                lang = "zh-CN" if key.endswith("_zh") else "en-US"
                clip = personal_audio.clip_path(Path(), lang, item[key])
                copy_sample(source, clip, private)
            for key, lang in (("spoken_en", "en-US"), ("gloss_zh", "zh-CN")):
                clip = polly.clip_path(Path(), "neural", lang, base[key])
                copy_sample(public, clip, root / "polly")
            image = row["file_path"]
            require(re.fullmatch(r"[a-f0-9]{2}/[a-f0-9]{64}\.(jpg|svg)", image)
                    and image.split("/")[1].split(".")[0] == row["sha256"], "invalid image path")
            copy_sample((data / "images").resolve(strict=True), Path(image), root / "images")
            items.append((item, base, image, row["sha256"]))
            if len(items) == 5:
                break
        require(len(items) == 5, "insufficient public learning material")
        return logins, pointer, items, tuple(synthetic)


@contextmanager
def server(cfg, sock):
    import uvicorn
    from wd.main import create_app

    app = create_app(cfg, configure_logs=False)
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=cfg.port, proxy_headers=False,
                                       log_config=None, access_log=False, lifespan="on", timeout_graceful_shutdown=5))
    thread = threading.Thread(target=srv.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    try:
        until = time.monotonic() + 60
        while not srv.started:
            require(thread.is_alive() and time.monotonic() < until, "candidate startup failed")
            time.sleep(.1)
        yield
    finally:
        srv.should_exit = True
        thread.join(timeout=10)
        require(not thread.is_alive(), "candidate shutdown timed out")


def call(client, method, path, expected=200, **kwargs):
    result = client.request(method, path, **kwargs)
    require(result.status_code == expected, f"{method} {path.split('?')[0].split('/export/')[0]} returned HTTP {result.status_code}, expected {expected}")
    return result


def learn(client, login, selected, private):
    call(client, "POST", "/api/auth/login", json=login)
    call(client, "POST", "/api/onboarding", json={"stages": ["zk"], "current_stage": "zk",
                                                  "timezone": "Asia/Shanghai", "push_time": "08:00"})
    call(client, "POST", "/api/onboarding/complete")
    flags = call(client, "GET", "/api/auth/me").json()["server"]
    prefix = "personal-full-" if private else "polly-full-"
    require(flags["audio"] and flags["audio_zh"] and flags["audio_key"].startswith(prefix)
            and not flags["ai_enabled"] and flags["membership"], "unexpected account audio flags")
    for item, base, image, sha in selected:
        wid = item["word_id"]
        result = call(client, "POST", f"/api/words/{wid}/mark", json={"action": "known"}).json()
        require(result["state"] == "known", "mark not persisted")
        event = {"client_event_id": str(uuid.uuid4()), "grade": "hard"}
        for repeat in (False, True):
            graded = call(client, "POST", f"/api/bank/study/{wid}/grade", json=event).json()
            require(graded["state"] == "learning" and graded["duplicate"] == repeat, "grade retry mismatch")
        pic = call(client, "GET", f"/media/images/{image}")
        require(hashlib.sha256(pic.content).hexdigest() == sha, "picture mismatch")
    first = selected[0][0 if private else 1]
    for lang, text in (("en-US", first["spoken_en"]), ("zh-CN", first["gloss_zh"])):
        clip = call(client, "GET", "/media/audio", params={"accent": lang, "text": text})
        require(clip.headers.get("content-type") == ("audio/mp4" if private else "audio/mpeg") and len(clip.content) > 256,
                "wrong audio format")
    playlist = call(client, "GET", "/api/bank/playlist?state=learning").json()
    require({row["word_id"] for row in playlist["items"]} == {x[0]["word_id"] for x in selected},
            "learning list did not round-trip")
    return playlist["items"][0]["word_id"]


def export(client, other, wid, private, root, deadline):
    options = dict(source="learning", start=1, start_word_id=wid, assigned_only=False,
                   zh=True, sentence=True, loop=True, minutes=30)
    job = call(client, "POST", EXPORT, 202, json=options).json()
    path = EXPORT + "/" + job["id"]
    require(job["options"]["sentence"] is private, "sentence policy mismatch")
    while True:
        require(time.monotonic() < deadline, "export timeout")
        status = call(client, "GET", EXPORT).json()
        info = status["job"]
        require(status["available"] and info and info["id"] == job["id"] and info["missing_at"] is None,
                "unexpected export status or missing recording")
        if info["state"] == "ready":
            break
        require(info["state"] == "running", "encoder failed")
        time.sleep(.75)
    call(other, "GET", path, 404)
    result = call(client, "GET", path)
    require(result.headers.get("content-type") == "audio/mp4" and result.content[4:8] == b"ftyp"
            and len(result.content) == info["size"] and info["count"] > 5, "invalid download")
    m4a, pcm = root / "download.m4a", root / "decoded.pcm"
    m4a.write_bytes(result.content)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                    "-err_detect", "explode", "-f", "mov", "-i", str(m4a), "-map", "0:a:0", "-ar", "8000",
                    "-ac", "1", "-f", "s16le", str(pcm)], timeout=max(1, min(60, deadline-time.monotonic())),
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    duration = pcm.stat().st_size / 16000
    with pcm.open("rb") as src:
        peak = max(map(abs, memoryview(src.read(160000)).cast("h")), default=0)
    require(1799.9 <= duration <= 1860 and abs(duration-info["seconds"]) < 1 and peak > 100, "silent audio or duration mismatch")
    pcm.unlink()
    m4a.unlink()
    print(f"{'private' if private else 'public'}: full decode {duration:.2f}s, {info['count']} items", flush=True)
    return path, hashlib.sha256(result.content).digest()


def enrollment(cfg, admin, learner):
    """Exercise the public flow only in the copy, using newly generated accounts and our disposable secret."""
    from wd import captcha, db, security
    from wd.clock import SYSTEM_CLOCK, to_iso
    now = SYSTEM_CLOCK.now_utc()
    manager = {"username": "mgr" + secrets.token_hex(7), "password": secrets.token_urlsafe(24)}
    signup = {"username": "new" + secrets.token_hex(7), "password": secrets.token_urlsafe(24)}
    with closing(db.connect(cfg.db_path)) as conn:
        aid = security.create_user(conn, username=manager["username"], password_hash=security.hash_password(manager["password"]),
                                   role="admin", now=now, password_set_at=to_iso(now))
        wid = conn.execute("""SELECT w.id FROM words w JOIN word_images i ON i.id=w.active_image_id
                              WHERE w.is_public=1 AND i.status='active' AND i.provider!='claude_svg'
                              AND w.merged_into_word_id IS NULL ORDER BY w.id LIMIT 1""").fetchone()
        if wid is None:
            wid = conn.execute("SELECT id FROM words WHERE is_public=1 AND active_image_id IS NOT NULL LIMIT 1").fetchone()
    call(admin, "POST", "/api/auth/login", json=manager)
    gate = "/api/admin/registration"
    signup_path = "/api/auth/register"
    call(admin, "POST", gate, json={"enabled": False})
    require(call(learner, "GET", "/api/health").json()["registration_mode"] == "closed", "pause failed")
    call(learner, "POST", signup_path, 403, json=signup)
    call(admin, "POST", gate, json={"enabled": True})
    require(call(learner, "GET", "/api/health").json()["registration_mode"] == "open", "reopen failed")
    call(learner, "POST", signup_path, 400, json=signup)
    require(call(learner, "GET", "/api/auth/captcha").json()["image"].startswith("data:image/png"), "no captcha")
    challenge, answer = captcha.new_challenge(cfg.secret_key, SYSTEM_CLOCK.now_utc())
    token = {k: challenge[k] for k in ("id", "exp", "sig")}
    user = call(learner, "POST", signup_path, 201, json={**signup, "captcha": {**token, "answer": answer}}).json()["user"]
    require(user["role"] == "user", "unexpected signup role")
    call(learner, "POST", gate, 403, json={"enabled": False})
    call(learner, "GET", "/api/admin/reports/image-ranking", 403)
    call(learner, "POST", "/api/auth/logout", 204)
    call(learner, "POST", "/api/auth/login", json=signup)
    word = f"/api/words/{wid[0]}"
    image = call(learner, "GET", word + "/image").json()
    require(image["id"] is not None, "missing sample picture")
    # Compare the change, not absolute counts. An actual user may already have reported this picture.
    params = dict(word_id=wid[0], image_id=image["id"], target="image", status="open")
    listing = "/api/admin/reports"
    def pending():
        return call(admin, "GET", listing, params=params).json()["total"]
    count = pending()
    ids = []
    for reason in ("unmemorable_image", "poor_quality_image"):
        report = dict(target="image", reason=reason, note="probe", image_id=image["id"])
        ids.append(call(learner, "POST", word + "/report", 201, json=report).json()["id"])
    require(pending() == count + 2, "feedback not recorded")
    require(call(admin, "GET", word + "/image").json()["id"] == image["id"], "picture was removed")
    call(learner, "POST", word + "/image/refresh", 403, json={"image_id": image["id"]})
    page = call(admin, "GET", listing + "/image-ranking").json()
    require(page["total"] > 0, "image ranking is empty")
    for rid in ids:
        call(admin, "POST", f"{listing}/{rid}", json={"status": "resolved"})
    require(pending() == count, "feedback not resolved")
    require(call(learner, "GET", word + "/image").json()["id"] == image["id"], "review removed image")
    call(admin, "POST", f"/api/admin/users/{user['id']}", json={"is_active": False})
    call(learner, "GET", "/api/auth/me", 401)
    call(admin, "POST", "/api/auth/logout", 204)
    print("OK: pause, resume, captcha, signup, login, permissions, image reports, review and session revocation", flush=True)
    return aid, user["id"]


def rehearse(program, data, work, deadline):
    global STAGE
    STAGE = "isolated settings"
    ready = hashlib.sha256((program / "deploy/check-private.py").read_bytes()).hexdigest() == (
        "d93e37ece650fbf1a0a30bbb86ebb00ca21a4417fbe5cb3a4bb680569b0c95bf")
    os.environ.clear()
    os.environ.update(PATH="/usr/bin:/bin", HOME=str(work), TMPDIR=str(work), LANG="C.UTF-8",
                      WD_DATA_DIR=str(work), WD_DB_PATH=str(work / DB), WD_SECRET_KEY=secrets.token_hex(32),
                      WD_SEED_PATH=str(program / "data/seed/vocab.jsonl.gz"), WD_FRONTEND_DIST=str(program / "frontend/dist"),
                      WD_HOST="127.0.0.1", WD_REGISTRATION_MODE="open" if ready else "closed", WD_CAPTCHA="on", WD_AI_ENABLED="0", WD_WORKER_ENABLED="0",
                      # A grade can enqueue an annotation and change dance_state even with AI and workers off.
                      WD_AI_DANCE_DAILY_BUDGET_USD="0", WD_IMAGES_ENABLED="0", WD_SVG_VIA_CLAUDE="0",
                      WD_CLAUDE_BIN="/usr/bin/false",
                      WD_AUDIO_PROVIDER="polly", WD_POLLY_ENGINE="neural", WD_MEMBERSHIP_ENABLED="1",
                      WD_SMS_PROVIDER="off", WD_SMTP_HOST="", WD_COOKIE_SECURE="0")
    tempfile.tempdir = str(work)
    logging.disable(logging.CRITICAL)
    import httpx
    from wd.config import Settings, REPO_ROOT

    require(REPO_ROOT == program and shutil.which("ffmpeg"), "wrong code root or FFmpeg missing")
    shutil.copyfile(data / DB, work / DB)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        os.environ["WD_PORT"] = str(sock.getsockname()[1])
        cfg = Settings.from_env()
        require(cfg.data_dir == work and cfg.db_path == work / DB and cfg.audio_provider_effective == "polly"
                and not cfg.worker_enabled and not cfg.ai_enabled and not cfg.ai_dance_daily_budget_usd, "unsafe settings")
        url = f"http://127.0.0.1:{cfg.port}"
        opts = dict(base_url=url, headers={"Origin": url, "X-WD-Request": "1"}, trust_env=False, timeout=20)
        STAGE = "work database before startup"
        baseline = fingerprints(cfg.db_path)
        STAGE = "HTTP startup"
        with server(cfg, sock), httpx.Client(**opts) as private, httpx.Client(**opts) as public:
            health = call(private, "GET", "/api/health").json()
            require(health["status"] == "ok" and not health["needs_setup"] and health["registration_mode"] in ({"open", "closed"} if ready else {"closed"}),
                    "unexpected health flags")
            require(call(private, "GET", "/").content == (cfg.frontend_dist / "index.html").read_bytes(), "SPA mismatch")
            STAGE = "work database after startup"
            verify_retained(cfg.db_path, baseline)
            enrollment_users = ()
            if ready:
                STAGE = "public enrollment and image feedback"
                enrollment_users = enrollment(cfg, private, public)
            STAGE = "sample recordings"
            logins, pointer, selected, synthetic = fixtures(cfg, data)
            STAGE = "login and study"
            first = learn(private, logins[0], selected, True)
            second = learn(public, logins[1], selected, False)
            print("OK: login, onboarding, grading, retries, media, two independent voice settings", flush=True)
            STAGE = "private export"
            a, ha = export(private, public, first, True, work, deadline)
            STAGE = "public export"
            b, hb = export(public, private, second, False, work, deadline)
            require(ha != hb, "identical exports")
            STAGE = "revocation"
            require(pointer.is_relative_to(work / "personal-audio"), "unexpected active path")
            pointer.unlink()
            call(private, "GET", a, 404)
            require(call(private, "GET", EXPORT).json()["job"] is None, "revoked export still visible")
            for client in (private, public):
                require(call(client, "GET", "/api/auth/me").json()["server"]["audio_key"].startswith("polly-full-"),
                        "public voice after revocation")
            call(public, "DELETE", b, 204)
            call(public, "GET", b, 404)
            for client in (private, public):
                call(client, "POST", "/api/auth/logout", 204)
                call(client, "GET", "/api/auth/me", 401)
            print("OK: cross-account denial, private revocation, public deletion, logout", flush=True)
        STAGE = "work database after shutdown"
        verify_retained(cfg.db_path, baseline, synthetic + enrollment_users)
        print("OK: original public words, cards, dances, images, users, bank and history unchanged in working database", flush=True)


def main(program, data):
    sys.path.insert(0, str(program / "backend"))
    os.umask(0o077)
    preflight(program, data)
    with tempfile.TemporaryDirectory(prefix="probe-", dir=data) as tmp:
        rehearse(program, data, Path(tmp), time.monotonic() + 420)


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3:
            raise Failure("expected absolute program and rehearsal data paths")
        main(Path(sys.argv[1]), Path(sys.argv[2]))
    except Exception as error:
        # Never echo account data, paths from the snapshot, HTTP bodies or authentication tokens.
        reason = str(error) if isinstance(error, Failure) else error.__class__.__name__
        sys.exit(f"probe failed at {STAGE}: {reason}")

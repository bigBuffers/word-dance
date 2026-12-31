"""Controlled upgrades of an existing Word Dance site on Ubuntu 24.04."""
import contextlib
import ctypes
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time

OPS = Path("/usr/local/lib/word-dance-private")
sys.path.insert(0, str(OPS))
from backup import APP, DATA, DB, ROOT, backup, exclusive, snapshot

SLOTS = Path("/opt/word-dance-releases")
STATE = ROOT / "program.json"
PENDING = ROOT / "pending.json"
ACCOUNT = pwd.getpwnam("word-dance")
SEED = "data/seed/vocab.jsonl.gz"
MIGRATIONS = "backend/wd/migrations/"
INDEX = "frontend/dist/index.html"
ASSETS = "frontend/dist/assets/"
PREVIOUS = "previous"
SHA = re.compile("[a-f0-9]{64}")
CURRENT = "SHA256SUMS"
PREFLIGHT = "deploy/check-private.py"
CLOSED_ONLY = "2456c42623d47011aefd1588c80825bab00d824bddae678d18f9b1b09558b2f7"
PUBLIC_READY = "d93e37ece650fbf1a0a30bbb86ebb00ca21a4417fbe5cb3a4bb680569b0c95bf"


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def execute(*args):
    return subprocess.check_output(args, text=True, timeout=320).strip()


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def files(app):
    manifest = app / CURRENT
    need(not manifest.is_symlink() and manifest.is_file(), "Missing program manifest")
    listing = {}
    for row in manifest.read_text().splitlines():
        expected, name = row.split("  ", 1)
        path = app / name
        need(SHA.fullmatch(expected) and name not in listing and path.resolve() == path
             and not Path(name).is_absolute() and path.is_relative_to(app)
             and not any(p.startswith(".") for p in Path(name).parts)
             and path.is_file() and sha(path) == expected, f"Invalid release member {name}")
        listing[name] = expected
    need({INDEX, SEED, "backend/wd/main.py", "backend/requirements.txt",
          "deploy/check-private.py", "backend/pyproject.toml"} <= listing.keys(), "Incomplete program")
    for item in (app / "backend/wd").rglob("*"):
        if item.is_file() and "__pycache__" not in item.parts:
            need(str(item.relative_to(app)) in listing, "Unlisted backend source")
    return listing


def db_read(path):
    return contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True))


def compatible(app, database):
    live, future = files(APP), files(app)
    def locked(items):
        return {k: v for k, v in items.items() if k.startswith((MIGRATIONS, "data/seed/"))
                or k in ("backend/requirements.txt", "backend/pyproject.toml", "deploy/check-private.py")}
    old, new = locked(live), locked(future)
    if {old[PREFLIGHT], new[PREFLIGHT]} == {CLOSED_ONLY, PUBLIC_READY}:
        # Only the two reviewed preflight files may cross this boundary, in either direction.
        del old[PREFLIGHT], new[PREFLIGHT]
    need(old == new, "Schema, seed, preflight or dependencies changed. Use a separate migration.")
    schema = sorted((int(k.stem[:4]), k.stem[5:]) for k in (app / MIGRATIONS).glob("*.sql"))
    with db_read(database) as conn, gzip.open(app / SEED) as seed:
        need(conn.execute("SELECT version,name FROM schema_migrations ORDER BY version").fetchall() == schema,
             "Database migrations do not match the release")
        need(conn.execute("SELECT value FROM kv WHERE key='seed_version'").fetchone()
             == (hashlib.file_digest(seed, "sha256").hexdigest(),), "Database seed digest mismatch")
        need(conn.execute("PRAGMA quick_check").fetchall() == [("ok",)], "SQLite integrity failed")
    return live, future


def contents(database, images=False):
    digest = hashlib.sha256()
    with db_read(database) as conn:
        conn.execute("BEGIN")
        for row in conn.execute("""SELECT w.lemma,w.display,w.translation,w.learn_rank,c.content_json,d.spec_json,i.sha256
               FROM words w LEFT JOIN word_contents c ON c.id=w.active_content_id
               LEFT JOIN word_dances d ON d.id=w.active_dance_id LEFT JOIN word_images i ON i.id=w.active_image_id
               WHERE w.is_public=1 ORDER BY w.lemma"""):
            digest.update(json.dumps(row).encode())
        if images:
            for name, ref in conn.execute("SELECT DISTINCT file_path,sha256 FROM word_images WHERE status='active'"):
                path = DATA / "images" / name
                need(path.resolve() == path and path.is_relative_to(DATA / "images") and sha(path) == ref,
                     "Missing or incorrect image file")
    return digest.digest()


def lineage():
    if not STATE.exists():
        return {"manifest": sha(APP / CURRENT), "commit": "baseline", PREVIOUS: None}
    state = json.loads(STATE.read_text())
    need(state["manifest"] == sha(APP / CURRENT), "Program was changed outside the release process")
    return state


def sync_folder(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def store(state, path=STATE):
    temp = path.with_suffix(".new")
    with temp.open("w") as output:
        json.dump(state, output)
        output.flush()
        os.fsync(output.fileno())
    os.replace(temp, path)
    sync_folder(path.parent)


def clear_transaction():
    PENDING.unlink(missing_ok=True)
    sync_folder(ROOT)


def stopped():
    need(execute("systemctl", "show", "-p", "MainPID", "--value", "word-dance.service") == "0",
         "Cannot replace a running program")


def registration():
    env = DATA / ".env"
    need(not env.is_symlink() and env.stat().st_uid == ACCOUNT.pw_uid and not env.stat().st_mode & 0o077,
         "Unexpected service configuration file")
    lines = [line for line in env.read_text().splitlines() if line.strip().startswith("WD_REGISTRATION_MODE")]
    need(len(lines) == 1 and lines[0] in ('WD_REGISTRATION_MODE="closed"', 'WD_REGISTRATION_MODE="open"'),
         "Expected a single explicit registration setting")
    return lines[0].split('"')[1]


def set_registration(mode):
    """Change only the enrollment line while stopped. Never put secrets in the release journal."""
    stopped()
    current = registration()
    need(mode in ("closed", "open"), "Invalid registration setting")
    if current == mode:
        return
    env = DATA / ".env"
    lines = env.read_bytes().splitlines(keepends=True)
    original = f'WD_REGISTRATION_MODE="{current}"'.encode()
    replacement = f'WD_REGISTRATION_MODE="{mode}"'.encode()
    with tempfile.NamedTemporaryFile(dir=DATA, prefix=".enrollment-", delete=False) as handle:
        temp = Path(handle.name)
        try:
            for line in lines:
                handle.write(line.replace(original, replacement) if line.rstrip() == original else line)
            handle.flush()
            os.fchown(handle.fileno(), ACCOUNT.pw_uid, ACCOUNT.pw_gid)
            os.fsync(handle.fileno())
            os.replace(temp, env)
            sync_folder(DATA)
        finally:
            temp.unlink(missing_ok=True)
    need(registration() == mode, "Failed to update registration setting")


def expected_mode():
    mode = registration()
    if mode == "open":
        with db_read(DATA / DB) as conn:
            paused = conn.execute("SELECT value FROM kv WHERE key='auth.registration_paused'").fetchone()
        if paused and paused[0] != "0":
            return "closed"
    return mode


def recover():
    if not PENDING.exists():
        return
    interrupted = json.loads(PENDING.read_text())
    before, after = interrupted["before"], interrupted["after"]
    slot = after[PREVIOUS]["slot"]
    need(re.fullmatch("[a-f0-9]{32}", slot), "Invalid recovery slot")
    other = SLOTS / slot
    need(not other.is_symlink() and other.is_dir(), "Missing recovery slot")
    # Determine which side of the atomic exchange survived. Never overwrite study data.
    stopped()
    files(APP)
    files(other)
    pair = (sha(APP / CURRENT), sha(other / CURRENT))
    intended = (after["manifest"], before["manifest"])
    state = json.loads(STATE.read_text())
    if state == after:
        need(pair == intended, "Inconsistent committed state")
    else:
        need(state == before and pair in (intended, intended[::-1]), "Ambiguous interrupted switch")
        if pair == intended:
            exchange(APP, other)
        need(sha(APP / CURRENT) == before["manifest"], "Failed to recover previous version")
    if "enrollment" in interrupted:
        set_registration(interrupted["enrollment"]["after" if state == after else "before"])
    clear_transaction()
    (ROOT / ("cutover-" + slot + ".db")).unlink(missing_ok=True)
    print("Recovered interrupted switch", state["commit"], flush=True)


def verify_host(domain):
    need(re.fullmatch(r"[a-z0-9][a-z0-9.-]*", domain), "Invalid production domain")
    config = (DATA / ".env").read_text()
    need(f'WD_PUBLIC_URL="https://{domain}"' in config.splitlines(), "Wrong production host")


def running(domain, expected, old_pid=None):
    verify_host(domain)
    pid = execute("systemctl", "show", "-p", "MainPID", "--value", "word-dance.service")
    need(pid.isdigit() and pid != "0" and pid != old_pid and Path("/proc", pid, "cwd").resolve() == APP,
         "Expected systemd process is not serving")
    need(sha(APP / CURRENT) == expected, "Active manifest mismatch")

    def get(path):
        return subprocess.check_output(["curl", "--silent", "--show-error", "--fail", "--max-time", "7",
                                        "--resolve", domain + ":443:127.0.0.1", "https://" + domain + path])
    health = json.loads(get("/api/health"))
    need(health["status"] == "ok" and health["registration_mode"] == expected_mode() and not health["needs_setup"]
         and (health["registration_mode"] != "open" or health["captcha"] is True),
         "Unexpected health response")
    need(get("/") == (APP / INDEX).read_bytes(), "Unexpected deployed frontend")
    demo = json.loads(get("/api/demo"))["items"]
    need(len(demo) == 3 and all(i["content"]["examples"] and i["image"]["kind"] == "svg" for i in demo),
         "Incomplete learning demo")
    assets = re.findall(r'"/(assets/[^"]+\.(?:js|css))"', (APP / INDEX).read_text())
    need(assets, "Frontend assets not found")
    for path in assets:
        need(re.fullmatch(r'assets/[\w.-]+', path) and get("/" + path) == (APP / "frontend/dist" / path).read_bytes(),
             "Live asset mismatch")
    need(pid == execute("systemctl", "show", "-p", "MainPID", "--value", "word-dance.service"), "Process changed")
    return pid


def exchange(first, second):
    # Linux RENAME_EXCHANGE keeps the service, editable package and venv at their original absolute paths.
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    if rename(-100, os.fsencode(first), -100, os.fsencode(second), 2):
        e = ctypes.get_errno()
        raise OSError(e, os.strerror(e))
    sync_folder(first.parent)
    sync_folder(second.parent)


def receive(token, expected):
    need(SHA.fullmatch(expected), "Invalid upload digest")
    with (ROOT / (token + ".tgz")).open("xb") as stream:
        total = 0
        while chunk := sys.stdin.buffer.read(1024 * 1024):
            total += len(chunk)
            need(total <= 128 * 1024**2, "Program upload too large")
            stream.write(chunk)
    need(sha(Path(stream.name)) == expected, "Transfer digest mismatch")


def extract(archive, candidate, expected):
    need(sha(archive) == expected, "Unexpected incoming package")
    total = 0
    seen = set()
    with tarfile.open(archive, "r:gz") as bundle:
        for item in bundle:
            total += item.size
            name = item.name.removeprefix("word-dance/")
            path = candidate / name
            need(item.name.startswith("word-dance/") and item.isreg() and item.name not in seen
                 and not Path(name).is_absolute() and path.resolve() == path and path.is_relative_to(candidate)
                 and not any(p.startswith(".") for p in Path(name).parts) and total < 512 * 1024**2,
                 "Invalid tar archive")
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with bundle.extractfile(item) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            seen.add(item.name)
    need(set(k.removeprefix("word-dance/") for k in seen) == set(files(candidate)) | {CURRENT}, "Unexpected package files")
    shutil.chown(candidate, "word-dance", "word-dance")
    for path in candidate.rglob("*"):
        shutil.chown(path, "word-dance", "word-dance")
    subprocess.run(["cp", "-a", APP / ".venv", candidate / ".venv"], check=True)


def copy_runtime(src, dst):
    path = shutil.copy2(src, dst)
    shutil.chown(path, "word-dance", "word-dance")
    return path


def old_assets(dest):
    source = files(APP)
    for path, digest in source.items():
        if path.startswith(ASSETS):
            target = dest / path
            if target.exists():
                need(sha(target) == digest, "Reused frontend hash with different bytes")
            else:
                copy_runtime(APP / path, target)


def rehearse(candidate):
    with tempfile.TemporaryDirectory(prefix="wd-rehearse-", dir="/var/tmp") as tmp:
        scratch = Path(tmp)
        data = scratch / "data"
        data.mkdir(mode=0o700)
        snapshot(data / DB)
        compatible(candidate, data / DB)
        before = contents(data / DB, images=True)
        marker = data / ".wd-rehearsal"
        marker.write_text(str(data))
        for p in (scratch, data, data / DB, marker):
            shutil.chown(p, "word-dance", "word-dance")
        for name in ("images", "personal-audio", "polly"):
            (data / name).symlink_to(DATA / name, target_is_directory=True)
        # A private network namespace gives the preview its own loopback. Only its copy is writable.
        subprocess.run(["systemd-run", "--pipe", "--wait", "--collect", "--quiet", "--uid=word-dance",
                        "-p", "PrivateNetwork=yes", "-p", "NoNewPrivileges=yes", "-p", "PrivateTmp=yes", "-p", f"BindPaths={scratch}",
                        "-p", "ProtectHome=yes", "-p", "ProtectSystem=strict", "-p", f"ReadWritePaths={data}",
                        "-p", "RuntimeMaxSec=12min", "-p", "MemoryMax=1400M", "-p", "CPUQuota=150%",
                        "-p", "UMask=0077", "--working-directory=" + str(data),
                        candidate / ".venv/bin/python", "-IB", OPS / "probe.py", candidate, data],
                       check=True, timeout=750)
        need(contents(data / DB) == before, "Unexpected library write on clone")
        print("Isolated site check OK", flush=True)


def check_quiet(rescue=False):
    records = execute("journalctl", "-q", "-u", "word-dance", "--since=-20min", "-o", "cat", "--no-pager")
    seen = False
    for line in records.splitlines():
        if not line.startswith("{"):
            continue
        record = json.loads(line)
        seen |= record.get("path") == "/api/demo"
        if (record.get("method") == "POST" and str(record.get("path", "")).startswith("/api/listen/export")
                and record.get("status") == 202):
            raise RuntimeError("Recent listening export. Retry after a quiet 20-minute interval.")
    need(seen or rescue, "Missing application access logs")
    need(subprocess.call(["systemctl", "is-active", "--quiet", "word-dance-backup.service"]) == 3,
         "Daily backup is active or its status is unknown")


def wait_site(domain, expected, last):
    for _ in range(36):
        try:
            return running(domain, expected, last)
        except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError):
            time.sleep(1)
    raise RuntimeError("New process failed HTTPS checks")


@contextlib.contextmanager
def pause_exports(domain):
    # This root-owned directory belongs to the transient systemd unit. Even a
    # SIGKILL removes it at unit teardown, so the proxy cannot stay paused.
    runtime = Path("/run/word-dance-rollout")
    need(os.environ.get("RUNTIME_DIRECTORY") == str(runtime)
         and runtime.stat().st_uid == 0 and not runtime.is_symlink(), "Missing unit runtime directory")
    marker = runtime / "paused"
    marker.touch(mode=0o600, exist_ok=False)
    try:
        status = execute("curl", "--silent", "--show-error",
                         "--max-time", "5", "--resolve", domain + ":443:127.0.0.1",
                         "-X", "POST", "-o", "/dev/null", "-w", "%{http_code}",
                         "https://" + domain + "/api/listen/export")
        need(status == "503", "Proxy did not block new exports")
        yield
    finally:
        marker.unlink(missing_ok=True)


def promote(candidate, domain, before, after, rescue, public):
    with exclusive():
        need(lineage() == before, "Concurrent program change")
        need(execute("systemctl", "is-active", "word-dance-recover.service") == "active", "Boot recovery not armed")
        check_quiet(rescue)
        backup("release")
        compatible(candidate, DATA / DB)
        old_assets(candidate)
        last = (execute("systemctl", "show", "-p", "MainPID", "--value", "word-dance") if rescue
                else running(domain, before["manifest"]))
        check_quiet(rescue)
        with pause_exports(domain):
            switch(candidate, domain, before, after, rescue, last, public)


def switch(candidate, domain, before, after, rescue, last, public):
    policy = sha(candidate / PREFLIGHT)
    old_mode = registration()
    if public:
        need(policy == PUBLIC_READY and old_mode == "closed", "Expected an explicit upgrade from closed registration")
    mode = "open" if public else "closed" if policy == CLOSED_ONLY else old_mode
    store(before)
    store({"before": before, "after": after, "enrollment": {"before": old_mode, "after": mode}}, PENDING)
    finalized = False
    # The unit runs independently of the operator's SSH connection. Never restore a database here.
    try:
        execute("systemctl", "stop", "word-dance.service")
        stopped()
        check_quiet(rescue)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            db = Path(tmp) / DB
            snapshot(db)
            original = contents(db)
            counts = progress(db)
            # Keep a final, verified checkpoint separate from normal daily backup filenames.
            checkpoint = ROOT / ("cutover-" + candidate.name + ".db")
            os.replace(db, checkpoint)
        set_registration(mode)
        exchange(APP, candidate)
        execute("systemctl", "start", "word-dance.service")
        wait_site(domain, after["manifest"], last)
        compatible(APP, DATA / DB)
        need(contents(DATA / DB) == original, "Learning content changed")
        need(all(x >= y for x, y in zip(progress(DATA / DB), counts)), "Study records decreased")
        store(after)
        finalized = True
        clear_transaction()
        checkpoint.unlink(missing_ok=True)
    finally:
        if not finalized:
            execute("systemctl", "stop", "word-dance.service")
            recover()
            execute("systemctl", "start", "word-dance.service")
            wait_site(domain, lineage()["manifest"], None)
            print("Previous program restored; no database replacement.", flush=True)
    print("Promoted", after["commit"], after["manifest"], flush=True)


def progress(db):
    with db_read(db) as conn:
        return [conn.execute("SELECT count(*) FROM " + table).fetchone()[0] for table in
                ("users", "user_words", "review_logs", "word_contents", "word_images", "word_dances")]


def check_exchange(candidate):
    # Exercise both swaps on disposable directories, on the same mount as the live site.
    with tempfile.TemporaryDirectory(dir=SLOTS) as root:
        other = Path(root) / "previous"
        other.mkdir()
        shutil.copyfile(APP / CURRENT, other / CURRENT)
        old, new = sha(other / CURRENT), sha(candidate / CURRENT)
        identity = candidate.stat().st_ino
        exchange(other, candidate)
        try:
            need(other.stat().st_ino == identity and sha(other / CURRENT) == new
                 and sha(candidate / CURRENT) == old, "Dry switch failed")
        finally:
            exchange(other, candidate)
        need(candidate.stat().st_ino == identity and sha(candidate / CURRENT) == new, "Dry rollback failed")
        print("Isolated directory switch and rollback OK", flush=True)


def run(mode, token, domain, commit, digest):
    SLOTS.mkdir(mode=0o711, exist_ok=True)
    need(not SLOTS.is_symlink() and SLOTS.stat().st_uid == 0, "Invalid program store")
    SLOTS.chmod(0o711)
    need(shutil.disk_usage(APP).free > 6 * 1024**3, "Insufficient disk space")
    need(not PENDING.exists(), "Unfinished release. Run the recovery procedure first.")
    before = lineage()
    verify_host(domain)
    rescue = mode == "rollback"
    pid = "rollback" if rescue else running(domain, before["manifest"])
    compatible(APP, DATA / DB)
    print("Site identity, schema, seed and manifest OK", pid, before["commit"], before["manifest"], flush=True)
    if mode == "status":
        print("Effective registration:", expected_mode())
        print("Rollback available:", bool(before.get(PREVIOUS)))
        for unit in ("word-dance", "caddy", "word-dance-backup.timer", "word-dance-vault.timer", "word-dance-recover.service"):
            print(unit, execute("systemctl", "is-active", unit))
        shots = list((ROOT / "restic/snapshots").glob("*"))
        need(shots, "No encrypted backups")
        print("Latest encrypted backup", time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(max(p.stat().st_mtime for p in shots))))
        return
    archive = ROOT / (token + ".tgz")
    candidate = SLOTS / token
    created = None
    try:
        candidate.mkdir(mode=0o700)
        created = candidate.stat().st_ino
        if mode == "rollback":
            previous = before.get(PREVIOUS)
            need(previous and re.fullmatch("[0-9a-f]{32}", previous["slot"]), "No compatible previous program yet")
            # Work on a new slot so rollback never edits a retained release.
            source = SLOTS / previous["slot"]
            need(not source.is_symlink() and source.is_dir() and sha(source / CURRENT) == previous["manifest"],
                 "Previous release missing or changed")
            subprocess.run(["cp", "-a", str(source) + "/.", candidate], check=True)
            commit = previous["commit"]
        else:
            extract(archive, candidate, digest)
        target = sha(candidate / CURRENT)
        compatible(candidate, DATA / DB)
        check_exchange(candidate)
        rehearse(candidate)
        need(sha(candidate / CURRENT) == target, "Candidate changed after preview")
        if not rescue:
            running(domain, before["manifest"])
        if mode == "check":
            check_quiet()
            print("Preflight passed. Production was not restarted.", flush=True)
            return
        if target == before["manifest"]:
            need(mode != "deploy-open", "Opening requires a reviewed program transition")
            print("Identical release. Nothing to restart.", flush=True)
            return
        after = {"manifest": target, "commit": commit, PREVIOUS: {
            "slot": token, "commit": before["commit"], "manifest": before["manifest"]}}
        # Retain the old program even if systemd or storage fails during fault recovery.
        promote(candidate, domain, before, after, rescue, mode == "deploy-open")
        # The previous slot is now two versions behind, and covered by the encrypted pre-release snapshots.
        previous = before.get(PREVIOUS)
        if previous and re.fullmatch("[0-9a-f]{32}", previous["slot"]) and previous["slot"] != token:
            stale = SLOTS / previous["slot"]
            if stale.is_dir() and not stale.is_symlink() and sha(stale / CURRENT) == previous["manifest"]:
                shutil.rmtree(stale)
    finally:
        archive.unlink(missing_ok=True)
        # Never clean a retained version on token collisions, failed restoration or pending recovery.
        if (created is not None and not PENDING.exists() and candidate.is_dir() and not candidate.is_symlink()
                and candidate.stat().st_ino == created and (lineage().get(PREVIOUS) or {}).get("slot") != token):
            shutil.rmtree(candidate)


def main():
    os.umask(0o077)
    if sys.argv[1:] == ["recover"] and os.geteuid() == 0:
        if PENDING.exists():
            with (ROOT / "release.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                recover()
        return
    mode, token, domain, commit, digest = sys.argv[1:]
    need(os.geteuid() == 0 and re.fullmatch("[a-f0-9]{32}", token), "Invalid release operation")
    need(re.fullmatch("(?:tree-)?[a-f0-9]{40}", commit) and SHA.fullmatch(digest), "Invalid source ID")
    if mode == "upload":
        return receive(token, digest)
    need(mode in {"check", "deploy", "deploy-open", "status", "rollback"}, "Unexpected action")
    with (ROOT / "release.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if mode in ("deploy", "deploy-open", "check"):
                (ROOT / (token + ".tgz")).unlink(missing_ok=True)
            sys.exit("Another release task is running. Retry after it finishes.")
        run(mode, token, domain, commit, digest)


if __name__ == "__main__":
    main()

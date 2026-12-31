"""Root-only encrypted backup for the private Ubuntu site. Run via the installed timer."""
import contextlib
import fcntl
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path("/var/backups/word-dance-private")
DATA = Path("/var/lib/word-dance")
APP = Path("/opt/word-dance")
OPS = Path("/usr/local/lib/word-dance-private")
DB = "word-dance.db"
LOCK = ROOT / "operations.lock"
REPO = ROOT / "restic"
KEY = ROOT / "password"


@contextlib.contextmanager
def exclusive():
    with LOCK.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def snapshot(dest):
    source = DATA / DB
    if source.is_symlink() or not source.is_file() or dest.exists():
        raise RuntimeError("Unsafe SQLite source or snapshot destination")
    with contextlib.closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as live, \
            contextlib.closing(sqlite3.connect(dest)) as copy:
        live.backup(copy, pages=2048, sleep=0.1)
        if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or copy.execute("PRAGMA foreign_key_check").fetchone():
            raise RuntimeError("Broken SQLite snapshot")
        if not copy.execute("SELECT 1 FROM users WHERE role='admin' AND is_active=1").fetchone():
            raise RuntimeError("Unexpected empty site")
        copy.execute("PRAGMA journal_mode=DELETE")


def restic(*args, capture=False):
    env = dict(PATH="/usr/bin:/bin", HOME=str(ROOT), RESTIC_REPOSITORY=str(REPO),
               RESTIC_PASSWORD_FILE=str(KEY), GOMAXPROCS="2", GOMEMLIMIT="650MiB")
    return subprocess.run([ROOT / "bin/usr/bin/restic", *args], cwd=ROOT, env=env,
                          check=True, text=True, stdout=subprocess.PIPE if capture else None).stdout


def backup(tag):
    if os.geteuid() or ROOT.is_symlink() or ROOT.stat().st_mode & 0o077:
        raise RuntimeError("Require private root backup directory")
    if not KEY.exists() and not REPO.exists() and tag == "initial":
        with KEY.open("x") as out:
            out.write(secrets.token_urlsafe(48) + "\n")
        restic("init")
    if not (REPO / "config").is_file() or KEY.stat().st_mode & 0o077:
        raise RuntimeError("Missing repository or insecure key")
    if shutil.disk_usage(ROOT).free < 5 * 1024**3:
        raise RuntimeError("Insufficient backup space")
    unit = Path("/etc/systemd/system")
    paths = [APP, DATA / ".env", DATA / "images", DATA / "personal-audio", DATA / "polly", OPS,
             Path("/etc/caddy/Caddyfile"), unit / "word-dance.service", unit / "word-dance-backup.service",
             unit / "word-dance-backup.timer", unit / "word-dance-vault.service", unit / "word-dance-vault.timer",
             unit / "word-dance-recover.service"]
    if any(p.is_symlink() or not p.exists() for p in paths):
        raise RuntimeError("Missing or linked site component")
    for p in paths[2:5]:
        if not any(p.iterdir()):
            raise RuntimeError("Refusing empty media library")
    with tempfile.TemporaryDirectory(dir=ROOT) as work:
        dest = ROOT / DB
        tmp = Path(work) / DB
        snapshot(tmp)
        os.replace(tmp, dest)
        try:
            restic("backup", "--quiet", "--tag", tag, dest, *paths)
        finally:
            dest.unlink(missing_ok=True)
    restic("check", "--quiet")
    if tag == "daily":
        # The existing SQLite + images timer has independent retention.
        restic("forget", "--quiet", "--keep-last", "8", "--keep-daily", "14", "--keep-weekly", "8",
               "--keep-monthly", "6", "--group-by", "host", "--prune")
    restic("snapshots", "--latest", "1", "--compact")


if __name__ == "__main__":
    os.umask(0o077)
    action, = sys.argv[1:]
    with exclusive():
        if action == "verify":
            restic("check", "--read-data")
        elif action in ("initial", "daily", "manual"):
            backup(action)
        else:
            sys.exit("Expected initial, daily, manual or verify")

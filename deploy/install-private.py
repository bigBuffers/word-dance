"""Prepare a fresh private instance as its non-root service user. Never changes or starts host services.

    python3 deploy/install-private.py --admin owner --data-dir /var/lib/word-dance --domain trial.example.com

Use an unpacked, prebuilt release at its final path. Review the resulting DATA/deploy/ files before
installing them. Use wd restore separately for an authorized migration, with the service stopped.
"""

import argparse
import os
from pathlib import Path
import pwd
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

DEPLOY = Path(__file__).resolve().parent
REPO = DEPLOY.parent
VENV = REPO / ".venv"
PYTHON = VENV / "bin/python"
DIST = REPO / "frontend/dist"
SEED = REPO / "data/seed/vocab.jsonl.gz"
CHECK = DEPLOY / "check-private.py"
TIMER = DEPLOY / "word-dance-backup.timer"
CADDY = DEPLOY / "Caddyfile.example"


def preflight(args: argparse.Namespace) -> None:
    if sys.version_info < (3, 12) or os.geteuid() == 0:
        raise SystemExit("Use Python 3.12+ as the non-root service account")
    ZoneInfo("Asia/Shanghai")
    if not re.fullmatch(r"[A-Za-z0-9_一-龥]{2,32}", args.admin):
        raise SystemExit("Admin name must be 2–32 letters, digits, underscores or CJK characters")
    if not 1024 <= args.port <= 65535:
        raise SystemExit("Use a non-privileged port (1024–65535)")
    if args.domain is not None and (len(args.domain) > 253 or not re.fullmatch(
        r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", args.domain
    )):
        raise SystemExit("Expected a DNS hostname without a scheme, port or path")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", args.user):
        raise SystemExit("Unsupported systemd user name")
    data = args.data_dir
    for path in (REPO, data, args.home):
        if not re.fullmatch(r"/[A-Za-z0-9_./+-]+", str(path)):
            raise SystemExit(f"Unsupported path in systemd or dotenv configuration: {path}")
    if data.is_relative_to(REPO) or REPO.is_relative_to(data):
        raise SystemExit("Keep the persistent data directory separate from the release")
    if VENV.is_symlink():
        raise SystemExit("The virtual environment must belong to this release")
    if data.exists() and (data.stat().st_uid != os.geteuid() or data.stat().st_mode & 0o077 or any(data.iterdir())):
        raise SystemExit(f"Fresh installs require a new or empty service-owned 0700 directory: {data}")
    for path in (SEED, DIST / "index.html", REPO / "backend/pyproject.toml", REPO / "backend/requirements.txt",
                 REPO / "backend/wd/cli.py", CHECK, TIMER, CADDY):
        if not path.is_file() or not path.stat().st_size:
            raise SystemExit(f"Missing release file: {path}")
    if not any((DIST / "assets").glob("*.js")) or (DIST / "dl").exists():
        raise SystemExit("Supply a complete frontend/dist build without the private dl/ directory")
    if args.wheelhouse and not args.wheelhouse.is_dir():
        raise SystemExit("Wheelhouse not found")


def configuration(args: argparse.Namespace) -> str:
    return f'''WD_DATA_DIR="{args.data_dir}"
WD_FRONTEND_DIST="{DIST}"
WD_SEED_PATH="{SEED}"
WD_SECRET_KEY="{secrets.token_hex(32)}"
WD_HOST="127.0.0.1"
WD_PORT="{args.port}"
WD_PUBLIC_URL="{f'https://{args.domain}' if args.domain else ''}"
WD_TRUST_PROXY="{int(bool(args.domain))}"
WD_COOKIE_SECURE="auto"
WD_DEV="0"
WD_REGISTRATION_MODE="closed"
WD_MEMBERSHIP_ENABLED="1"
WD_WORKER_ENABLED="0"
WD_AI_ENABLED="0"
WD_CLAUDE_BIN="/usr/bin/false"
WD_CLAUDE_PATH="/usr/local/bin:/usr/bin:/bin"
WD_IMAGES_ENABLED="0"
WD_SVG_VIA_CLAUDE="0"
WD_AUDIO_PROVIDER="off"
WD_POLLY_ENGINE="neural"
WD_SMS_PROVIDER="off"
WD_SMTP_HOST=""
'''


def render_units(args: argparse.Namespace, dest: Path) -> None:
    # Pin WD_DATA_DIR. wd's dotenv loader reads the remaining settings without sourcing a shell file.
    # Block outbound connections, including synchronous webhook tests independent of the worker switch.
    common = f"""[Service]
User={args.user}
WorkingDirectory={REPO}
Environment=HOME={args.home} WD_DATA_DIR={args.data_dir} LANG=C.UTF-8 PYTHONUNBUFFERED=1
UMask=0077
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths={args.data_dir}
PrivateTmp=yes
IPAddressDeny=any
IPAddressAllow=localhost
SystemCallFilter=~connect
SystemCallErrorNumber=EPERM
"""
    dest.mkdir()
    (dest / "word-dance.service").write_text(f"""[Unit]
Description=word-Dance private web service
After=network.target

{common}ExecStartPre={PYTHON} -IB {CHECK} {args.data_dir}
ExecStart={VENV}/bin/wd serve
Restart=on-failure
RestartSec=5
TimeoutStopSec=300
KillMode=mixed

[Install]
WantedBy=multi-user.target
""")
    (dest / "word-dance-backup.service").write_text(f"""[Unit]
Description=word-Dance private database and images backup

{common}Type=oneshot
ExecStart={VENV}/bin/wd backup --with-images --keep-daily 14 --keep-weekly 8
""")
    shutil.copyfile(TIMER, dest / TIMER.name)
    if args.domain:
        site = CADDY.read_text().replace("__DOMAIN__", args.domain).replace("127.0.0.1:8000", f"127.0.0.1:{args.port}")
        (dest / "word-dance.caddy").write_text(site)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admin", required=True, help="initial administrator, password prompted in a terminal")
    parser.add_argument("--data-dir", type=Path, default=os.environ.get("WD_DATA_DIR") or Path.home() / "word-dance-data")
    parser.add_argument("--domain", type=str.lower, help="also render a Caddy site for this hostname")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--wheelhouse", type=Path, help="install offline from local Python wheels, including build dependencies")
    parser.add_argument("--dry-run", action="store_true", help="validate inputs and show paths without writing or installing")
    args = parser.parse_args()
    account = pwd.getpwuid(os.geteuid())
    args.user, args.home = account.pw_name, Path(account.pw_dir)
    data = args.data_dir = args.data_dir.expanduser().resolve()
    preflight(args)
    print(f"Service user {args.user}, release {REPO}, data {data}, loopback port {args.port}")
    if args.dry_run:
        print("Plan: install Python dependencies, migrate, import seed, create admin, verify, render private units")
        return
    if not sys.stdin.isatty():
        raise SystemExit("An interactive terminal is required to set the administrator password")
    os.umask(0o077)
    # Never inherit WD_* from an existing site or accept an administrator password from its environment.
    env = {"HOME": str(args.home), "PATH": os.defpath, "LANG": "C.UTF-8",
           "PIP_CONFIG_FILE": os.devnull, "PYTHONDONTWRITEBYTECODE": "1"}
    if not (VENV / "bin/wd").exists():
        if not VENV.exists():
            subprocess.run([sys.executable, "-I", "-m", "venv", VENV], env=env, check=True)
        wheels = ["--no-index", "--find-links", args.wheelhouse.resolve()] if args.wheelhouse else []
        subprocess.run([PYTHON, "-I", "-m", "pip", "install", "--no-input", "--disable-pip-version-check",
                        "--no-cache-dir", *wheels, "-e", REPO / "backend"], env=env, check=True)
    # A retry after e.g. a password mismatch can reuse the release's own venv without changing it.
    subprocess.run([PYTHON, "-IB", "-c", "import sys, wd; from pathlib import Path; "
                    "sys.exit(Path(wd.__file__).resolve() != Path(sys.argv[1]))", REPO / "backend/wd/__init__.py"],
                   check=True, env=env)
    data.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Stage under the target so aborting (including a mistyped password) leaves no half-configured site.
    with tempfile.TemporaryDirectory(dir=data, prefix=".bootstrap-") as tmp:
        stage = Path(tmp)
        (stage / ".env").write_text(configuration(args))
        env["WD_DATA_DIR"] = tmp  # overrides the final path in .env until all checks succeed
        for command in (["migrate"], ["import-seed"], ["learn-order"], ["create-admin", "--username", args.admin]):
            subprocess.run([VENV / "bin/wd", *command], env=env, check=True)
        subprocess.run([PYTHON, "-IB", CHECK, stage], env=env, check=True)
        render_units(args, stage / "deploy")
        if any(path != stage for path in data.iterdir()):
            raise SystemExit("Data directory changed during setup. Refusing to overwrite files.")
        for path in list(stage.iterdir()):
            path.rename(data / path.name)
    print(f"Prepared only. Review {data}/deploy/ before installing any units or proxy configuration.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Private setup failed: {exc}") from exc

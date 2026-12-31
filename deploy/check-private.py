"""Refuse startup of a private site with an unsafe configuration or an unclaimed database."""

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import sys

from wd.cli import load_dotenv_if_present
from wd.config import Settings


def check(data: Path) -> None:
    # Use exactly the same configuration loader as wd serve, including the real environment's precedence.
    if os.geteuid() == 0 or os.environ.get("WD_DATA_DIR") != str(data):
        raise SystemExit("Refusing root or a mismatched WD_DATA_DIR")
    config = data / ".env"
    for path in (data, config):
        if path.is_symlink() or path.stat().st_uid != os.geteuid() or path.stat().st_mode & 0o077:
            raise SystemExit(f"Expected a private, service-owned path: {path}")
    load_dotenv_if_present()
    cfg = Settings.from_env()
    if cfg.data_dir != data or cfg.db_path != data / "word-dance.db":
        raise SystemExit("Unexpected database path")
    if not os.environ.get("WD_SECRET_KEY", "").strip() or cfg.dev or cfg.host != "127.0.0.1":
        raise SystemExit("Service requires a persistent secret, loopback and WD_DEV=0")
    if cfg.registration_mode not in {"closed", "open"}:
        raise SystemExit("Expected closed or explicitly open registration")
    if cfg.registration_mode == "open" and not (
        cfg.public_url_is_https and cfg.cookie_secure_effective and cfg.trust_proxy
        and cfg.captcha == "on" and not cfg.auth_fake_providers
    ):
        raise SystemExit("Public signup requires HTTPS, secure cookies, a trusted local proxy, captcha and real providers")
    if not (cfg.frontend_dist / "index.html").is_file():
        raise SystemExit("Missing prebuilt frontend")
    # mode=ro must not recreate a deleted database. Even closed registration gives an empty site's first signup admin.
    with closing(sqlite3.connect(cfg.db_path.as_uri() + "?mode=ro", uri=True)) as conn:
        if not conn.execute(
            "SELECT 1 FROM users WHERE role='admin' AND is_active=1 AND password_set_at IS NOT NULL LIMIT 1"
        ).fetchone():
            raise SystemExit("Missing active administrator with a password. Run wd create-admin before starting.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))

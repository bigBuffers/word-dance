"""Operator-installed, per-account recordings alongside the site's Polly library.

The operator installs a separate pack for each recipient. Only a session identity can
select it. A client cannot request a different account or a specific directory.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from dataclasses import dataclass, field, replace
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import tempfile
from typing import Mapping

from . import voice_library
from .config import Settings

VOICES = {"en-US": "Ava (Premium)", "en-GB": "Serena (Premium)", "zh-CN": "Lili (Premium)"}


@dataclass(frozen=True)
class AccountSettings(Settings):
    """Per-request binding. No environment setting can activate an account's private pack."""
    recordings: Path = field(kw_only=True, repr=False)


def _bind(cfg: Settings, root: Path) -> AccountSettings:
    return AccountSettings(**vars(cfg), recordings=root)


def directory(cfg: Settings) -> Path | None:
    return cfg.recordings if isinstance(cfg, AccountSettings) else None


def clip_path(root: Path, lang: str, text: str) -> Path:
    """Use the original Mac cache keys. Only the reviewed recordings are installed."""
    key = "say\n" + VOICES[lang] + "\n" + lang + "\n" + text
    digest = hashlib.sha256(key.encode()).hexdigest()
    return root / digest[:2] / (digest + ".m4a")


def _account(cfg: Settings, user: Mapping) -> Path:
    # SQLite integer IDs can be reused. A replacement account must not inherit an earlier grant.
    identity = json.dumps([user["id"], user["created_at"], user["username"]], ensure_ascii=False)
    return cfg.data_dir / "personal-audio" / hashlib.sha256(identity.encode()).hexdigest()


def resolve(cfg: Settings, user: Mapping) -> Settings:
    """The public library stays the default. Never change process-wide settings."""
    if cfg.audio_provider_effective != "polly" or directory(cfg) is not None:
        return cfg
    account = _account(cfg, user)
    active = account / "active"
    try:
        if account.parent.is_symlink() or account.is_symlink() or active.is_symlink():
            raise ValueError
        if not active.exists():
            return cfg
        if not active.is_file() or active.stat().st_size != 32:
            raise ValueError
        revision = active.read_text(encoding="ascii")
        if not re.fullmatch("[a-f0-9]{32}", revision):
            raise ValueError
        root = account / revision
        if root.is_symlink() or not root.is_dir():
            raise ValueError
    except (OSError, ValueError):
        # A bad grant should disable audio for this account without blocking login.
        return replace(cfg, audio_provider="off")
    return _bind(cfg, root)


def sample_path(cfg: Settings) -> Path:
    return (directory(cfg) or cfg.data_dir / "polly") / "sample.txt"


def trial(cfg: Settings) -> bool:
    return cfg.audio_provider_effective == "polly" and sample_path(cfg).is_file() and not voice_library.complete(cfg)


def allowed_trial(cfg: Settings, user: Mapping) -> bool:
    return directory(cfg) is not None or user["role"] == "admin"


def install(cfg: Settings, user: Mapping, source: Path, *, issuer: str | None = None) -> int:
    """Install only content-addressed files listed in a local, operator-reviewed manifest."""
    from . import audio, polly

    if cfg.audio_provider_effective != "polly":
        raise ValueError("个人录音包仅用于以 Polly 为默认音源的站点。")
    account = _account(cfg, user)
    if account.parent.is_symlink() or account.is_symlink():
        raise ValueError("账号目录不能是符号链接。")
    account.parent.mkdir(mode=0o700, exist_ok=True)
    account.mkdir(mode=0o700, exist_ok=True)
    base = source.resolve()
    root = account / secrets.token_hex(16)
    tmp = account / (root.name + ".tmp")
    root.mkdir(mode=0o700)
    try:
        library = base / "library.jsonl"
        full = library.is_file() and issuer is None
        manifest = library if full else base / "demo.jsonl"
        if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size > 64 * 1024 * 1024:
            raise ValueError("录音清单不存在或不是安全的常规文件。")
        copied = set()
        approved = set(voice_library.segments(cfg.seed_path)) if full else set()
        with manifest.open(encoding="utf-8") as lines:
            for line in lines:
                row = json.loads(line)
                lang, text = row["lang"], row["text"]
                if (lang not in VOICES or not isinstance(text, str) or not text
                        or text != audio.normalize_text(text, lang)):
                    raise ValueError("录音清单的语言或文本不符合播放器规则。")
                if full:
                    if (lang, text) not in approved:
                        raise ValueError("完整包中有重复或不属于基础词库的录音。")
                    approved.remove((lang, text))
                src = clip_path(base / "audio", lang, text)
                dst = clip_path(root, lang, text)
                if dst in copied:
                    continue
                if not polly.check_clip(src):
                    raise ValueError("清单中有缺失的录音。")
                with src.open("rb") as f:
                    if f.read(12)[4:8] != b"ftyp":
                        raise ValueError("录音格式应为 M4A。")
                dst.parent.mkdir(mode=0o700, exist_ok=True)
                shutil.copyfile(src, dst)
                dst.chmod(0o600)
                copied.add(dst)
        if not copied:
            raise ValueError("清单为空。")
        if approved:
            raise ValueError("词库未覆盖全部中英文录音，保留当前版本。")
        if full:
            (root / "library.sha256").write_text(voice_library.fingerprint(cfg.seed_path), encoding="ascii")
        marker = base / "audio" / "sample.txt"
        if marker.is_symlink():
            raise ValueError("试音文件不能是符号链接。")
        if marker.exists():
            if not marker.is_file() or marker.stat().st_size > 4096:
                raise ValueError("试音文件无效。")
            shutil.copyfile(marker, root / "sample.txt")
            from .services.listen import sample_playlist

            with closing(sqlite3.connect(cfg.db_path.as_uri() + "?mode=ro", uri=True)) as db:
                db.row_factory = sqlite3.Row
                if not sample_playlist(db, _bind(cfg, root)):
                    raise ValueError("试音词与站点词典或录音不匹配，未启用。")
        if issuer is not None:
            (root / "issued-by").write_text(issuer, encoding="ascii")
        with tmp.open("x", encoding="ascii") as f:
            f.write(root.name)
        os.replace(tmp, account / "active")
    except BaseException:
        tmp.unlink(missing_ok=True)
        shutil.rmtree(root)
        raise
    return len(copied)


def manager_pack(cfg: Settings, user: Mapping) -> Path | None:
    """Only the operator can mark a particular install as manageable. Never inherit this via a grant."""
    if user.get("guardian_user_id") is not None or user.get("session_actor_user_id") is not None:
        return None
    root = directory(resolve(cfg, user))
    if root is None or (root / "issued-by").exists():
        return None
    marker = root / "manager"
    return root if marker.is_file() and not marker.is_symlink() else None


def _issued(root: Path | None, issuer: str) -> bool:
    if root is None:
        return False
    marker = root / "issued-by"
    try:
        return (marker.is_file() and not marker.is_symlink() and marker.stat().st_size == 64
                and marker.read_text(encoding="ascii") == issuer)
    except (OSError, ValueError):
        return False


def recipients(conn: sqlite3.Connection, cfg: Settings, manager: Path) -> list[str]:
    rows = conn.execute("SELECT id, created_at, username FROM users ORDER BY username")
    return [row["username"] for row in rows if _issued(directory(resolve(cfg, row)), manager.parent.name)]


def change_access(conn: sqlite3.Connection, cfg: Settings, manager: Path, target: Mapping, enabled: bool) -> None:
    """Serialize at the caller. Only copy the dictionary trial pairs, never any unrelated Mac cache entries."""
    from . import polly
    from .errors import ApiError
    from .services.listen import sample_playlist

    account = _account(cfg, target)
    issuer = manager.parent.name
    current = directory(resolve(cfg, target))
    ours = _issued(current, issuer)
    if not enabled:
        if not ours or current is None:
            raise ApiError("invalid_transition")
        (account / "active").unlink()
        # The active pointer is the grant. Clean up only the copy made by this manager.
        shutil.rmtree(current, ignore_errors=True)
        return
    if ours:
        return
    if (account == manager.parent or account.is_symlink() or (account / "active").is_symlink()
            or (account / "active").exists() or not target["is_active"]):
        raise ApiError("invalid_transition")
    items = sample_playlist(conn, _bind(cfg, manager))
    if len(items) != 20:
        raise ApiError("invalid_transition")
    with tempfile.TemporaryDirectory(prefix="voice-grant-", dir=cfg.tmp_dir) as tmp:
        base = Path(tmp)
        marker = base / "audio" / "sample.txt"
        marker.parent.mkdir(mode=0o700)
        shutil.copyfile(manager / "sample.txt", marker)
        with (base / "demo.jsonl").open("x", encoding="utf-8") as manifest:
            for item in items:
                for lang, text in (("en-US", item["spoken_en"]), ("zh-CN", item["gloss_zh"])):
                    src = clip_path(manager, lang, text)
                    if not polly.check_clip(src):
                        raise ApiError("invalid_transition")
                    dst = clip_path(marker.parent, lang, text)
                    dst.parent.mkdir(mode=0o700, exist_ok=True)
                    shutil.copyfile(src, dst)
                    manifest.write(json.dumps({"lang": lang, "text": text}, ensure_ascii=False) + "\n")
        install(cfg, target, base, issuer=issuer)


def main() -> None:
    from .cli import load_dotenv_if_present

    parser = argparse.ArgumentParser(description="按账号管理个人语音。仅安装有权为该账号使用的录音。")
    parser.add_argument("action", choices=["install", "status", "revoke", "enable-manager", "disable-manager"])
    parser.add_argument("--user", required=True, help="当前站点的准确登录名")
    parser.add_argument("--source", type=Path, help="该账号的独立语音包目录")
    args = parser.parse_args()
    if (args.action == "install") != bool(args.source):
        parser.error("只有 install 需要 --source。")
    os.umask(0o077)
    load_dotenv_if_present()
    cfg = Settings.from_env()
    with closing(sqlite3.connect(cfg.db_path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        user = db.execute("SELECT id, username, created_at, is_active, guardian_user_id FROM users WHERE username = ?", (args.user,)).fetchone()
    if user is None or (args.action in ("install", "enable-manager") and not user["is_active"]):
        parser.error("账号不存在或未启用。")
    user = dict(user)
    if args.action == "install":
        print(f"已安装 {install(cfg, user, args.source)} 段录音。")
    elif args.action == "revoke":
        account = _account(cfg, user)
        if account.parent.is_symlink() or account.is_symlink():
            parser.error("账号目录异常。")
        (account / "active").unlink(missing_ok=True)
    elif args.action in ("enable-manager", "disable-manager"):
        active = resolve(cfg, user)
        root = directory(active)
        if root is None or (root / "issued-by").exists() or user["guardian_user_id"] is not None:
            parser.error("请选择已有独立试音包的非子账号。")
        marker = root / "manager"
        if args.action == "enable-manager":
            from .services.listen import sample_playlist
            with closing(sqlite3.connect(cfg.db_path.as_uri() + "?mode=ro", uri=True)) as db:
                db.row_factory = sqlite3.Row
                if len(sample_playlist(db, active)) != 20:
                    parser.error("语音授权只适用于已核对的 20 词试音包。")
            if marker.is_symlink():
                parser.error("授权标记异常。")
            marker.touch(mode=0o600)
        else:
            marker.unlink(missing_ok=True)
    active = resolve(cfg, user)
    print(user["username"], "个人版" if directory(active) else active.audio_provider_effective,
          "完整词库" if voice_library.complete(active) else "试音" if trial(active) else "常规",
          "可管理授权" if manager_pack(cfg, user) else "")


if __name__ == "__main__":
    # With python -m the local class lives under __main__. Use the same AccountSettings
    # class as the player so install checks and status inspect the intended recordings.
    from .personal_audio import main as run_cli

    run_cli()

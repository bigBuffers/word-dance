"""Pull the site's encrypted restic vault over pinned SSH, then publish a verified local copy."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import time
import uuid

CONFIG = Path.home() / ".config/word-dance/production.json"
LOCAL = Path.home() / "WordDance-Backups/production"
VAULT = "/var/backups/word-dance-private"
SSH = ["/usr/bin/ssh", "-oBatchMode=yes", "-oConnectTimeout=15", "-oStrictHostKeyChecking=yes",
       "-oServerAliveInterval=20", "-oServerAliveCountMax=4"]


def site():
    if CONFIG.is_symlink() or CONFIG.stat().st_uid != os.getuid() or CONFIG.stat().st_mode & 0o077:
        raise RuntimeError("Require owner-only production.json")
    info = json.loads(CONFIG.read_text())
    for key, pattern in [("target", r"[a-z_][a-z0-9_-]*@[a-z0-9][a-z0-9.-]*"),
                         ("domain", r"[a-z0-9][a-z0-9.-]*"), ("vault_config", "[a-f0-9]{64}")]:
        if not re.fullmatch(pattern, info[key]):
            raise ValueError(f"Invalid site configuration: {key}")
    return info


def verify(root, expected):
    if not (root / "config").is_file() or not all((root / name).is_dir() and any((root / name).iterdir())
               for name in ("snapshots", "data", "keys", "index")):
        raise RuntimeError("Incomplete encrypted backup")
    for path in root.rglob("*"):
        if path.is_symlink():
            raise RuntimeError("Unexpected link in backup")
        if path.is_file():
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != (expected if path == root / "config" else path.name):
                raise RuntimeError(f"Failed backup verification: {path.name}")


def pull():
    os.umask(0o077)
    info = site()
    LOCAL.mkdir(mode=0o700, parents=True, exist_ok=True)
    if LOCAL.is_symlink() or LOCAL.stat().st_mode & 0o077 or LOCAL.stat().st_uid != os.getuid():
        raise RuntimeError("Untrusted mirror directory")
    with (LOCAL / "mirror.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pointer = LOCAL / "latest"
        tmp = LOCAL / "incoming"
        if tmp.is_symlink():
            raise RuntimeError("Invalid incoming path")
        tmp.mkdir(mode=0o700, exist_ok=True)
        previous = []
        if pointer.is_symlink():
            old = pointer.resolve(strict=True)
            if old.parent.parent != LOCAL or old.name != "restic" or not (old.parent / ".verified").is_file():
                raise RuntimeError("Unexpected backup location")
            previous = ["--link-dest=" + str(old)]
        # Only an unfinished copy is reconciled. Never delete files inside a verified generation.
        remote = f"sudo -n /usr/bin/flock -s -w 300 {VAULT}/operations.lock /usr/bin/rsync"
        subprocess.run(["/usr/bin/rsync", "-rt", "--delete-after", "--partial", "--timeout=300", "--exclude=locks/*",
                        "--rsync-path=" + remote, "-e", shlex.join(SSH), *previous,
                        f"{info['target']}:{VAULT}/restic/", str(tmp) + "/"], check=True)
        verify(tmp, info["vault_config"])
        # A file-by-file digest alone cannot detect omitted packs. Verify all referenced data before rotation.
        key = CONFIG.parent / "recovery.key"
        if key.is_symlink() or key.stat().st_mode & 0o077:
            raise RuntimeError("Expected private recovery key")
        subprocess.run([CONFIG.parent / "restic", "--repo", tmp, "--password-file", key,
                        "--quiet", "--no-cache", "check", "--read-data"], check=True)
        new = LOCAL / (time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8])
        new.mkdir()
        tmp.rename(new / "restic")
        (new / ".verified").write_text(info["vault_config"] + "\n")
        link = new / "next"
        link.symlink_to(new.name + "/restic")
        os.replace(link, pointer)
        print("Verified encrypted backup:", new, flush=True)
        # Keep two local mirrors. Each contains the server's retained snapshot history.
        for item in LOCAL.iterdir():
            if (previous and item not in (new, old.parent)
                    and re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{8}", item.name)
                    and not item.is_symlink() and (item / ".verified").is_file()
                    and (item / ".verified").read_text().strip() == info["vault_config"]):
                shutil.rmtree(item)


if __name__ == "__main__":
    pull()

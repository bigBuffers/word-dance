"""Build a private Linux release from reviewed sources. No Git checkout or live frontend snapshot on the host."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

REPO = Path(__file__).resolve().parents[1]
STATIC = (
    "LICENSE", "ATTRIBUTION.md", "backend/pyproject.toml", "backend/requirements.txt",
    "deploy/install-private.py", "deploy/check-private.py", "deploy/word-dance-backup.timer",
    "deploy/Caddyfile.example", "data/seed/vocab.jsonl.gz", "data/seed/ATTRIBUTION.md",
    "data/seed/learn_order.json", "data/seed/stats.json",
)
# Include the current worktree's new files even before they are committed.
ADDITIONS = {"backend/wd/routers/listen_export.py", "backend/wd/services/listen_audio.py", "backend/wd/polly.py",
             "backend/wd/personal_audio.py", "backend/wd/voice_library.py"}


def git_paths(prefix: str) -> set[str]:
    files = subprocess.check_output(["git", "ls-files", "-z", "--", prefix], cwd=REPO)
    return {os.fsdecode(p) for p in files.split(b"\0") if p}


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def stage(root: Path) -> None:
    backend = git_paths("backend/wd") | ADDITIONS
    for rel in sorted(backend | set(STATIC)):
        src, dest = REPO / rel, root / rel
        if src.resolve() != src or not src.is_file() or any(p.startswith(".") for p in Path(rel).parts):
            raise SystemExit(f"Invalid release file: {rel}")
        if rel in backend and src.suffix not in {".py", ".json", ".sql", ".html", ".txt"}:
            raise SystemExit(f"Unexpected backend file: {rel}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)

    frontend, dist = REPO / "frontend", root / "frontend/dist"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("VITE_", "WD_"))}
    if any((frontend / f".env{ext}").exists() for ext in ("", ".local", ".production", ".production.local")):
        raise SystemExit("Review local frontend environment files before building in a clean workspace.")
    subprocess.run(["npm", "run", "typecheck"], cwd=frontend, env=env, check=True)
    subprocess.run(["npm", "run", "build", "--", "--outDir", dist], cwd=frontend, env=env, check=True)
    public = {name.removeprefix("frontend/public/") for name in git_paths("frontend/public")}
    for path in dist.rglob("*"):
        relative = path.relative_to(dist)
        if path.is_symlink() or "dl" in relative.parts or path.suffix in {".apk", ".ipa", ".map"}:
            raise SystemExit(f"Unexpected frontend output: {relative}")
        if path.is_dir():
            continue
        asset = relative.parent == Path("assets") and path.suffix in {".js", ".css", ".svg", ".png", ".woff", ".woff2"}
        if not asset and relative.as_posix() not in public | {"index.html", "sw.js"}:
            raise SystemExit(f"Unreviewed public file: {relative}")
    if not (dist / "index.html").is_file() or not (dist / "sw.js").is_file() or not any((dist / "assets").glob("*.js")):
        raise SystemExit("No frontend build found")
    listing = "".join(f"{digest(p)}  {p.relative_to(root).as_posix()}\n" for p in sorted(root.rglob("*")) if p.is_file())
    (root / "SHA256SUMS").write_text(listing, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New .tar.gz outside this repository")
    output = parser.parse_args().output.expanduser().absolute()
    checksum = output.with_name(output.name + ".sha256")
    if output.resolve().is_relative_to(REPO) or not output.name.endswith(".tar.gz") or output.exists() or checksum.exists():
        parser.error("Use a new .tar.gz path outside this repository.")
    os.umask(0o077)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp) / "word-dance"
        stage(root)
        archive = Path(tmp) / "release.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    info = tar.gettarinfo(str(path), arcname=str(path.relative_to(root.parent)))
                    info.uid = info.gid = info.mtime = 0
                    info.uname = info.gname = ""
                    info.mode = 0o600
                    with path.open("rb") as source:
                        tar.addfile(info, source)
        sha = digest(archive)
        os.link(archive, output)
        with checksum.open("x", encoding="utf-8") as out:
            out.write(f"{sha}  {output.name}\n")
        print(f"{output}\nSHA256 {sha}")


if __name__ == "__main__":
    main()

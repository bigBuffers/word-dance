"""Stage a self-contained Mac release from a Git commit and the current LaunchAgents.

Run with .venv/bin/python -IB scripts/prepare_mac_runtime.py --commit REV --frontend PATH.
Nothing is loaded, stopped or installed into ~/Library/LaunchAgents. The independent
venv shares the Homebrew Python installation but no packages with the development venv.
Use the copy of this script in the release with --check to recheck it offline.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import importlib.metadata as metadata
import io
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
from datetime import datetime

AGENTS = Path.home() / "Library/LaunchAgents"
LABELS = {"server": "serve", "backup": "backup"}
RELEASES = Path.home() / "word-dance-runtime/releases"
FILES = ("backend/wd", "backend/requirements.txt", "backend/pyproject.toml", "data/seed")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_plist(path: Path) -> dict:
    # plutil accepts the original Mac plist's comments, including inline --flags.
    data = subprocess.check_output(["/usr/bin/plutil", "-convert", "xml1", "-o", "-", str(path)])
    return plistlib.loads(data)


def prepare_agents(root: Path, frontend: Path) -> None:
    (root / "original").mkdir()
    (root / "launchagents").mkdir()
    for role, command in LABELS.items():
        name = f"com.word-dance.{role}.plist"
        live = AGENTS / name
        require(live.is_file() and not live.is_symlink(), f"Unexpected agent: {name}")
        backup = root / "original" / name
        backup.write_bytes(live.read_bytes())
        cfg = read_plist(backup)
        old = Path(cfg["WorkingDirectory"])
        args = cfg["ProgramArguments"]
        env = cfg["EnvironmentVariables"]
        require(cfg["Label"] == name[:-6] and "Program" not in cfg and
                args[:2] == [str(old / ".venv/bin/wd"), command], f"Unexpected command: {name}")
        require(Path(env["WD_DATA_DIR"]).resolve() == (Path.home() / "word-dance-data").resolve(),
                f"Unexpected data directory: {name}")
        cfg["WorkingDirectory"] = str(root)
        args[0] = str(root / ".venv/bin/wd")
        env["WD_FRONTEND_DIST"] = str(frontend)
        env["WD_SEED_PATH"] = str(root / "data/seed/vocab.jsonl.gz")
        target = root / "launchagents" / name
        target.write_bytes(plistlib.dumps(cfg))
        require(read_plist(target) == cfg, "Staged plist failed validation")
        require(str(old) + "/" not in target.read_text(), f"Agent points back to previous release: {name}")


def copy_runtime_packages(root: Path, target: Path) -> dict[str, str]:
    """Resolve only installed runtime dependencies. Copy hash-verified files, no editable links."""
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name

    pending = [Requirement(line) for line in (root / "backend/requirements.txt").read_text().splitlines()
               if line.strip() and not line.lstrip().startswith("#")]
    expanded = set()
    versions = {}
    source = Path(sysconfig.get_path("purelib")).resolve()
    while pending:
        req = pending.pop()
        name = canonicalize_name(req.name)
        dist = metadata.distribution(req.name)
        require(not req.url and req.specifier.contains(dist.version), f"Installed dependency mismatch: {name}")
        key = name, frozenset(req.extras)
        if key in expanded:
            continue
        expanded.add(key)
        for dependency in dist.requires or ():
            dep = Requirement(dependency)
            if not dep.marker or any(dep.marker.evaluate({"extra": extra}) for extra in req.extras | {""}):
                pending.append(dep)
        if name in versions:
            continue
        versions[name] = dist.version
        # Skip generated console scripts and bytecode. Never copy a .pth or an editable finder.
        record = None
        copied = []
        for entry in dist.files or ():
            if entry.parts[:4] == ("..", "..", "..", "bin") or entry.suffix == ".pyc":
                continue
            require(not entry.is_absolute() and ".." not in entry.parts and entry.suffix != ".pth"
                    and entry.name != "direct_url.json", f"Unsupported installed file in {name}")
            if entry.name == "RECORD" and entry.parent.name.endswith(".dist-info"):
                record = entry
                continue
            path = Path(dist.locate_file(entry))
            require(not path.is_symlink() and path.resolve().is_relative_to(source)
                    and entry.hash is not None and entry.hash.mode == "sha256", f"Unverifiable file in {name}")
            data = path.read_bytes()
            sha = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
            require(sha == entry.hash.value, f"Installed file hash mismatch in {name}")
            out = target / entry
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("xb") as dest:
                dest.write(data)
            copied.append((str(entry), "sha256=" + sha, len(data)))
        require(record is not None and bool(copied), f"Missing package RECORD: {name}")
        with (target / record).open("x", newline="") as stream:
            csv.writer(stream).writerows([*copied, (str(record), "", "")])
    return versions


def build_venv(root: Path) -> dict[str, str]:
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    python = Path(sys.prefix) / "bin" / version
    require(python.is_symlink(), "Use the project's Homebrew-backed development venv")
    base = python.readlink()
    require(base.is_absolute() and base.is_relative_to("/opt/homebrew/opt") and base.samefile(sys._base_executable),
            "Cannot identify the original Homebrew interpreter")
    env = root / ".venv"
    subprocess.run([base, "-IB", "-m", "venv", "--without-pip", env], check=True)
    site = env / "lib" / version / "site-packages"
    versions = copy_runtime_packages(root, site)
    (site / "word_dance.pth").write_text(str(root / "backend") + "\n")
    launcher = env / "bin/wd"
    launcher.write_text(f"#!{env}/bin/python -IB\nfrom wd.cli import main\nraise SystemExit(main())\n")
    launcher.chmod(0o700)
    return versions


# Never start lifespan, open SQLite, bind a port or use the real data directory in smoke tests.
SMOKE = r"""
import asyncio, importlib.metadata, json, re, sys
from pathlib import Path

def guard(event, args):
    if event in {"socket.connect", "socket.bind", "sqlite3.connect", "subprocess.Popen"}:
        raise RuntimeError("Unexpected side effect: " + event)
sys.addaudithook(guard)
import httpx, uvicorn, uvloop, httptools, bcrypt
from PIL import Image
from wd import cli, config, db, main, seed
root = Path(sys.prefix).parent
assert config.REPO_ROOT == root
for module in (cli, httpx, uvicorn, uvloop, httptools, bcrypt, Image):
    assert Path(module.__file__).resolve().is_relative_to(root)
manifest = json.loads((root / "release.json").read_text())
for name, v in manifest["dependencies"].items():
    assert importlib.metadata.version(name) == v
cfg = config.Settings.from_env()
assert not cfg.ai_enabled and not cfg.worker_enabled and not cfg.images_enabled
assert cfg.data_dir == Path.cwd()
assert cfg.seed_path == root / "data/seed/vocab.jsonl.gz"
assert cfg.frontend_dist == Path(manifest["frontend"])
assert seed.seed_digest(cfg.seed_path) and db.list_migration_files()
app = main.create_app(cfg, configure_logs=False)
async def check():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://local") as client:
        result = await client.get("/")
        assert result.status_code == 200 and result.content == (cfg.frontend_dist / "index.html").read_bytes()
        assets = re.findall(r'["\x27](/assets/[^"\x27]+[.](?:js|css))["\x27]', result.text)
        assert assets
        for asset in assets:
            resp = await client.get(asset)
            assert resp.status_code == 200 and resp.content == (cfg.frontend_dist / asset[1:]).read_bytes()
asyncio.run(check())
"""


def check(root: Path) -> None:
    manifest = json.loads((root / "release.json").read_text())
    require(str(root) == manifest["path"], "Release moved after staging")
    for name, sha in manifest["files"].items():
        path = root / name
        require(not path.is_symlink() and digest(path.read_bytes()) == sha, f"Changed file: {name}")
    for name, sha in manifest["frontend_files"].items():
        path = Path(manifest["frontend"]) / name
        require(not path.is_symlink() and digest(path.read_bytes()) == sha, f"Changed frontend file: {name}")
    with tempfile.TemporaryDirectory() as tmp:
        env = {"HOME": tmp, "PATH": "/usr/bin:/bin", "WD_DATA_DIR": os.path.realpath(tmp),
               "WD_AI_ENABLED": "0", "WD_WORKER_ENABLED": "0", "WD_IMAGES_ENABLED": "0",
               "WD_SVG_VIA_CLAUDE": "0", "WD_AUDIO_PROVIDER": "off", "LANG": "en_US.UTF-8"}
        for role in LABELS:
            cfg = read_plist(root / "launchagents" / f"com.word-dance.{role}.plist")
            for name in ("WD_FRONTEND_DIST", "WD_SEED_PATH"):
                env[name] = cfg["EnvironmentVariables"][name]
            args = cfg["ProgramArguments"]
            subprocess.run([*args, "--help"], env=env, cwd=tmp, check=True, stdout=subprocess.DEVNULL)
        subprocess.run([root / ".venv/bin/python", "-IB", "-c", SMOKE], env=env, cwd=tmp, check=True)
    print(f"OK: {manifest['commit']}, {len(manifest['dependencies'])} dependencies, both agents and SPA verified")


def prepare(revision: str, frontend: Path) -> None:
    repo = Path(__file__).resolve().parents[1]
    frontend = frontend.expanduser().resolve(strict=True)
    require(frontend.parent == (Path.home() / "word-dance-data/frontend-releases").resolve()
            and (frontend / "index.html").is_file(), "Pass a published Mac frontend release")
    require(Path(sys.prefix) == repo / ".venv", "Run using .venv/bin/python -IB in the checkout")
    commit = subprocess.check_output(["git", "rev-parse", "--verify", "--end-of-options",
                                      revision + "^{commit}"], cwd=repo, text=True).strip()
    archive = subprocess.check_output(["git", "archive", "--format=tar", commit, "--", *FILES], cwd=repo)
    for p in (RELEASES.parent, RELEASES):
        p.mkdir(mode=0o700, exist_ok=True)
        require(not p.is_symlink() and not (p.stat().st_mode & 0o077), f"Require private directory: {p}")
    root = RELEASES / (commit[:7] + "-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    root.mkdir()
    try:
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            require(all(f.isfile() or f.isdir() for f in tar), "Unexpected release archive member")
            tar.extractall(root, filter="data")
        prepare_agents(root, frontend)
        deps = build_venv(root)
        shutil.copyfile(__file__, root / "prepare_mac_runtime.py")
        files = {str(f.relative_to(root)): digest(f.read_bytes()) for f in root.rglob("*")
                 if not f.is_symlink() and f.is_file()}
        web = {str(f.relative_to(frontend)): digest(f.read_bytes()) for f in frontend.rglob("*")
               if f.is_file() and not f.is_symlink()}
        manifest = {"path": str(root), "commit": commit, "dependencies": deps, "files": files,
                    "frontend": str(frontend), "frontend_files": web}
        (root / "release.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        check(root)
    except BaseException:
        shutil.rmtree(root)
        raise
    print(f"Staged in {root}\nNo launch agent or service was changed.")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--commit")
    mode.add_argument("--check", type=Path)
    parser.add_argument("--frontend", type=Path)
    args = parser.parse_args()
    if args.check:
        check(args.check.resolve(strict=True))
    elif not args.frontend:
        parser.error("--commit requires --frontend")
    else:
        prepare(args.commit, args.frontend)

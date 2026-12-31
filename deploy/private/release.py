"""Mac driver for the preinstalled private-site operator. No working tree files are shipped."""
import hashlib
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from pull import SSH, pull, site

OPS = "/usr/local/lib/word-dance-private/"
BIN = ["/usr/bin/python3", "-IB", OPS + "server.py"]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def remote(info, *args, **kwargs):
    return subprocess.run([*SSH, info["target"], shlex.join(args)], check=True, **kwargs)


def verify_operator(info):
    for name in ("server.py", "backup.py", "probe.py"):
        result = remote(info, "sha256sum", OPS + name, stdout=subprocess.PIPE, text=True)
        if result.stdout.split()[0] != digest(HERE / name):
            raise SystemExit("服务器运维脚本与本机版本不同，请先审核并更新运维脚本。")


def invoke(info, action, token, source="0"*40, sha="0"*64, archive=None):
    args = [token, info["domain"], source, sha]
    if action == "status":
        return remote(info, "sudo", "-n", *BIN, "status", *args)
    if archive:
        with archive.open("rb") as handle:
            remote(info, "sudo", "-n", *BIN, "upload", *args, stdin=handle)
    unit = "wd-release-" + token
    # No --pipe: if this SSH session drops, systemd still finishes the transaction.
    cmd = BIN + [action, *args] if action != "backup" else ["/usr/bin/python3", "-IB", OPS + "backup.py", "manual"]
    extra = ["-p", "RuntimeDirectory=word-dance-rollout", "-p", "RuntimeDirectoryMode=0755"] if action in ("deploy", "deploy-open", "rollback") else []
    print("Ubuntu task:", unit, flush=True)
    try:
        remote(info, "sudo", "-n", "systemd-run", "--unit=" + unit, "--quiet", "--collect", "--wait",
               "-p", "UMask=0077", "-p", "Nice=5", *extra, *cmd)
    finally:
        remote(info, "sudo", "-n", "journalctl", "--no-pager", "-o", "cat", "-n", "50", "-u", unit)


def build(info, action, token):
    ref = os.environ.get("RELEASE_REF")
    if not ref and git("status", "--porcelain", "--untracked-files=normal"):
        raise SystemExit("工作区有未提交内容。请提交要上线的版本，或显式设置 RELEASE_REF 选择已有提交。")
    source = git("rev-parse", "--verify", "--end-of-options", (ref or "HEAD") + "^{commit}")
    git("merge-base", "--is-ancestor", source, "main")
    print(f"Release source {source} (committed files only)", flush=True)
    env = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "LANG") if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE="1", npm_config_update_notifier="false")
    python = ROOT / ".venv/bin/python"
    with tempfile.TemporaryDirectory(prefix="wd-build-") as tmp:
        tree = Path(tmp).resolve() / "source"
        archive = tree.parent / "release.tar.gz"
        git("worktree", "add", "--detach", "--quiet", str(tree), source)
        try:
            subprocess.run(["npm", "ci", "--no-audit", "--no-fund", "--prefer-offline"],
                           cwd=tree / "frontend", env=env, check=True)
            subprocess.run([python, "-IB", ROOT / "scripts/check_local.py", "--root", tree],
                           cwd=tree, env=env, check=True)
            subprocess.run([python, "-IB", tree / "scripts/build_private_release.py", "--output", archive],
                           cwd=tree, env=env, check=True)
            if git("-C", str(tree), "status", "--porcelain", "--untracked-files=normal"):
                raise RuntimeError("Build changed tracked sources or produced unexpected files")
            invoke(info, action, token, source, digest(archive), archive)
        finally:
            git("worktree", "remove", "--force", str(tree))


def main():
    os.umask(0o077)
    action, = sys.argv[1:]
    if action not in {"status", "check", "deploy", "rollback", "backup"}:
        raise SystemExit("Unknown action")
    info = site()
    verify_operator(info)
    token = uuid.uuid4().hex
    if action in ("check", "deploy"):
        build(info, action, token)
    else:
        invoke(info, action, token)
    if action == "backup":
        pull()


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(f"操作未完成，退出码 {error.returncode}。请查看上面的失败步骤，再用 make status-prod 核实当前状态。")

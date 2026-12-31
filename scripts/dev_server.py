"""Supervise a loopback-only development stack on macOS and Linux."""
from __future__ import annotations

import argparse
import fcntl
import http.client
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
MARKER = ".word-dance-dev"


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def storage(directory):
    """Only adopt an empty directory. Never use a local site's .env, database or linked files."""
    check(directory.resolve() == directory, "开发目录不能使用符号链接。")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    check(directory.stat().st_uid == os.getuid() and not directory.stat().st_mode & 0o077,
          "开发目录必须由当前用户独占（0700）。")
    marker = directory / MARKER
    if not any(directory.iterdir()):
        marker.write_text("word-dance-dev-v1\n")
    check(marker.is_file() and not marker.is_symlink() and marker.read_text() == "word-dance-dev-v1\n",
          "目录并非本工具创建的开发库。请指定 .dev-data 下新的空子目录。")
    check(not (directory / ".env").exists(), "开发目录不应包含 .env。")
    for item in directory.rglob("*"):
        check(not item.is_symlink() and (item.is_dir() or item.stat().st_nlink == 1),
              "开发目录不能使用软链接或共享文件。")
    return marker


def serve(tcp_fd, private_fd):
    import uvicorn
    from wd import main as backend

    tcp = socket.socket(fileno=tcp_fd)
    private = socket.socket(fileno=private_fd)
    root = Path(os.environ["WD_DATA_DIR"])
    check(tcp.getsockname() == (HOST, int(os.environ["WD_PORT"])) and private.family == socket.AF_UNIX,
          "预留的本地开发连接不匹配。")
    check(root.is_relative_to(ROOT / ".dev-data") or root == Path(private.getsockname()).parent / "store",
          "开发库路径不匹配。")
    storage(root)
    check(Path(backend.__file__).resolve() == ROOT / "backend/wd/main.py",
          "Python 环境指向另一份代码，请在当前项目重新安装依赖。")
    app = backend.create_app()
    cfg = app.state.settings
    check(cfg.dev and cfg.db_path == root / "word-dance.db" and not cfg.worker_enabled
          and not cfg.ai_enabled and not cfg.images_enabled and cfg.audio_provider_effective == "off",
          "开发隔离配置不匹配，已停止。")
    # Ports do not scope HTTP cookies. Protect both proxied and direct API users.
    prefix = f"wd_dev_{cfg.port}_".encode()
    identity = os.environ["WD_DEV_RUN"].encode()

    async def isolated(scope, receive, send):
        if scope["type"] != "http":
            return await app(scope, receive, send)
        headers = []
        for key, value in scope["headers"]:
            if key == b"cookie":
                value = b"; ".join(s.strip()[len(prefix):] for s in value.split(b";")
                                    if s.strip().startswith(prefix))
            headers.append((key, value))

        async def reply(message):
            if message["type"] == "http.response.start":
                message["headers"] = [(k, prefix + v if k == b"set-cookie" else v)
                                      for k, v in message["headers"]]
                message["headers"].append((b"x-wd-dev", identity))
            await send(message)

        await app({**scope, "headers": headers}, receive, reply)

    config = uvicorn.Config(isolated, host=HOST, port=cfg.port, proxy_headers=False, loop="asyncio",
                            access_log=False, log_config=None)
    uvicorn.Server(config).run(sockets=[tcp, private])


def request(port, path, *, payload=None, cookie=""):
    headers = {"X-WD-Request": "1", "Origin": f"http://{HOST}:{port}", "Cookie": cookie}
    conn = http.client.HTTPConnection(HOST, port, timeout=2)
    try:
        body = None
        if payload is not None:
            body = json.dumps(payload)
            headers["Content-Type"] = "application/json"
        conn.request("GET" if body is None else "POST", path, body, headers)
        response = conn.getresponse()
        return response.status, response.headers, response.read()
    finally:
        conn.close()


def ready(port, identity, children):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        check(all(child.poll() is None for child in children), "开发服务提前退出。")
        try:
            status, headers, data = request(port, "/api/health")
        except (OSError, http.client.HTTPException):
            time.sleep(0.15)
            continue
        check(status == 200 and headers["x-wd-dev"] == identity and json.loads(data)["status"] == "ok",
              "未连接到本次启动的开发服务。")
        return
    raise SystemExit("开发服务启动超时。")


def exercise(port, api_port, preview):
    # Only ever run on the throwaway --check instance.
    body = {"username": "local_check", "password": secrets.token_urlsafe(20)}
    status, headers, _ = request(port, "/api/auth/register", payload=body)
    cookie = headers.get("set-cookie", "").partition(";")[0]
    prefix = f"wd_dev_{api_port}_"
    check(status == 201 and cookie.startswith(prefix + "wd_session="), "开发账号注册或 Cookie 隔离失败。")
    check(request(port, "/api/auth/me", cookie=cookie)[0] == 200, "开发账号会话失败。")
    check(request(port, "/api/auth/me", cookie=cookie[len(prefix):])[0] == 401, "开发 API 接受了未隔离的 Cookie。")
    check(request(api_port, "/api/auth/me", cookie=cookie)[0] == 200, "开发 API 与代理的账号不一致。")
    status, _, page = request(port, "/")
    check(status == 200 and (preview or "本地开发".encode() in page), "前端入口异常。")
    status, _, demo = request(port, "/api/demo")
    check(status == 200, "开发演示接口异常。")
    media = json.loads(demo)["items"][0]["image"]["url"]
    check(media.startswith("/media/") and request(port, media)[0] == 200, "开发配图代理异常。")
    print("开发环境检查通过，使用临时数据库。")


def stop(child):
    # npm launches Vite as a descendant. Stop only our own process group.
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(child.pid, sig)
        except ProcessLookupError:
            pass
        try:
            child.wait(timeout=5)
            return
        except subprocess.TimeoutExpired:
            continue


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="临时数据库检查端口、代理及登录隔离后退出")
    parser.add_argument("--preview", action="store_true", help="预览已构建的 frontend/dist")
    args = parser.parse_args()
    local = {key: os.environ.get(key) for key in ("WD_DEV", "WD_REGISTRATION_MODE", "WD_CLAUDE_BIN")}
    check(local == {"WD_DEV": "1", "WD_REGISTRATION_MODE": "open", "WD_CLAUDE_BIN": str(ROOT / "backend/tests/fake_claude.py")},
          "请使用 scripts/dev.sh 启动隔离开发环境。")
    api = int(os.environ.get("DEV_PORT", 8011))
    web = int(os.environ.get("DEV_PREVIEW_PORT", 4173) if args.preview else os.environ.get("DEV_FRONTEND_PORT", 5173))
    check(api != web and all(1024 <= p <= 65535 and p != 8000 for p in (api, web)), "请选择独立端口，避开个人站 8000。")
    if args.preview:
        check((ROOT / "frontend/dist/index.html").is_file(), "请先运行 make build。")
    from watchfiles import PythonFilter, watch

    os.umask(0o077)
    with ExitStack() as stack:
        tmp = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="wd-dev-", dir="/tmp"))).resolve()
        data = tmp / "store" if args.check else ROOT / os.environ.get("DEV_DATA_DIR", ".dev-data")
        check(args.check or data.is_relative_to(ROOT / ".dev-data"), "开发数据仅允许放在 .dev-data 内。")
        tcp = stack.enter_context(socket.socket())
        tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        tcp.bind((HOST, api))
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((HOST, web))
            probe.listen()
        marker = storage(data)
        lock = stack.enter_context(marker.open())
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Vite cannot follow a reused TCP port. This private socket belongs to this
        # launch, and both listeners stay bound across backend code reloads.
        private = stack.enter_context(socket.socket(socket.AF_UNIX))
        endpoint = str(tmp / "api.sock")
        private.bind(endpoint)
        identity = secrets.token_hex(16)
        common = {"PATH": os.environ["PATH"], "LANG": os.environ.get("LANG", "C"), "HOME": str(tmp)}
        env = dict(common, **local, WD_DATA_DIR=str(data), WD_DB_PATH=str(data / "word-dance.db"),
                   WD_HOST=HOST, WD_PORT=str(api), WD_DEV_RUN=identity,
                   WD_SECRET_KEY=secrets.token_hex(32), WD_SMOKE_MOCK_HTTP="1", WD_AUDIO_PROVIDER="off",
                   WD_CAPTCHA="off",
                   WD_WORKER_ENABLED="0", WD_AI_ENABLED="0", WD_IMAGES_ENABLED="0", WD_SMS_PROVIDER="off")
        fds = tcp.fileno(), private.fileno()
        cmd = [sys.executable, "-IB", str(Path(__file__).resolve()), "--serve", *map(str, fds)]
        backend = subprocess.Popen(cmd, env=env, pass_fds=fds, start_new_session=True)
        stack.callback(lambda: stop(backend))
        ready(api, identity, [backend])
        print(f"本地开发 · 后端 http://{HOST}:{api} · 数据 {data} · 可注册独立测试账号", flush=True)
        frontend = subprocess.Popen(["npm", "run", "preview" if args.preview else "dev"],
                                    cwd=ROOT / "frontend", start_new_session=True,
                                    env=dict(common, DEV_API_SOCKET=endpoint, DEV_WEB_PORT=str(web),
                                             npm_config_offline="true", npm_config_update_notifier="false"))
        stack.callback(stop, frontend)
        ready(web, identity, [backend, frontend])
        if args.check:
            exercise(web, api, args.preview)
            return
        for changed in watch(ROOT / "backend/wd", watch_filter=PythonFilter(), yield_on_timeout=True, rust_timeout=500):
            check(backend.poll() is None and frontend.poll() is None, "开发服务已退出。")
            if changed:
                print("后端代码已变更，重新加载…", flush=True)
                stop(backend)
                backend = subprocess.Popen(cmd, env=env, pass_fds=fds, start_new_session=True)
                ready(api, identity, [backend, frontend])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--serve"]:
        serve(*map(int, sys.argv[2:]))
    else:
        signal.signal(signal.SIGTERM, signal.default_int_handler)
        try:
            main()
        except KeyboardInterrupt:
            pass
        except (OSError, ValueError) as exc:
            sys.exit(f"本地开发启动失败，请检查端口占用和开发目录。{exc}")

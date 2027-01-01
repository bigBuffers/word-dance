#!/usr/bin/env python3
"""End-to-end smoke test — `make smoke` (DEPLOY §8, DESIGN §12, TASKS WP9 acceptance).

Boots a throwaway word-Dance instance and walks the whole product once against the real HTTP API:

    health needs_setup:true → register alice (no invite code → admin) → needs_setup:false → invite → public signup with CAPTCHA
    → onboarding (gate 409 before completion) → stages → vocab → mark → bank/add "abandoned, children\\nubiquitous；bases"
    → worker-once (lookup → content → image) → content + image ready for abandon and ubiquitous (Wikimedia fixture
    photos: image/jpeg + fixture attribution, abandon's the CC0 one) → today/build → tick → 磨耳朵 playlist (the batch's
    study words as a voice reads them, read-only)
    → grade every kind incl. an in-batch screen 不熟悉 (second row) → master → restore (snapshot back) → master again
    → re-add via unfamiliar (times_added 2) → export → import into bob → history/stats → admin overview
    (today_usd > 0 with the fake; with_photo + with_claude_svg + card_only == with_content) → pronunciation clip
    (English, and Chinese with accent=zh-CN where the host's `say` has a Chinese voice)
    → 记忆图卡 (docs/MEMORY_CARDS_DESIGN.md §7): `wd images-import` of ONE card (backend/tests/fixtures/memo: moon.svg + manifest,
    dry run first) → ImageMeta.word_layer true with its hook → `?plain=1` serves the same picture without `word-art` →
    Settings.image_word off / on reads back → a second import is `unchanged` → 换一张 leaves the card in place → 不合适 on the
    card is only recorded (the report is open in the admin's list, the card stays) → `--undo`
    → third-party sign-in with the dev fakes (WD_AUTH_FAKE_PROVIDERS=1, slice 2-A): health flags → WeChat bridge
    (ticket → scan → confirm → poll = session, providers ['wechat_mini']; 89 wants a password; unbind the last way in → 409;
    with a password → unbind 200) → QQ (start → fake consent → callback → finish → session) → Apple (start → fake consent
    form → form_post callback → finish → session) — the QQ / Apple steps are skipped with a reason while endpoints 118–122
    are not in the tree → logout → 401

Instance: a fresh directory, port 8010 (or --port 0 for a free port), the fake `claude` (backend/tests/fake_claude.py), mocked image
providers (WD_SMOKE_MOCK_HTTP=1 + WD_DEV=1 — honoured by create_app AND by every `wd` subprocess
this script spawns through wd.cli.main, so `wd worker-once` / `wd tick --once` answer Wikimedia/Openverse/image
downloads from backend/tests/fixtures and nothing leaves the box), registration open, worker threads OFF — the queue
is drained deterministically with `wd worker-once` and the scheduler is driven with `wd tick --once`, which both
refuse to run next to a live worker lease (DEPLOY §9), hence WD_WORKER_ENABLED=0. Nothing touches
/home/sqin/word-dance-data.

Exit 0 when every step passes. On failure: the failing step, the last response and the server-log tail are printed,
the data directory is kept for inspection and the exit code is 1. An explicit --data-dir must not exist yet.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

REPO = Path(__file__).resolve().parents[1]
BACKEND = REPO / "backend"  # overridable with --backend (another checkout's backend/, e.g. an integration tree)
UTC = timezone.utc

USERNAME_A, USERNAME_B = "alice", "bob"
PASSWORD = "Smoke-Passw0rd!"
BANK_ADD_TEXT = "abandoned, children\nubiquitous；bases"
# The attribution lines of the two candidates in backend/tests/fixtures/wikimedia_search.json — what every fetch_image
# job can activate while the mock serves the `wd worker-once` subprocesses (the first fetch takes the CC0 featured
# picture, a later one the CC BY picture once the first ref counts as used). A real Wikimedia search would never
# answer "abandon" with these.
WIKIMEDIA_FIXTURE_ATTRIBUTIONS = (
    '"Tree with red apples in Barkedal 4" · W.carter · CC0',
    '"Red Apple" · Abhijit Tembhekar from Mumbai, India · CC BY 2.0',
)
JPEG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class SmokeFailure(Exception):
    def __init__(self, step: str, detail: str):
        super().__init__(f"{step}: {detail}")
        self.step = step
        self.detail = detail


def expect(condition: bool, detail: str) -> None:
    if not condition:
        raise AssertionError(detail)


def utcnow() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def parse_iso(value: str) -> datetime:
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


# ------------------------------------------------------------------------------------------- HTTP
class Api:
    """A logged-in actor: one cookie jar, `X-WD-Request: 1` preset, status assertions with readable failures."""

    def __init__(self, base_url: str, name: str, *, csrf_header: bool = True, timeout: float = 30.0):
        import httpx

        headers = {"X-WD-Request": "1"} if csrf_header else {}
        self.name = name
        # trust_env=False: the run talks to 127.0.0.1 only — a shell that exports HTTP_PROXY (the owner's Mac) must not route it
        self.client = httpx.Client(base_url=base_url, headers=headers, timeout=timeout, follow_redirects=False, trust_env=False)
        self.last: Any = None

    def close(self) -> None:
        self.client.close()

    def raw(self, method: str, path: str, **kw: Any):
        # Fake OAuth callbacks and media URLs come from the app. Never send a request elsewhere.
        request = self.client.build_request(method, path, **kw)
        url, base = request.url, self.client.base_url
        expect((url.scheme, url.host, url.port) == (base.scheme, base.host, base.port), "non-smoke request origin")
        r = self.client.send(request)
        self.last = r
        return r

    def call(self, method: str, path: str, *, expect_status: int | tuple[int, ...] = 200, **kw: Any) -> Any:
        r = self.raw(method, path, **kw)
        allowed = expect_status if isinstance(expect_status, tuple) else (expect_status,)
        if r.status_code not in allowed:
            raise AssertionError(f"{self.name}: {method} {path} → {r.status_code} (expected {allowed}): {r.text[:600]}")
        if r.status_code == 204 or not r.content:
            return None
        ctype = r.headers.get("content-type", "")
        if "json" in ctype:
            return r.json()
        return r

    def get(self, path: str, **kw: Any) -> Any:
        return self.call("GET", path, **kw)

    def post(self, path: str, body: dict | None = None, **kw: Any) -> Any:
        return self.call("POST", path, json=body, **kw)

    def error_code(self) -> str | None:
        try:
            return self.last.json()["error"]["code"]
        except Exception:
            return None


# ------------------------------------------------------------------------------------------ runner
class Smoke:
    def __init__(self, args: argparse.Namespace):
        self.port: int = args.port
        self.host = "127.0.0.1"
        self.listener: socket.socket | None = None
        self.keep: bool = args.keep
        python = shutil.which(args.python)
        if not python:
            raise ValueError("Python interpreter not found")
        self.python = os.path.abspath(python)  # preserve virtualenv symlinks
        self.verbose: bool = args.verbose
        self.startup_timeout: float = args.startup_timeout
        self.backend = Path(args.backend).resolve() if args.backend else BACKEND
        self.fake_claude = self.backend / "tests" / "fake_claude.py"
        if not self.fake_claude.is_file() or self.fake_claude.is_symlink() or not os.access(self.fake_claude, os.X_OK):
            raise ValueError("expected an executable tests/fake_claude.py in the selected backend")
        if args.data_dir is None:
            self.data_dir = Path(tempfile.mkdtemp(prefix="wd-smoke-")).resolve()
        else:
            path = Path(args.data_dir).expanduser().absolute()
            # Never follow a final symlink or reuse a directory, even an apparently empty one.
            self.data_dir = path.parent.resolve(strict=True) / path.name
            self.data_dir.mkdir(mode=0o700)
        self.created = self.data_dir.lstat()
        self.log_path = self.data_dir / "smoke-server.log"
        self.server: subprocess.Popen | None = None
        self.steps: list[str] = []
        self.skipped: list[tuple[str, str]] = []
        self.started = time.monotonic()
        self.env = self._build_env(args.seed)

    # ---------------------------------------------------------------- environment / processes
    def _build_env(self, seed: str | None) -> dict[str, str]:
        # Build from scratch. In particular no ambient database paths, proxy credentials,
        # provider keys, Python overrides, or home-directory CLI configuration.
        path = os.pathsep.join((str(Path(self.python).parent), os.defpath))
        env = {
            "PATH": path,
            "HOME": str(self.data_dir),
            "TMPDIR": str(self.data_dir),
            "LANG": "C.UTF-8",
            "PYTHONPATH": str(self.backend),
            "PYTHONNOUSERSITE": "1",
            "PYTHONSAFEPATH": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "WD_DATA_DIR": str(self.data_dir),
            "WD_DB_PATH": str(self.data_dir / "word-dance.db"),
            "WD_HOST": self.host,
            "WD_PORT": str(self.port),
            "WD_PUBLIC_URL": "",
            "WD_REGISTRATION_MODE": "open",
            "WD_SECRET_KEY": secrets.token_hex(32),
            "WD_CLAUDE_BIN": str(self.fake_claude),
            "WD_CLAUDE_CWD": str(self.data_dir / "claude-cwd"),
            "WD_CLAUDE_HOME": str(self.data_dir),
            "WD_CLAUDE_PATH": path,
            "WD_SMOKE_MOCK_HTTP": "1",
            "WD_WORKER_ENABLED": "0",
            "WD_DEV": "1",
            "WD_TZ": "Asia/Shanghai",
            "WD_LOG_FORMAT": "text",
            "WD_LOG_LEVEL": "INFO",
            "WD_CONTACT_EMAIL": "smoke@localhost",
            "WD_AI_ENABLED": "1",
            "WD_IMAGES_ENABLED": "1",
            "WD_AUTH_FAKE_PROVIDERS": "1",  # slice 2-A: the fake WeChat / QQ / Apple clients + the fake consent pages (dev only; nothing leaves the box)
        }
        if seed:
            env["WD_SEED_PATH"] = str(Path(seed).resolve())
        return env

    def cli(self, *args: str, check: bool = True, timeout: float = 300) -> subprocess.CompletedProcess[str]:
        cmd = [self.python, "-m", "wd.cli", *args]
        cp = subprocess.run(cmd, env=self.env, cwd=str(self.data_dir), umask=0o077, capture_output=True, text=True, timeout=timeout)
        if self.verbose:
            print(f"    $ wd {' '.join(args)} → {cp.returncode}\n{cp.stdout.strip()}\n{cp.stderr.strip()}".rstrip())
        if check and cp.returncode != 0:
            raise AssertionError(f"wd {' '.join(args)} exited {cp.returncode}\nstdout: {cp.stdout[-800:]}\nstderr: {cp.stderr[-800:]}")
        return cp

    def start_server(self) -> None:
        # Keep our listener open until cleanup, including if the child exits unexpectedly.
        # A bind/check/close/rebind sequence could send the scenario to a different service.
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self.listener.bind((self.host, self.port))
            self.listener.listen()
        except OSError as exc:
            raise SmokeFailure("start", f"cannot reserve port {self.port}: {exc} (try --port 0)") from exc
        self.port = self.listener.getsockname()[1]
        self.base_url = f"http://{self.host}:{self.port}"
        self.env["WD_PORT"] = str(self.port)
        print(f"smoke: reserved {self.base_url}")
        fd = self.listener.fileno()
        with self.log_path.open("xb") as log:
            self.server = subprocess.Popen(
                [self.python, "-m", "uvicorn", "wd.main:create_app", "--factory", "--fd", str(fd),
                 "--workers", "1", "--limit-concurrency", "200", "--no-access-log", "--no-proxy-headers"],
                pass_fds=(fd,),
                env=self.env,
                cwd=str(self.data_dir),
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
                umask=0o077,
            )
        deadline = time.monotonic() + self.startup_timeout
        import httpx

        while time.monotonic() < deadline:
            if self.server.poll() is not None:
                raise SmokeFailure("start", f"server exited with {self.server.returncode} during startup\n{self.log_tail()}")
            try:
                r = httpx.get(f"{self.base_url}/api/health", timeout=2.0, trust_env=False)
                if r.status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.5)
        raise SmokeFailure("start", f"server did not answer /api/health within {self.startup_timeout:.0f}s\n{self.log_tail()}")

    def stop_server(self) -> None:
        if self.server is None or self.server.poll() is not None:
            return
        try:
            os.killpg(self.server.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
        try:
            self.server.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(self.server.pid, signal.SIGKILL)
            self.server.wait(timeout=10)

    def log_tail(self, lines: int = 40) -> str:
        try:
            text = self.log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return "(no server log)"
        return "--- server log tail ---\n" + "\n".join(text[-lines:])

    # ---------------------------------------------------------------------------- bookkeeping
    @contextmanager
    def step(self, name: str) -> Iterator[None]:
        t0 = time.monotonic()
        try:
            yield
        except SmokeFailure:
            raise
        except Exception as e:  # AssertionError, httpx errors, KeyError on an unexpected shape …
            raise SmokeFailure(name, f"{type(e).__name__}: {e}") from e
        self.steps.append(name)
        print(f"  ok  {name} ({time.monotonic() - t0:.1f}s)")

    # ---------------------------------------------------------------------------- job draining
    def drain(self, admin: Api, *, max_rounds: int = 10, max_wait_s: float = 60.0) -> None:
        """`wd worker-once` until no queued job is runnable; waits for debounced jobs (lookup_word run_after ≈ +20 s)."""
        for _ in range(max_rounds):
            self.cli("worker-once")
            queued = admin.get("/api/admin/jobs", params={"status": "queued", "page_size": 100})["items"]
            running = admin.get("/api/admin/jobs", params={"status": "running", "page_size": 100})["items"]
            expect(not running, f"jobs still running after worker-once: {[(j['id'], j['type']) for j in running]}")
            if not queued:
                dead = admin.get("/api/admin/jobs", params={"status": "dead", "page_size": 100})["items"]
                expect(not dead, "dead jobs after the drain: " + "; ".join(f"#{j['id']} {j['type']}: {j.get('last_error')}" for j in dead))
                return
            soonest = min(parse_iso(j["run_after"]) for j in queued)
            wait = (soonest - utcnow()).total_seconds()
            expect(wait <= max_wait_s, f"{len(queued)} job(s) deferred {wait:.0f}s into the future: {[(j['type'], j['run_after']) for j in queued][:5]}")
            time.sleep(max(0.5, wait + 0.5))
        raise AssertionError(f"queue did not drain after {max_rounds} rounds")

    def skip(self, name: str, why: str) -> None:
        """A step this tree cannot run yet (an endpoint another implementer owns is missing): reported, never a failure."""
        self.skipped.append((name, why))
        print(f"  skip {name} — {why}")

    def issue_reauth_code(self, user_id: int) -> str:
        """A `reauth` code written into the smoke database by the wd package itself (the same `security.issue_login_code` endpoint 85
        calls — which refuses an account without a phone / verified e-mail, exactly the third-party-only account whose 409
        `last_login_method` the step checks). Runs as a `wd`-style subprocess under the smoke environment; prints only the code."""
        script = (
            "import sys\n"
            "from datetime import datetime, timezone\n"
            "from wd import db, security\n"
            "from wd.config import Settings\n"
            "cfg = Settings.from_env()\n"
            "c = db.connect(cfg.db_path)\n"
            "try:\n"
            "    print(security.issue_login_code(c, channel='email', target='smoke@localhost', purpose='reauth', user_id=int(sys.argv[1]), ip='127.0.0.1', secret_key=cfg.secret_key, now=datetime.now(timezone.utc)))\n"
            "finally:\n"
            "    c.close()\n"
        )
        cp = subprocess.run([self.python, "-c", script, str(int(user_id))], env=self.env, cwd=str(self.data_dir), umask=0o077, capture_output=True, text=True, timeout=60)
        expect(cp.returncode == 0, f"reauth code helper exited {cp.returncode}: {cp.stderr[-400:]}")
        code = cp.stdout.strip().splitlines()[-1].strip()
        expect(re.fullmatch(r"\d{6}", code) is not None, f"reauth code helper printed {code!r}")
        return code

    def registration_challenge(self) -> dict[str, Any]:
        """Use the selected backend's test challenge and the ephemeral key belonging to this isolated run."""
        script = (
            "import json, os\n"
            "from wd import captcha\n"
            "from wd.clock import SYSTEM_CLOCK\n"
            "challenge, answer = captcha.new_challenge(os.environ['WD_SECRET_KEY'], SYSTEM_CLOCK.now_utc())\n"
            "print(json.dumps(dict(id=challenge['id'], exp=challenge['exp'], sig=challenge['sig'], answer=answer)))\n"
        )
        cp = subprocess.run([self.python, "-c", script], env=self.env, cwd=self.data_dir, umask=0o077, capture_output=True, text=True, timeout=30)
        expect(cp.returncode == 0, f"registration challenge helper exited {cp.returncode}")
        return json.loads(cp.stdout)

    def cleanup(self, success: bool) -> None:
        try:
            self.stop_server()
        finally:
            if self.listener is not None:
                self.listener.close()
        if success and not self.keep:
            if not os.path.samestat(self.created, self.data_dir.lstat()):
                print("smoke: directory changed during run, refusing cleanup", file=sys.stderr)
                return
            shutil.rmtree(self.data_dir)
        else:
            print(f"data dir kept: {self.data_dir} (server log: {self.log_path})")


# ---------------------------------------------------------------------------------------- scenario
def run_scenario(s: Smoke) -> None:
    alice = Api(s.base_url, USERNAME_A)
    bob = Api(s.base_url, USERNAME_B)
    anon = Api(s.base_url, "anon", csrf_header=False)
    ids: dict[str, Any] = {}

    with s.step("health: needs_setup true on an empty server"):
        h = anon.get("/api/health")
        expect(h["status"] == "ok" and h["needs_setup"] is True, f"unexpected health {h}")
        expect(h["registration_mode"] == "open", f"registration_mode {h['registration_mode']}")
        expect("X-Request-Id" in anon.last.headers and anon.last.headers.get("cache-control") == "no-store", "missing API headers")

    with s.step("csrf: POST without X-WD-Request is rejected"):
        anon.post("/api/auth/logout", expect_status=403)
        expect(anon.error_code() == "csrf_rejected", f"code {anon.error_code()}")

    with s.step("register alice without an invite code → admin"):
        r = alice.post("/api/auth/register", {"username": USERNAME_A, "password": PASSWORD, "display_name": "Alice"}, expect_status=201)
        expect(r["user"]["role"] == "admin" and r["user"]["onboarding_state"] == "pending", f"user {r['user']}")
        expect(r["settings"]["next_push_at"] is not None, "next_push_at must be set at registration")
        ids["alice"] = r["user"]["id"]

    with s.step("health: needs_setup false afterwards; /me carries counters"):
        expect(anon.get("/api/health")["needs_setup"] is False, "needs_setup still true")
        me = alice.get("/api/auth/me")
        expect(me["server"]["needs_setup"] is False and me["user"]["username"] == USERNAME_A, f"me {me['user']}")
        expect({"suggestions_open", "attention"} <= set(me["counters"]), f"counters {me['counters']}")

    with s.step("admin creates an invite code"):
        inv = alice.post("/api/admin/invites", {"max_uses": 1, "expires_in_days": 7, "note": "smoke"}, expect_status=201)
        expect(isinstance(inv["code"], str) and len(inv["code"]) >= 8, f"invite {inv}")
        ids["invite"] = inv["code"]
        listed = alice.get("/api/admin/invites")["items"]
        expect(any(i["id"] == inv["id"] for i in listed), "invite not listed")

    with s.step("public registration requires a CAPTCHA → bob signs up without an invite as an ordinary user"):
        signup = {"username": USERNAME_B, "password": PASSWORD}
        bob.post("/api/auth/register", signup, expect_status=400)
        expect(bob.error_code() == "captcha_required", f"code {bob.error_code()}")
        challenge = bob.get("/api/auth/captcha")
        expect(challenge["image"].startswith("data:image/png;base64,") and "answer" not in challenge, "invalid public challenge")
        r = bob.post("/api/auth/register", {**signup, "captcha": s.registration_challenge()}, expect_status=201)
        expect(r["user"]["role"] == "user", f"bob role {r['user']['role']}")
        ids["bob"] = r["user"]["id"]
        bob.post("/api/admin/invites", {"max_uses": 1}, expect_status=403)
        expect(bob.error_code() == "forbidden", f"code {bob.error_code()}")

    onboarding = {"stages": ["cet4", "cet6"], "current_stage": "cet4", "timezone": "Asia/Shanghai", "push_time": "08:00"}
    with s.step("onboarding gate: /api/today is 409 until completion; vocab/bank work before it"):
        alice.get("/api/today", expect_status=409)
        expect(alice.error_code() == "onboarding_required", f"code {alice.error_code()}")
        alice.post("/api/onboarding/complete", expect_status=409)
        expect(alice.error_code() == "invalid_transition", f"code {alice.error_code()}")
        alice.get("/api/vocab", params={"page_size": 1})
        alice.get("/api/bank")

    with s.step("onboarding step 1 + complete for alice and bob (idempotent)"):
        for actor in (alice, bob):
            r = actor.post("/api/onboarding", onboarding)
            expect(r["onboarding_state"] == "screen" and r["settings"]["current_stage"] == "cet4", f"onboarding {r}")
            expect(r["settings"]["stages"] == ["cet4", "cet6"], f"stages {r['settings']['stages']}")
            expect(actor.post("/api/onboarding/complete")["onboarding_state"] == "done", "not done")
            expect(actor.post("/api/onboarding/complete")["onboarding_state"] == "done", "complete not idempotent")
        expect(alice.get("/api/auth/me")["user"]["onboarding_state"] == "done", "me.onboarding_state")

    with s.step("stages + vocab browsing + search + letters"):
        stages = alice.get("/api/stages")["items"]
        expect([x["stage"] for x in stages] == ["xs", "zk", "gk", "cet4", "cet6"], f"stages {stages}")
        # every stage of the shipped K-12 seed has words (PLAN §7.3: smoke expects five populated stages)
        empty = [x["stage"] for x in stages if x["total"] == 0]
        expect(empty == [], f"empty stage totals {empty} — seed not imported? (every stage of the K-12 seed has words, PLAN §7.3)")
        page = alice.get("/api/vocab", params={"stage": "cet4", "page_size": 30, "sort": "freq"})
        expect(page["total"] > 100 and len(page["items"]) == 30, f"vocab page {page['total']}")
        ids["vocab"] = [w for w in page["items"] if w["kind"] == "word" and w["my_state"] is None and w["lemma"] != "abandon"]
        found = alice.get("/api/vocab", params={"q": "aband", "page_size": 10})["items"]
        expect(any(w["lemma"] == "abandon" for w in found), "q=aband did not find abandon")
        letters = alice.get("/api/vocab/letters", params={"stage": "cet4"})["items"]
        expect(len(letters) >= 20 and all("letter" in x and "count" in x for x in letters), f"letters {letters[:3]}")
        expect(alice.get("/api/lookup", params={"q": "children"})["via"] == "form", "lookup children should resolve via a form")

    with s.step("mark: abandon + 4 vocabulary words unfamiliar, one known (no job side effects for browsing)"):
        detail = alice.get("/api/words/abandon")
        ids["abandon"] = detail["word"]["id"]
        expect(detail["word"]["lemma"] == "abandon" and detail["image"]["url"], f"detail {detail['word']}")
        r = alice.post(f"/api/words/{ids['abandon']}/mark", {"action": "unfamiliar", "context": "browse"})
        expect(r["status"] == "added" and r["state"] == "new" and r["mine"]["origin"] == "browse" and r["mine"]["times_added"] == 1, f"mark {r}")
        ids["marked"] = []
        for w in ids["vocab"][:4]:
            r = alice.post(f"/api/words/{w['id']}/mark", {"action": "unfamiliar", "context": "browse"})
            expect(r["status"] == "added", f"mark {w['lemma']} → {r['status']}")
            ids["marked"].append(w["id"])
        known_word = ids["vocab"][4]
        r = alice.post(f"/api/words/{known_word['id']}/mark", {"action": "known", "context": "browse"})
        expect(r["state"] == "known", f"known → {r}")
        ids["known"] = known_word["id"]
        again = alice.post(f"/api/words/{ids['abandon']}/mark", {"action": "unfamiliar"})
        expect(again["status"] == "exists", f"idempotent unfamiliar → {again['status']}")

    with s.step('bank/add "abandoned, children\\nubiquitous；bases" → exists / added / pending_ai / ambiguous'):
        r = alice.post("/api/bank/add", {"text": BANK_ADD_TEXT})
        statuses = [x["status"] for x in r["results"]]
        expect(statuses == ["exists", "added", "pending_ai", "ambiguous"], f"statuses {statuses}: {r}")
        expect((r["exists"], r["added"], r["pending_ai"], r["ambiguous"], r["invalid"]) == (1, 1, 1, 1, 0), f"counts {r}")
        children, ubiquitous, bases = r["results"][1], r["results"][2], r["results"][3]
        expect(children["word"]["lemma"] == "child" and children["resolved_via"] == "form", f"children → {children['word']}")
        expect(ubiquitous["word"]["is_valid_english"] is None and ubiquitous["word"]["is_public"] is False, f"ubiquitous → {ubiquitous['word']}")
        expect({c["lemma"] for c in bases["candidates"]} == {"base", "basis"}, f"bases candidates {bases['candidates']}")
        ids["child"] = children["word"]["id"]
        ids["ubiquitous"] = ubiquitous["word"]["id"]
        base = next(c for c in bases["candidates"] if c["lemma"] == "base")
        r = alice.post("/api/bank/add-word", {"word_id": base["id"]}, expect_status=(200, 201))
        expect(r["status"] in ("added", "readded"), f"add-word base → {r['status']}")
        ids["base"] = base["id"]
        bank = alice.get("/api/bank")
        expect(bank["counts"]["new"] >= 8, f"bank counts {bank['counts']}")
        expect(alice.get("/api/auth/me")["counters"]["attention"] == 0, "no attention flag expected yet")

    with s.step("jobs: lookup_word for ubiquitous is debounced ≈ 20 s; no content job for a provisional word"):
        jobs = alice.get("/api/admin/jobs", params={"type": "lookup_word", "page_size": 50})["items"]
        mine = [j for j in jobs if j["payload"].get("word_id") == ids["ubiquitous"]]
        expect(len(mine) == 1 and mine[0]["status"] == "queued", f"lookup jobs {mine}")
        expect(mine[0]["dedupe_key"] == f"lookup:{ids['ubiquitous']}", f"dedupe {mine[0]['dedupe_key']}")
        content_jobs = alice.get("/api/admin/jobs", params={"type": "generate_content", "page_size": 100})["items"]
        expect(not any(j["payload"].get("word_id") == ids["ubiquitous"] for j in content_jobs), "content job for an unvalidated word")
        # visibility rule (API.md §1): the holder sees the private provisional word, another user gets 404 (never 403)
        alice.get(f"/api/words/{ids['ubiquitous']}")
        bob.get(f"/api/words/{ids['ubiquitous']}", expect_status=404)
        expect(bob.error_code() == "word_not_found", f"visibility code {bob.error_code()}")
        bob.get(f"/media/card/{ids['ubiquitous']}.svg", expect_status=404)
        expect(not any(w["id"] == ids["ubiquitous"] for w in bob.get("/api/vocab", params={"q": "ubiq", "page_size": 10})["items"]), "private word listed for another user")

    with s.step("worker-once: drain lookup → content → image (fake claude, mocked providers)"):
        s.drain(alice)
        w = alice.get(f"/api/words/{ids['ubiquitous']}")["word"]
        expect(w["is_valid_english"] is True, f"ubiquitous after lookup: {w}")

    with s.step("content + image ready for abandon and ubiquitous: Wikimedia fixture photos (image/jpeg + fixture attribution)"):
        for key in ("abandon", "ubiquitous"):
            c = alice.get(f"/api/words/{ids[key]}/content")
            expect(c["state"] == "ready" and c["content"] is not None, f"{key} content {c['state']}")
            expect(len(c["content"]["examples"]) >= 3 and c["content"]["word"], f"{key} examples {c['content']}")
            # wd.cli.main honours WD_SMOKE_MOCK_HTTP=1 + WD_DEV=1 like create_app does, so the `wd worker-once` subprocesses
            # answer Wikimedia from the fixture: every fetch is a photo — never the card a failed real request would leave
            # behind, never a real provider's picture — and its attribution is one of the two fixture lines.
            img = alice.get(f"/api/words/{ids[key]}/image")
            expect(img["kind"] == "photo" and img["provider"] == "wikimedia" and img["mime"] == "image/jpeg", f"{key} image {img}")
            expect(img["url"].startswith("/media/images/") and img["width"] and img["height"], f"{key} image meta {img}")
            att = img["attribution"]
            expect(att is not None and att["text"] in WIKIMEDIA_FIXTURE_ATTRIBUTIONS, f"{key} attribution not from the fixture: {att}")
            expect(att["license"] in ("CC0", "CC BY 2.0") and att["landing_url"].startswith("https://commons.wikimedia.org/"), f"{key} attribution {att}")
            body = alice.get(img["url"])
            ctype = body.headers.get("content-type", "")
            expect(ctype.startswith("image/jpeg") and body.content[:3] == JPEG_MAGIC, f"{key} media content-type {ctype}, magic {body.content[:3]!r}")
            card = alice.get(f"/media/card/{ids[key]}.svg")
            expect(card.headers.get("content-type", "").startswith("image/svg+xml"), "card content-type")
            expect("default-src 'none'" in card.headers.get("content-security-policy", ""), "card CSP")
        # abandon was marked first, so its content job heads the queue and its photo is the first activation of the run:
        # the CC0 featured picture (score 5) before any fixture ref counts as used
        att = alice.get(f"/api/words/{ids['abandon']}/image")["attribution"]
        expect(att["text"] == WIKIMEDIA_FIXTURE_ATTRIBUTIONS[0] and att["creator"] == "W.carter", f"abandon should carry the CC0 fixture picture: {att}")

    with s.step("today/build → batch with new + screen items; GET /api/today has no side effects"):
        today = alice.post("/api/today/build")
        expect(today["status"] in ("building", "ready", "published") and today["batch"] is not None, f"today {today['status']}")
        batch = today["batch"]
        kinds = {i["kind"] for i in batch["items"]}
        expect(batch["counts"]["new"] >= 5 and batch["counts"]["screen"] > 0, f"counts {batch['counts']}")
        expect(kinds <= {"review", "new", "screen", "extra"} and {"new", "screen"} <= kinds, f"kinds {kinds}")
        ids["batch"] = batch["id"]
        ids["local_date"] = today["local_date"]
        twice = alice.get("/api/today")
        expect(twice["batch"]["id"] == batch["id"] and len(twice["batch"]["items"]) == len(batch["items"]), "GET /api/today changed the batch")
        expect(alice.post("/api/today/build")["batch"]["id"] == batch["id"], "build not idempotent")

    with s.step("drain batch content + tick → status ready, pending_content 0, every item has content"):
        s.drain(alice)
        s.cli("tick", "--once")
        today = alice.get("/api/today")
        expect(today["status"] in ("ready", "published"), f"status {today['status']} after tick")
        batch = today["batch"]
        expect(batch["counts"]["pending_content"] == 0, f"pending_content {batch['counts']['pending_content']}")
        expect(all(i["content_state"] in ("ready", "failed") for i in batch["items"]), "items without content")
        expect(all(i["image"]["kind"] in ("photo", "svg", "card") for i in batch["items"]), "items without image meta")
        ids["items"] = batch["items"]

    with s.step("磨耳朵: GET /api/today/playlist → the batch's study words in order, one row each, with what a voice says; no side effects"):
        playlist = alice.get("/api/today/playlist")
        expect(playlist["batch_id"] == ids["batch"] and playlist["local_date"] == ids["local_date"], f"playlist of batch {playlist['batch_id']} on {playlist['local_date']}")
        study = sorted((i for i in ids["items"] if i["kind"] != "screen"), key=lambda i: i["position"])
        expect([i["item_id"] for i in playlist["items"]] == [i["item_id"] for i in study], "the playlist is not the batch's review / new / extra rows in position order")
        expect(all(i["spoken_en"] and i["done"] is False for i in playlist["items"]), "a headword without a spoken form, or an item done before any grade")
        expect(any(i["gloss_zh"] and i["sentence_en"] and i["sentence_zh"] for i in playlist["items"]), "no word with a gloss, a sentence and its translation although the batch has content")
        expect(alice.get("/api/today/playlist") == playlist, "GET /api/today/playlist changed between two calls")
        expect(alice.get("/api/today")["batch"]["counts"] == batch["counts"], "listening changed the batch counts")

    def item_of(kind: str, used: set[int]) -> dict:
        for i in ids["items"]:
            if i["kind"] == kind and i["result"] is None and i["item_id"] not in used:
                used.add(i["item_id"])
                return i
        raise AssertionError(f"no ungraded {kind} item left")

    used: set[int] = set()

    def grade(item: dict, g: str, *, expect_status: int | tuple[int, ...] = 200) -> Any:
        return alice.post(f"/api/today/items/{item['item_id']}/grade", {"client_event_id": str(uuid.uuid4()), "grade": g, "elapsed_ms": 1500}, expect_status=expect_status)

    with s.step("grade new: good (intermediate, requeue) → good (final) → duplicate event replays"):
        a = item_of("new", used)
        r = grade(a, "good")
        expect(r["item"]["result"] is None and r["item"]["requeue_at"] is not None, f"first good should be intermediate: {r['item']}")
        expect(r["next_due_zh"] == "10 分钟后" and r["mine"]["state"] == "learning", f"intermediate {r['next_due_zh']} {r['mine']['state']}")
        done_before = r["today"]["new_done"]
        event = str(uuid.uuid4())
        r2 = alice.post(f"/api/today/items/{a['item_id']}/grade", {"client_event_id": event, "grade": "good"})
        expect(r2["item"]["result"] == "good" and r2["item"]["requeue_at"] is None, f"second good should graduate: {r2['item']}")
        expect(r2["next_due_zh"] == "明天" and r2["mine"]["srs"]["interval_days"] == 1, f"graduated {r2['next_due_zh']} {r2['mine']['srs']}")
        expect(r2["today"]["new_done"] == done_before + 1 and r2["duplicate"] is False, f"new_done {r2['today']}")
        r3 = alice.post(f"/api/today/items/{a['item_id']}/grade", {"client_event_id": event, "grade": "good"})
        expect(r3["duplicate"] is True and r3["item"]["result"] == "good", f"duplicate replay {r3}")
        grade(a, "good", expect_status=409)
        expect(alice.error_code() == "item_already_graded", f"code {alice.error_code()}")

    with s.step("grade new: again → hard → good (relearning step) and skip; invalid grade → 400"):
        b = item_of("new", used)
        expect(grade(b, "again")["item"]["result"] is None, "again must be intermediate")
        expect(grade(b, "hard")["item"]["result"] is None, "hard on the step must be intermediate")
        r = grade(b, "good")
        expect(r["item"]["result"] == "good" and r["mine"]["srs"]["interval_days"] == 1, f"graduation after again/hard: {r['item']} {r['mine']['srs']}")
        c = item_of("new", used)
        r = grade(c, "skip")
        expect(r["next_due_zh"] == "已跳过" and r["item"]["skip_count"] == 1 and r["item"]["result"] is None, f"skip {r}")
        grade(c, "known", expect_status=400)
        expect(alice.error_code() == "invalid_grade", f"code {alice.error_code()}")

    with s.step("grade screen: in-batch 不熟悉 (second row), 认识, skip; 409 on a second verdict"):
        s1 = item_of("screen", used)
        r = grade(s1, "unfamiliar")
        expect(r["item"]["result"] == "unfamiliar" and r["mine"]["state"] == "new" and r["mine"]["origin"] == "push", f"screen unfamiliar {r['item']} {r['mine']}")
        if r["study_item"] is not None:
            si = r["study_item"]
            expect(si["kind"] == "new" and si["word"]["id"] == s1["word"]["id"], f"study_item {si['kind']} {si['word']['id']}")
            today = alice.get("/api/today")["batch"]
            rows = [i for i in today["items"] if i["word"]["id"] == s1["word"]["id"]]
            expect({i["kind"] for i in rows} == {"screen", "new"}, f"rows for the word: {[i['kind'] for i in rows]}")
            ids["appended"] = si
        else:
            expect(r["next_due_zh"] == "明天", f"no study_item but next_due_zh {r['next_due_zh']}")
        s2 = item_of("screen", used)
        r = grade(s2, "known")
        expect(r["item"]["result"] == "known" and r["mine"]["state"] == "known", f"screen known {r['item']} {r['mine']}")
        grade(s2, "known", expect_status=409)
        expect(alice.error_code() == "item_already_graded", f"code {alice.error_code()}")
        s3 = item_of("screen", used)
        expect(grade(s3, "skip")["next_due_zh"] == "已跳过", "screen skip")
        grade(s3, "good", expect_status=400)
        expect(alice.error_code() == "invalid_grade", f"code {alice.error_code()}")
        if "appended" in ids:
            r = alice.post(f"/api/today/items/{ids['appended']['item_id']}/grade", {"client_event_id": str(uuid.uuid4()), "grade": "good"})
            expect(r["item"]["result"] is None and r["item"]["requeue_at"], f"appended card first good {r['item']}")

    with s.step("master → restore puts the snapshot back → master again → re-add via unfamiliar (times_added 2)"):
        d = item_of("new", used)
        wid = d["word"]["id"]
        r = grade(d, "master")
        expect(r["item"]["result"] == "master" and r["mine"]["state"] == "mastered" and r["next_due_zh"] == "已掌握", f"master {r['item']} {r['mine']['state']}")
        expect(r["mine"]["mastered_at"] is not None, "mastered_at missing")
        new_done = r["today"]["new_done"]
        restored = alice.post(f"/api/words/{wid}/mark", {"action": "restore", "context": "today"})
        expect(restored["status"] == "restored" and restored["state"] == "new", f"restore {restored['status']} {restored['state']}")
        srs = restored["mine"]["srs"]
        expect(srs["repetitions"] == 0 and srs["interval_days"] == 0 and srs["step"] == 0 and abs(srs["ease"] - 2.5) < 1e-9, f"snapshot not restored: {srs}")
        expect(restored["mine"]["times_added"] == 1 and restored["mine"]["mastered_at"] is None, f"restore changed times_added/mastered_at: {restored['mine']}")
        today = alice.get("/api/today")["batch"]
        row = next(i for i in today["items"] if i["item_id"] == d["item_id"])
        expect(row["result"] is None and today["counts"]["new_done"] == new_done - 1, f"item not gradable again: {row['result']} {today['counts']}")
        r = grade(d, "master")
        expect(r["mine"]["state"] == "mastered", "second master")
        again = alice.post(f"/api/words/{wid}/mark", {"action": "restore"})
        expect(again["status"] == "restored", "second restore within the window")
        r = grade(d, "master")
        expect(r["mine"]["state"] == "mastered", "third master")
        readded = alice.post(f"/api/words/{wid}/mark", {"action": "unfamiliar", "context": "bank"})
        expect(readded["status"] == "readded" and readded["state"] == "new", f"re-add {readded['status']} {readded['state']}")
        expect(readded["mine"]["times_added"] == 2 and readded["mine"]["priority"] == 80, f"re-add counters {readded['mine']}")
        expect(abs(readded["mine"]["srs"]["ease"] - 2.3) < 1e-9, f"re-add from mastered must lower ease to 2.3: {readded['mine']['srs']}")
        alice.post(f"/api/words/{wid}/mark", {"action": "restore"}, expect_status=409)  # a re-add is not undoable
        expect(alice.error_code() == "undo_expired", f"code {alice.error_code()}")
        ids["readded"] = wid

    with s.step("screen page: verdict known → restore deletes the row again"):
        nxt = alice.get("/api/screen/next", params={"stage": "auto", "count": 5})
        expect(len(nxt["items"]) >= 1 and nxt["remaining"] >= 1, f"screen/next {nxt['remaining']}")
        sw = nxt["items"][0]["word"]
        r = alice.post("/api/screen/verdict", {"client_event_id": str(uuid.uuid4()), "word_id": sw["id"], "verdict": "known", "context": "screen_page"})
        expect(r["verdict"] == "known" and r["mine"]["state"] == "known" and r["duplicate"] is False, f"verdict {r}")
        r = alice.post(f"/api/words/{sw['id']}/mark", {"action": "restore", "context": "screen_page"})
        expect(r["status"] == "restored" and r["state"] is None and r["mine"] is None, f"restore of a ∅-origin known: {r}")
        expect(any(i["word"]["id"] == sw["id"] for i in alice.get("/api/screen/next", params={"stage": "auto", "count": 50})["items"]), "word not a candidate again")

    with s.step("today/more + complete (session summary)"):
        more = alice.post("/api/today/more", {"source": "new", "count": 5})
        expect(isinstance(more["added"], int) and more["batch"]["id"] == ids["batch"], f"more {more.get('added')}")
        more = alice.post("/api/today/more", {"source": "screen", "count": 3})
        expect(isinstance(more["added"], int), "more screen")
        summary = alice.post("/api/today/complete")["summary"]
        expect(summary["local_date"] == ids["local_date"] and summary["mastered"] >= 1 and summary["known"] >= 1 and summary["unfamiliar"] >= 1, f"summary {summary}")

    with s.step("export json + csv (alice) → import into bob"):
        exp = alice.get("/api/account/export", params={"format": "json"})
        if not isinstance(exp, dict):
            exp = json.loads(exp.text)
        expect(exp["version"] == 1 and exp["username"] == USERNAME_A and len(exp["words"]) >= 8, f"export {len(exp.get('words', []))} words")
        expect(isinstance(exp.get("review_logs"), list) and len(exp["review_logs"]) >= 1, "export without review_logs")
        fields = {"word", "phonetic", "translation", "state", "origin", "note", "times_added", "added_at", "mastered_at", "ease", "interval_days", "repetitions", "lapses", "due_at"}
        expect(fields <= set(exp["words"][0]), f"export fields {sorted(exp['words'][0])}")
        reduced = json.dumps({"version": exp["version"], "words": exp["words"]}, ensure_ascii=False)
        imp = bob.post("/api/bank/import", {"format": "json", "data": reduced})
        expect(imp["rows"] == len(exp["words"]) and imp["added"] >= 1, f"import {imp['rows']} rows, added {imp['added']}")
        bbank = bob.get("/api/bank")
        expect(bbank["total"] >= 1 and all(i["mine"]["origin"] == "import" for i in bbank["items"]), f"bob bank {bbank['counts']}")
        csv_text = alice.get("/api/account/export", params={"format": "csv"})
        csv_body = csv_text if isinstance(csv_text, str) else csv_text.text
        expect(csv_body.splitlines()[0].startswith("word,phonetic,translation,state,origin,note,times_added"), f"csv header {csv_body.splitlines()[0]}")
        imp2 = bob.post("/api/bank/import", {"format": "csv", "data": csv_body})
        expect(imp2["rows"] == len(exp["words"]) and imp2["exists"] >= 1, f"csv re-import {imp2}")
        bob.post("/api/bank/import", {"format": "json", "data": "not json at all"}, expect_status=400)
        expect(bob.error_code() == "import_too_large", f"code {bob.error_code()}")

    with s.step("history / batches / stats"):
        day = datetime.strptime(ids["local_date"], "%Y-%m-%d")
        hist = alice.get("/api/history", params={"from": (day - timedelta(days=7)).strftime("%Y-%m-%d"), "to": ids["local_date"]})
        today_row = next((d for d in hist["days"] if d["date"] == ids["local_date"]), None)
        expect(today_row is not None and today_row["graded"] >= 1 and today_row["batch_id"] == ids["batch"], f"history today {today_row}")
        expect(hist["streak_days"] >= 1 and hist["longest_streak"] >= 1, f"streak {hist['streak_days']}")
        batches = alice.get("/api/history/batches")
        expect(batches["total"] >= 1 and batches["items"][0]["id"] == ids["batch"], f"batches {batches['total']}")
        one = alice.get(f"/api/batches/{ids['batch']}")
        expect(one["batch"]["id"] == ids["batch"] and one["batch"]["gradable"] is True, "batch replay")
        bob.get(f"/api/batches/{ids['batch']}", expect_status=404)
        stats = alice.get("/api/stats")
        expect(len(stats["stages"]) == 5 and len(stats["heatmap"]) == 84, f"stats shape {len(stats['stages'])} {len(stats['heatmap'])}")
        # total_mastered counts words mastered *now*: the one word mastered above was deliberately re-added (times_added 2)
        expect(stats["total_graded"] >= 1 and isinstance(stats["total_mastered"], int) and stats["streak_days"] >= 1, f"stats {stats['total_graded']} {stats['total_mastered']} {stats['streak_days']}")
        expect(stats["bank"]["new"] + stats["bank"]["learning"] >= 1 and stats["bank"]["known"] >= 1, f"bank {stats['bank']}")
        expect(stats["custom_words"] >= 1, f"custom_words {stats['custom_words']}")

    with s.step("admin overview: today_usd > 0 with the fake; image tiles sum to with_content; no dead jobs"):
        ov = alice.get("/api/admin/overview")
        expect(ov["ai"]["today_usd"] > 0 and ov["ai"]["calls_today"] >= 1, f"ai {ov['ai']}")
        w = ov["words"]
        expect(w["with_photo"] + w["with_claude_svg"] + w["card_only"] == w["with_content"], f"image tiles {w}")
        expect(w["with_content"] >= 2 and w["user_added"] >= 1, f"words {w}")
        expect(ov["jobs"]["dead"] == 0 and ov["jobs"]["running"] == 0, f"jobs {ov['jobs']}")
        expect(ov["users"]["total"] == 2 and ov["bank_entries"] >= 1 and ov["batches_today"] >= 1, f"overview {ov['users']} {ov['bank_entries']}")
        health = alice.get("/api/admin/health")
        expect(health["db_ok"] is True and health["migrations_version"] >= 1 and health["seed_version"], f"admin health {health}")
        cfg = alice.get("/api/admin/config")["entries"]
        secret = next(e for e in cfg if e["key"] == "WD_SECRET_KEY")
        expect(secret["value"] == "***" and secret["source"] == "env", f"secret entry {secret}")
        calls = alice.get("/api/admin/ai/calls")
        expect(calls["total"] >= 1 and calls["today_usd"] > 0, f"calls {calls['total']}")
        users = alice.get("/api/admin/users")
        expect(users["total"] == 2, f"users {users['total']}")
        alice.get("/api/admin/events")
        bob.get("/api/admin/overview", expect_status=403)

    with s.step("pronunciation clip: GET /media/audio — the real `say` on a Mac (headers, cache, range), 503 off elsewhere; text rule"):
        me = alice.get("/api/auth/me")
        alice.get("/media/audio", params={"text": "farmer"}, expect_status=(200, 503))
        if alice.last.status_code == 200:
            expect(me["server"]["audio"] is True, "server.audio false although a clip was served")
            ctype = alice.last.headers.get("content-type", "")
            expect(ctype.startswith("audio/"), f"content-type {ctype!r}")
            expect(alice.last.headers.get("cache-control") == "private, max-age=604800", f"cache-control {alice.last.headers.get('cache-control')!r}")
            expect(alice.last.headers.get("accept-ranges") == "bytes", "no Accept-Ranges: the client plays the URL in an <audio> element")
            body = alice.last.content
            expect(len(body) >= 256, f"clip of {len(body)} bytes")
            alice.get("/media/audio", params={"text": "farmer"})
            expect(alice.last.content == body, "the second request served a different clip (cache miss)")
            alice.get("/media/audio", params={"text": "farmer"}, headers={"Range": "bytes=0-9"}, expect_status=206)
            expect(alice.last.content == body[:10], "the range answer differs from the clip's first bytes")
            alice.get("/media/audio", params={"text": "\"Hello,\" she said — it\u2019s 5 o\u2019clock\u2026"})  # an example sentence with typographic punctuation
            expect(alice.last.headers.get("content-type", "").startswith("audio/"), "sentence clip is not audio")
        else:
            expect(me["server"]["audio"] is False, "server.audio true although the endpoint answers 503")
            expect(alice.error_code() == "audio_unavailable" and alice.last.json()["error"]["details"].get("reason") == "off", f"503 {alice.last.text[:200]}")
        alice.get("/media/audio", params={"text": "-ish"}, expect_status=400)
        expect(alice.error_code() == "validation_error", f"code {alice.error_code()}")
        # 磨耳朵's Chinese clips (accent=zh-CN): `say` with a Chinese voice — Tingting ships with macOS —, 503 failed / off without one
        alice.get("/media/audio", params={"text": "今晚的月亮很亮。", "accent": "zh-CN"}, expect_status=(200, 503))
        chinese = alice.last
        flags = alice.get("/api/auth/me")["server"]  # read after the request: it settles the Chinese voice if the warm-up had not yet
        if chinese.status_code == 200:
            expect(flags["audio_zh"] is True, "server.audio_zh false although a Chinese clip was served")
            expect(chinese.headers.get("content-type", "").startswith("audio/") and len(chinese.content) >= 256, f"Chinese clip: {chinese.headers.get('content-type')!r}, {len(chinese.content)} bytes")
        else:
            expect(flags["audio_zh"] is False, "server.audio_zh true although Chinese answers 503")
            expect(chinese.json()["error"]["code"] == "audio_unavailable" and chinese.json()["error"]["details"].get("reason") in ("off", "failed"), f"503 {chinese.text[:200]}")
        alice.get("/media/audio", params={"text": "moon", "accent": "zh-CN"}, expect_status=400)  # no Han character: that is an English accent's text
        expect(alice.error_code() == "validation_error", f"code {alice.error_code()}")

    # ------------------------------------------------------------------ 记忆图卡 (docs/MEMORY_CARDS_DESIGN.md §7 acceptance)
    memo_step = "记忆图卡: wd images-import (dry run → import) → ImageMeta.word_layer + hook → ?plain=1 without word-art → image_word round trip → unchanged → 换一张 keeps the card → 不合适 is only recorded → --undo"
    memo_dir = s.backend / "tests" / "fixtures" / "memo"  # moon.svg — one of the ten approved sample cards — and its manifest
    memo_manifest = memo_dir / "manifest.json"
    probe = alice.raw("GET", "/api/words/moon")
    if probe.status_code == 404:
        s.skip(memo_step, "the seed in use has no word `moon` (a --seed override); the shipped K-12 seed has it")
    else:
        with s.step(memo_step):
            expect(probe.status_code == 200, f"GET /api/words/moon → {probe.status_code}: {probe.text[:200]}")
            wid = probe.json()["word"]["id"]
            before = probe.json()["image"]
            expect(before["word_layer"] is False and before["hook_zh"] is None and before["note_zh"] is None, f"moon should not wear a memory card yet: {before}")
            card = json.loads(memo_manifest.read_text(encoding="utf-8"))["cards"]["moon"]
            cp = s.cli("images-import", str(memo_dir), "--manifest", str(memo_manifest), "--dry-run")
            expect("1 would be imported, 0 unchanged, 0 rejected" in cp.stdout and "nothing written" in cp.stdout, f"dry run: {cp.stdout[-300:]}")
            expect(alice.get(f"/api/words/{wid}/image") == before, "the dry run changed the word's image")
            cp = s.cli("images-import", str(memo_dir), "--manifest", str(memo_manifest))
            expect("1 imported, 0 unchanged, 0 rejected" in cp.stdout, f"import: {cp.stdout[-300:]}")
            img = alice.get(f"/api/words/{wid}/image")
            expect(img["kind"] == "svg" and img["provider"] == "claude_svg" and img["mime"] == "image/svg+xml" and img["attribution"] is None, f"card meta {img}")
            expect(img["word_layer"] is True and img["hook_zh"] == card["hook_zh"] and img["note_zh"] == card["note_zh"] and img["alt_zh"] == card["alt_zh"], f"card captions {img}")
            expect(img["url"].startswith("/media/images/") and img["url"].endswith(".svg") and (img["width"], img["height"]) == (800, 500), f"card url / size {img}")
            expect(alice.get("/api/words/moon")["image"] == img, "WordDetail.image differs from GET /api/words/{id}/image")
            full = alice.get(img["url"])
            expect(full.headers.get("content-type", "").startswith("image/svg+xml") and "default-src 'none'" in full.headers.get("content-security-policy", ""), "card media headers")
            expect('<g id="word-art"' in full.text and "wa-0-m" in full.text and '<desc id="aigc-label">' in full.text and "<text" not in full.text, "the stored card lacks its word layer or its AIGC label")
            plain = alice.get(img["url"], params={"plain": "1"})
            expect("word-art" not in plain.text and "wa-" not in plain.text and '<g id="scene"' in plain.text, "?plain=1 still carries the word layer (or lost the scene)")
            expect(plain.text == full.text[: full.text.index('<g id="word-art"')] + "</svg>", "?plain=1 is not the stored file cut before the word layer")
            expect(plain.headers.get("cache-control") == full.headers.get("cache-control") == "private, max-age=31536000, immutable", f"cache-control {plain.headers.get('cache-control')!r}")
            expect(plain.headers.get("content-type") == full.headers.get("content-type") and plain.headers.get("content-security-policy") == full.headers.get("content-security-policy"), "?plain=1 changed the media headers")
            expect(alice.get(img["url"], params={"plain": "0"}).text == full.text, "plain=0 must be the full picture")
            expect(alice.get("/api/settings")["image_word"] is True, "image_word should default to true")
            off = alice.call("PUT", "/api/settings", json={"image_word": False})
            expect(off["image_word"] is False and alice.get("/api/settings")["image_word"] is False and alice.get("/api/auth/me")["settings"]["image_word"] is False, f"image_word off did not read back: {off}")
            expect(alice.call("PUT", "/api/settings", json={"image_word": True})["image_word"] is True and alice.get("/api/settings")["image_word"] is True, "image_word on did not read back")
            cp = s.cli("images-import", str(memo_dir), "--manifest", str(memo_manifest))
            expect("0 imported, 1 unchanged, 0 rejected" in cp.stdout, f"second import: {cp.stdout[-300:]}")
            expect(alice.get(f"/api/words/{wid}/image") == img, "an unchanged import replaced the card")
            # 换一张 from a client that still offers it: the job runs in a `wd worker-once` subprocess, searches nothing and the card stays
            r = alice.post(f"/api/words/{wid}/image/refresh", {"image_id": img["id"]}, expect_status=202)
            expect(r["image_state"] == "queued", f"refresh {r}")
            s.drain(alice)
            expect(alice.get(f"/api/words/{wid}/image") == img, "换一张 replaced a memory card")
            expect(alice.get(f"/api/words/{wid}")["word"]["image_state"] == "ready", "image_state did not return to ready after the skipped fetch")
            # 不合适 on the card (API.md 28): the report is recorded for the admin and that is all — nothing rejected, no fetch queued
            rep = bob.post(f"/api/words/{wid}/report", {"target": "image", "reason": "irrelevant_image", "image_id": img["id"]}, expect_status=201)
            expect(isinstance(rep.get("id"), int), f"report {rep}")
            expect(alice.get(f"/api/words/{wid}/image") == img, "a learner's report took a memory card down")
            expect(alice.get(f"/api/words/{wid}")["word"]["image_state"] == "ready", "a report on a memory card queued a fetch")
            expect(any(x["id"] == rep["id"] and x["status"] == "open" and x["image_id"] == img["id"] and x["image_current"]
                       for x in alice.get("/api/admin/reports")["items"]), "the report is not open on the current card")
            cp = s.cli("images-import", "--undo", str(memo_manifest))
            expect("1 memory card(s) superseded" in cp.stdout, f"undo: {cp.stdout[-300:]}")
            expect(alice.get(f"/api/words/{wid}/image") == before, "the undo did not bring the previous picture (the template card) back")

    # ------------------------------------------------------------------ third-party sign-in (slice 2-A, the dev fakes)
    wx = Api(s.base_url, "wechat-web")
    mp = Api(s.base_url, "miniprogram")
    with s.step("third-party sign-in: health and /me show wechat / qq / apple enabled (WD_AUTH_FAKE_PROVIDERS=1)"):
        h = anon.get("/api/health")
        expect((h["wechat_enabled"], h["qq_enabled"], h["apple_enabled"]) == (True, True, True), f"health flags {h}")
        server = alice.get("/api/auth/me")["server"]
        expect((server["wechat_enabled"], server["qq_enabled"], server["apple_enabled"]) == (True, True, True), f"server flags {server}")

    with s.step("wechat bridge: ticket → scan (fake js_code) → confirm → poll gets a session (created) → /me providers == ['wechat_mini']"):
        t = wx.post("/api/auth/wechat/ticket", {"kind": "login"}, expect_status=201)
        expect(re.fullmatch(r"[a-z2-7]{26}", t["ticket"]) is not None and re.fullmatch(r"\d{6}", t["pairing_code"]) is not None and t["expires_in_s"] == 180, f"ticket {t}")
        expect(wx.client.cookies.get("wd_wxt") is not None, "no wd_wxt poll cookie")
        expect(wx.get(f"/api/auth/wechat/ticket/{t['ticket']}")["status"] == "pending", "the poll should say pending")
        anon.get(f"/api/auth/wechat/ticket/{t['ticket']}", expect_status=404)  # no poll cookie: identical to an unknown ticket
        png = wx.get(t["qr_url"])
        expect(png.headers.get("content-type", "").startswith("image/png") and png.content[:8] == PNG_MAGIC, "the 小程序码 is not a PNG")
        info = mp.post("/api/auth/wechat/scan", {"js_code": "smoke-wx-1", "pairing_code": t["pairing_code"]})
        expect(info["kind"] == "login" and info["account"] == "new" and info["mp_token"] and info["web_ip_masked"] == "127.0.0.*", f"scan {info}")
        expect(wx.get(f"/api/auth/wechat/ticket/{t['ticket']}")["status"] == "scanned", "the poll should say scanned")
        done = mp.post("/api/auth/wechat/confirm", {"mp_token": info["mp_token"], "ticket": t["ticket"], "accept": True})
        expect(done == {"status": "confirmed", "created": True}, f"confirm {done}")
        got = wx.call("GET", f"/api/auth/wechat/ticket/{t['ticket']}", expect_status=201)
        expect(got["status"] == "confirmed" and got["created"] is True and got["user"]["providers"] == ["wechat_mini"] and got["user"]["needs_profile"] is True, f"poll {got}")
        expect("wd_session=" in wx.last.headers.get("set-cookie", ""), "the confirmed poll set no session cookie")
        ids["wx_user"] = got["user"]["id"]
        me = wx.get("/api/auth/me")
        expect(me["user"]["id"] == ids["wx_user"] and me["user"]["providers"] == ["wechat_mini"] and me["user"]["has_password"] is False, f"me {me['user']}")
        wx.get(f"/api/auth/wechat/ticket/{t['ticket']}", expect_status=404)  # consumed: delivered exactly once

    with s.step("wechat account: 89 wants a password (third-party-only) → unbind the last way in → 409 last_login_method → with a password → unbind 200"):
        wx.post("/api/account/profile", {"display_name": "微信用户", "age_band": "adult"}, expect_status=400)
        fields = wx.last.json()["error"].get("details", {}).get("fields", {})
        expect(fields.get("password", "").startswith("用微信"), f"89 should ask for the password: {fields}")
        code = s.issue_reauth_code(ids["wx_user"])
        wx.call("DELETE", "/api/account/identities/wechat_mini", json={"code": code}, expect_status=409)
        expect(wx.error_code() == "last_login_method", f"code {wx.error_code()}")
        r = wx.post("/api/account/profile", {"display_name": "微信用户", "age_band": "adult", "password": PASSWORD})
        expect(r["user"]["has_password"] is True and r["user"]["needs_profile"] is False and r["user"]["providers"] == ["wechat_mini"], f"profile {r['user']}")
        r = wx.call("DELETE", "/api/account/identities/wechat_mini", json={"password": PASSWORD})
        expect(r["user"]["providers"] == [], f"unbind {r['user']}")
        wx.call("DELETE", "/api/account/identities/wechat_mini", json={"password": PASSWORD}, expect_status=409)
        expect(wx.error_code() == "invalid_transition", f"code {wx.error_code()}")

    def form_fields(page_text: str) -> dict[str, str]:
        """The hidden inputs of the FIRST form on the fake Apple consent page — the 同意 form (the 取消 form next to it carries `error`);
        attribute order free, both quote styles."""
        m = re.search(r"<form\b[^>]*>(.*?)</form>", page_text, flags=re.IGNORECASE | re.DOTALL)
        scope = m.group(1) if m else page_text
        fields: dict[str, str] = {}
        for tag in re.findall(r"<input\b[^>]*>", scope, flags=re.IGNORECASE):
            name = re.search(r'\bname\s*=\s*["\']([^"\']+)["\']', tag)
            value = re.search(r'\bvalue\s*=\s*["\']([^"\']*)["\']', tag)
            if name:
                fields[html.unescape(name.group(1))] = html.unescape(value.group(1)) if value else ""
        return fields

    qq_step = "qq: start → fake consent → callback → finish → session (providers == ['qq'])"
    qq = Api(s.base_url, "qq-web", csrf_header=False)  # navigations only: GETs need no CSRF header
    probe = qq.raw("GET", "/api/auth/qq/start", params={"kind": "login"})
    if probe.status_code == 404:
        s.skip(qq_step, "endpoints 118–122 (the QQ / Apple implementer) are not in this tree yet (404)")
    else:
        with s.step(qq_step):
            expect(probe.status_code == 302, f"start → {probe.status_code}: {probe.text[:200]}")
            consent_url = probe.headers["location"]
            expect("/api/auth/fake/qq?" in consent_url, f"start should send to the fake consent page, got {consent_url}")
            page = qq.raw("GET", consent_url)
            expect(page.status_code == 200, f"consent page → {page.status_code}")
            m = re.search(r'href\s*=\s*["\']([^"\']*api/auth/qq/callback\?[^"\']*code=[^"\']*)["\']', page.text)
            expect(m is not None, "no 同意 link to /api/auth/qq/callback on the fake consent page")
            r = qq.raw("GET", html.unescape(m.group(1)))
            finish = r.headers.get("location", "")
            expect(r.status_code == 302 and "/api/auth/oauth/finish?grant=" in finish, f"callback → {r.status_code} {finish}")
            r = qq.raw("GET", finish)
            expect(r.status_code == 302 and r.headers.get("location", "").endswith("/welcome"), f"finish → {r.status_code} {r.headers.get('location')}")
            expect("wd_session=" in r.headers.get("set-cookie", ""), "finish set no session cookie")
            qq.raw("GET", finish)
            expect(qq.last.status_code == 302 and "error=invalid_grant" in qq.last.headers.get("location", ""), f"a reused grant should bounce to /login?error=invalid_grant, got {qq.last.headers.get('location')}")
            me = qq.get("/api/auth/me")
            expect(me["user"]["providers"] == ["qq"] and me["user"]["needs_profile"] is True, f"me {me['user']}")

    apple_step = "apple: start → fake consent form → callback (form_post, CSRF-exempt) → finish → session (providers == ['apple'])"
    ap = Api(s.base_url, "apple-web", csrf_header=False)  # the form_post callback is CSRF-exempt by path; the rest are GETs
    probe = ap.raw("GET", "/api/auth/apple/start", params={"kind": "login"})
    if probe.status_code == 404:
        s.skip(apple_step, "endpoints 118–122 (the QQ / Apple implementer) are not in this tree yet (404)")
    else:
        with s.step(apple_step):
            expect(probe.status_code == 302, f"start → {probe.status_code}: {probe.text[:200]}")
            consent_url = probe.headers["location"]
            expect("/api/auth/fake/apple?" in consent_url, f"start should send to the fake consent page, got {consent_url}")
            page = ap.raw("GET", consent_url)
            expect(page.status_code == 200 and "/api/auth/apple/callback" in page.text, f"consent page → {page.status_code}")
            fields = form_fields(page.text)
            expect({"state", "id_token"} <= set(fields), f"the consent form lacks state / id_token: {sorted(fields)}")
            r = ap.raw("POST", "/api/auth/apple/callback", data=fields)
            finish = r.headers.get("location", "")
            expect(r.status_code == 302 and "/api/auth/oauth/finish?grant=" in finish, f"callback → {r.status_code} {finish} {r.text[:200]}")
            r = ap.raw("GET", finish)
            expect(r.status_code == 302 and r.headers.get("location", "").endswith("/welcome"), f"finish → {r.status_code} {r.headers.get('location')}")
            expect("wd_session=" in r.headers.get("set-cookie", ""), "finish set no session cookie")
            me = ap.get("/api/auth/me")
            expect(me["user"]["providers"] == ["apple"] and me["user"]["needs_profile"] is True, f"me {me['user']}")
            anon.post("/api/auth/logout", expect_status=403)  # the exemption is for that one path only: other POSTs still need the header
            expect(anon.error_code() == "csrf_rejected", f"code {anon.error_code()}")

    with s.step("logout → 401"):
        alice.post("/api/auth/logout", expect_status=204)
        alice.get("/api/auth/me", expect_status=401)
        expect(alice.error_code() == "unauthorized", f"code {alice.error_code()}")
        bob.post("/api/auth/logout", expect_status=204)

    with s.step("data dir hygiene: database 0600 on the isolated server"):
        mode = os.stat(s.data_dir / "word-dance.db").st_mode & 0o777
        expect(mode == 0o600, f"word-dance.db mode {oct(mode)}")

    for actor in (alice, bob, anon, wx, mp, qq, ap):
        actor.close()


# -------------------------------------------------------------------------------------------- main
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="word-Dance end-to-end smoke test against a throwaway instance (fake claude, mocked providers)")
    p.add_argument("--port", type=int, default=8010, help="loopback port (default 8010, 0 selects an available port)")
    p.add_argument("--data-dir", help="new directory to create under an existing parent (default: fresh temporary directory)")
    p.add_argument("--keep", action="store_true", help="keep the data directory after a successful run")
    p.add_argument("--seed", default=None, help="WD_SEED_PATH override (default: the shipped data/seed/vocab.jsonl.gz)")
    p.add_argument("--startup-timeout", type=float, default=180.0, help="seconds to wait for /api/health (the first start imports the seed)")
    p.add_argument("--python", default=sys.executable, help="interpreter for uvicorn and wd CLI commands (default: this one)")
    p.add_argument("--backend", default=None, help="backend/ directory to run (default: this checkout's; point it at another checkout to smoke that tree)")
    p.add_argument("-v", "--verbose", action="store_true", help="print every CLI invocation")
    args = p.parse_args(argv)
    if not 0 <= args.port <= 65535:
        p.error("--port must be between 0 and 65535")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        import httpx  # noqa: F401
    except ImportError:
        print("smoke: httpx is required (it is pinned in backend/requirements.txt — run with .venv/bin/python)", file=sys.stderr)
        return 2
    try:
        s = Smoke(args)
    except FileExistsError:
        print("smoke: --data-dir must be a new directory. Refusing to reuse an existing path.", file=sys.stderr)
        return 2
    except (OSError, ValueError) as e:
        print(f"smoke: {e}", file=sys.stderr)
        return 2
    print(f"smoke: backend {s.backend}, data dir {s.data_dir}, port {s.port}, fake claude, mocked providers, registration open")
    ok = False
    try:
        with s.step("start isolated uvicorn (worker threads off) and wait for /api/health"):
            s.start_server()
        run_scenario(s)
        ok = True
    except SmokeFailure as e:
        print(f"\nFAIL {e.step}\n  {e.detail}", file=sys.stderr)
        print(s.log_tail(), file=sys.stderr)
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
    finally:
        s.cleanup(ok)
    if ok:
        skipped = f", {len(s.skipped)} skipped" if s.skipped else ""
        print(f"\nSMOKE PASSED — {len(s.steps)} steps{skipped} in {time.monotonic() - s.started:.0f}s")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())

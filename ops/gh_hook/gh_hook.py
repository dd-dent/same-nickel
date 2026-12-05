"""gh_hook: GitHub webhooks from dd-dent/same-nickel -> a held ring on the same-nickel bell.

One process, loopback only, stdlib + redis. It verifies GitHub's X-Hub-Signature-256 against a shared secret read
from a file (mode 0600, written by Ambi; this process never prints or logs it), keeps three kinds of event, and hands
each to wye's outbox (outbox_core.hold_once). The outbox flusher rings the bell through `ring`, so this file never
writes a stream by hand. It only rings: it never touches arbor (colony arbor law: nothing unattended calls that door).

    python3 ops/gh_hook/gh_hook.py serve [--port 8643] [--secret-file ~/.wye/gh_hook_secret]
    python3 ops/gh_hook/gh_hook.py check            # config sanity, exit 0 = ready; never prints the secret

Kept events (everything else answers 204 and rings nothing):
    pull_request  closed + merged             "PR #12 merged into main: <title> (by <login>)"
    workflow_run  completed, head_branch main  "CI <workflow> on main: <conclusion> @<sha7>"
    release       published                    "release <tag> published: <name>"
    push          a tag created                "tag <name> pushed @<sha7>"
    ping          answered 200, rings nothing

Retries are safe: GitHub's X-GitHub-Delivery id is the outbox idempotency key, so a redelivery holds nothing new.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import importlib.util
import json
import os
import stat
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WYE_GUILD = os.path.expanduser("~/code/choff-lab/wye/src/wye/guild")
GUILD_ORDER = ("response_contract", "send_ack_core", "outbox_core")

REPO = "dd-dent/same-nickel"
OFFICE = "same-nickel"
SIGN = "HOOK/SAME-NICKEL@9d1b"
HOOK_PATH = "/gh/same-nickel"
DEFAULT_PORT = 8643
DEFAULT_SECRET = "~/.wye/gh_hook_secret"
REDIS_URL = "redis://127.0.0.1:6379/0"
HOLD_S = 5                       # the outbox floor: land almost at once
IDEM = "net:same-nickel:gh_hook_idem:{delivery}"
IDEM_TTL_S = 7 * 86400           # GitHub lets a delivery be redelivered by hand for days
BODY_MAX = 5 * 1024 * 1024


# ---------------------------------------------------------------- pure parts (tested without redis or a socket)

def verify(secret: bytes, body: bytes, header) -> bool:
    """GitHub's X-Hub-Signature-256: 'sha256=' + hex HMAC of the raw body. Constant-time compare, as bytes, so a
    non-ASCII header is a mismatch rather than a TypeError."""
    want = b"sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest().encode()
    got = header.encode("utf-8", "replace") if isinstance(header, str) else b""
    return hmac.compare_digest(want, got)


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def _s(x) -> str:
    return x if isinstance(x, str) else ("" if x is None else str(x))


def summarize(event: str, p) -> str | None:
    """The one line to ring for this delivery, or None to ignore it. Any payload shape is survivable."""
    p = _d(p)
    if _d(p.get("repository")).get("full_name") != REPO:
        return None
    action = p.get("action")
    if event == "pull_request":
        pr = _d(p.get("pull_request"))
        if action == "closed" and pr.get("merged") is True:
            by = _s(_d(pr.get("merged_by") or pr.get("user")).get("login") or "?")
            return (f"PR #{_s(pr.get('number'))} merged into {_s(_d(pr.get('base')).get('ref') or '?')}: "
                    f"{_s(pr.get('title'))} (by {by}) {_s(pr.get('html_url'))}")
    elif event == "workflow_run":
        run = _d(p.get("workflow_run"))
        if action == "completed" and run.get("head_branch") == "main":
            return (f"CI {_s(run.get('name') or '?')} on main: {_s(run.get('conclusion') or '?')} "
                    f"@{_s(run.get('head_sha'))[:7]} {_s(run.get('html_url'))}")
    elif event == "release":
        rel = _d(p.get("release"))
        if action == "published":
            return (f"release {_s(rel.get('tag_name') or '?')} published: {_s(rel.get('name'))} "
                    f"{_s(rel.get('html_url'))}")
    elif event == "push":
        ref = _s(p.get("ref"))
        if ref.startswith("refs/tags/") and p.get("created") is True:
            return f"tag {ref[len('refs/tags/'):]} pushed @{_s(p.get('after'))[:7]}"
    return None


def read_secret(path: str) -> bytes:
    """The secret's bytes, stripped. Refuses a missing, empty, or group/other-readable file. Never prints it."""
    path = os.path.expanduser(path)
    st = os.stat(path)
    if st.st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        raise SystemExit(f"gh_hook: {path} is readable by group/other; chmod 600 it")
    with open(path, "rb") as f:
        secret = f.read().strip()
    if len(secret) < 16:
        raise SystemExit(f"gh_hook: {path} holds under 16 bytes; write a long random secret")
    return secret


# ---------------------------------------------------------------- the outbox door

def load_outbox():
    """wye's outbox_core loaded by path, the way tools/desk_server.py does, without importing the wye package."""
    mods, saved = {}, {n: sys.modules.get(n) for n in GUILD_ORDER}
    try:
        for name in GUILD_ORDER:
            spec = importlib.util.spec_from_file_location(f"gh_hook_guild_{name}", os.path.join(WYE_GUILD, f"{name}.py"))
            mod = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = mod
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
            mods[name] = mod
    finally:
        for name, prev in saved.items():
            if prev is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = prev
    return mods["outbox_core"]


class Ringer:
    def __init__(self, redis_url=REDIS_URL):
        import redis
        self.r = redis.Redis.from_url(redis_url, decode_responses=True)
        self.oc = load_outbox()

    def __call__(self, delivery: str, line: str) -> str:
        eid, created = self.oc.hold_once(self.r, IDEM.format(delivery=delivery), SIGN, OFFICE,
                                         f"{line}\n\nvia github webhook · delivery {delivery}",
                                         idem_ttl_s=IDEM_TTL_S, re=line[:120], hold_s=HOLD_S, via="gh_hook")
        return f"{'held' if created else 'already held'} {eid}"


# ---------------------------------------------------------------- http

def make_handler(secret: bytes, ring):
    class Hook(BaseHTTPRequestHandler):
        server_version = "gh_hook"
        sys_version = ""

        def _reply(self, code, text=""):
            body = text.encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body:
                self.wfile.write(body)

        def do_GET(self):
            self._reply(404)

        def do_POST(self):
            # Funnel's --set-path may or may not strip its mount prefix; accept both, the HMAC is the gate
            if self.path.split("?")[0] not in (HOOK_PATH, "/"):
                return self._reply(404)
            try:
                n = int(self.headers.get("Content-Length") or "0")
            except ValueError:
                return self._reply(400)
            if not 0 < n <= BODY_MAX:
                return self._reply(413 if n > BODY_MAX else 400)
            body = self.rfile.read(n)
            if not verify(secret, body, self.headers.get("X-Hub-Signature-256")):
                return self._reply(401, "bad signature")
            event = self.headers.get("X-GitHub-Event", "")
            delivery = self.headers.get("X-GitHub-Delivery", "")
            if event == "ping":
                return self._reply(200, "pong")
            try:
                payload = json.loads(body)
            except ValueError:
                return self._reply(400)
            line = summarize(event, payload)
            if line is None:
                return self._reply(204)
            if not delivery or len(delivery) > 64 or not all(c.isalnum() or c == "-" for c in delivery):
                return self._reply(400, "no delivery id")
            try:
                out = ring(delivery, line)
            except Exception as e:      # the outbox refused (no flusher, redis down): let GitHub show a failure
                sys.stderr.write(f"gh_hook: {event} {delivery} NOT held: {type(e).__name__}: {str(e)[:200]}\n")
                return self._reply(503, "not held")
            sys.stderr.write(f"gh_hook: {event} {delivery} {out}\n")
            return self._reply(202, out)

        def log_message(self, fmt, *args):   # one line per request, no addresses, no bodies
            sys.stderr.write(f"gh_hook: {self.command} {self.path.split('?')[0][:40]} {args[1] if len(args) > 1 else ''}\n")

    return Hook


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gh_hook")
    ap.add_argument("cmd", choices=("serve", "check"))
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--secret-file", default=DEFAULT_SECRET)
    ap.add_argument("--redis-url", default=REDIS_URL)
    a = ap.parse_args(argv)
    secret = read_secret(a.secret_file)
    ring = Ringer(a.redis_url)
    live, why = ring.oc.daemon_live(ring.r)
    if a.cmd == "check":
        print(f"secret file ok ({len(secret)} bytes) · flusher {'live' if live else 'DEAD: ' + why} · "
              f"would listen 127.0.0.1:{a.port}{HOOK_PATH}")
        return 0 if live else 1
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(secret, ring))
    sys.stderr.write(f"gh_hook: listening 127.0.0.1:{a.port}{HOOK_PATH} for {REPO} -> {OFFICE}\n")
    srv.serve_forever()


if __name__ == "__main__":
    sys.exit(main())

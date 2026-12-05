"""gh_hook tests: properties for the signature and the summarizer, examples for each kept event, and one HTTP
round trip with a fake ringer (no redis, no outbox, nothing on the wire).

    uv run --with pytest --with hypothesis pytest ops/gh_hook -q
"""
import hashlib
import hmac
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from hypothesis import given, strategies as st

sys.path.insert(0, os.path.dirname(__file__))
import gh_hook as g  # noqa: E402

REPO = {"repository": {"full_name": g.REPO}}


def sig(secret, body):
    return "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()


# ---------------------------------------------------------------- properties

@given(st.binary(min_size=16, max_size=64), st.binary(max_size=2048))
def test_own_signature_verifies(secret, body):
    assert g.verify(secret, body, sig(secret, body))


@given(st.binary(min_size=16, max_size=64), st.binary(min_size=1, max_size=512), st.data())
def test_any_flipped_byte_fails(secret, body, data):
    i = data.draw(st.integers(0, len(body) - 1))
    bent = body[:i] + bytes([body[i] ^ 1]) + body[i + 1:]
    assert not g.verify(secret, bent, sig(secret, body))


@given(st.binary(min_size=16, max_size=64), st.binary(min_size=16, max_size=64), st.binary(max_size=256))
def test_other_secret_fails(a, b, body):
    if a != b:
        assert not g.verify(b, body, sig(a, body))


@given(st.one_of(st.none(), st.text(max_size=80)))
def test_garbage_header_fails(header):
    assert not g.verify(b"x" * 32, b"{}", header)


json_ = st.recursive(st.none() | st.booleans() | st.integers() | st.text(max_size=20),
                     lambda c: st.lists(c, max_size=4) | st.dictionaries(st.text(max_size=12), c, max_size=5),
                     max_leaves=20)


@given(st.sampled_from(["pull_request", "workflow_run", "release", "push", "issues", ""]),
       st.dictionaries(st.sampled_from(["action", "pull_request", "workflow_run", "release", "ref", "created",
                                        "after", "x"]), json_, max_size=6))
def test_summarize_never_crashes_and_ignores_other_repos(event, p):
    # other repos (and no repo) are always ignored, whatever else the payload holds
    assert g.summarize(event, p) is None
    p = {**p, **REPO}
    out = g.summarize(event, p)
    assert out is None or isinstance(out, str)


# ---------------------------------------------------------------- examples

def test_merged_pr():
    p = {**REPO, "action": "closed", "pull_request": {"merged": True, "number": 12, "title": "v5 fog",
         "base": {"ref": "main"}, "merged_by": {"login": "planchet"}, "html_url": "https://x/12"}}
    assert g.summarize("pull_request", p) == "PR #12 merged into main: v5 fog (by planchet) https://x/12"


def test_closed_unmerged_pr_ignored():
    p = {**REPO, "action": "closed", "pull_request": {"merged": False, "number": 3}}
    assert g.summarize("pull_request", p) is None


def test_ci_on_main_only():
    run = {"name": "selftest", "conclusion": "failure", "head_sha": "abcdef1234", "head_branch": "main",
           "html_url": "https://x/r"}
    p = {**REPO, "action": "completed", "workflow_run": run}
    assert g.summarize("workflow_run", p) == "CI selftest on main: failure @abcdef1 https://x/r"
    p["workflow_run"] = {**run, "head_branch": "claude/x"}
    assert g.summarize("workflow_run", p) is None
    assert g.summarize("workflow_run", {**p, "action": "requested", "workflow_run": run}) is None


def test_release_and_tag():
    p = {**REPO, "action": "published", "release": {"tag_name": "v5", "name": "Fog", "html_url": "u"}}
    assert g.summarize("release", p) == "release v5 published: Fog u"
    p = {**REPO, "ref": "refs/tags/v5", "created": True, "after": "1234567890"}
    assert g.summarize("push", p) == "tag v5 pushed @1234567"
    assert g.summarize("push", {**REPO, "ref": "refs/heads/main", "created": False}) is None


# ---------------------------------------------------------------- http round trip, fake ringer

def test_http_round_trip():
    secret = os.urandom(32)          # a throwaway test value, never the real secret
    rung = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), g.make_handler(secret, lambda d, l: rung.append((d, l)) or "held X"))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}{g.HOOK_PATH}"

    def post(event, payload, good=True, delivery="72d3162e-cc78-11e3-81ab-4c9367dc0958", path=None):
        body = json.dumps(payload).encode()
        req = urllib.request.Request(path or url, data=body, method="POST", headers={
            "X-GitHub-Event": event, "X-GitHub-Delivery": delivery, "Content-Type": "application/json",
            "X-Hub-Signature-256": sig(secret if good else b"wrong" * 8, body)})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    merged = {**REPO, "action": "closed", "pull_request": {"merged": True, "number": 1, "title": "t",
              "base": {"ref": "main"}, "user": {"login": "u"}}}
    try:
        assert post("pull_request", merged, good=False) == 401 and rung == []
        assert post("ping", {"zen": "hi"}) == 200 and rung == []
        assert post("issues", {**REPO, "action": "opened"}) == 204 and rung == []
        assert post("pull_request", merged, path=url.replace(g.HOOK_PATH, "/other")) == 404
        assert post("ping", {}, path=url.replace(g.HOOK_PATH, "/")) == 200
        assert post("pull_request", merged, delivery="bad key!") == 400 and rung == []
        assert post("pull_request", merged) == 202
        assert rung == [("72d3162e-cc78-11e3-81ab-4c9367dc0958", "PR #1 merged into main: t (by u) ")]
    finally:
        srv.shutdown()

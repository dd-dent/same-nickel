"""Cross-tier review gate: passes when a PR carries a recorded review the charter accepts.

The record is one line, anywhere in a submitted PR review body (not a plain
comment: comments do not rerun the gate, so they are not read either):

    cross-tier-review: author=<tier> reviewer=<tier> verdict=<merge|fixes|block>

and, when the verdict is not `merge`, a later line from the author (or Planchet):

    cross-tier-review: decision=merge

Tiers are opus, sonnet, haiku, fable. Author and reviewer must differ.
Every Claude posts as the same GitHub user, so this checks that the record
exists and is well formed, not who wrote it.

Run with --selftest to check the parser, or with no arguments in Actions
(needs GITHUB_TOKEN, GITHUB_REPOSITORY, PR_NUMBER).
"""

import json
import os
import re
import sys
import urllib.request

TIERS = {"opus", "sonnet", "haiku", "fable"}
VERDICTS = {"merge", "fixes", "block"}
LINE = re.compile(r"^\s*cross-tier-review:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)


def fields(text):
    """Yield one dict per record line in text."""
    for m in LINE.finditer(text or ""):
        kv = dict(re.findall(r"([a-z-]+)=([A-Za-z0-9_-]+)", m.group(1).lower()))
        yield kv


def judge(posts):
    """posts: [(time_iso, body)]. Returns (ok, reason)."""
    review = None  # (time, kv) of the latest well-formed review record
    decision_at = None  # time of the latest decision=merge
    problems = []
    for at, body in sorted(posts, key=lambda p: p[0]):
        for kv in fields(body):
            if "decision" in kv:
                if kv["decision"] == "merge":
                    decision_at = at
                else:
                    decision_at = None
                continue
            a, r, v = kv.get("author"), kv.get("reviewer"), kv.get("verdict")
            if a not in TIERS or r not in TIERS or v not in VERDICTS:
                problems.append(f"malformed record at {at}: {kv}")
                continue
            if a == r:
                problems.append(f"same tier at {at}: author={a} reviewer={r}")
                continue
            review = (at, kv)
    if review is None:
        why = "; ".join(problems) or "no `cross-tier-review: author=… reviewer=… verdict=…` line yet"
        return False, why
    at, kv = review
    tag = f"{kv['author']}→{kv['reviewer']}"
    if kv["verdict"] == "merge":
        return True, f"{tag} verdict=merge ({at})"
    if decision_at and decision_at >= at:
        return True, f"{tag} verdict={kv['verdict']}, author decision=merge ({decision_at})"
    return False, f"{tag} verdict={kv['verdict']} ({at}); waiting for `cross-tier-review: decision=merge`"


def fetch(url, token):
    out, page = [], 1
    while True:
        req = urllib.request.Request(
            f"{url}?per_page=100&page={page}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(req) as resp:
            batch = json.load(resp)
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def main():
    token, repo, pr = os.environ["GITHUB_TOKEN"], os.environ["GITHUB_REPOSITORY"], os.environ["PR_NUMBER"]
    api = f"https://api.github.com/repos/{repo}"
    posts = [
        (r["submitted_at"], r.get("body") or "")
        for r in fetch(f"{api}/pulls/{pr}/reviews", token)
        if r.get("submitted_at") and r.get("state") not in ("PENDING", "DISMISSED")
    ]
    ok, why = judge(posts)
    print(("PASS: " if ok else "WAIT: ") + why)
    return 0 if ok else 1


def selftest():
    rec = "cross-tier-review: author=opus reviewer=sonnet verdict="
    cases = [
        ([], False),
        ([("t1", rec + "merge")], True),
        ([("t1", "notes\n" + rec + "fixes\nmore")], False),
        ([("t1", rec + "fixes"), ("t2", "cross-tier-review: decision=merge")], True),
        ([("t2", rec + "fixes"), ("t1", "cross-tier-review: decision=merge")], False),
        ([("t1", rec + "block"), ("t2", "Cross-Tier-Review: decision=merge")], True),
        ([("t1", "cross-tier-review: author=opus reviewer=opus verdict=merge")], False),
        ([("t1", "cross-tier-review: author=opus reviewer=gpt verdict=merge")], False),
        ([("t1", rec + "merge"), ("t2", rec + "block")], False),
        ([("t1", rec + "merge.")], True),
        ([("t1", rec + "fixes"), ("t2", "cross-tier-review: decision=merge"), ("t3", rec + "block")], False),
    ]
    for posts, want in cases:
        got, why = judge(posts)
        assert got == want, (posts, got, why)
    print(f"review_gate selftest: {len(cases)} cases ok")
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else main())

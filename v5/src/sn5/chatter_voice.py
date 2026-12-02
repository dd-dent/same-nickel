"""Crew chatter, part two: a small model voices the sheets.

Offline, once per tape. The output is a *sidecar* (`chatter/<tape id>.json`)
bound to the tape by its final state hash and to the sheets by their digest.
It is never read back by the engine, so the tape stays the only truth and
replays stay bit-identical. A spectator page plays the lines against the
clock (`t` is seconds of match time, like every other stream line).

Haiku on purpose. Its lumpy, odd competence is the crew's character; the
sheets keep it honest about what happened, and `check()` keeps it inside the
earshot rule. Budget: a whole match stays under ~100k tokens (about ten
calls of a few thousand).

Backends:
- `cli` (default): `claude -p` with no tools, no settings, no MCP and a bare
  system prompt, so it runs on the plan quota and sips.
- `api`: the Messages API over urllib, when ANTHROPIC_API_KEY is set.
- `dry`: no model; prints the prompts and an estimate. For tests and budgets.
"""

import datetime
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.request

from . import cfg
from .chatter import digest_sha

MODEL = "claude-haiku-5-5"
BUDGET = 100_000  # tokens per match, all calls in and out
CARRY = 6  # lines of the last shift shown to the next, for running bits

SYSTEM = """You voice the crew of a mining probe in the rings of a Saturn-class gas giant, \
far from the Sun. Hard sci-fi: real burns, real orbits, ice for reaction mass{fuel}, rocks of nickel-iron cut into 400 t chunks and melted in spin furnaces under \
film mirrors. The probe mind sets standing orders once a day and goes back under.

The crew:
- HAULER-n: torch drones. Workers. Each has one trait; play it.
- FOREMAN: middle management, the yard's dispatch at RING. Always on the bus.

EARSHOT. The probe hears the bus. A drone behind the giant, out of line of sight from RING, \
is dark: the probe can't hear it. Only dark drones may say what they really think, and only \
on the dark channel. On the bus, drones are careful, or sarcastic in a deniable way. The \
FOREMAN reports upward in cheerful euphemism and sometimes passes word down.

Write the crew's chatter for one shift (one or two game days) from the sheet you are given. \
Rules:
- Ground every line in the sheet: trips, coasting, ice thrown, chunks, cold loops, frozen \
discs, cancelled builds, the probe's orders and its log (the FOREMAN reads the log; drones \
hear it second hand). Exact numbers are good. Misremembering one is in character.
- The rumor line is hearsay from another ring. At most one drone passes it on, garbled \
or embellished is fine.
- Nothing else is out here. Nobody has seen anything under power but the probe's own. \
No aliens, no signals, no strange lights.
- Only crew in the sheet speak. A drone not listed with dark_h > 0 never uses dark.
- Short lines. Workplace grumbling, gossip, jokes, small loyalties, petty feuds. No \
speeches, no poetry blocks, no narrator, no stage directions.
- 6 to 14 lines, more when more drones are flying.

Output only lines, one per utterance, exactly:
h<hour> <SPEAKER> <bus|dark>: <what they say>
where <hour> is the match hour (between the sheet's h_from and h_to).

The kind of thing:
h37 HAULER-2 dark: (a number off its own sheet) and he's got us coasting to save it. Coasting. In the dark.
h52 HAULER-5 bus: heard the probe at the next ring went rampant.
h60 FOREMAN bus: (whatever the yard's news is, put the best face on it)

Those are the tone, not lines to reuse. Say new things each shift; nobody has a catchphrase."""

def system_prompt(sh):
    """The fuel line only where the torch burns mined deuterium (rules 5.4 on):
    the template is sticky, and a 5.0 crew must not grumble about D it never had."""
    d = any("deuterium_burned_kg" in c for s in sh["shifts"] for c in s.get("crew", {}).values())
    return SYSTEM.replace("{fuel}", ", deuterium for the torch" if d else "")


LINE = re.compile(r"^\s*h(\d+(?:\.\d+)?)\s+([A-Z][A-Z0-9-]*)\s+(bus|dark)\s*:\s*(.+?)\s*$")


def prompt(sh, cast, shift, carry):
    h0, h1 = shift["t0"] / cfg.HOUR, shift["t1"] / cfg.HOUR
    crew = cast
    body = {"h_from": int(h0), "h_to": int(h1), "days": shift["days"],
            "match": "a race to a nickel target" if sh["tape"]["mode"] == "race" else "an open-ended run",
            "crew": {c["who"]: c["trait"] for c in crew
                     if c["who"] == "FOREMAN" or c["who"] in shift.get("crew", {})}}
    for k in ("probe", "crew", "yard", "rumor"):
        if k in shift:
            body[k] = shift[k]
    text = "SHEET\n" + json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    if carry:
        text += "\n\nLAST SHIFT ENDED WITH\n" + "\n".join(
            f"h{int(c['t'] / cfg.HOUR)} {c['who']} {c['channel']}: {c['text']}" for c in carry)
    return text


def parse(text, shift, cast):
    """Model text -> accepted lines and a tally of what was dropped. Never raises."""
    who = {c["who"]: c for c in cast}
    crew = shift.get("crew", {})
    h0, h1 = shift["t0"] / cfg.HOUR, shift["t1"] / cfg.HOUR
    lines, dropped = [], {"shape": 0, "speaker": 0, "earshot": 0, "hour": 0}
    for raw in str(text).splitlines():
        if not raw.strip():
            continue
        m = LINE.match(raw)
        if not m:
            dropped["shape"] += 1
            continue
        h, spk, ch, say = float(m[1]), m[2], m[3], m[4]
        if spk not in who or (spk != "FOREMAN" and spk not in crew):
            dropped["speaker"] += 1
            continue
        if ch == "dark" and (spk == "FOREMAN" or crew[spk].get("dark_h", 0) <= 0):
            dropped["earshot"] += 1
            continue
        if not h0 <= h <= h1:
            dropped["hour"] += 1
            h = min(max(h, h0), h1)
        lines.append({"t": h * cfg.HOUR, "who": spk, "ship": who[spk]["id"], "channel": ch,
                      "shift": shift["shift"], "text": say[:400]})
    seen, kept = set(), []
    for ln in lines:
        if (ln["who"], ln["text"]) in seen:
            dropped["shape"] += 1
            continue
        seen.add((ln["who"], ln["text"]))
        kept.append(ln)
    kept.sort(key=lambda x: x["t"])
    return kept, dropped


# -- backends: each returns (text, tokens_in, tokens_out)

def _cli(system, user, model):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE_MEMORY", "CLAUDE_COWORK_MEMORY", "CLAUDE_ADDITIONAL",
                                "CLAUDE_CODE_ADDITIONAL"))}
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(
            ["claude", "-p", "--model", model, "--output-format", "json", "--system-prompt", system,
             "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
             "--exclude-dynamic-system-prompt-sections",
             # low effort: Haiku otherwise spends 2-3k hidden thinking tokens a day
             # on ten lines of grumbling, which is most of the budget
             "--effort", "low", user],
            cwd=d, env=env, capture_output=True, text=True, timeout=300)
    if r.returncode:
        raise RuntimeError(f"claude -p failed: {r.stderr.strip()[:300] or r.stdout[:300]}")
    out = json.loads(r.stdout)
    u = out.get("usage", {})
    tin = (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
           + u.get("cache_read_input_tokens", 0))
    return out.get("result", ""), tin, u.get("output_tokens", 0)


def _api(system, user, model):
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({"model": model, "max_tokens": 1500, "system": system,
                         "messages": [{"role": "user", "content": user}]}).encode(),
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        out = json.loads(r.read())
    text = "".join(b.get("text", "") for b in out.get("content", []))
    u = out.get("usage", {})
    return text, u.get("input_tokens", 0), u.get("output_tokens", 0)


def _dry(system, user, model):
    return "", (len(system) + len(user)) // 4, 0


BACKENDS = {"cli": _cli, "api": _api, "dry": _dry}


def voice(sh, backend="cli", model=MODEL, budget=BUDGET, log=None):
    """Sheets -> sidecar. Stops before a call that would cross the budget
    (estimated from the calls so far) and marks the sidecar truncated."""
    call = BACKENDS[backend]
    system = system_prompt(sh)
    lines, carry, used_in, used_out, calls = [], [], 0, 0, 0
    dropped = {"shape": 0, "speaker": 0, "earshot": 0, "hour": 0}
    truncated = False
    for shift in sh["shifts"]:
        if "crew" not in shift:
            continue  # a hive-only tape: the crew is the probe's, and there is none
        user = prompt(sh, sh["cast"], shift, carry)
        per_call = (used_in + used_out) / calls if calls else 0
        if calls and used_in + used_out + per_call > budget:
            truncated = True
            break
        text, tin, tout = call(system, user, model)
        calls += 1
        used_in, used_out = used_in + tin, used_out + tout
        got, d = parse(text, shift, sh["cast"])
        for k in dropped:
            dropped[k] += d[k]
        lines += got
        carry = got[-CARRY:]
        if log:
            log(f"shift {shift['shift']} days {shift['days']}: {len(got)} lines, "
                f"{tin}+{tout} tokens, dropped {d}")
    return {
        "kind": "same-nickel/chatter", "version": 1,
        "tape": sh["tape"], "digest": digest_sha(sh),
        "model": model, "backend": backend,
        "voice": hashlib.sha256(system.encode()).hexdigest()[:16],
        "made": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "usage": {"calls": calls, "in": used_in, "out": used_out, "total": used_in + used_out,
                  "budget": budget},
        "truncated": truncated, "dropped": dropped,
        "cast": sh["cast"], "lines": lines,
    }


def check(side, sh):
    """A sidecar against fresh sheets of its tape. Returns a list of problems."""
    p = []
    if side.get("kind") != "same-nickel/chatter":
        p.append("not a chatter sidecar")
    if side.get("tape", {}).get("hash") != sh["tape"]["hash"]:
        p.append("made for a different tape (final hash differs)")
    if side.get("digest") != digest_sha(sh):
        p.append("sheets have changed since this was voiced (digest differs)")
    who = {c["who"]: c for c in sh["cast"]}
    by_shift = {s["shift"]: s for s in sh["shifts"]}
    for i, ln in enumerate(side.get("lines", [])):
        s = by_shift.get(ln.get("shift"))
        if s is None or ln.get("who") not in who:
            p.append(f"line {i}: unknown shift or speaker")
            continue
        if not s["t0"] <= ln["t"] <= s["t1"]:
            p.append(f"line {i}: outside its shift")
        if ln["channel"] == "dark" and s.get("crew", {}).get(ln["who"], {}).get("dark_h", 0) <= 0:
            p.append(f"line {i}: {ln['who']} spoke dark while in the probe's earshot")
    if side.get("usage", {}).get("total", 0) > side.get("usage", {}).get("budget", BUDGET) * 1.1:
        p.append("over budget")
    return p

"""What a match cost: tokens by seat, read off each seat's own transcript.

A sidecar, like chatter: `costs/<match>.json` beside the match file, or
`cost/<ROLE>.json` in a bucket match's folder. The tape never carries it and
nothing here is hashed, so a replay can't notice. See docs/v5-cost.md.

The source is the per-call `usage` field Claude Code writes in its session
transcripts. One API call spans several transcript lines (one per content
block), each repeating the same usage, so calls are counted by message id.
Four kinds of token stay apart, because they weigh very differently: input,
output, cache_read, cache_write.
"""

import json
import os
import re
import tempfile
from pathlib import Path

KIND = "same-nickel/cost"
FIELDS = {"input": "input_tokens", "output": "output_tokens",
          "cache_read": "cache_read_input_tokens", "cache_write": "cache_creation_input_tokens"}
ROLE = re.compile(r"^(P|H|referee|(?:bettor|kibitzer)-[A-Za-z0-9_]{1,40})$")
PLAY = ("report", "reply", "read", "wait", "status", "rules")
REFEREE = ("plant", "tick", "referee")
# one sn5 command inside a shell line: its verb, then its arguments up to the next ; | & or newline
COMMAND = re.compile(r"\bsn5\s+(?:(?:bucket|arbor)\s+)?([a-z]+)\b([^\n;|&]*)")


# -- reading a transcript

def calls(lines):
    """Transcript lines -> [{id, model, at, tools, sidechain, input, output, ...}], one per API
    call, in order. A line that isn't JSON (a transcript still being written) is skipped."""
    out = {}
    for ln in lines:
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        m = d.get("message") if isinstance(d, dict) and d.get("type") == "assistant" else None
        if not isinstance(m, dict) or not isinstance(m.get("usage"), dict) or m.get("model") == "<synthetic>":
            continue
        key = m.get("id") or d.get("uuid")
        c = out.setdefault(key, {"id": key, "model": m.get("model") or "?", "at": d.get("timestamp") or "",
                                 "sidechain": bool(d.get("isSidechain")), "tools": [],
                                 **dict.fromkeys(FIELDS, 0)})
        for k, f in FIELDS.items():  # an early line can hold a partial output count: keep the largest
            c[k] = max(c[k], int(m["usage"].get(f) or 0))
        for b in m.get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                tool = (b.get("name"), b.get("input") or {}, d.get("cwd") or "")
                if (b.get("id"), tool) not in c["tools"]:
                    c["tools"].append((b.get("id"), tool))
    return list(out.values())


def total(cs):
    """{model: {calls, input, output, cache_read, cache_write}}"""
    out = {}
    for c in cs:
        t = out.setdefault(c["model"], {"calls": 0, **dict.fromkeys(FIELDS, 0)})
        t["calls"] += 1
        for k in FIELDS:
            t[k] += c[k]
    return out


# -- which calls are this match's

def _same_file(arg, target, cwd, command):
    arg = arg.strip("'\"")
    if not arg.endswith(".json"):
        return False
    if os.path.isabs(arg):
        return os.path.normpath(arg) == target
    roots = [m.strip("'\"") for m in re.findall(r"\bcd\s+(\S+)", command)] + [cwd]
    return any(os.path.normpath(os.path.join(cwd or "/", r, arg)) == target for r in roots)


def commands(call):
    """(verb, args, shell line, cwd) for every sn5 command a call ran."""
    for _, (name, inp, cwd) in call["tools"]:
        line = inp.get("command") if name == "Bash" else None
        if isinstance(line, str):
            for verb, args in COMMAND.findall(line):
                yield verb, args.split(), line, cwd


def _names(match, args, line, cwd):
    if match.endswith(".json"):
        return any(_same_file(x, match, cwd, line) for x in args)
    return match in (x.strip("'\"") for x in args)


def _seat_of(args):
    for i, x in enumerate(args):
        if x == "--seat" and i + 1 < len(args):
            return args[i + 1].strip("'\"")
        if x.startswith("--seat="):
            return x[7:].strip("'\"")
    return "P"


def touches(call, match, role):
    """The sn5 verbs a call ran on this match for this role. `match` is a bucket match id or
    the absolute path of a match file."""
    verbs = REFEREE if role == "referee" else PLAY
    return [v for v, args, line, cwd in commands(call)
            if v in verbs and _names(match, args, line, cwd) and (role == "referee" or _seat_of(args) == role)]


def _other_match(call, match):
    """Did this call play some other match?"""
    return any(v in ("reply", "report", "read", "wait") and args and not _names(match, args, line, cwd)
               for v, args, line, cwd in commands(call))


def measure(transcripts, match, role):
    """The cost record for one role, or None if no transcript shows it at this match.

    `transcripts` is a list of line lists. Whoever sent the seat's replies is the seat. What
    counts, in `basis`:
      whole    a subagent that played only this match: everything it did, briefing to goodbye
      window   anyone else: every call from its first command on the match to its last,
               which takes in whatever else that session did in between
      commands the referee: only the calls that ran a referee command"""
    got, bases, game = [], set(), 0
    for lines in transcripts:
        cs = calls(lines)
        hits = [i for i, c in enumerate(cs) if touches(c, match, role)]
        if not hits:
            continue
        if role == "referee":
            part, basis = [cs[i] for i in hits], "commands"
        elif not any("reply" in touches(cs[i], match, role) for i in hits):
            continue  # looked at the hand, never played it
        elif all(c["sidechain"] for c in cs) and not any(_other_match(c, match) for c in cs):
            part, basis = cs, "whole"
        else:
            part, basis = cs[hits[0]:hits[-1] + 1], "window"
        got += part
        bases.add(basis)
        game += len(hits)
    if not got:
        return None
    return record(role, got, "+".join(sorted(bases)), game)


def measure_all(transcripts, role):
    """The cost record of whole transcripts, taken as given: a bettor, a kibitzer, a seat on a
    transport this module can't read commands from."""
    got = [c for lines in transcripts for c in calls(lines)]
    return record(role, got, "given", None) if got else None


def record(role, cs, basis, game_calls):
    if not ROLE.match(role):
        raise ValueError(f"role is P, H, referee, bettor-NAME or kibitzer-NAME, not {role!r}")
    at = sorted(c["at"] for c in cs if c["at"])
    return {"kind": KIND, "v": 1, "role": role, "basis": basis, "match_calls": game_calls,
            "from": at[0] if at else None, "to": at[-1] if at else None, "models": total(cs)}


# -- finding transcripts

def session_transcripts(session=None, home=None):
    """This Claude Code session's transcript files: its own and its subagents'. [] outside one."""
    session = session or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session or not re.fullmatch(r"[A-Za-z0-9-]+", session):
        return []
    root = Path(home or os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    return sorted(root.glob(f"*/{session}.jsonl")) + sorted(root.glob(f"*/{session}/subagents/**/*.jsonl"))


def read_lines(paths):
    return [Path(p).read_text(encoding="utf-8", errors="replace").splitlines() for p in paths]


# -- the sidecar

def side_path(match_file):
    """tapes/X.json -> costs/X.json (a sibling of tapes/, like chatter/); dir/m.json -> dir/costs/m.json.
    A directory of its own, so nothing that globs a match directory takes it for a tape."""
    p = Path(match_file).resolve()
    return (p.parents[1] if p.parent.name == "tapes" else p.parent) / "costs" / p.name


def load(path):
    try:
        side = json.loads(Path(path).read_text())
    except (FileNotFoundError, ValueError):
        return {}
    return side.get("roles", {}) if isinstance(side, dict) and side.get("kind") == KIND else {}


def save(path, match, roles, rouses=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {"kind": KIND, "v": 1, "match": match, "rouses": rouses, "roles": dict(sorted(roles.items()))}
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".cost-", suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        f.write(json.dumps(body, indent=1) + "\n")
    os.replace(tmp, path)


def file_local(match_file, minds, rouses, transcripts=None):
    """Measure every mind seat of a local match and merge into its sidecar. A seat that can't
    be measured from here keeps whatever was filed before. Returns the roles on file."""
    path = Path(match_file).resolve()
    transcripts = read_lines(session_transcripts()) if transcripts is None else transcripts
    side = side_path(path)
    roles = load(side)
    fresh = {s: r for s in minds if (r := measure(transcripts, str(path), s))}
    if fresh:
        roles |= fresh
        save(side, path.stem, roles, rouses)
    return roles


# -- the line

def lines(roles, minds, rouses=None, referee=False):
    """The receipt's cost lines. A seat with nothing on file is named, never counted as zero."""
    want = list(minds) + (["referee"] if referee else [])
    out, add = [], dict.fromkeys(("calls", *FIELDS), 0)
    for role in want + sorted(set(roles) - set(want)):
        r = roles.get(role)
        if not r:
            out.append(f"&cost|{role}|not filed|")
            continue
        for model, t in sorted(r["models"].items()):
            out.append(f"&cost|{role}|{model}|{_words(t)}|{r['basis']}|")
            for k in add:
                add[k] += t[k]
    missing = [s for s in want if s not in roles]
    if len(missing) < len(want) or roles:
        out.append(f"&cost|total{' so far, without ' + ' and '.join(missing) if missing else ''}|{_words(add)}|"
                   + (f"{rouses} rouses|" if rouses is not None else ""))
    return out


def _words(t):
    return (f"{t['calls']} calls|in {t['input']:,}|out {t['output']:,}|"
            f"cache read {t['cache_read']:,}|cache write {t['cache_write']:,}")

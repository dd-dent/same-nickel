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
import shlex
from pathlib import Path

KIND = "same-nickel/cost"
FIELDS = {"input": "input_tokens", "output": "output_tokens",
          "cache_read": "cache_read_input_tokens", "cache_write": "cache_creation_input_tokens"}
ROLE = re.compile(r"^(P|H|referee|(?:bettor|kibitzer)-[A-Za-z0-9_]{1,40})\Z")
PLAY = ("report", "reply", "read", "wait", "status", "rules")
HEREDOC = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n(?:.*?\n)??[ \t]*\2[ \t]*(?=\n|\Z)", re.S)
LAUNCHERS = ("uv", "uvx", "env", "time", "timeout", "nohup", "python", "python3")
KEYWORDS = ("do", "then", "else", "if", "while", "until", "!", "{")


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


def _segments(line):
    """A shell line as its simple commands, each a word list. Quotes hold, heredoc bodies are
    data, a redirect's & is no separator. A line the shell itself couldn't read gives nothing."""
    line = HEREDOC.sub(r"\3", line).replace("\\\n", " ")
    lex = shlex.shlex(line, posix=True, punctuation_chars=";|&()<>\n")
    lex.whitespace, lex.commenters, lex.whitespace_split = " \t\r", "", True
    out = [[]]
    try:
        for w in lex:
            if w and not set(w) - set(";|&()\n"):
                out.append([])
            else:
                out[-1].append(w)
    except ValueError:
        return []
    return out


def commands(call):
    """(group, verb, args, shell line, cwd) for every sn5 command a call ran. `sn5` has to be
    what the shell runs (bare, by path, or through uv and the like), not a word in some text."""
    for _, (name, inp, cwd) in call["tools"]:
        line = inp.get("command") if name == "Bash" else None
        for words in _segments(line) if isinstance(line, str) else []:
            while words and (words[0] in KEYWORDS or re.match(r"\w+=", words[0])):
                words = words[1:]
            at = next((i for i, w in enumerate(words) if w == "sn5" or w.endswith("/sn5")), None)
            if at is None or (at and words[0].rsplit("/", 1)[-1] not in LAUNCHERS and words[0][:1] != "$"):
                continue
            rest = words[at + 1:]
            group = rest.pop(0) if rest and rest[0] in ("bucket", "arbor") else ""
            if rest:
                yield group, rest[0], rest[1:], line, cwd


def _names(match, args, line, cwd):
    if match.endswith(".json"):
        return any(_same_file(x, match, cwd, line) for x in args)
    return match in args


def _seat_of(group, args):
    for i, x in enumerate(args):
        if x == "--seat" and i + 1 < len(args):
            return args[i + 1]
        if x.startswith("--seat="):
            return x[7:]
    return None if group else "P"  # a bucket command must name its seat; a local one means P


def played(call, match):
    """[(verb, seat)] for the play commands a call ran on this match. `match` is a bucket match
    id or the absolute path of a match file."""
    return [(v, _seat_of(g, args)) for g, v, args, line, cwd in commands(call)
            if v in PLAY and _names(match, args, line, cwd)]


def _refereed(call, match):
    return [v for _, v, args, line, cwd in commands(call)
            if v in ("tick", "referee") and _names(match, args, line, cwd)]


def _other_match(call, match):
    """Did this call play some other match?"""
    return any(v in ("reply", "report", "read", "wait") and args and not _names(match, args, line, cwd)
               for _, v, args, line, cwd in commands(call))


def _since_new(all_calls, match):
    """Drop play from an earlier match at the same path: everything before the newest `sn5 new`
    (or rematch) onto it, if someone had already replied there."""
    opened = [c["at"] for cs in all_calls for c in cs for _, v, args, line, cwd in commands(c)
              if v in ("new", "rematch") and _names(match, args[1:] if v == "rematch" else args, line, cwd)]
    if not opened or not match.endswith(".json"):
        return all_calls
    t = max(opened)
    old = any(c["at"] < t and any(v == "reply" for v, _ in played(c, match)) for cs in all_calls for c in cs)
    return [[c for c in cs if c["at"] >= t] for cs in all_calls] if old else all_calls


def measure(transcripts, match, role):
    """The cost record for one role, or None if no transcript shows it at this match.

    `transcripts` is a list of line lists. Whoever sent the seat's replies is the seat. What
    counts, in `basis`:
      whole    a subagent that played only this seat of this match: everything it did
      window   anyone else: every call from its first command on the match to its last,
               which takes in whatever else that session did in between
      shared   one transcript played several seats: its calls on all of them, the same
               figure on each seat's record, counted once in a total
      commands a referee that ticks by hand: only the calls that ran `tick`
      program  a referee loop: no tokens"""
    got, bases, game, shared = [], set(), 0, set()
    for cs in _since_new([calls(lines) for lines in transcripts], match):
        if role == "referee":
            ran = [(c, _refereed(c, match)) for c in cs]
            part = [c for c, vs in ran if "tick" in vs]
            if part:
                bases.add("commands")
            elif any(vs for _, vs in ran):
                bases.add("program")
            got += part
            game += len(part)
            continue
        plays = [played(c, match) for c in cs]
        seats = {s for p in plays for v, s in p if v == "reply" and s}
        if role not in seats:
            continue  # looked at the hand, or wrote about it; never played it
        hits = [i for i, p in enumerate(plays) if any(s in seats for _, s in p)]
        if all(c["sidechain"] for c in cs) and not any(_other_match(c, match) for c in cs):
            part, basis = cs, "whole"
        else:
            part, basis = cs[hits[0]:hits[-1] + 1], "window"
        if len(seats) > 1:
            basis, shared = "shared", shared | seats
        got += part
        bases.add(basis)
        game += len(hits)
    if not bases:
        return None
    r = record(role, got, "+".join(sorted(bases)), game)
    return r | {"shared": sorted(shared)} if shared else r


def program_referee():
    return record("referee", [], "program", 0)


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
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(body, indent=1) + "\n")
    tmp.replace(path)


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
        if not r["models"]:
            out.append(f"&cost|{role}|a program, no tokens|")
        twice = any(o in roles and roles[o].get("shared") == r["shared"] and (_n(roles[o]), o) > (_n(r), role)
                    for o in r.get("shared", []))
        note = f"shared by {' and '.join(r['shared'])}, counted once" if r.get("shared") else r["basis"]
        for model, t in sorted(r["models"].items()):
            out.append(f"&cost|{role}|{model}|{_words(t)}|{note}|")
            for k in add if not twice else ():
                add[k] += t[k]
    missing = [s for s in want if s not in roles]
    if len(missing) < len(want) or roles:
        out.append(f"&cost|total{' so far, without ' + ' and '.join(missing) if missing else ''}|{_words(add)}|"
                   + (f"{rouses} rouses|" if rouses is not None else ""))
    return out


def _n(r):
    return sum(t["calls"] for t in r["models"].values())


def _words(t):
    return (f"{t['calls']} calls|in {t['input']:,}|out {t['output']:,}|"
            f"cache read {t['cache_read']:,}|cache write {t['cache_write']:,}")

"""Play by bucket: a match as a folder in a shared HF bucket, the referee a fold.

Same referee as arbor (`sn5.arbor.fold`, `arbor.owed`), a different log under
it. A bucket gives no order and no ids, and any path can be overwritten, so
the referee is the sequencer: it lands each seat's reply file into a
hash-chained ledger, one page per tick, and folds the ledger. See
docs/v5-bucket.md.

    games/same-nickel/<match>/log/NNNNNN.json   ledger pages (referee)
    games/same-nickel/<match>/in/<SEAT>/*.md    replies (that seat)
    games/same-nickel/<match>/seat/<SEAT>.md    the seat's hand (referee)
    games/same-nickel/<match>/table.md          the table (referee)
    games/same-nickel/<match>/tape.json         the finished tape (referee)
    games/same-nickel/<match>/cost/<ROLE>.json  what a seat cost, in tokens (whoever holds its transcript)

The pure part takes a `wire` with three verbs (list, get, put). `MemWire` is
the bucket in memory, for tests; `HfWire` is the real one and the only
place that imports huggingface_hub.
"""

import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone

from . import arbor

VIA = "sn5-bucket/1"
BUCKET = os.environ.get("SN5_BUCKET", "ambi-smiles/colony-mail")
ROOT = os.environ.get("SN5_BUCKET_ROOT", "games/same-nickel")
REF_PATHS = re.compile(r"^(log/\d{6}\.json|log/head\.json|seat/[A-Z](\.legend)?\.md|table\.md|tape\.json)$")
SEAT_PATH = re.compile(r"^in/([A-Z])/[A-Za-z0-9_.-]{1,120}$")
MATCH_RX = re.compile(r"^\d{8}T\d{4}Z-[0-9a-f]{8}$")
FROM = re.compile(r"^from:[ \t]*(\S[^\n]{0,95})$")
MAX_REPLY = 64 * 1024
SEP = "\n\n---\n\n"


class Broken(Exception):
    """The ledger does not chain: someone wrote into log/, or two referees raced."""


# -- wires

class MemWire:
    """A bucket in memory. `clock` is the server's: each put stamps uploaded_ms."""

    def __init__(self, t0=1_797_000_000_000):
        self.files = {}  # path -> (bytes, uploaded_ms)
        self.t = t0
        self.puts = []  # [(who, [paths])], for tests

    def now(self, step=1):
        self.t += step
        return self.t

    def list(self, prefix):
        return sorted((p, ms) for p, (_, ms) in self.files.items() if p.startswith(prefix))

    def get_many(self, paths):
        missing = [p for p in paths if p not in self.files]
        if missing:
            raise FileNotFoundError(missing[0])
        return {p: self.files[p][0] for p in paths}

    def server_ms(self):
        return self.now()

    def put(self, files, who="?"):
        ms = self.now()
        for p, b in files.items():
            self.files[p] = (b if isinstance(b, bytes) else b.encode(), ms)
        self.puts.append((who, sorted(files)))


class HfWire:
    """The HF bucket. Auth as bucket_mail does it: HF_TOKEN_RW if set; in a cloud
    thread no token at all (the egress proxy injects one); else the stored login."""

    def __init__(self, bucket=BUCKET, api=None):
        os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")  # stdout is for the game
        if api is None:
            from huggingface_hub import HfApi
            if os.environ.get("HF_TOKEN_RW"):
                token = os.environ["HF_TOKEN_RW"]
            elif os.environ.get("CLAUDE_CODE_REMOTE") == "true":
                token = False
            else:
                token = None
            api = HfApi(token=token)
        self.api, self.bucket = api, bucket

    def server_ms(self):
        """The bucket host's clock (its HTTP Date header, to the second), so the referee
        stamps its events in the same clock as the seats' uploads. The local clock if the
        host can't be asked."""
        from email.utils import parsedate_to_datetime
        try:
            from huggingface_hub.utils import get_session
            r = get_session().head(getattr(self.api, "endpoint", None) or "https://huggingface.co", timeout=10)
            return int(parsedate_to_datetime(r.headers["date"]).timestamp() * 1000) + 500
        except Exception:
            return int(time.time() * 1000)

    def list(self, prefix):
        out = []
        for f in self.api.list_bucket_tree(self.bucket, prefix=prefix, recursive=True):
            if getattr(f, "type", "") == "file":
                out.append((f.path, int(f.uploaded_at.timestamp() * 1000)))
        return sorted(out)

    def get_many(self, paths):
        import tempfile
        from pathlib import Path
        if not paths:
            return {}
        with tempfile.TemporaryDirectory() as d:
            locs = {p: Path(d) / hashlib.sha256(p.encode()).hexdigest() for p in paths}
            self.api.download_bucket_files(self.bucket, [(p, str(loc)) for p, loc in locs.items()])
            return {p: loc.read_bytes() for p, loc in locs.items()}

    def put(self, files, who="?"):
        self.api.batch_bucket_files(
            self.bucket, add=[(b if isinstance(b, bytes) else b.encode(), p) for p, b in files.items()])


# -- names

def match_id(seal, now_ms):
    t = datetime.fromtimestamp(now_ms / 1000, timezone.utc).strftime("%Y%m%dT%H%MZ")
    return f"{t}-{arbor.seal_hash(seal)[:8]}"


def base(mid):
    if not MATCH_RX.match(mid):
        raise ValueError(f"match id looks like 20261212T1200Z-1a2b3c4d, got {mid!r}")
    return f"{ROOT}/{mid}/"


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _page_bytes(page):
    return (json.dumps(page, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


# -- the ledger

def _page_files(b, page):
    """A page and the head that names it, written in one batch. The head is what
    catches an edit to the newest page, which no later page chains to yet."""
    raw = _page_bytes(page)
    return {f"{b}log/{page['n']:06d}.json": raw,
            f"{b}log/head.json": json.dumps({"n": page["n"], "sha256": _sha(raw)}).encode()}


def read_ledger(wire, mid, cache=None):
    """Every ledger page in order, chain checked. `cache` (dict) keeps pages
    already read: they never change, so a referee loop downloads each once."""
    b = base(mid)
    head_path = f"{b}log/head.json"
    names = [p for p, _ in wire.list(b + "log/") if p != head_path]
    want = [p for p in names if cache is None or p not in cache]
    try:
        got = wire.get_many(want + ([head_path] if names else []))
    except (FileNotFoundError, KeyError) as e:
        raise Broken(f"a ledger file went missing while it was read: {e}")
    head = got.pop(head_path, None)
    if cache is not None:
        cache.update(got)
        got = cache
    pages, prev = [], ""
    for i, p in enumerate(names):
        if p != f"{b}log/{i:06d}.json":
            raise Broken(f"ledger page {p} is out of sequence (expected log/{i:06d}.json)")
        raw = got[p]
        try:
            page = json.loads(raw)
        except ValueError:
            raise Broken(f"ledger page {i} is not JSON")
        if not isinstance(page, dict) or page.get("n") != i or page.get("prev") != prev:
            raise Broken(f"ledger page {i} does not chain to page {i - 1}")
        evs = page.get("events")
        if not (isinstance(evs, list) and evs and all(
                isinstance(e, dict) and isinstance(e.get("ev"), dict)
                and isinstance(e.get("eid"), str) and re.fullmatch(r"\d+-\d+", e["eid"]) for e in evs)):
            raise Broken(f"ledger page {i} has malformed events")
        pages.append(page)
        prev = _sha(raw)
    if names:
        try:
            h = json.loads(head)
        except (TypeError, ValueError):
            h = None
        if not isinstance(h, dict) or h.get("n") != len(names) - 1 or h.get("sha256") != prev:
            raise Broken(f"ledger head does not match page {len(names) - 1}")
    return pages, prev


def events_of(pages):
    """The ledger as arbor's fold reads it: [(eid, event)]."""
    return [(e["eid"], e["ev"]) for pg in pages for e in pg.get("events", [])]


def _last(pages):
    evs = [e for pg in pages for e in pg.get("events", [])]
    if not evs:
        return 0, -1
    ms, _, seq = evs[-1]["eid"].partition("-")
    return int(ms), int(seq)


def parse_reply(raw, seat, spec):
    """An in/ file -> (from, office, content). A `from:` first line names the sign;
    without one the path is the identity and the seat's own sign is used."""
    text = raw[:MAX_REPLY].decode("utf-8", errors="replace").replace("\r\n", "\n")
    lines = text.split("\n")
    i = next((k for k, ln in enumerate(lines) if ln.strip()), None)
    who = None
    if i is not None and (m := FROM.match(lines[i].strip())):
        who = m.group(1).strip()
        text = "\n".join(lines[:i] + lines[i + 1:])
    if who is None:
        who = spec.get("sign", "") if spec else ""
    return who, _office(who, spec), text


def _office(sign, spec):
    if spec and (spec.get("sign") == sign or spec.get("bind") == "office"):
        return spec.get("office")  # an office-bound seat: the in/ path is its office
    s = sign.split("@", 1)[0]
    return (s.split("/", 1)[1] if "/" in s else s).strip().lower()


# -- planting

def plant(wire, seal, referee, now_ms=None, title=None):
    """Open a match folder: ledger page 0 is the plant, then the hands and the table."""
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    params = arbor.plant(seal, referee, title)
    mid = match_id(seal, now_ms)
    b = base(mid)
    if wire.list(b):
        raise ValueError(f"{b} already holds files; a match folder is planted once")
    ev = {k: v for k, v in params.items() if k != "do"} | {"kind": "plant", "match": mid, "via": VIA,
                                                           "office": referee["office"]}
    page = {"n": 0, "prev": "", "events": [{"eid": f"{now_ms}-0", "ev": ev}]}
    files = _page_files(b, page)
    files.update(_views(mid, [page]))
    wire.put(files, who=referee["sign"])
    return mid


# -- the referee

def _act_event(a):
    if a["do"] == "grow":
        return {"kind": "grow", "from": a["from"], "branch": a["branch"], "office": a["office"]}
    return {"kind": "reply", "from": a["from"], "office": a["office"], "branch": a["branch"],
            "content": a["content"]}


def _landable(wire, mid, pages, seal):
    """In/ files not landed yet, oldest upload first: [(path, uploaded_ms, seat)]."""
    b = base(mid)
    landed = {e["src"]["path"] for pg in pages for e in pg.get("events", []) if "src" in e}
    out = []
    for p, ms in wire.list(b + "in/"):
        rel = p[len(b):]
        m = SEAT_PATH.match(rel)
        if p in landed or not m:
            continue
        out.append((ms, p, m.group(1)))
    return [(p, ms, s) for ms, p, s in sorted(out)]


def _land(wire, files, seal, ms0, seq0):
    got = wire.get_many([p for p, _, _ in files])
    evs, ms, seq = [], ms0, seq0
    for p, up, seat in files:
        raw = got[p]
        spec = seal["seats"].get(seat)
        who, office, content = parse_reply(raw, seat, spec)
        ms, seq = max(ms, up), seq + 1
        evs.append({"eid": f"{ms}-{seq}",
                    "ev": {"kind": "reply", "from": who, "office": office, "branch": seat, "content": content},
                    "src": {"path": p, "uploaded_ms": up, "sha256": _sha(raw)}})
    return evs, ms, seq


def _dropped(pages, new, seal, referee_sign):
    """A note for each landed reply signed by someone other than its seat's sign: the fold
    drops it as kibitzing and says nothing, so the bucket referee says it on the branch."""
    said = {arbor._key_of(e["ev"].get("content") or "") for pg in pages for e in pg["events"]
            if e["ev"].get("from") == referee_sign}
    out = []
    for e in [e for pg in pages for e in pg["events"]] + new:
        ev = e["ev"]
        spec = seal["seats"].get(ev.get("branch"))
        if "src" not in e or not spec or spec["kind"] != "mind" or spec.get("bind") == "office":
            continue
        key = f"dropped|{e['eid']}"
        if ev.get("from") != spec["sign"] and ev.get("from") != referee_sign and key not in said:
            out.append((ev["branch"], f"{arbor._mark(key)}\n&refused|this reply is signed {ev.get('from')}|"
                                      f"seat {ev['branch']} plays as {spec['sign']}|"
                                      f"sign it so, or leave out the from: line|"))
    return out


def tick(wire, mid, referee, now_ms=None, start=False, cache=None):
    """One referee pass: land new replies, append what is owed, refresh the views.

    Idempotent: a second pass with nothing new writes nothing. Returns a summary.
    `now_ms` defaults to the bucket host's clock, read after landing."""
    b = base(mid)
    pages, prev = read_ledger(wire, mid, cache)
    if not pages:
        raise Broken(f"{b} has no ledger")
    plant_ev = events_of(pages)[0][1]
    if plant_ev.get("from") != referee["sign"] or plant_ev.get("office", referee["office"]) != referee["office"]:
        raise ValueError(f"this match's referee is {plant_ev.get('office')}:{plant_ev.get('from')}, "
                         f"not {referee['office']}:{referee['sign']}")
    seal = arbor.find_seal(events_of(pages))
    ms, seq = _last(pages)
    new, ms, seq = _land(wire, _landable(wire, mid, pages, seal), seal, ms, seq)
    if now_ms is None:
        now_ms = wire.server_ms() if hasattr(wire, "server_ms") else int(time.time() * 1000)

    def owed(extra):
        return arbor.owed(events_of(pages) + [(e["eid"], e["ev"]) for e in extra],
                          referee, mid, max(now_ms, ms), start=start)

    acts = owed(new)
    if any(arbor._key_of(a.get("content") or "") and arbor._key_of(a["content"]).startswith("clock|")
           for a in acts):
        # a clock mark is about to lapse someone: take any reply that beat it first
        seen = {e["src"]["path"] for e in new}
        late = [f for f in _landable(wire, mid, pages, seal) if f[0] not in seen]
        if late:
            more, ms, seq = _land(wire, late, seal, ms, seq)
            new += more
            acts = owed(new)
    ms = max(ms, now_ms)
    for a in acts:
        seq += 1
        new.append({"eid": f"{ms}-{seq}", "ev": _act_event(a)})
    for branch, content in _dropped(pages, new, seal, referee["sign"]):
        seq += 1
        new.append({"eid": f"{ms}-{seq}", "ev": {"kind": "reply", "from": referee["sign"],
                                                "office": referee["office"], "branch": branch,
                                                "content": content}})
    if not new:
        tb = arbor.fold(events_of(pages), referee["sign"])
        if tb.m.done and not wire.list(f"{b}tape.json"):  # heal a tape a failed batch left out
            files = _views(mid, pages, referee["sign"])
            files[f"{b}tape.json"] = json.dumps(tape(pages, mid, referee["sign"]), indent=1).encode()
            wire.put(files, who=referee["sign"])
        return {"match": mid, "wrote": 0, "rouse": tb.m.rouse, "done": tb.m.done}
    page = {"n": len(pages), "prev": prev, "events": new}
    pages = pages + [page]
    files = _page_files(b, page)
    files.update(_views(mid, pages, referee["sign"]))
    tb = arbor.fold(events_of(pages), referee["sign"])
    if tb.m.done and not wire.list(f"{b}tape.json"):
        files[f"{b}tape.json"] = json.dumps(tape(pages, mid, referee["sign"]), indent=1).encode()
    # one referee at a time is a rule; this catches most breaches before they land
    if any(p >= f"{b}log/{page['n']:06d}.json" for p, _ in wire.list(b + "log/") if p != f"{b}log/head.json"):
        raise Broken(f"ledger page {page['n']} was written by someone else during this tick; "
                     f"two referees are ticking this match")
    wire.put(files, who=referee["sign"])
    if cache is not None:
        cache[f"{b}log/{page['n']:06d}.json"] = files[f"{b}log/{page['n']:06d}.json"]
    return {"match": mid, "wrote": len(new), "page": page["n"], "rouse": tb.m.rouse, "done": tb.m.done,
            "landed": sum(1 for e in new if "src" in e)}


def tape(pages, mid, referee_sign):
    tb = arbor.fold(events_of(pages), referee_sign)
    t = tb.tape(mid)
    t["via"] |= {"transport": VIA, "match": mid, "ledger_pages": len(pages),
                 "ledger_head": _sha(_page_bytes(pages[-1]))}
    return t


# -- views

NOTICE = "&status:notice|the referee has answered you since this report|its answer is at the very bottom of this file|"


def _branch(pages, branch):
    out = []
    for _, ev in events_of(pages):
        if ev.get("kind") == "plant":
            out += [x["content"] for x in ev.get("branches", []) if x.get("id") == branch]
        elif ev.get("kind") == "reply" and ev.get("branch") == branch and isinstance(ev.get("content"), str):
            out.append(ev)
    return out


def _legend(said):
    """Every legend line a seat has been shown, a reworded line in place of its older self."""
    out = {}
    for text in said:
        for ln in arbor.legend_lines(text):
            if arbor.EARLIER not in ln:
                out[ln[:32]] = ln
    return list(out.values())


def _views(mid, pages, referee_sign=None):
    """seat/<S>.md: the newest report on that seat's branch and everything the referee said
    after it. table.md: everything said on TABLE."""
    b = base(mid)
    plant_ev = events_of(pages)[0][1]
    referee_sign = referee_sign or plant_ev.get("from")
    files = {}
    for br in plant_ev.get("branches", []):
        if br["id"] in (arbor.SEAL,):
            continue
        said = []
        for x in _branch(pages, br["id"]):
            if isinstance(x, str):
                said.append(x)
            elif x.get("from") == referee_sign:
                said.append(x["content"])
        if br["id"] == arbor.TABLE:
            files[f"{b}table.md"] = SEP.join(said) + "\n"
            continue
        start = max((i for i, c in enumerate(said)
                     if (arbor._key_of(c) or "").split("|")[0] in ("report", "over")), default=0)
        hand_ = said[start:]
        if len(hand_) > 1:  # a refusal under a long report is easy to miss for a seat that only reads files
            hand_.insert(0, NOTICE)
        # the hand is overwritten each rouse, so the legend it no longer repeats gets its own file
        files[f"{b}seat/{br['id']}.md"] = SEP.join(hand_).replace(
            arbor.EARLIER, f"they are all in seat/{br['id']}.legend.md (`sn5 bucket read ... --legend`)") + "\n"
        if rules := _legend(said):
            files[f"{b}seat/{br['id']}.legend.md"] = "\n".join(rules) + "\n"
    return files


# -- the seat's side

def hand(wire, mid, seat, legend=False):
    p = f"{base(mid)}seat/{seat}{'.legend' if legend else ''}.md"
    return wire.get_many([p])[p].decode()


def hand_key(text):
    """The key of the newest referee message in a hand."""
    return arbor._key_of(text.split(SEP)[-1].strip("\n")) or ""


def hand_rouse(text):
    """The rouse the newest report in a hand asks orders for; None once the match is over."""
    for blk in reversed(text.split(SEP)):
        k = (arbor._key_of(blk.strip("\n")) or "").split("|")
        if k[0] == "over":
            return None
        if k[0] == "report" and len(k) > 2 and k[2].isdigit():
            return int(k[2])
    return None


def last_rouse_sent(wire, mid, seat):
    """The [rouse:N] of the newest reply file this seat has written, or None."""
    files = sorted((ms, p) for p, ms in wire.list(f"{base(mid)}in/{seat}/"))
    if not files:
        return None
    raw = wire.get_many([files[-1][1]])[files[-1][1]]
    for ln in raw.decode("utf-8", errors="replace").split("\n"):
        if m := arbor.TAG.match(ln):
            return int(m.group(1))
    return None


def moved(text, sent, first=None):
    """Has the hand moved past the seat's last reply? Yes for the end, for a report after
    rouse `sent` (or any report if the seat never replied), and for a refusal that arrived
    since `first` (the hand as it was when the seat started waiting)."""
    k = hand_key(text).split("|")
    if k[0] == "over" or sent is None:
        return True
    r = hand_rouse(text)
    if r is not None and r > sent:
        return True
    return text != first and k[0] in ("refused", "dropped")


def reply(wire, mid, seat, text, sign=None, now_ms=None):
    """Write one reply file under in/<seat>/. Opens with [rouse:N] if the text doesn't."""
    if not re.fullmatch(r"[A-Z]", seat):
        raise ValueError("seat is one capital letter, P or H")
    body = text.strip("\n")
    if not any(arbor.TAG.match(ln) for ln in body.split("\n")):
        r = hand_rouse(hand(wire, mid, seat))
        if r is None:
            raise ValueError("no [rouse:N] in the reply and none found in the hand")
        body = f"[rouse:{r}]\n{body}"
    raw = ((f"from: {sign}\n" if sign else "") + body + "\n").encode()
    if len(raw) > MAX_REPLY:
        raise ValueError(f"a reply is at most {MAX_REPLY} bytes")
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    stamp = datetime.fromtimestamp(now_ms / 1000, timezone.utc).strftime("%Y%m%dT%H%M%S")
    path = f"{base(mid)}in/{seat}/{stamp}-{_sha(raw)[:8]}.md"
    wire.put({path: raw}, who=sign or seat)
    return path


# -- what it cost (docs/v5-cost.md): beside the ledger, never in it

def table(wire, mid):
    """(mind seats, rouse, done) off the ledger."""
    pages, _ = read_ledger(wire, mid)
    if not pages:
        raise Broken(f"{base(mid)} has no ledger")
    evs = events_of(pages)
    seal = arbor.find_seal(evs)
    m = arbor.fold(evs, evs[0][1].get("from")).m
    return [s for s, v in sorted(seal["seats"].items()) if v["kind"] == "mind"], m.rouse, m.done


def costs(wire, mid):
    """{role: cost record} filed for a match. A file that isn't a cost record is left out."""
    from . import cost
    b = base(mid) + "cost/"
    out = {}
    for p, raw in wire.get_many([p for p, _ in wire.list(b) if p.endswith(".json")]).items():
        try:
            r = json.loads(raw)
        except ValueError:
            continue
        role = p[len(b):-len(".json")]
        if cost.ROLE.match(role) and isinstance(r, dict) and r.get("kind") == cost.KIND and r.get("role") == role:
            out[role] = r
    return out


def file_costs(wire, mid, records):
    from . import cost
    for r in records:
        if not cost.ROLE.match(r["role"]):
            raise ValueError(f"bad role {r['role']!r}")
    if records:
        wire.put({f"{base(mid)}cost/{r['role']}.json": (json.dumps(r, indent=1) + "\n").encode() for r in records},
                 who="cost")

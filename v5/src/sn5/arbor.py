"""Play by arbor: a match as a colony tree, the engine as a stateless referee.

A match is one arbor tree. Each seat has a branch only its own office can
read; the referee posts that seat's report there, and the seat replies with
its orders on the same branch. A common TABLE branch carries fog-safe status.
A SEAL branch, addressed only to the referee's office, holds the seed; the
TABLE carries a hash of it from the start, and the seed is revealed there at
the end, so anyone can check the finished tape.

The referee keeps no state of its own. `fold(events)` reads the tree's event
log in order and rebuilds the match from the seats' replies alone, the same
way the match server would have taken them one by one. It also lists every
reply the referee owes; `owed(events)` drops the ones already on the tree.
So a referee is: read the log, post what is owed, repeat. Running it twice
posts nothing twice, and the tape it yields is an ordinary v5 tape.

This module does no I/O. Whoever runs the referee (an attended seat, by the
colony's ring-door law) reads the log and makes the arbor calls.
"""

import hashlib
import json
import re
import secrets

from . import RULES
from .match import SEATS, Match, Refused, state_hash
from .seats import rules_reply
from .server import MAX_ROUSES

MARK = "⟦sn5 ref|"  # every referee reply opens with MARK + key + "⟧"
TAG = re.compile(r"^\s*\[rouse:\s*(\d{1,6})\s*\]\s*$", re.ASCII)
SEAL = "SEAL"
TABLE = "TABLE"
VIA = "sn5-arbor/1"


# -- the seal

def _minutes(d):
    return isinstance(d, int) and not isinstance(d, bool) and 1 <= d <= 10080


def make_seal(seed, mode="race", rouses=20, seats=None, rules=RULES, salt=None, deadline_min=None):
    """What the referee keeps sealed: everything needed to rebuild the world.

    deadline_min: wall-clock minutes a rouse stays open. When it passes, each mind
    seat that has not replied gets the rule seat's reply for that rouse (a stand-in,
    marked on the tape). None means the table waits for ever, as the server does.
    A mind seat may carry its own deadline_min, which wins over the table's: a slow
    engine or a once-a-day seat gets a clock it can keep (Ambi: «afford» PROTEGE)."""
    seats = dict(seats or {})
    if deadline_min is not None and not _minutes(deadline_min):
        raise ValueError("deadline_min must be whole minutes, 1..10080")
    if not seats or set(seats) - set(SEATS):
        raise ValueError(f"seats must be some of {', '.join(SEATS)}")
    if not any(v.get("kind") == "mind" for v in seats.values()):
        raise ValueError("an arbor table needs at least one mind seat")
    for s, v in seats.items():
        if v.get("kind") == "mind" and not (v.get("office") and v.get("sign")):
            raise ValueError(f"mind seat {s} needs an office and a sign")
        if v.get("kind") not in ("mind", "rules"):
            raise ValueError(f"seat {s} kind must be mind or rules")
        if v.get("bind", "sign") not in ("sign", "office"):
            raise ValueError(f"seat {s} bind must be sign or office")
        if "bind" in v and v["kind"] != "mind":
            raise ValueError(f"seat {s}: only a mind seat can be bound")
        if "deadline_min" in v and not (v["kind"] == "mind" and _minutes(v["deadline_min"])):
            raise ValueError(f"seat {s}: deadline_min is for mind seats, whole minutes 1..10080")
    bound = [v["office"] for v in seats.values() if v.get("bind") == "office"]
    others = [v["office"] for v in seats.values() if v.get("kind") == "mind"]
    if any(others.count(o) > 1 for o in bound):
        raise ValueError("a seat bound by office needs an office no other seat shares")
    if not 1 <= int(rouses) <= MAX_ROUSES:
        raise ValueError(f"rouses must be 1..{MAX_ROUSES}")
    return {"via": VIA, "rules": rules, "seed": seed, "mode": mode, "rouses": rouses,
            "seats": seats, "salt": salt or secrets.token_hex(16)} | (
                {"deadline_min": deadline_min} if deadline_min is not None else {})


def seal_text(seal):
    return json.dumps(seal, sort_keys=True, separators=(",", ":"))


def seal_hash(seal):
    return hashlib.sha256(seal_text(seal).encode()).hexdigest()


def _match(seal):
    kinds = {s: v["kind"] for s, v in seal["seats"].items()}
    return Match(seal["seed"], seal["mode"], kinds, seal["rouses"], rules=seal["rules"])


# -- planting

def _mark(key):
    return f"{MARK}{key}⟧"


def _key_of(content):
    first = content.split("\n", 1)[0]
    if first.startswith(MARK) and first.endswith("⟧"):
        return first[len(MARK):-1]
    return None


EARLIER = "the earlier reports here have them, rouse 0 most of all"


def legend_lines(text):
    return [ln for ln in text.split("\n") if ln.startswith("legend:")]


def _report(m, seat, taken=None):
    took = ""
    if taken:
        took = (f"&status:taken|your rouse {m.rouse - 1} orders were played"
                + ("|the deadline passed, so the rule seat played them for you|" if taken.startswith("lapse:")
                   else f"|from event {taken}|") + "\n")
    return (f"{_mark(f'report|{seat}|{m.rouse}')}\n{took}"
            f"[context:sn5 rouse {m.rouse} of {m.rouses}|reply on this branch|"
            f"open your reply with the line [rouse:{m.rouse}]]\n\n{m.report(seat)}")


def _table(m):
    s = m.status()
    wait = ", ".join(s["waiting_on"]) or "nobody"
    return (f"{_mark(f'table|{m.rouse}')}\n"
            f"&status:table|rouse {s['rouse']} of {s['of']}|hour {s['hour']:.0f}|waiting on {wait}|")


def plant(seal, referee, title=None):
    """The arbor `plant` params for a new match tree.

    referee: {"sign": ..., "office": ...}. Each mind seat in the seal names
    its {"office", "sign"}; rule seats play inside the referee and need none.
    """
    m = _match(seal)
    minds = {s: v for s, v in seal["seats"].items() if v["kind"] == "mind"}
    if any(v["sign"] == referee["sign"] for v in minds.values()):
        raise ValueError("a seat cannot share the referee's sign: the referee ignores its own replies")
    if any(v.get("bind") == "office" and v["office"] == referee["office"] for v in minds.values()):
        raise ValueError("a seat bound by office cannot share the referee's office")
    offices = sorted({referee["office"], *(v["office"] for v in minds.values())})
    shared = len({v["office"] for v in minds.values()}) < len(minds)
    seats_line = "; ".join(
        (f"{s} = office {v['office']} (any sign it sends; nominally {v['sign']})" if v.get("bind") == "office"
         else f"{s} = {v['sign']} ({v['office']})") if v["kind"] == "mind" else f"{s} = rules"
        for s, v in sorted(seal["seats"].items()))
    table = (f"{_mark('open')}\n"
             f"{{state:intensity|plain[0.9]|}}\n"
             f"Same Nickel {seal['rules']}, {seal['mode']}, {seal['rouses']} rouses.\n"
             f"Seats: {seats_line}.\n"
             f"Each seat reads and replies on its own branch only. A reply opens with [rouse:N].\n"
             f"Seal sha256: {seal_hash(seal)} (the seed is revealed here when the match ends).\n"
             + ("Two seats share an office, so their branches are not hidden from each other.\n"
                if shared else "")
             + f"\n{_table(m).split(chr(10), 1)[1]}")
    branches = [{"id": TABLE, "label": "the table", "audience": "common", "content": table},
                {"id": SEAL, "label": "the seal (referee only)", "audience": [referee["office"]],
                 "content": f"{_mark('seal')}\n{seal_text(seal)}"}]
    for s, v in sorted(minds.items()):
        branches.append({"id": s, "label": f"seat {s}", "audience": [v["office"]],
                         "content": _report(m, s)})
    return {"do": "plant", "from": referee["sign"],
            "re": title or f"⛏ Same Nickel match, seal {seal_hash(seal)[:8]}",
            "to": offices, "reply_rouse": "parties", "branches": branches}


# -- reading the log

def normalize(events):
    """Accept [eid, {"e": json}] (an XRANGE of net:arbor:<id>:events) or [eid, dict]."""
    out = []
    for eid, ev in events:
        if isinstance(ev, list):  # redis-cli --json gives the fields flat: ["e", "<json>"]
            ev = dict(zip(ev[::2], ev[1::2]))
        if isinstance(ev, dict) and set(ev) == {"e"} and isinstance(ev["e"], str):
            try:
                ev = json.loads(ev["e"])
            except ValueError:
                ev = {}
        out.append((str(eid), ev if isinstance(ev, dict) else {}))
    return out


def _eid_key(eid):
    a, _, b = str(eid).partition("-")
    try:
        return (int(a), int(b or 0))
    except ValueError:
        return (float("inf"), 0)  # not a stream id: sort it last, never crash


def find_seal(events):
    for _, ev in events:
        if ev.get("kind") == "plant":
            for b in ev.get("branches", []):
                if b.get("id") == SEAL:
                    body = b["content"].split("\n", 1)[1]
                    return json.loads(body)
    raise ValueError("no plant with a SEAL branch in this log")


class Table:
    """A match rebuilt from a tree, plus every reply the referee owes."""

    def __init__(self, seal, referee_sign):
        self.seal, self.referee = seal, referee_sign
        self.m = _match(seal)
        self.expected = []  # [(key, branch, content)] in the order they fell due
        self.accepted = {}  # seat -> [eid, ...]
        self.kibitz = 0
        # Legend once per match (BARD, arbor tournament): the rouse-0 report on each branch carries
        # the whole legend; later reports carry only the legend lines a seat hasn't been shown.
        self.shown = {s: set(legend_lines(_report(self.m, s)))
                      for s, v in seal["seats"].items() if v["kind"] == "mind"}
        # ms when the current rouse opened: the start mark for rouse 0, then the landing of the
        # referee's first report or table line for that rouse. A seat's clock starts when it
        # can read, so a slow referee costs the seats nothing and a lapse never cascades.
        self.opened = None
        d = seal.get("deadline_min")
        self.deadline_ms = d * 60_000 if _minutes(d) else None
        # each mind seat's own clock: its deadline_min if it has one, else the table's
        self.seat_ms = {}
        for s, v in seal["seats"].items():
            if v["kind"] == "mind":
                own = v.get("deadline_min")
                ms = own * 60_000 if _minutes(own) else self.deadline_ms
                if ms is not None:
                    self.seat_ms[s] = ms
        self.clocked = bool(self.seat_ms)

    def _quiet(self):
        return [s for s in sorted(self.seat_ms) if s not in self.m.pending]

    def due(self):
        """When the next quiet seat lapses, in ms, or None."""
        if not self.clocked or self.opened is None or self.m.done:
            return None
        dues = [self.opened + self.seat_ms[s] for s in self._quiet()]
        return min(dues) if dues else None

    def open_at(self, ms, ev):
        """The referee's start mark (`table|0`) opens rouse 0, so the clock waits until the
        seats have been told; a referee report or table line for rouse r opens r."""
        if not self.clocked or self.opened is not None or self.m.done:
            return
        if ev.get("kind") != "reply" or ev.get("from") != self.referee:
            return
        c = ev.get("content")
        key = (_key_of(c) if isinstance(c, str) else None) or ""
        parts = key.split("|")
        r = parts[2] if parts[0] == "report" and len(parts) > 2 else (
            parts[1] if parts[0] == "table" and len(parts) == 2 else None)
        if r == str(self.m.rouse):
            self.opened = ms

    def clock(self, ms):
        """Time passes: an event stamped `ms` has landed. Lapse each quiet seat whose own
        clock it outran; the rouse stays open for a seat whose clock is still running."""
        if (first := self.due()) is not None and ms > first:
            m, r = self.m, self.m.rouse
            late = [(s, self.opened + self.seat_ms[s]) for s in self._quiet()
                    if ms > self.opened + self.seat_ms[s]]
            for s, due in late:
                m.submit(s, rules_reply(m.world, s))
                self.accepted.setdefault(s, []).append(f"lapse:{due}")
                self._owe(f"lapse|{s}|{r}", s,
                          f"&status:lapsed|rouse {r}|the deadline passed with no orders from you|"
                          f"the rule seat played this rouse for you|")
            if m.rouse != r:
                self.opened = None
                self._rouse_turned()

    def _owe(self, key, branch, body):
        self.expected.append((key, branch, f"{_mark(key)}\n{body}" if body is not None else None))

    def take(self, eid, ev):
        """One reply event from the log."""
        seat, who = ev.get("branch"), ev.get("from")
        spec = self.seal["seats"].get(seat)
        if who == self.referee or spec is None or spec["kind"] != "mind":
            return
        mine = (ev.get("office") == spec["office"]) if spec.get("bind") == "office" else (who == spec["sign"])
        if not mine:
            self.kibitz += 1
            return
        m = self.m
        content = ev.get("content")
        lines = (content if isinstance(content, str) else "").split("\n")
        tagged = [i for i, ln in enumerate(lines) if TAG.match(ln)]
        if m.done:
            return self._refuse(eid, seat, ["&refused|match over|"])
        if not tagged:
            return self._refuse(eid, seat, [f"&refused|name the rouse|open the reply with [rouse:{m.rouse}]|"])
        n = int(TAG.match(lines[tagged[0]]).group(1))
        if n != m.rouse:
            return self._refuse(eid, seat, [f"&refused|this reply names rouse {n}|the table is at rouse {m.rouse}|"])
        text = "\n".join(ln for i, ln in enumerate(lines) if i != tagged[0]).strip("\n")
        before = m.rouse
        try:
            m.submit(seat, text)
        except Refused as e:
            return self._refuse(eid, seat, e.refusals)
        self.accepted.setdefault(seat, []).append(eid)
        if m.rouse != before:
            self.opened = None
        if m.rouse == before:
            self._owe(f"ack|{eid}", seat, "\n".join([f"&status:accepted|rouse {before}|waiting on the table|"] + m.said.get(seat, [])))
            self._owe(f"table|{before}|{seat}", TABLE, _table(m).split("\n", 1)[1])
        else:
            if m.said.get(seat):
                self._owe(f"ack|{eid}", seat, "\n".join([f"&status:accepted|rouse {before}|"] + m.said[seat]))
            self._rouse_turned()

    def _refuse(self, eid, seat, refusals):
        self._owe(f"refused|{eid}", seat, "\n".join(refusals))

    def _rouse_turned(self):
        m = self.m
        for s, v in sorted(self.seal["seats"].items()):
            if v["kind"] == "mind":
                if m.done:
                    self._owe(f"over|{s}", s, f"{self._thin(s, m.report(s))}\n&status:over|the match has ended|")
                else:
                    key = f"report|{s}|{m.rouse}"
                    self.expected.append((key, s, self._thin(s, _report(m, s, (self.accepted.get(s) or [None])[-1]))))
        if m.done:
            self._owe("end", TABLE, self._end())
        else:
            self._owe(f"table|{m.rouse}", TABLE, _table(m).split("\n", 1)[1])

    def _thin(self, seat, text):
        """Drop the legend lines this seat has already been shown, leaving one pointer line."""
        seen = self.shown.setdefault(seat, set())
        lines = text.split("\n")
        legend = [i for i, ln in enumerate(lines) if ln.startswith("legend:")]
        known = [i for i in legend if lines[i] in seen]
        if not known:
            seen.update(lines[i] for i in legend)
            return text
        seen.update(lines[i] for i in legend)
        new = len(legend) - len(known)
        k = len(known)
        pointer = (f"legend: {k} legend line{'s' if k != 1 else ''} you were already shown on this branch "
                   f"{'are' if k != 1 else 'is'} left out; {EARLIER}"
                   + (f", and the {new} line{'s' if new != 1 else ''} below {'are' if new != 1 else 'is'} new or changed."
                      if new else "."))
        drop = set(known)
        out = []
        for i, ln in enumerate(lines):
            if i == legend[0]:
                out.append(pointer)
            if i not in drop:
                out.append(ln)
        return "\n".join(out)

    def _end(self):
        m = self.m
        return (f"&status:over|rouse {m.rouse} of {m.rouses}|{json.dumps(m.world.over)}|\n"
                f"seal: {seal_text(self.seal)}\n"
                f"state sha256: {state_hash(m.world)}"
                + ("\nThe hands are open: every seat may now read the other seats' branches."
                   if hands(self.seal) else ""))

    def tape(self, tree=None):
        t = self.m.to_tape()
        seen = {s: iter(e) for s, e in self.accepted.items()}
        for r in t["replies"]:
            it = seen.get(r["seat"])
            if it is not None and self.seal["seats"][r["seat"]]["kind"] == "mind":
                r["eid"] = next(it)
                if r["eid"].startswith("lapse:"):
                    r["stand_in"] = "rules"
        t["via"] = {"transport": VIA, "tree": tree, "seal_sha256": seal_hash(self.seal),
                    "salt": self.seal["salt"]}
        return t


def fold(events, referee_sign, seal=None):
    """Rebuild the match from a tree's event log. Referee events do not steer it."""
    events = sorted(normalize(events), key=lambda x: _eid_key(x[0]))
    seal = seal or find_seal(events)
    tb = Table(seal, referee_sign)
    for eid, ev in events:
        ms = _eid_key(eid)[0]
        if ms != float("inf"):
            tb.clock(ms)
            tb.open_at(ms, ev)
        if ev.get("kind") == "reply":
            tb.take(eid, ev)
    return tb


def posted_keys(events, referee_sign):
    keys = set()
    for _, ev in normalize(events):
        if ev.get("kind") == "reply" and ev.get("from") == referee_sign:
            c = ev.get("content")
            k = _key_of(c) if isinstance(c, str) else None
            if k:
                keys.add(k)
    return keys


def hands(seal):
    """Ambi's call (2026-12-02): when a match ends, open the hands. Each mind seat's
    branch grows to every other mind seat's office, so players can read what the
    other side was shown and what it ordered. Fog holds until then."""
    minds = {s: v for s, v in seal["seats"].items() if v["kind"] == "mind"}
    return [(s, o) for s, v in sorted(minds.items())
            for o in sorted({w["office"] for w in minds.values()} - {v["office"]})]


def grown(events, referee_sign):
    return {(ev.get("branch"), ev.get("office")) for _, ev in normalize(events)
            if ev.get("kind") == "grow" and ev.get("from") == referee_sign}


def owed(events, referee, tree, now_ms=None, start=False):
    """The arbor acts the referee still owes, in order: replies, then at the end, the hands.

    With a deadline on the table and `now_ms` past it, the referee also owes a clock
    mark on TABLE: the fold only sees time through events, so the mark's own stamp is
    what lapses the rouse on the next tick."""
    tb = fold(events, referee["sign"])
    done = posted_keys(events, referee["sign"])
    if start and tb.clocked and tb.m.rouse == 0 and "table|0" not in done:
        mins = {s: ms // 60_000 for s, ms in tb.seat_ms.items()}
        span = (f"each rouse stays open {next(iter(mins.values()))} min from its report"
                if len(set(mins.values())) == 1 and len(mins) == len(tb.shown)
                else "each rouse stays open from its report: " + ", ".join(
                    f"{s} {mins[s]} min" if s in mins else f"{s} no limit" for s in sorted(tb.shown)))
        tb.expected.append(("table|0", TABLE, f"{_mark('table|0')}\n&status:clock|the clock starts|{span}|"))
    due = tb.due()
    if due is not None and now_ms is not None and now_ms > due:
        # a mark already in the log for this rouse landed at or before `due` (clock skew),
        # so it lapsed nothing: post another, numbered, until one lands past it
        n = sum(1 for k in done if k.startswith(f"clock|{tb.m.rouse}|"))
        key = f"clock|{tb.m.rouse}|{n}"
        tb.expected.append((key, TABLE, f"{_mark(key)}\n&status:clock|rouse {tb.m.rouse}|deadline passed|"))
    acts = [{"do": "reply", "from": referee["sign"], "office": referee["office"], "id": tree,
             "branch": branch, "content": content, "hold_s": 5}
            for key, branch, content in tb.expected if key not in done]
    if tb.m.done:
        have = grown(events, referee["sign"])
        acts += [{"do": "grow", "from": referee["sign"], "id": tree, "branch": s, "office": o}
                 for s, o in hands(tb.seal) if (s, o) not in have]
    return acts


def verify_end(content):
    """Check a TABLE 'end' reply against the seal hash posted at the start: returns the seal."""
    line = next(ln for ln in content.split("\n") if ln.startswith("seal: "))
    return json.loads(line[len("seal: "):])

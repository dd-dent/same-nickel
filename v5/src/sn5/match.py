"""A match: a world, seats, rouses, and the tape.

A tape is (rules, seed, mode, parsed replies). Replaying it rebuilds the
world bit for bit; each rouse's summary and the final state hash are
recorded so a replay can say whether it verified.
"""

import hashlib
import json

from . import KNOWN_RULES, RULES, cfg
from .dialect import apply, order_notes, parse, report
from .mass import tonnes
from .seats import rules_reply
from .world import World

SEATS = ("P", "H")  # the probe; and from rules 5.2, the hive


def state_hash(world):
    blob = json.dumps(world.to_json(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


class Refused(Exception):
    def __init__(self, refusals):
        super().__init__("\n".join(refusals))
        self.refusals = refusals


FEEDBACK_TEMPLATE = "{branch:F} <optional playtester feedback"


def strip_feedback_line(text):
    """A quiet table: the reply template without its playtester-feedback line. Only the
    template's own line goes, never a seat's note that happens to start with {branch:F}."""
    return "\n".join(x for x in text.split("\n") if not x.startswith(FEEDBACK_TEMPLATE))


class Match:
    def __init__(self, seed, mode="race", seats=None, rouses=cfg.ROUSES, rules=RULES, hooks=False, shelf=None, ghost=None,
                 feedback=True):
        self.seed, self.mode, self.rouses = seed, mode, rouses
        self.seats = dict(seats or {"P": "mind"})
        self.world = World(seed, mode, rules, seats=tuple(self.seats))
        # hooks step 1: the course and its record, frozen at the start and kept in the
        # tape header (replay ignores it), so what a seat was shown can be rebuilt
        self.hooks, self.course = bool(hooks), None
        self.ghost = bool(hooks) and bool(ghost)  # step 2: off unless asked for (coordinator, after round 8)
        # a table whose reply template carries no playtester-feedback line, to measure what
        # the playtester frame does to how long a mind plays (PR 59). Report-only.
        self.feedback = bool(feedback)
        if self.hooks:
            from . import marks
            tapes = marks.shelf(shelf)
            self.course = {s: marks.standing(marks.course_of(self.seats, s, seed, mode, self.world.rules), tapes,
                                             ghost=self.ghost)
                           for s, k in self.seats.items() if k == "mind"}
        self.rouse = 0
        self.replies = []  # {"rouse","seat","orders","raw"}
        self.summaries = []  # one per completed rouse
        self.pending = {}
        self.notes = {}
        self.said = {}  # seat -> what the table answers to the reply it just took
        self.last_refusals = {}
        self.done = False
        self.snap = None  # report-side: what the hive held as the last rouse began
        self._auto()

    # -- the narrow surface
    def report(self, seat):
        if seat not in self.seats:  # an answer, not an exception: the door never throws on a look
            return f"&refused|no seat {seat}|this table seats {', '.join(sorted(self.seats))}|"
        text = report(self.world, seat, self.notes.get(seat), self.last_refusals.get(seat),
                      end_t=self.rouses * cfg.ROUSE_H * cfg.HOUR, snap=self.snap,
                      psnap=getattr(self, "psnap", None))
        if not getattr(self, "feedback", True):
            text = strip_feedback_line(text)
        if self.done:  # nothing to order once the match is over (BARD, arbor tournament)
            text = drop_reply_shape(text)
        if self.done and not (self.hooks and self.seats[seat] == "mind"):  # the debrief below says it otherwise
            from .marks import result_line
            text = result_line(self.world, seat) + "\n" + text
        if not self.hooks or self.seats[seat] != "mind":  # deep run, PR 48: hooks speak to minds only
            return text
        if self.done:
            return "\n".join(self.close(seat)) + "\n" + text
        from .marks import course_line, ghost_line
        st = (self.course or {}).get(seat)
        if self.rouse == 0:
            line = course_line(st)
        else:
            w = self.world
            mine = tonnes(w.stock["ni"] if seat == "P" else w.hive.kept(w))
            rec = (st or {}).get("record")
            target = tonnes(w.k("TARGET_NI")) if seat == "P" else tonnes(w.k("HIVE")["target_bank"])
            line = ghost_line(st, self.rouse, mine, rec["h"] if rec else 0.0, target)
        if line:
            lines = text.split("\n")
            at = next((i + 1 for i, x in enumerate(lines) if x.startswith("&status:goal|")), 1)
            lines.insert(at, line)
            text = "\n".join(lines)
        return text

    def close(self, seat):
        """The debrief a seat sees after the whistle: result, record, marks, and an offer."""
        if not (self.hooks and self.done and self.seats.get(seat) == "mind"):
            return []
        from .marks import close_lines
        offer = f"same seed, same side, same table: `sn5 rematch <this match file> <a new file> --seat {seat}`"
        from .marks import next_course
        new_offer = (f"seed {next_course(self.seed)}, same side, same table, a different sky: "
                     f"`sn5 rematch <this match file> <a new file> --seat {seat} --new-course`")
        return close_lines(self.world, seat, (self.course or {}).get(seat), offer, new_offer)

    def submit(self, seat, text):
        """Record a reply. Raises Refused with the fixes if it does not parse."""
        if self.done:
            raise Refused(["&refused|match over|"])
        if seat not in self.seats:
            raise Refused([f"&refused|no seat {seat}|"])
        if seat in self.pending:
            raise Refused([f"&refused|{seat} already replied for rouse {self.rouse}|"])
        orders, refusals = parse(self.world, text, seat)
        if refusals:
            self.last_refusals[seat] = refusals
            raise Refused(refusals)
        self.last_refusals.pop(seat, None)
        self.said[seat] = order_notes(self.world, orders)
        self.pending[seat] = (orders, text)
        if all(s in self.pending for s in self.seats):
            self._advance()
        return orders

    def status(self, seat=None):
        """The table's state. With a seat, only that side's numbers: on a map with
        both animals neither seat sees the other's score (round 5: two hive seats
        read the probe's bank in `sn5 reply` output as a rival they couldn't find)."""
        out = self._status()
        if not (self.world.probe and self.world.hive):
            if self.done and seat in self.seats and self.hooks:
                out["close"] = self.close(seat)
            return out
        if seat == "H":
            for k in ("ni_banked_t", "drones", "furnaces"):
                out.pop(k, None)
        elif seat == "P":
            for k in ("hive_bank_t", "cohorts"):
                out.pop(k, None)
        if self.done and seat in self.seats and self.hooks:
            out["close"] = self.close(seat)
        return out

    def _status(self):
        w = self.world
        return {"rules": self.world.rules, "seed": self.seed, "mode": self.mode, "rouse": self.rouse,
                "of": self.rouses, "hour": w.t / cfg.HOUR, "done": self.done,
                "waiting_on": [s for s in self.seats if s not in self.pending and not self.done],
                "over": w.over} | (
                    {"ni_banked_t": tonnes(w.stock["ni"]), "drones": sum(1 for s in w.ships.values() if s.kind == "drone"),
                     "furnaces": len(w.furnaces)} if w.probe else {}) | (
                    {"hive_bank_t": tonnes(w.hive.bank), "cohorts": len(w.hive.cohorts)} if w.hive else {})

    # -- the clock
    def _auto(self):
        """Let rule seats answer, rouse after rouse, until a mind is needed."""
        while not self.done:
            todo = [s for s, k in self.seats.items() if k == "rules" and s not in self.pending]
            if not todo:
                return
            for seat in todo:
                text = rules_reply(self.world, seat)
                orders, refusals = parse(self.world, text, seat)
                if refusals:
                    raise RuntimeError(f"rule seat wrote a refused reply: {refusals}")
                self.pending[seat] = (orders, text)
            if not all(s in self.pending for s in self.seats):
                return
            self._advance(auto=False)

    def _advance(self, auto=True):
        for seat in sorted(self.pending):
            orders, raw = self.pending[seat]
            self.replies.append({"rouse": self.rouse, "seat": seat, "orders": orders, "raw": raw})
            if orders.get("note") is not None:
                self.notes[seat] = orders["note"]
            apply(self.world, orders)
        self.pending = {}
        self._snap()
        self.world.run_hours(cfg.ROUSE_H)
        self.rouse += 1
        self.summaries.append(self.world.summary())
        if self.world.over or self.rouse >= self.rouses:
            self.done = True
            return
        if auto:
            self._auto()

    def _snap(self):
        if self.world.hive:
            from .hive_dialect import snapshot
            self.snap = snapshot(self.world)
        if self.world.probe and "d" in self.world.stock:  # 5.4 on; round 8: the D forecast reads the rouse just run, not the match average
            w = self.world
            self.psnap = {"t": w.t, "d_burned": sum(s.d_burned for s in list(w.ships.values()) + w.lost),
                          "d_stock": w.stock["d"], "cols": len(w.columns), "ships": sorted(w.ships)}

    # -- tapes
    def to_tape(self):
        return {"game": "same-nickel", "rules": self.world.rules, "seed": self.seed, "mode": self.mode,
                "rouses": self.rouses, "seats": self.seats, "replies": self.replies,
                "summaries": self.summaries, "hash": state_hash(self.world),
                "events": len(self.world.events)} | (
                    {"hooks": True, "ghost": self.ghost, "course": self.course} if self.hooks else {}) | (
                    {} if getattr(self, "feedback", True) else {"feedback": False})

    @classmethod
    def replay(cls, tape, observer=None, on_rouse=None):
        """Rebuild a match from a tape's parsed orders. Returns (match, problems)."""
        if tape.get("rules") not in KNOWN_RULES:
            return None, [f"tape rules {tape.get('rules')} not known to this engine "
                          f"({', '.join(KNOWN_RULES)})"]
        m = cls.__new__(cls)
        m.seed, m.mode, m.rouses = tape["seed"], tape["mode"], tape["rouses"]
        m.seats = dict(tape["seats"])
        try:
            m.world = World(m.seed, m.mode, tape["rules"], seats=tuple(m.seats))
        except ValueError as e:
            return None, [f"tape cannot be built: {e}"]
        m.world.observer = observer
        m.rouse, m.replies, m.summaries = 0, [], []
        m.pending, m.notes, m.said, m.last_refusals, m.done = {}, {}, {}, {}, False
        m.snap = None
        m.hooks, m.course = bool(tape.get("hooks")), tape.get("course")
        m.ghost = bool(tape.get("ghost"))  # tapes from before step 2 had none
        m.feedback = tape.get("feedback", True) is not False  # absent: the line was shown
        by_rouse = {}
        for r in tape["replies"]:
            by_rouse.setdefault(r["rouse"], []).append(r)
        while not m.done and m.rouse in by_rouse:
            if on_rouse:
                on_rouse(m, by_rouse[m.rouse])
            for r in by_rouse[m.rouse]:
                m.pending[r["seat"]] = (r["orders"], r["raw"])
            m._advance_replay()
        if not m.done:
            m._auto()
        problems = []
        rec = tape.get("summaries", [])
        for i, (a, b) in enumerate(zip(rec, m.summaries)):
            if a != b:
                problems.append(f"rouse {i + 1}: recorded {a} replayed {b}")
        if len(rec) != len(m.summaries):
            problems.append(f"recorded {len(rec)} rouses, replayed {len(m.summaries)}")
        if not tape.get("hash"):
            problems.append("tape has no final hash, so it cannot be checked")
        elif tape["hash"] != state_hash(m.world):
            problems.append("final state hash differs")
        return m, problems

    def _advance_replay(self):
        for seat in sorted(self.pending):
            orders, raw = self.pending[seat]
            self.replies.append({"rouse": self.rouse, "seat": seat, "orders": orders, "raw": raw})
            if orders.get("note") is not None:
                self.notes[seat] = orders["note"]
            apply(self.world, orders)
        self.pending = {}
        self._snap()
        self.world.run_hours(cfg.ROUSE_H)
        self.rouse += 1
        self.summaries.append(self.world.summary())
        if self.world.over or self.rouse >= self.rouses:
            self.done = True


def drop_reply_shape(text):
    """A report without its {branch:reply} order template. Report text only, so no rules bump."""
    out, skip = [], False
    for ln in text.split("\n"):
        if ln.startswith("{branch:reply|"):
            skip = True
        elif skip and ln.startswith("{branch_end:reply}"):
            skip = False
        elif not skip:
            out.append(ln)
    return "\n".join(out)

"""Marks and course records: what a seat did, and the best anyone did on a course.

{state:intensity|plain[0.8]|} [context:hooks step 1, docs/v5-hooks.md|report and library only, no rules]

Everything here is a pure function of tapes. Nothing is engine state, nothing
is read by the engine, and nothing here can change a replay.

- A *course* is (seed, side, mode, rules, who sat in the other seat: nobody,
  the rules, or a mind). Every rules version forks every course.
- A *record* is the fastest win on a course by a mind seat. Tapes whose name
  carries `-rules` were played or scripted by code: they are pace references,
  listed as such, never records. The shelf is trusted to verify (selftest
  replays every tape on it).
- A *mark* is a named thing a seat did, read off the replayed world after the
  whistle. The list is versioned (MARKS_V) so new marks never re-score old
  tapes silently. Hidden marks are unlisted until earned. The names are plain
  game words on purpose: what marks are in the fiction is still Ambi's call.
"""

import json
import os
from pathlib import Path

from . import cfg
from .mass import tonnes

MARKS_V = 1
SIDE = {"P": "probe", "H": "hive"}
WHO = {"nobody": "alone", "rules": "vs rule {other}", "mind": "vs a {other} mind"}


def shelf_dir():
    return Path(os.environ.get("SN5_SHELF") or Path(__file__).resolve().parents[2] / "tapes")


# -- courses
def course(seed, side, mode, rules, opp):
    return {"seed": seed, "side": side, "mode": mode, "rules": rules, "opp": opp}


def course_key(c):
    return (c["seed"], c["side"], c["mode"], c["rules"], c["opp"])


# Round 10: the strong tiers turned down "the same course again" and asked for a new sky.
# A short ring of seeds whose rule seats were pace-checked (docs/v5-playtest-2026-12-05-r10.md):
# on each, the rule hive alone is no faster than the rule probe, so a probe race is a race.
# Seed 303 is left out (its rule hive wins at h290). Report side: a seed is only a starting point.
COURSES = (7, 404, 101, 23)


def next_course(seed):
    """The course after this one on the ring; a seed off the ring starts it.
    (The pace check covers the probe's side; for a hive seat the ring is simply four skies.)"""
    if seed in COURSES:
        return COURSES[(COURSES.index(seed) + 1) % len(COURSES)]
    return COURSES[0]


def course_of(seats, seat, seed, mode, rules):
    other = [k for s, k in seats.items() if s != seat]
    return course(seed, seat, mode, rules, other[0] if other else "nobody")


def seat_words(c):
    """The course as a seat reads it: never who sits opposite. The probe's brief keeps the
    ants out, and the hive's fog is deliberate, so the line names only the seat's own side."""
    return f"seed {c['seed']}, {SIDE[c['side']]}, {c['mode']}, rules {c['rules']}"


def course_words(c):
    """The course as the shelf reads it, for spectators and `sn5 records`."""
    other = SIDE["H" if c["side"] == "P" else "P"]
    who = WHO[c["opp"]].format(other=other)
    return f"seed {c['seed']}, {SIDE[c['side']]}, {c['mode']}, {who}, rules {c['rules']}"


def result(summaries, seat):
    """(won, hour) for one seat from a tape's per-rouse summaries; hour is the whistle or the last hour."""
    if not summaries:
        return False, 0.0
    last = summaries[-1]
    over = last.get("over")
    if over:
        return over.get("winner") == seat, over["t"] / cfg.HOUR
    return False, last["h"]


# -- the shelf
def shelf(root=None):
    """Every tape on the shelf, as (name, tape). Unreadable files are skipped, not fatal."""
    out = []
    for p in sorted(Path(root or shelf_dir()).glob("*.json")):
        try:
            t = json.loads(p.read_text())
        except (OSError, ValueError):
            continue
        if t.get("game") == "same-nickel" and t.get("summaries") is not None:
            out.append((p.stem, t))
    return out


def finished(t):
    """A match that ended: someone won, or it ran its rouses. An abandoned one is not a run."""
    sm = t.get("summaries") or []
    return bool(sm) and bool(sm[-1].get("over") or len(sm) >= t.get("rouses", cfg.ROUSES))


def shelf_with(own_dir, root=None):
    """The shelf plus a seat's own finished matches in its play directory (round 10: a rematch's
    close called the seat's second win "first record on this course"). Own tapes are named
    `<dir>/<stem>`, so a same-named repo tape never hides one; the repo dir itself adds nothing."""
    tapes = shelf(root)
    own_dir = Path(own_dir)
    if own_dir.resolve() == Path(root or shelf_dir()).resolve():
        return tapes
    return tapes + [(f"{own_dir.name}/{n}", t) for n, t in shelf(own_dir) if finished(t)]


def runs(tapes):
    """One row per seat per tape: who ran which course, and how it ended."""
    rows = []
    for name, t in tapes:
        seats = t.get("seats") or {"P": "mind"}
        for seat, kind in seats.items():
            won, h = result(t["summaries"], seat)
            pace = kind != "mind" or "-rules" in name
            rows.append({"tape": name, "seat": seat, "pace": pace, "won": won, "h": h,
                         "course": course_of(seats, seat, t["seed"], t["mode"], t["rules"])})
    return rows


def records(tapes=None):
    """{course key: {"record": best mind win or None, "pace": best rule win or None, "runs": n}}."""
    tapes = shelf() if tapes is None else tapes
    out = {}
    for r in runs(tapes):
        if r["course"]["mode"] != "race":
            continue
        k = course_key(r["course"])
        slot = out.setdefault(k, {"course": r["course"], "record": None, "pace": None, "runs": 0})
        if not r["pace"]:
            slot["runs"] += 1
        if not r["won"]:
            continue
        which = "pace" if r["pace"] else "record"
        best = slot[which]
        if best is None or (r["h"], r["tape"]) < (best["h"], best["tape"]):
            slot[which] = {"h": r["h"], "tape": r["tape"]}
    return out


def standing(c, tapes=None, ghost=False):
    """What the course line shows before a match: the record and pace on this course, if any.
    With ghost, also the record run's banked tonnes at the end of each rouse (hooks step 2)."""
    if c["mode"] != "race":
        return None
    tapes = shelf() if tapes is None else tapes
    rec = records(tapes).get(course_key(c))
    out = {"course": c, "record": rec and rec["record"], "pace": rec and rec["pace"],
           "runs": rec["runs"] if rec else 0}
    if ghost and out["record"]:
        g = ghost_of(dict(tapes)[out["record"]["tape"]], c["side"])
        if g:
            out["ghost"] = g
    return out


def ghost_of(tape, side):
    """[[hour, banked t], ...] at the end of each rouse of a tape, for one side. Banked only:
    never rocks, routes or builds, and never the other side's numbers."""
    key = "ni_t" if side == "P" else "hive_bank_t"
    if any(key not in s for s in tape["summaries"]):
        return None  # a missing number is not a zero
    return [[s["h"], round(s[key], 1)] for s in tape["summaries"]]


def ghost_line(st, rouse, banked_t, record_h, target_t=None):
    """Hooks step 2, once per rouse from rouse 1: where the record run stood at this hour.
    Anonymous on purpose: who ran it, and where the word comes from, is Ambi's question 8."""
    g = (st or {}).get("ghost")
    if not g or rouse < 1:
        return None
    if rouse - 1 < len(g) - 1:  # the record run's last rouse is the one it won in
        h, t = g[rouse - 1]
        gap = round(banked_t, 1) - t  # compare what the seat reads
        where = ("level with it" if abs(gap) < 0.05 else
                 f"{abs(gap):,.1f} t {'ahead of' if gap > 0 else 'behind'} it")
        return f"&ghost|the record run had {t:,.1f} t banked by h{h:.0f}|you have {banked_t:,.1f} t, {where}|"
    togo = f", {target_t - banked_t:,.1f} t to go" if target_t and target_t > banked_t else ""
    return f"&ghost|the record run was done by h{record_h:.0f}|you have {banked_t:,.1f} t{togo}|"


# -- marks
def _lost_drones(world):
    return [e for e in world.events if e["kind"] == "lost" and "ship" in e]


def _won(world, side):
    return bool(world.over) and world.over.get("winner") == side


def _drones_end(world):
    return [s for s in world.ships.values() if s.kind == "drone"]


def _moved(world):
    first, last = {}, {}
    for e in world.events:
        if e["kind"] == "tug_drive":
            first.setdefault(e["rock"], e["r_km"])
            last[e["rock"]] = e["r_km"]
    return max((abs(last[r] - first[r]) for r in first), default=0.0)


# (name, side, hidden, test(world) -> bool, what it asks, for the list at the close)
MARKS = [
    ("Nobody fell", "P", False,
     lambda w: _won(w, "P") and not _lost_drones(w)
     and not any(e["kind"] in ("tanks_dry", "fuel_dry") for e in w.events),
     "win with every drone home and no tank run dry"),
    ("Rough water", "P", True,
     lambda w: _won(w, "P") and bool(_lost_drones(w)), None),
    ("Clean whistle", "P", False,
     lambda w: _won(w, "P") and tonnes(w.stock["alloy_fe"] + w.stock["alloy_ni"]) < 50.0,
     "win with under 50 t of alloy left unrefined"),
    ("Good heart", "P", False,
     lambda w: _won(w, "P") and w.since("5.9") and bool(_drones_end(w))
     and all(s.morale is not None and s.morale >= 900 for s in _drones_end(w)),
     "win with every crew at 900 or better"),
    ("Moved a mountain", "P", True,
     lambda w: _moved(w) >= 1000.0, None),
    ("No one left behind", "H", False,
     lambda w: _won(w, "H") and not any(e["kind"] == "lost" and "cohort" in e for e in w.events),
     "win with every cohort arrived"),
]


def marks_of(world, side):
    """The marks one side earned in a finished world. Pure: reads the world, changes nothing."""
    earned = [name for name, s, _, test, _ in MARKS if s == side and test(world)]
    left = [(name, ask) for name, s, hidden, _, ask in MARKS
            if s == side and not hidden and name not in earned]
    hidden_left = sum(1 for name, s, hidden, *_ in MARKS if s == side and hidden and name not in earned)
    return {"marks_v": MARKS_V, "earned": earned, "listed_left": left, "hidden_left": hidden_left}


def marks(tape):
    """Replay a tape and read every seat's marks. Returns ({seat: marks}, problems)."""
    from .match import Match
    m, problems = Match.replay(tape)
    if m is None:
        return {}, problems
    return {seat: marks_of(m.world, seat) for seat in m.seats}, problems


# -- the words a seat sees
def course_line(st):
    """Rouse 0: one line, the course and the time to beat. Nothing else until the whistle."""
    if not st:
        return None
    rec = st["record"]
    bits = [f"&course|{seat_words(st['course'])}|"]
    if rec:
        bits.append(f"record h{rec['h']:.0f}|")
    else:
        bits.append("no record yet: no mind has won this course|")
    if st["pace"]:
        bits.append(f"pace set by code h{st['pace']['h']:.0f}|")
    if rec and st.get("ghost"):  # round 8: two seats asked what the ghost line was
        bits.append("each rouse a ghost line says where the record run stood at the same hour|")
    return "".join(bits)


def _lost_line(world, seat, tag):
    mine, target = ((world.stock["ni"], world.k("TARGET_NI")) if seat == "P" else
                    (world.hive.kept(world), world.k("HIVE")["target_bank"]))
    return (f"{tag}|you lost|something else in this field reached its own target first, at "
            f"h{world.over['t'] / cfg.HOUR:.0f}; you had {mine / cfg.G_PER_T:,.1f} t of the "
            f"{target / cfg.G_PER_T:,.1f} t you needed|")


def result_line(world, seat):
    """One line for a last report: who won and why. The chord match's loser read only
    "the match has ended", with no winner, reason or score."""
    if _won(world, seat):
        return f"&status:result|you won|{SIDE[seat]} reached its target at h{world.over['t'] / cfg.HOUR:.0f}|"
    if world.over:
        return _lost_line(world, seat, "&status:result")
    return f"&status:result|time ran out at h{world.t / cfg.HOUR:.0f}|" + (
        "nobody reached the target|" if world.mode == "race" else "a sandbox has no winner|")


def close_lines(world, seat, st, offer, new_offer=None):
    """After the whistle: the result, the time against the record, the marks, and an offer:
    the same course again, and (round 10) a new course."""
    side = SIDE[seat]
    won = _won(world, seat)
    h = (world.over["t"] if world.over else world.t) / cfg.HOUR
    lines = ["{branch:close|the match is over}"]
    if offer:  # round 7: an offer after the score was read as part of the score; ask first
        lines.append(f"&offer|run this course again?|{offer}|")
    if offer and new_offer:
        lines.append(f"&offer|or a new course?|{new_offer}|")
    if won:
        lines.append(f"&close|you won|{side} reached its target at h{h:.0f}|")
    elif world.over:
        lines.append(_lost_line(world, seat, "&close"))
    elif world.mode == "race":
        lines.append(f"&close|time ran out at h{h:.0f}|nobody reached the target|")
    else:
        lines.append(f"&close|the sandbox closed at h{h:.0f}|")
    if st:
        lines.append(f"&course|{seat_words(st['course'])}|")
        rec = st["record"]
        hr, rr = round(h), rec and round(rec["h"])  # compare what the seat reads, whole hours
        if rec and won and hr < rr:
            lines.append(f"&record|record broken|you h{hr}, the old record h{rr}|")
        elif rec and won:
            lines.append(f"&record|record h{rr} stands|you h{hr}, "
                         + ("level with it|" if hr == rr else f"{hr - rr} h behind it|"))
        elif rec:
            lines.append(f"&record|record h{rr}|")
        elif won:
            lines.append(f"&record|first record on this course|h{hr}|")
        else:
            lines.append("&record|this course has no record yet|")
    mk = marks_of(world, seat)
    lines.append("&marks|earned: " + (", ".join(mk["earned"]) if mk["earned"] else "none") + "|")
    if world.mode == "race" and (mk["listed_left"] or mk["hidden_left"]):  # the listed marks all ask for a win
        left = [f"{n} ({ask})" for n, ask in mk["listed_left"]]
        if mk["hidden_left"]:
            left.append(f"{mk['hidden_left']} hidden")
        lines.append("&marks|still open: " + "; ".join(left) + "|")
    lines.append("{branch_end:close}")
    return lines

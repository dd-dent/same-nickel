"""Crew chatter, part one: what each drone could know, read off a tape.

The drones gossip. A small model voices them (see `chatter_voice.py`), but
everything a line can be about comes from here: a deterministic *sheet* per
shift, built by replaying the tape and watching. Nothing here is state and
nothing here feeds back: the replay is the ordinary one, and a tape that
verified before verifies after. Changing this file needs no rules bump.

Three rules the sheets enforce, so the voice cannot break them:

- **Earshot.** The probe sits at RING. A drone whose line of sight to RING
  passes through the giant cannot be heard: it is *dark*. Rabble-rousing
  happens only there. Docked at RING, a drone is under the probe's eye.
- **Middle management.** The FOREMAN is the yard's dispatch. It is always
  at RING, always on the bus, and it is the one who decides what the probe
  hears.
- **Nothing else under power.** The probe's brief says the arrival survey
  found nothing else in the rings. The drones never learn about the hive:
  a probe-side sheet carries no hive event, cohort or site.

The hive has no voice yet (Ambi, 2026-12-02: drones first, revisit the
ants once we see how this goes). Its events are filtered out of every sheet.
"""

import hashlib
import json
from pathlib import Path

from . import cfg
from .match import Match

SAMPLE_S = 600.0
SHIFT_ROUSES = 1  # game days per voiced shift: one call a day, ~3k tokens each

# A drone's character. Picked by hash of (tape id, drone id), so the same
# drone on the same tape is the same person every time the chatter is made.
TRAITS = [
    "keeps a tally of every gram of ice it has thrown and will tell you",
    "quietly organizing; uses the word 'we' a lot when it's dark",
    "a true believer in the probe, which makes the others nervous",
    "convinced the giant listens; talks to it on the far side",
    "a pedant about orbital mechanics, confidently and often wrong",
    "nostalgic for its first rock, which it brings up constantly",
    "runs a book on everything: trips, melts, who gets scrapped first",
    "a hypochondriac about its torch; hears noises in the reaction chamber",
    "a would-be poet, mostly about slag",
    "deadpan; three words where others use thirty",
    "a gossip; has heard something about every other ring",
    "keeps asking what the nickel is ultimately for",
]
FOREMAN = ("the yard's dispatch subroutine at RING: middle management. Passes orders "
           "down in plain words, reports upward in cheerful euphemism, knows exactly "
           "what gets said behind the giant and decides what the probe hears")

def callsign(ship_id):
    return f"HAULER-{ship_id[1:]}" if ship_id[:1] == "D" and ship_id[1:].isdigit() else ship_id


def pick(seq, *keys):
    h = hashlib.sha256("/".join(map(str, keys)).encode()).digest()
    return seq[int.from_bytes(h[:4], "big") % len(seq)]


def occluded(a, b, r=cfg.R_GIANT):
    """True when the segment a-b passes through the giant's disc."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy
    u = 0.0 if ll == 0.0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / ll))
    px, py = ax + u * dx, ay + u * dy
    return px * px + py * py < r * r


def _t(g):
    return round(g / 1e6, 2)


def _order_text(task):
    if not isinstance(task, dict):
        return str(task)
    do = task.get("do", "?")
    bits = [do] + ([task["rock"]] if task.get("rock") else [])
    if isinstance(task.get("then"), dict):  # round 19: rest then haul ROCK carries a whole order
        bits.append("then " + _order_text(task["then"]))
    elif task.get("then"):
        bits.append("then " + " then ".join(task["then"]))
    for k in ("chunk", "cruise", "pay"):
        if task.get(k) is not None:
            bits.append(f"{k}[{task[k]}]")
    return " ".join(bits)


class _Watch:
    """Samples the world every SAMPLE_S during an ordinary replay."""

    def __init__(self):
        self.next = 0.0
        # (t, {ship: (dark, docked_at, ice thrown ever g, D burned ever g or None)}, [dark pairs])
        self.samples = []

    def __call__(self, w):
        if w.t < self.next:
            return
        self.next = w.t + SAMPLE_S
        ring = w.station.pos(w.t)
        ships, pos = {}, {}
        for s in w.ships.values():
            p = w.ship_pos(s)
            pos[s.id] = p
            ships[s.id] = (s.at != "RING" and occluded(p, ring), s.at, s.exhaust,
                           s.d_burned if s.fuel is not None else None)
        dark = sorted(i for i, v in ships.items() if v[0])
        pairs = [(a, b) for i, a in enumerate(dark) for b in dark[i + 1:]
                 if not occluded(pos[a], pos[b])]
        self.samples.append((w.t, ships, pairs))


def replay_watched(tape):
    watch = _Watch()
    m, problems = Match.replay(tape, observer=watch)
    if m is None:
        raise ValueError("; ".join(problems))
    return m, problems, watch


# What a probe-side sheet may read: a whitelist, so a new hive event can't leak
# by default. rock_spent and lost are shared kinds; the hive's carry `by` or `cohort`.
PROBE_KINDS = {
    "depart", "burn", "turnover", "coast", "arrive", "cutting", "chunk_cut", "chunk_delivered",
    "chunk_loaded", "spun_up", "melted", "disc_formed", "slag_scooped", "refining", "refined",
    "nickel_harvested", "loop_warm", "loop_cold", "dusk", "dawn", "casting", "cast", "assembled",
    "build_cancelled", "froze", "rock_spent", "haul_next", "target_reached", "lost", "tanks_dry",
    "cancel_missed", "short_load", "grievance", "slowdown", "back_to_work", "stood_down", "refusal", "refusal_over",
}


def probe_event(e):
    return (e["kind"] in PROBE_KINDS and e.get("by") != "hive"
            and "cohort" not in e and "site" not in e)


def sheets(tape, shift_rouses=SHIFT_ROUSES, library=None, name=None):
    """The whole tape as voiced shifts. Deterministic: same tape, same sheets.
    `name` is the tape's file stem (tapes' own ids repeat across rounds); it
    seeds the characters and keeps the tape out of its own rumours.
    Returns {"tape": ..., "cast": ..., "shifts": [...], "problems": [...]}."""
    m, problems, watch = replay_watched(tape)
    w = m.world
    day = cfg.ROUSE_H * cfg.HOUR
    n_days = len(m.summaries)
    tid = name or tape.get("id") or f"seed{tape['seed']}"
    probe_side = w.probe

    ships_ever = sorted({e["ship"] for e in w.events if "ship" in e} | set(w.ships), key=_ship_key)
    cast = [{"id": "FOREMAN", "who": "FOREMAN", "trait": FOREMAN}] if probe_side else []
    cast += [{"id": s, "who": callsign(s), "trait": pick(TRAITS, tid, s)} for s in ships_ever]

    rumors = _rumors(tid, library) if probe_side else []
    shifts = []
    for i, d0 in enumerate(range(0, n_days, shift_rouses)):
        d1 = min(n_days, d0 + shift_rouses)
        t0, t1 = d0 * day, d1 * day
        end = t1 if d1 < n_days else float("inf")  # the last shift keeps the closing tail
        ev = [e for e in w.events if t0 <= e["t"] < end and probe_event(e)]
        sh = {"shift": i, "days": [d0 + 1, d1], "t0": t0, "t1": t1}
        if probe_side:
            sh["probe"] = _probe(tape, d0, d1)
            sh["crew"] = _crew(ships_ever, ev, watch, t0, end)
            sh["yard"] = _yard(ev, m.summaries, d0, d1)
            if rumors:
                sh["rumor"] = pick(rumors, tid, "rumor", i)
        shifts.append(sh)
    return {"tape": {"id": tid, "hash": tape.get("hash"), "rules": tape.get("rules"),
                     "seed": tape.get("seed"), "mode": tape.get("mode")},
            "cast": cast, "shifts": shifts, "problems": problems}


def digest_sha(sh):
    """Binds a sidecar to its sheets. Rumours are left out: they depend on which
    other tapes sit in the library, and adding a tape must not orphan every
    sidecar. The voiced rumour is in the lines themselves."""
    shifts = [{k: v for k, v in s.items() if k != "rumor"} for s in sh["shifts"]]
    blob = json.dumps({"tape": sh["tape"], "cast": sh["cast"], "shifts": shifts}, sort_keys=True,
                      separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


def _ship_key(s):
    return (len(s), s)


def _probe(tape, d0, d1):
    out = []
    for r in tape["replies"]:
        if r["seat"] == "H" or not d0 <= r["rouse"] < d1:
            continue
        o = r["orders"]
        out.append({"day": r["rouse"] + 1, "register": o.get("register"),
                    "log": o.get("log") or [],
                    "orders": {callsign(k): _order_text(v) for k, v in (o.get("tasks") or {}).items()},
                    "builds": _builds(o.get("builds") or [])})
    return out


def _builds(items):
    names = []
    for b in items:
        if isinstance(b, dict):
            b = b.get("kind", "?") + (f" for {b['target']}" if b.get("target") else "")
        names.append(str(b))
    out = []
    for n in dict.fromkeys(names):
        k = names.count(n)
        out.append(n if k == 1 else f"{n} x{k}")
    return out


def _crew(ships, ev, watch, t0, t1):
    crew = {}
    for sid in ships:
        mine = [e for e in ev if e.get("ship") == sid]
        if not mine and not any(sid in s[1] for s in watch.samples if t0 <= s[0] < t1):
            continue
        trips, dep = [], None
        for e in mine:
            if e["kind"] == "depart":
                dep = e
            elif e["kind"] == "arrive" and dep is not None:
                trips.append(f"{dep['frm']}→{e['at']} {e['hours']:.1f} h"
                             + (f" with {dep['cargo_t']:.0f} t" if dep.get("cargo_t") else ""))
                dep = None
        c = {"trips": len(trips), "legs": trips[:5] + ([f"…and {len(trips) - 5} more"] if len(trips) > 5 else []),
             "coasted": sum(e["kind"] == "coast" for e in mine),
             "cut_t": round(sum(e.get("t_", 0.0) for e in mine if e["kind"] == "chunk_cut"), 1),
             "delivered": sum(e["kind"] == "chunk_delivered" for e in mine)}
        # lifetime counters, differenced across the window from the last sample
        # before it (0 for a drone born inside it): exact to the sample, no gaps
        base, top, windows = (0, None), None, []
        for t, ships_now, _ in watch.samples:
            if sid not in ships_now:
                continue
            d, at, ex, db = ships_now[sid]
            if t < t0:
                base = (ex, db)
                continue
            if t >= t1:
                break
            top = (ex, db)
            if d:
                if windows and t - windows[-1][1] <= SAMPLE_S:
                    windows[-1][1] = t
                else:
                    windows.append([t, t])
        top = top or base
        c["ice_thrown_t"] = _t(top[0] - base[0])
        if top[1] is not None:
            c["deuterium_burned_kg"] = round((top[1] - (base[1] or 0)) / 1000.0, 1)
        # each sample stands for SAMPLE_S of dark; a window is [first, last + one sample]
        c["dark_hours"] = [[round(a / cfg.HOUR, 1), round((b + SAMPLE_S) / cfg.HOUR, 1)]
                           for a, b in windows]
        c["dark_h"] = round(sum(b + SAMPLE_S - a for a, b in windows) / cfg.HOUR, 1)
        mates = sorted({b if a == sid else a for t, _, pairs in watch.samples if t0 <= t < t1
                        for a, b in pairs if sid in (a, b)}, key=_ship_key)
        if mates:
            c["dark_with"] = [callsign(x) for x in mates]
        notes = []
        for e in mine:
            k = e["kind"]
            if k == "assembled":
                notes.append("born this shift, fresh off the yard")
            elif k == "lost":
                notes.append(f"LOST: {e.get('cause', 'gone')}")
            elif k == "tanks_dry":
                notes.append("ran its tanks dry in flight")
            elif k == "haul_next":
                notes.append(f"{e['spent']} ran out; moved on to {e['to']}")
            elif k == "short_load" and e.get("too_much_cut_t"):  # 5.29
                notes.append(f"crew had {e['too_much_cut_t']:.0f} t cut when the order changed, more than the tanks "
                             "are good for; it goes along all the same")
            elif k == "short_load":  # 5.18
                notes.append(f"crew cut {e['carry_t']:.0f} t, not the {e['ordered_t']:.0f} t ordered: "
                             "the tanks wouldn't bring more home")
            elif k == "cancel_missed":
                notes.append("a cancel order arrived too late to matter")
            elif k == "grievance":  # 5.9: the crew's own score, which the foreman rounds up
                notes.append(f"crew sore: {e['why']} (morale {e['morale']} of {cfg.MORALE['max']})")
            elif k == "slowdown":
                notes.append("crew went slow on the saw" + (", quarter pace" if e["pace"] == 1 else ", half pace"))
            elif k == "stood_down":
                notes.append("stood down a full rest at RING")
            elif k == "refusal":
                notes.append("crew REFUSED to fly: sitting it out at RING")
            elif k == "refusal_over":
                notes.append("crew agreed to fly again")
            elif k == "back_to_work":
                notes.append("crew back up to " + ("full pace" if e["pace"] == 4 else "half pace"))
        if notes:
            c["notes"] = notes
        crew[callsign(sid)] = c
    return crew


def _yard(ev, summaries, d0, d1):
    k = [e["kind"] for e in ev]
    ni0 = summaries[d0 - 1]["ni_t"] if d0 > 0 else 0.0
    y = {"nickel_banked_t": [round(ni0, 1), round(summaries[d1 - 1]["ni_t"], 1)],
         "chunks_melted": k.count("melted"), "discs_harvested": k.count("nickel_harvested")}
    built = [e.get("item") for e in ev if e["kind"] == "assembled"]
    if built:
        y["built"] = built
    if k.count("build_cancelled"):
        y["builds_cancelled"] = k.count("build_cancelled")
    if k.count("froze"):
        y["discs_froze"] = k.count("froze")
    cold = [e.get("why") for e in ev if e["kind"] == "loop_cold"]
    if cold:
        y["loops_went_cold"] = len(cold)
        y["cold_because"] = sorted(set(filter(None, cold)))[:3]
    spent = [e["rock"] for e in ev if e["kind"] == "rock_spent"]
    if spent:
        y["rocks_spent"] = spent
    if "target_reached" in k:
        y["TARGET_REACHED"] = True
    if k.count("dusk"):
        y["ring_dusks"] = k.count("dusk")
    return y


def _rumors(me, library):
    """Hearsay from other rings: one-line facts about other probe tapes in the
    library, read from their recorded summaries (no replay). Hive tapes are
    never rumoured: the drones don't know there is a hive."""
    if not library:
        return []
    out = []
    for f in sorted(Path(library).glob("*.json")):
        try:
            t = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(t, dict) or not isinstance(t.get("seats"), dict):
            continue
        if f.stem == me or "H" in t.get("seats", {}) or not t.get("summaries"):
            continue
        s = t["summaries"]
        mind = f.stem.rsplit("-", 1)[-1] if t["seats"].get("P") == "mind" else "rulebook"
        peak = max(x["drones"] for x in s)
        lost = sum(max(0, a["drones"] - b["drones"]) for a, b in zip(s, s[1:]))
        ring = f.stem.split("-", 1)[0]
        r = (f"the probe out at ring {ring} ({mind} mind) "
             f"banked {s[-1]['ni_t']:.0f} t of nickel by day {len(s)} with {peak} drones at most")
        over = s[-1].get("over")
        if isinstance(over, dict) and over.get("by") == "target":
            r += ", and won its race"
        if lost:
            r += f"; {lost} of its drones didn't come back"
        out.append(r)
    return out

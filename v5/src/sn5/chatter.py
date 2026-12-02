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
    if task.get("then"):
        bits.append("then " + " then ".join(task["then"]))
    for k in ("chunk", "cruise"):
        if task.get(k) is not None:
            bits.append(f"{k}[{task[k]}]")
    return " ".join(bits)


class _Watch:
    """Samples the world every SAMPLE_S during an ordinary replay."""

    def __init__(self):
        self.next = 0.0
        self.samples = []  # (t, {ship: (dark, docked_at, prop_g, fuel_g)}, [dark pairs])

    def __call__(self, w):
        if w.t < self.next:
            return
        self.next = w.t + SAMPLE_S
        ring = w.station.pos(w.t)
        ships, pos = {}, {}
        for s in w.ships.values():
            p = w.ship_pos(s)
            pos[s.id] = p
            ships[s.id] = (s.at != "RING" and occluded(p, ring), s.at, s.prop, s.fuel)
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


HIVE_KINDS = {"spit", "cohort_launch", "cohort_arrive", "bored", "hive_target", "out_of_reach",
              "cohort_lost"}


def _is_hive(e):
    return e["kind"] in HIVE_KINDS or "cohort" in e or "site" in e


def sheets(tape, shift_rouses=SHIFT_ROUSES, library=None, name=None):
    """The whole tape as voiced shifts. Deterministic: same tape, same sheets.
    `name` is the tape's file stem (tapes' own ids repeat across rounds); it
    seeds the characters and keeps the tape out of its own rumours.
    Returns {"tape": ..., "cast": ..., "shifts": [...], "problems": [...]}."""
    m, problems, watch = replay_watched(tape)
    w = m.world
    day = cfg.ROUSE_H * cfg.HOUR
    n_days = max(1, len(m.summaries))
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
        ev = [e for e in w.events if t0 <= e["t"] < t1 or (d1 == n_days and e["t"] >= t1)]
        sh = {"shift": i, "days": [d0 + 1, d1], "t0": t0, "t1": t1}
        if probe_side:
            sh["probe"] = _probe(tape, d0, d1)
            sh["crew"] = _crew(ships_ever, [e for e in ev if not _is_hive(e)], watch, t0, t1)
            sh["yard"] = _yard([e for e in ev if not _is_hive(e)], m.summaries, d0, d1)
            if rumors:
                sh["rumor"] = pick(rumors, tid, "rumor", i)
        shifts.append(sh)
    return {"tape": {"id": tid, "hash": tape.get("hash"), "rules": tape.get("rules"),
                     "seed": tape.get("seed"), "mode": tape.get("mode")},
            "cast": cast, "shifts": shifts, "problems": problems}


def digest_sha(sh):
    blob = json.dumps({k: sh[k] for k in ("tape", "cast", "shifts")}, sort_keys=True,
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
        ice, fuel, dark, last = 0, 0, 0, None
        for t, ships_now, _ in watch.samples:
            if not t0 <= t < t1 or sid not in ships_now:
                continue
            d, at, prop, fu = ships_now[sid]
            dark += d
            if last is not None:
                ice += max(0, last[0] - prop)
                if fu is not None and last[1] is not None:
                    fuel += max(0, last[1] - fu)
            last = (prop, fu)
        c["ice_thrown_t"] = _t(ice)
        if fuel:
            c["deuterium_burned_kg"] = round(fuel / 1000.0, 1)
        c["dark_h"] = round(dark * SAMPLE_S / cfg.HOUR, 1)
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
            elif k == "cancel_missed":
                notes.append("a cancel order arrived too late to matter")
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

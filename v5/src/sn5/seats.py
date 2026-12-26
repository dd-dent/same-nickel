"""Rule seats: no mind, just enough sense to keep a match moving.

They write CHOFF replies and go through the same parser as a mind, so they
double as a parser test. Use them to check a mode terminates, not to judge
balance: rule-seat win rates have never predicted what minds do.
"""

from . import cfg, rig
from .dialect import trip_estimate
from .mass import G_PER_T


def rules_reply(world, seat="P"):
    if seat == "H":
        from .hive_dialect import rules_reply as hive_reply
        return hive_reply(world)
    lines = ["{state:intensity|rules[1.0]|}"]
    live = {rid: r for rid, r in world.probe_rocks().items() if r.mass > 0 and not r.odd}  # 5.11: code doesn't chase a "?"
    scored = []
    for rid, r in live.items():
        d, out, back, far = trip_estimate(world, rid)
        ni_per_trip = cfg.DEFAULT_CHUNK * r.metal * r.ni
        scored.append((ni_per_trip / (out + back + 2.0), rid))
    scored.sort(reverse=True)
    best = [rid for _, rid in scored]
    if world.since("5.15") and world.fog is not None:
        best = _poacher(world, live, best)
    hulls = [sid for sid in sorted(world.ships, key=lambda k: int(k[1:])) if world.ships[sid].kind == "drone"]
    for i, sid in enumerate(hulls):  # a tug is not a hauler; the rule seat leaves it be
        s = world.ships[sid]
        rock = s.task.get("rock")
        if s.task["do"] == "rest":  # 5.10: let the stand-down run
            continue
        homing = s.at == "RING" or (s.at is None and s.dest == "RING")
        on = (world.t - s.shift) / cfg.HOUR if s.shift is not None else 0.0
        if s.shift is not None and on > world.k("MORALE")["shift_h"] - (24 if homing else 6):  # rest on the way home; turn back a leg only when late
            lines.append(f"{sid} → rest")  # stand the crew down before the shift wears it
            continue
        if s.task["do"] == "haul" and rock in live:
            continue
        if best:
            pick = best[i % min(3, len(best))]
            spare = [r for r in best[:4] if r != pick][:1] if world.since("5.3") else []
            cruise = " cruise[40]" if world.since("5.4") else ""  # coasting saves deuterium
            lines.append(f"{sid} → haul {pick}" + "".join(f" then {r}" for r in spare) + cruise)
    st = world.stock
    queued = [b["kind"] for b in world.builds]
    if world.since("5.3"):
        lines.extend(_builds_53(world, best))
    elif not queued:
        alloy = st["alloy_fe"] + st["alloy_ni"]
        if alloy > 400 * G_PER_T and len(world.refineries) < 4:
            lines.append("build → refinery")
        elif len(world.yard) >= 3 and len(world.furnaces) < 3:
            lines.append("build → furnace")
        elif _drones(world) < 6:
            lines.append("build → drone")
    lines.append(f"log → &status:rules|Ni {st['ni'] / G_PER_T:.0f} t|drones {_drones(world)}|")
    from .dialect import _probe_names  # 5.15: the rule seat names NEST as its survey does
    return _probe_names(world, "\n".join(lines))


def _poacher(world, live, best):
    """5.15: the rule probe follows evidence, its own only. A chunk that came home with loose
    metal in it says someone piles metal there: go back. Before that, once something under
    power has been seen, look once at the biggest body, the likeliest home for it."""
    loot = {}
    for e in world.events:
        if e["kind"] == "chunk_cut" and e["rock"] in live:
            loot[e["rock"]] = e.get("loose_metal_t", 0.0)
    rich = sorted((r for r, t in loot.items() if t >= 1.0), key=lambda r: (-loot[r], r))
    if rich:
        return rich + [r for r in best if r not in rich]
    seen = any(c["kind"] == "burn" for c in world.fog["P"]["contacts"])
    visited = {e["at"] for e in world.events if e["kind"] == "arrive"}
    big = max(live, key=lambda r: (live[r].mass, r), default=None)
    if seen and big is not None and big not in visited:
        return [big] + [r for r in best if r != big]
    return best


def _drones(world):
    return sum(1 for s in world.ships.values() if s.kind == "drone")


def _builds_53(world, best):
    """5.3: keep every slot busy, and try each new machine once a works can pay."""
    if len(world.builds) >= world.slots:
        return []
    st = world.stock
    alloy = st["alloy_fe"] + st["alloy_ni"]
    f1 = world.furnaces[0]
    kinds = [b["kind"] for b in world.builds]
    if world.since("5.4"):  # fuel first: a column for every drone
        cols = len(world.columns) + kinds.count("column")
        drones = _drones(world) + kinds.count("drone")
        if cols < drones + 1 and "column" not in kinds:
            return ["build → column"]
    if world.rigs is not None and best and world.next_rig == 1 and "rig" not in kinds:  # 5.27: one, on the richest rock
        rich = max(best, key=lambda r: (rig.day(world, r)[0], r))
        return [f"build → rig {rich}"]
    coupled = sum(1 for c in world.coupled if c["furnace"] == f1.id) + kinds.count("coupled")
    if alloy > 400 * G_PER_T and "coupled" not in kinds and coupled < cfg.COUPLED_MAX:
        return ["build → coupled F1"]
    if alloy > 400 * G_PER_T and len(world.refineries) < 3 and "refinery" not in kinds:
        return ["build → refinery"]
    if st["ni"] > 150 * G_PER_T and world.slots + kinds.count("slot") < 2:
        return ["build → slot"]
    if f1.scoops + kinds.count("scoop") < 2 and st["fe"] > 60 * G_PER_T:
        return ["build → scoop F1"]
    if len(world.yard) >= 3 and len(world.furnaces) + kinds.count("furnace") < 3:
        return ["build → furnace"]
    if _drones(world) + kinds.count("drone") < 6 and best:
        return [f"build → drone haul {best[0]}"]
    return []

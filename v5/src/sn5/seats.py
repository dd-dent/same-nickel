"""Rule seats: no mind, just enough sense to keep a match moving.

They write CHOFF replies and go through the same parser as a mind, so they
double as a parser test. Use them to check a mode terminates, not to judge
balance: rule-seat win rates have never predicted what minds do.
"""

from . import cfg
from .dialect import trip_estimate
from .mass import G_PER_T


def rules_reply(world, seat="P"):
    if seat == "H":
        from .hive_dialect import rules_reply as hive_reply
        return hive_reply(world)
    lines = ["{state:intensity|rules[1.0]|}"]
    live = {rid: r for rid, r in world.rocks.items() if r.mass > 0}
    scored = []
    for rid, r in live.items():
        d, out, back, far = trip_estimate(world, rid)
        ni_per_trip = cfg.DEFAULT_CHUNK * r.metal * r.ni
        scored.append((ni_per_trip / (out + back + 2.0), rid))
    scored.sort(reverse=True)
    best = [rid for _, rid in scored]
    for i, sid in enumerate(sorted(world.ships, key=lambda k: int(k[1:]))):
        s = world.ships[sid]
        rock = s.task.get("rock")
        if s.task["do"] == "haul" and rock in live:
            continue
        if best:
            lines.append(f"{sid} → haul {best[i % min(3, len(best))]}")
    st = world.stock
    queued = [b["kind"] for b in world.builds]
    if not queued:
        alloy = st["alloy_fe"] + st["alloy_ni"]
        if alloy > 400 * G_PER_T and len(world.refineries) < 4:
            lines.append("build → refinery")
        elif len(world.yard) >= 3 and len(world.furnaces) < 3:
            lines.append("build → furnace")
        elif len(world.ships) < 6:
            lines.append("build → drone")
    lines.append(f"log → &status:rules|Ni {st['ni'] / G_PER_T:.0f} t|drones {len(world.ships)}|")
    return "\n".join(lines)

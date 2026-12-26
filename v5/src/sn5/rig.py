"""Rules 5.27, the rig: something of the probe's that stays at a rock.

{state:intensity|bolted_down[0.8]|unattended[0.6]|} Ambi picked the rig (2026-12-26) and gave RING a
track to catch with. A rig is a saw, a caster and a mass driver under one film mirror. The next drone
that leaves RING carries it out and bolts it on; from then on it can't be moved. In sunlight it saws
rock, leaves the slag where it falls, casts the metal into slugs of some 7 kg and slings one a second
at RING, whose track is a driver run backwards and takes them at the speed they come.

What makes it worth a fight: it glows for as long as it works, it can't run, and its wreck is 110 t of
metal. What defends it is its saw, 10 t of ants an hour, and a hull worth two drones'; both only do
anything for it in sunlight (the hull just lasts). fight.py has the shooting, hive.py the eating.

Slugs in flight are on the books: an hour's worth is one entry in `world.sling`. Left out for now
(docs/v5-fight-plan.md): slugs that miss, slugs that hit something, and what the recoil does to the
rock, which is why a rig throws ahead and behind in turn.
"""

import copy

from . import cfg, flight
from .detmath import PI, atan2, sqrt
from .mass import G_PER_T, take, tonnes
from .system import sunlit

METAL = ("fe", "ni")
HULL = 1_000_000  # points in one drone's hull; fight.HULL is this one


class Rig:
    def __init__(self, rid, spec, want=None):
        self.id = rid
        self.fe, self.ni = spec["dry_fe"], spec["dry_ni"]
        self.hull = self.whole = spec["hulls"] * HULL
        self.at = "RING"  # RING, the drone that carries it, or the rock it is bolted to
        self.want = want  # the rock it is meant for
        self.up = False  # bolted on and standing
        self.slugs = {"fe": 0, "ni": 0}  # cast since the last hour struck
        self.slung = {"fe": 0, "ni": 0}  # all it ever threw: a tally, not matter
        self.why = None  # why it does nothing just now

    def to_json(self):
        return {k: getattr(self, k) for k in ("id", "fe", "ni", "hull", "at", "want", "up", "slugs", "slung", "why")}


def at(world, rid):
    """The rigs that stand on a rock, by id."""
    rigs = world.rigs
    return [rigs[k] for k in sorted(rigs, key=lambda k: int(k[1:])) if rigs[k].up and rigs[k].at == rid] if rigs else []


def lit(world, rid):
    return sunlit(*world.body(rid).pos(world.t))


def flight_h(world, rid, t=None):
    """Hours a slug takes from a rock to RING, thrown and caught at 3 km/s or less, by how far round
    the giant the rock is: a straight line through solved throws (2 h beside RING, 18 h opposite)."""
    t = world.t if t is None else t
    r = world.k("RIG")
    x, y = world.body(rid).pos(t)
    a, b = world.station.pos(t)
    gap = atan2(x * b - y * a, x * a + y * b)
    return r["flight_h"][0] + (r["flight_h"][1] - r["flight_h"][0]) * (gap if gap >= 0.0 else -gap) / PI


# -- out to the rock
def aboard(world, ship):
    return next((q for q in world.rigs.values() if q.at == ship.id), None) if world.rigs else None


def pick_up(world, ship, t):
    """A drone about to leave RING on a haul takes the first rig that has a rock to go to, if its
    tanks reach there with the rig and home without it. Returns that rock, or None."""
    if ship.kind != "drone" or ship.cutting:
        return None
    for k in sorted(world.rigs, key=lambda k: int(k[1:])):
        q = world.rigs[k]
        if q.at != "RING" or q.want is None or ship.task["do"] == "guard" and q.want != ship.task["rock"]:
            continue
        if world.prock(q.want).mass <= 0:
            q.why = "its rock is spent"
            continue
        if not _reaches(world, ship, q, t):
            q.why = f"{q.want} is out of a loaded drone's reach today"
            continue
        q.at, q.why = ship.id, None
        ship.dry_fe += q.fe  # it flies as part of the hull until it is set down
        ship.dry_ni += q.ni
        world.emit("rig_out", rig=q.id, ship=ship.id, to=q.want, moves=[["RING", ship.id, q.fe + q.ni]])
        return q.want
    return None


def post(world, rid):
    """5.28: is there a rig for a guard to stand by at this rock: one that works there, or one on
    the stand or on its way that is meant for it?"""
    return world.prock(rid).mass > 0 and any(
        q.at == rid if q.up else q.want == rid for q in (world.rigs or {}).values())


def beside(world, rid):
    """5.28: the guards at a rock, whose saws feed the rig there while nothing else wants them."""
    return [s for s in world.ships.values() if s.kind == "drone" and s.at == rid and s.task["do"] == "guard" and s.task["rock"] == rid and not s.cargo]


def feeding(world, ship):
    """5.28: is this guard's saw at work for the rig? An idle one is dark."""
    return ship.kind == "drone" and ship.task["do"] == "guard" and ship.at == ship.task["rock"] and any(not q.why for q in at(world, ship.at))


def gone_out(world, rid):
    """5.28: a rig meant for this rock has left RING: it stands there, or a drone has it aboard."""
    return any(q.at == rid if q.up else q.want == rid and q.at != "RING" for q in (world.rigs or {}).values())


def gang_t(world, guards=0, nerve=None):
    """The smallest gang, in tonnes landing together, whose spit outlasts a rig in sunlight with so many
    guards beside it. The spit goes to the drones first, evenly, until they run; every saw there bites
    till then. For reports: the rates of the fight, integrated."""
    f, r = world.k("FIGHT"), world.k("RIG")
    hull = f["hull_slag"] * 1000.0 / f["spit_permille"]  # gram-hours of soldiers that use one up
    share = 1.0 - (f["nerve"] if nerve is None else nerve) / HULL
    return sqrt(2.0 * f["saw_g_h"] * hull * ((guards + 1) * guards * share + r["hulls"])) / G_PER_T


def expected(world, rid):
    """5.28: a rig still being built for this rock. Its guard waits at RING for it."""
    return any(b["kind"] == "rig" and b.get("target") == rid for b in world.builds)


def unload(world, ship):
    """5.28: a guard back at RING with a chunk it never finished. The yard takes it as it is."""
    c, rock = ship.cutting, next(iter(ship.sawn or ()), ship.task["rock"])
    ship.cutting = ship.sawn = None
    g = {k: c[k] for k in ("slag", "fe", "ni")}
    if not any(g.values()):
        return
    world.chunks_cut += 1
    chunk = g | {"id": f"C{world.chunks_cut}", "rock": rock}
    world.yard.append(chunk)
    world.emit("chunk_delivered", ship=ship.id, chunk=chunk["id"], moves=[[ship.id, "yard", sum(g.values())]])


def stand_easy(world, ship):
    """5.28: nothing left to guard."""
    world.emit("guard_over", ship=ship.id, rock=ship.task["rock"])
    ship.task = {"do": "hold"}


def _reaches(world, ship, q, t):
    c = copy.copy(ship)
    c.cargo = c.cutting = None
    c.dry_fe, c.dry_ni = ship.dry_fe + q.fe, ship.dry_ni + q.ni
    lo, r2 = world.k("LOAD"), cfg.R_GIANT * cfg.R_GIANT
    end = t + lo["horizon_h"] * cfg.HOUR
    for frm, to in (("RING", q.want), (q.want, "RING")):
        c.x, c.y, c.vx, c.vy = world.body(frm).state(t)
        c.route, c.phase, c.phase_seen = 0.0, None, None
        while True:
            if c.prop <= 0 or (c.fuel is not None and c.fuel <= 0) or c.x * c.x + c.y * c.y < r2 or t >= end:
                return False
            if flight.step(c, world.body(to), t, cfg.DT, heavy_aware=True, guard=True)[0]:
                break
            t += cfg.DT
        c.dry_fe, c.dry_ni = ship.dry_fe, ship.dry_ni
    return c.prop >= lo["spare_ice_t"] * G_PER_T and (c.fuel is None or c.fuel >= lo["spare_d_kg"] * 1000)


def set_down(world, ship, q):
    """The drone has docked: at the rig's rock it is bolted on, at RING it goes back on the stand."""
    if ship.at != "RING" and (ship.at != q.want or world.prock(q.want).mass <= 0):
        return False
    ship.dry_fe -= q.fe
    ship.dry_ni -= q.ni
    q.at, q.up = ship.at, ship.at != "RING"
    if q.up:
        world.emit("rig_up", rig=q.id, ship=ship.id, rock=q.at, moves=[[ship.id, q.id, q.fe + q.ni]])
    return True


# -- at the rock, in the air, on the track
def step(world):
    dt, t = cfg.DT, world.t
    for k in sorted(world.rigs, key=lambda k: int(k[1:])):
        q = world.rigs[k]
        if q.up:
            _work(world, q)
        elif q.at != "RING" and q.at not in world.ships:  # went down with its drone, whose books hold the metal
            del world.rigs[k]
            world.emit("rig_lost", rig=q.id, cause=f"{q.at} was lost with it aboard")
    if (t + dt) % cfg.HOUR == 0:
        for k in sorted(world.rigs, key=lambda k: int(k[1:])):
            _sling(world, world.rigs[k])
    while world.sling and min(b["due"] for b in world.sling) <= t:
        b = min(world.sling, key=lambda b: b["due"])
        world.sling.remove(b)
        pile = world.track.setdefault(b["rig"], {"fe": 0, "ni": 0, "rock": b["rock"]})
        for m in METAL:
            pile[m] += b[m]
    for k in sorted(world.track):
        pile = world.track[k]
        g = pile["fe"] + pile["ni"]
        last = not any(b["rig"] == k for b in world.sling) and (
            k not in world.rigs or world.prock(world.rigs[k].at).mass <= 0 and not any(world.rigs[k].slugs.values()))
        if g >= world.k("RIG")["bundle_g"] or last:
            del world.track[k]
            if g <= 0:
                continue
            world.chunks_cut += 1
            c = {"slag": 0, "fe": pile["fe"], "ni": pile["ni"], "id": f"C{world.chunks_cut}", "rock": pile["rock"]}
            world.yard.append(c)
            world.emit("bundle_caught", rig=k, chunk=c["id"], t_=tonnes(g), ni_t=tonnes(c["ni"]),
                       moves=[["track", "yard", g]])


def busy(world, q):
    """Is this rig's saw on ants rather than on the rock?"""
    site = world.hive.sites.get(q.at) if world.fights is not None else None
    return site is not None and lit(world, q.at) and (
        site.grams("soldier") > 0 or not site.bored and site.grams("worker") > 0)


def _work(world, q):
    rock = world.prock(q.at)
    was = q.why
    q.why = ("the rock is spent" if rock.mass <= 0 else "in the giant's shadow" if not lit(world, q.at) else
             "its saw is on what lives there" if busy(world, q) else None)
    if q.why:
        if was != q.why and q.why == "the rock is spent":
            world.emit("rig_done", rig=q.id, rock=q.at)
        return
    r = world.k("RIG")
    step = r["saw_step"] + r.get("feed_step", 0) * sum(s.pace for s in beside(world, q.at)) // 4  # 5.28
    wreck = take(rock.debris, min(step, rock.debris["fe"] + rock.debris["ni"]), METAL)  # what lies on top goes first
    for m in METAL:
        q.slugs[m] += wreck[m]
    got, _ = rock.cut(min(step - wreck["fe"] - wreck["ni"], rock.mass))
    rock.debris["slag"] += got["slag"]
    for m in METAL:
        q.slugs[m] += got[m]
    rock.emptied()
    if rock.mass <= 0:
        world.emit("rock_spent", rock=rock.id)


def _sling(world, q):
    g = q.slugs["fe"] + q.slugs["ni"]
    if not q.up or g <= 0:
        return
    world.sling.append({"rig": q.id, "rock": q.at, **q.slugs, "due": world.t + flight_h(world, q.at) * cfg.HOUR})
    for m in METAL:
        q.slung[m] += q.slugs[m]
        q.slugs[m] = 0


def break_up(world, q):
    """Its hull is gone. Everything of it stays on the rock, the last slugs too; what it threw is still coming."""
    d = world.prock(q.at).debris
    metal = q.fe + q.ni + q.slugs["fe"] + q.slugs["ni"]
    d["fe"] += q.fe + q.slugs["fe"]
    d["ni"] += q.ni + q.slugs["ni"]
    del world.rigs[q.id]
    world.emit("rig_lost", rig=q.id, cause=f"its hull gave out at {q.at}", moves=[[q.id, f"{q.at}:debris", metal]])


def day(world, rid):
    """What a rig would sling from this rock in a day, in grams of nickel, and the share of a day
    the rock is in sunlight. For reports: exact rails, the rock's own mix, no ants."""
    rock = world.prock(rid)
    n, rail = 120, rock.rail
    on = sum(1 for i in range(n) if sunlit(*rail.pos(world.t + rail.period * i / n)))
    whole = sum(rock.pool.values())
    ni = rock.pool["ni"] * world.k("RIG")["saw_step"] * cfg.STEPS_PER_H * 24 // whole if whole else 0
    return ni * on // n, on / n

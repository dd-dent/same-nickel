"""Rules 5.24, teeth and saws: what happens when ants and a drone want the same rock.

{state:intensity|braced[0.7]|plain[0.7]|} Ambi, 2026-12-25: "the bet is u committed enough soldiers
to take rock". docs/v5-fight-plan.md has the sums behind the numbers in cfg.FIGHT.

Soldiers standing at a rock spit slag from the site's pellet pile at any ship docked there, and
its hull wears. A drone goes on cutting under fire and breaks off when its hull is down to its
nerve, half unless its order says otherwise. A drone ordered with nerve[x] turns its saw on the
ants instead: soldiers first, then workers who haven't got into the rock. While such a drone
stands there nobody bores. Workers at a rock that is bored, and at NEST, are inside it and safe.
A drone that breaks off flies home and RING mends it. One that stands until its hull is gone is a
wreck: its metal, its chunk and all the slag spat stay on the rock as debris, on the books and
inedible (food is a later rules version). Its ice and deuterium are lost with it.

No dice. Neither side is told the other's numbers; that is where the bet is. Whole grams and
whole hull points only, every physics step, so a fight replays bit for bit.
"""

from . import cfg, rig
from .mass import take, tonnes, total

HULL = rig.HULL  # a whole hull, in points
BODY = ("fe", "ni", "ice")
DEBRIS = ("slag", "fe", "ni", "ice")
QUIET_H = 2  # hours without a bite or a shot, both still there, before a fight counts as over


def armed(world):
    """Do hulls wear in this world? Only from 5.24, and only where there are ants."""
    return world.since("5.24") and world.hive is not None


def line_of(world, ship):
    """The hull at which this ship breaks off."""
    return ship.task.get("nerve", world.k("FIGHT")["nerve"])


def prey(site):
    """Grams of ants a saw can reach at a site: soldiers, and workers not yet in the rock."""
    return site.grams("soldier") + (0 if site.bored else site.grams("worker"))


def fighting(world, ship):
    """Is this drone, docked at a rock, turning its saw on ants rather than on the rock?"""
    task = ship.task  # a guard (5.28) is there for nothing else
    if ship.kind != "drone" or not (task["do"] == "guard" or task["do"] == "haul" and "nerve" in task) or ship.at != task["rock"]:
        return False
    site = world.hive.sites.get(ship.at)
    return site is not None and prey(site) > 0


def pinned(world, sid):
    """Nobody bores under a saw that is after them."""
    if any(rig.busy(world, q) for q in rig.at(world, sid)):  # 5.27
        return True
    return world.probe and any(s.at == sid and fighting(world, s) for s in world.ships.values())


def step(world):
    """One physics step of every fight in the field."""
    hive, there = world.hive, {}
    for sid in sorted(world.ships):
        s = world.ships[sid]
        if s.at in hive.sites and not s.cargo:  # a drone with its chunk free is already leaving
            there.setdefault(s.at, []).append(s)
    for q in (world.rigs or {}).values():  # 5.27
        if q.up and q.at in hive.sites:
            there.setdefault(q.at, [])
    if not there and not world.fights:
        return
    f = world.k("FIGHT")
    for rid in sorted(there):
        _exchange(world, f, rid, hive.sites[rid], there[rid])
    for rid in sorted(world.fights):
        rec = world.fights[rid]
        still = [s for s in rec["ships"] if s in world.ships and world.ships[s].at == rid]
        rigs = rig.at(world, rid)
        idle = hive.sites[rid].grams("soldier") == 0 and not any(fighting(world, world.ships[s]) for s in still) \
            and not any(rig.busy(world, q) for q in rigs)
        still = still or rigs
        if not still or idle or world.t - rec["last"] >= QUIET_H * cfg.HOUR:
            _over(world, rid, rec, bool(still))


def _exchange(world, f, rid, site, ships):
    soldiers = site.grams("soldier")
    rigs = rig.at(world, rid)  # 5.27: bolted down, so they can wait: the spit goes to what may fly off first
    shot = min(soldiers * f["spit_permille"] // (1000 * cfg.STEPS_PER_H), total(site.pellets))
    saws = [s for s in ships if fighting(world, s)]
    bite = sum(f["saw_g_h"] * s.pace // (4 * cfg.STEPS_PER_H) for s in saws)
    grind = [q for q in rigs if rig.busy(world, q)]
    bite += sum(f["saw_g_h"] // cfg.STEPS_PER_H for _ in grind)
    bite = min(bite, prey(site))
    if shot <= 0 and bite <= 0:
        return
    rec = world.fights.get(rid)
    if rec is None:
        rec = world.fights[rid] = {"t0": world.t, "last": world.t, "ships": [], "hulls": {}, "shot": 0, "soldier": 0, "worker": 0,
                                   "ended": None}
    rec["last"] = world.t
    rock = world.prock(rid)
    for s in ships:
        if s.id not in rec["ships"]:
            rec["ships"].append(s.id)
        if shot > 0 and s.id not in rec["hulls"]:
            rec["hulls"][s.id] = s.hull
            world.emit("under_fire", ship=s.id, rock=rid)
    if shot > 0:
        for k, g in take(site.pellets, shot).items():
            rock.debris[k] += g
        rec["shot"] += shot
    if bite > 0:
        for caste in ("soldier", "worker"):
            g = min(bite, site.grams(caste))
            if g > 0:
                for k, v in take(site.castes[caste], g, BODY).items():
                    rock.debris[k] += v
                rec[caste] += g
                world.hive.slain[caste] += g
                bite -= g
        if soldiers > 0 and site.grams("soldier") == 0:
            rec["ended"] = "your last soldier there fell"
            world.emit("rock_quiet", rock=rid, ships=",".join(s.id for s in [*saws, *grind]))
        left, line = site.grams("soldier"), (world.hive.weights.get("march") or {}).get(rid, {}).get("back", 0)
        if 0 < left <= line and rec["soldier"] and world.hive.turn_back(world, rid):  # 5.25
            rec["ended"] = "the last of your soldiers there turned back"
            world.emit("rock_quiet", rock=rid, ships=",".join(s.id for s in [*saws, *grind]))
    if shot > 0 and not ships:
        for q in rigs:
            if q.id not in rec["hulls"]:
                rec["hulls"][q.id] = q.hull
                world.emit("rig_under_fire", rig=q.id, rock=rid)
            q.hull -= shot * HULL // (f["hull_slag"] * len(rigs))
            if q.hull <= 0:
                rec["ended"] = "it broke up, and what is left of it lies on the rock"
                rig.break_up(world, q)
    if shot > 0:
        for s in ships:  # the fire is spread over whoever is there
            s.hull -= shot * HULL // (f["hull_slag"] * len(ships))
            if s.hull <= 0:
                rec["ended"] = "it broke up, and what is left of it lies on the rock"
                _wreck(world, s, rock)
            elif s.hull <= line_of(world, s):
                rec["ended"] = "it broke off and ran"
                _break_off(world, s, rock, site)


def note(ship, rid, place, grams):
    """5.24: remember where each gram under the saw came from, so a drive-off can put it back there."""
    if ship.hull is None or not any(grams.values()):
        return
    if ship.sawn is None:
        ship.sawn = {}
    book = ship.sawn.setdefault(rid, {}).setdefault(place, {})
    for k, g in grams.items():
        book[k] = book.get(k, 0) + g


def _drop(world, ship, rock, site):
    """What was cut here isn't free yet, so it stays, each gram where the saw found it. What was
    cut at another rock and carried here is aboard, and stays aboard."""
    book = (ship.sawn or {}).pop(rock.id, None)
    if book is None:
        return
    for place, grams in sorted(book.items()):
        if place == "bank":
            world.hive.bank += grams["ni"]
        elif place == "foul":
            site.foul += grams["slag"]
        else:
            to = {"larder": site.larder, "cache": rock.cache, "pool": rock.pool,
                  "debris": rock.debris}[place]
            if place == "cache" and total(grams) > rock.room:  # someone filled or finished the hollow meanwhile
                to = rock.pool
            for k, g in grams.items():
                to[k] += g
            if place in ("cache", "pool"):
                world.rock_cut[rock.id] -= sum(grams.values())
        for k, g in grams.items():
            ship.cutting[k] -= g
    if not ship.sawn:
        ship.cutting = ship.sawn = None
        return
    left = {p: [b[p] for b in ship.sawn.values() if p in b] for p in ("larder", "bank", "foul", "cache", "debris")}
    grams = {p: sum(sum(g.values()) for g in left[p]) for p in left}
    tally = {"packed": grams["larder"] + grams["bank"] + grams["cache"] + grams["debris"], "salvage": grams["debris"],
             "lifted": grams["larder"] + grams["bank"] + grams["foul"], "lifted_slag": grams["foul"],
             "lifted_ni": sum(g.get("ni", 0) for p in ("larder", "bank") for g in left[p])}
    for k, g in tally.items():
        ship.cutting.pop(k, None)
        if g:
            ship.cutting[k] = g


def _break_off(world, ship, rock, site):
    _drop(world, ship, rock, site)
    came = world.fights[rock.id]["hulls"][ship.id]  # it may have come with a hull already worn
    world.emit("driven_off", ship=ship.id, rock=rock.id, hull_pct=ship.hull * 100 // HULL, wear=came - ship.hull)
    task = ship.task
    if task["do"] == "haul" and task.get("then"):  # its next rock now, this one last
        rocks = [*task["then"], task["rock"]]
        ship.task = dict(task, rock=rocks[0], then=rocks[1:])
    world._depart(ship, "RING", world.t)


def _wreck(world, ship, rock):
    _drop(world, ship, rock, world.hive.sites[rock.id])
    metal, aboard = ship.dry, ship.cutting
    if aboard:  # cut elsewhere and carried here
        for k in ("slag", "fe", "ni"):
            rock.debris[k] += aboard[k]
        metal += sum(aboard[k] for k in ("slag", "fe", "ni"))
        ship.cutting = ship.sawn = None
    rock.debris["fe"] += ship.dry_fe
    rock.debris["ni"] += ship.dry_ni
    ship.dry_fe = ship.dry_ni = 0
    ship.hull = 0
    world.lost.append(world.ships.pop(ship.id))
    world.emit("lost", ship=ship.id, cause=f"its hull gave out at {rock.id}",
               moves=[[ship.id, f"{rock.id}:debris", metal], [ship.id, "space", ship.prop + (ship.fuel or 0)]])


def _over(world, rid, rec, still):
    """Tell the hive how it went. The probe was told ship by ship."""
    del world.fights[rid]
    end = rec["ended"] or ("it left on its own" if not still else
                           "your soldiers there have nothing left to spit" if world.hive.sites[rid].grams("soldier") else
                           "your soldiers had left the rock" if rec["shot"] else "nobody was left outside the rock")
    world.emit("fought", at=rid, hours=(rec["last"] - rec["t0"]) / cfg.HOUR + cfg.DT / cfg.HOUR,
               soldiers_lost_t=tonnes(rec["soldier"]), workers_lost_t=tonnes(rec["worker"]),
               slag_spat_t=tonnes(rec["shot"]), end=end,
               moves=[[rid, f"{rid}:debris", rec["shot"] + rec["soldier"] + rec["worker"]]])


def mend(world, ship):
    """At RING: a worn hull is made good, so much an hour, while the tanks fill."""
    ship.hull = min(HULL, ship.hull + HULL // (world.k("FIGHT")["mend_h"] * cfg.STEPS_PER_H))

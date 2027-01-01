"""What a seat is shown and how its reply is read.

Changes here are free (no rules bump): tapes store the parsed orders, so
a replay never re-reads a reply. Show the shape you want; minds copy it.
"""

import re

from . import cfg, fight, rig
from .flight import blocked, brachistochrone_h
from . import forecast
from .furnace import HEAT, IDLE, SPIN, STRATIFY
from .hive import hive_event
from . import senses
from .mass import G_PER_T
from .system import sunlit

G = 9.80665
FLIGHT = {"burn", "coast", "turnover", "depart", "arrive", "cutting"}
CREW = {"grievance", "slowdown", "back_to_work", "stood_down", "refusal", "refusal_over"}  # 5.9: the crews' truth; the probe hears the foreman
# never trimmed from the since branch, however busy the day was
# one word per build stage in the since log (seats read "cast" and "casting" as the same thing)
STAGE_WORD = {"casting": "build_paid_casting", "cast": "build_cast_assembling", "assembled": "build_done"}
NOTABLE = {"lost", "under_fire", "driven_off", "rock_quiet", "tanks_dry", "short_load", "rock_spent", "target_reached", "assembled", "froze",
           "guard_over", "rig_out", "rig_up", "rig_under_fire", "rig_lost", "rig_done"}


def _t(grams):
    return f"{grams / G_PER_T:,.1f} t"


def _km(m):
    return f"{m / 1000.0:,.0f} km"


def _h(s):
    return f"{s / cfg.HOUR:.1f} h"


def next_shadow(world):
    """Seconds until the station's next dusk and the length of that shadow."""
    t, rail = world.t, world.station
    lit = sunlit(*rail.pos(t))
    step = 60.0
    k = 0.0
    while sunlit(*rail.pos(t + k)) == lit and k < rail.period:
        k += step
    if not lit:  # in shadow now: k is time to dawn
        return 0.0, k
    j = k
    while not sunlit(*rail.pos(t + j)) and j < rail.period * 2:
        j += step
    return k, j - k


def _laden_g(chunk_t):
    d = cfg.DRONE
    m = (d["dry_fe"] + d["dry_ni"] + d["tank"] + chunk_t * G_PER_T) / 1000.0
    return min(d["thrust"] / m, d["a_cap"]) / G


def _pull_g(r):
    return cfg.GM / (r * r) / G


def rouse_start(world):
    """When the rouse being reported on began. A match can end mid-rouse;
    the closing report then covers only the part of that rouse that ran."""
    day = cfg.ROUSE_H * cfg.HOUR
    k = int(world.t // day)
    if world.t == k * day:
        k -= 1
    return k * day


def trip_estimate(world, rid, t=None):
    """Rough flip-and-burn hours out empty and back loaded, and if the giant is in the way,
    now or (round 18: "standing orders follow a rock to the far side silently") at time t."""
    t = world.t if t is None else t
    a = world.station.pos(t)
    b = world.prock(rid).rail.pos(t)
    d = world.dist(a, b)
    out = brachistochrone_h(d, cfg.DRONE["a_cap"] * 0.5)
    m = (cfg.DRONE["dry_fe"] + cfg.DRONE["dry_ni"] + cfg.DEFAULT_CHUNK + cfg.DRONE["tank"] // 2) / 1000.0
    back = brachistochrone_h(d, cfg.DRONE["thrust"] / m * 0.5)
    far = blocked(a[0], a[1], b[0], b[1])
    if far:
        out, back = out * 1.6, back * 1.6
    return d, out, back, far


def order_words(task):
    """A standing order as the seat would write it."""
    if task["do"] == "tug":  # 5.8
        return f"tug {task['rock']} r[{task['r'] / 1000:.0f}]"
    if task["do"] == "rest" and task.get("then"):  # 5.10
        return f"rest, then {order_words(task['then'])}"
    if task["do"] == "guard":  # 5.28
        return f"guard {task['rock']}" + (f" nerve[{task['nerve'] / fight.HULL:g}]" if "nerve" in task else "")
    if task["do"] != "haul":
        return task["do"]
    bits = [f"haul {task['rock']}"] + [f"then {r}" for r in task.get("then", ())]
    if "chunk" in task:
        bits.append(f"chunk[{task['chunk'] / G_PER_T:g}]")
    if task.get("cruise"):
        bits.append(f"cruise[{task['cruise'] / 1000:g}]")
    if task.get("pay"):  # 5.21
        bits.append(f"pay[{task['pay'] / 1000:g}]")
    if "nerve" in task:  # 5.24
        bits.append(f"nerve[{task['nerve'] / fight.HULL:g}]")
    return " ".join(bits)


def _fired_on(world):
    """5.24: has anything ever spat at a ship of ours?"""
    return any(e["kind"] == "under_fire" for e in world.events)


def _fire_words(world, e):
    """5.24: what a drive-off says about whoever did it, and what standing up to them would take.
    Read off the hull and the clock, as the crew could: it is what stood there then, no more."""
    f = world.k("FIGHT")
    t0 = max((x["t"] for x in world.events if x["kind"] == "under_fire" and x["ship"] == e["ship"]
              and x["rock"] == e["rock"] and x["t"] <= e["t"]), default=e["t"])
    mates = len({x["ship"] for x in world.events if x["kind"] in ("under_fire", "driven_off")
                 and x["rock"] == e["rock"] and t0 <= x["t"] <= e["t"]})
    hours = (e["t"] - t0 + cfg.DT) / cfg.HOUR
    per_t = f["spit_permille"] / 1000 * G_PER_T / f["hull_slag"]  # hulls an hour that a tonne of them wears away
    saw = f["saw_g_h"] / G_PER_T
    s = e["wear"] / fight.HULL * mates / hours / per_t
    left = {n: 1 - per_t * s * s / (2 * saw * n * n) for n in (1, 2)}  # of each hull, once n saws are through them
    who = world.ships.get(e["ship"])  # round 29: a guard was shown the order for a hauler
    verb = "guard" if who and "guard" in (who.task["do"], (who.task.get("then") or {}).get("do") if who.task["do"] == "rest" else None) and rig.post(world, e["rock"]) else "haul"
    eg = f"{verb} {e['rock']} nerve[0], the share of its hull at which it runs, 0 to 0.9"
    ends = (f"one whole drone told to stand ({eg}) would clear them with about {left[1] * 100:.0f}% of its hull left"
            if left[1] > 0 else
            f"one drone told to stand ({eg}) would be wrecked first" + (
                f", two together would clear them with about {left[2] * 100:.0f}% left each" if left[2] > 0 else ", and so would two"))
    return (f"something there spat slag at it, by the wear about {s:.0f} t of them; a saw turned on them gets through "
            f"{saw:g} t an hour, so if no more have come {ends}")


def _backup(world, task):
    """5.3: the first backup rock on a haul that still has rock in it, else None."""
    return next((r for r in task.get("then", ()) if world.prock(r).mass > 0), None)


def build_words(b):
    """A queued build as the seat would write it."""
    if "target" in b:
        return f"{b['kind']} {b['target']}"
    if "task" in b:
        return f"{b['kind']} {order_words(b['task'])}"
    return b["kind"]


def ship_line(world, s):
    task = s.task
    order = order_words(task)
    if task["do"] == "hold":  # round 7b: EMBER held at a rock meaning RING; say where it holds
        order += f" (at {s.at})" if s.at is not None else " (where it stops)"
    cargo = f"|cargo {_t(s.cargo_mass)}" if s.cargo else ""
    if rig.aboard(world, s):  # 5.27
        q = rig.aboard(world, s)
        cargo += f"|{q.id} aboard, {_t(q.fe + q.ni)}, for {q.want}: it bolts it on there, then takes up its order"
    if s.at is not None:
        doing = f"at {s.at}"
        if task["do"] == "haul" and world.prock(task["rock"]).mass <= 0:
            nxt = _backup(world, task)
            doing += (f"|{task['rock']} is spent, on to {nxt}" if nxt
                      else f"|idle: {task['rock']} is spent")
        if task["do"] == "guard":  # 5.28
            doing += "|" + _guard_words(world, s)
        if s.kind == "tug" and s.at in world.probe_rocks():
            doing += "|" + _tug_words(world, s)
        cutting_here = task["do"] == "haul" and s.at == task["rock"]
        if s.cutting and not cutting_here:  # round 19: "cutting 55 t so far" at RING read as a stale line
            doing += f"|part-cut {_t(sum(s.cutting[k] for k in ('slag', 'fe', 'ni')))} aboard: " + (
                "it comes home when the drone does" if task["do"] == "guard" else
                "it rides along, isn't unloaded at RING, and the next cut tops it up to the chunk")
        elif s.cutting:
            doing += f"|cutting {_t(sum(s.cutting[k] for k in ('slag', 'fe', 'ni')))} so far"
            if "cap" in s.cutting:  # 5.18: the crew's own load, sized to what the tanks bring home
                doing += f" of the {_t(s.cutting['cap'])} the crew will carry home"
        if world.fights is not None and fight.fighting(world, s):  # 5.24
            doing += "|its saw is on what lives there, not on the rock"
        if s.cutting and s.at in world.probe_rocks():  # the rock under the saw, even after a mid-cut re-task
            doing += f"|{s.at} has {_t(world.prock(s.at).mass)} left"
    else:
        rail = world.body(s.dest)
        tx, ty, tvx, tvy = rail.state(world.t)
        dx, dy = s.x - tx, s.y - ty
        dvx, dvy = s.vx - tvx, s.vy - tvy
        d = (dx * dx + dy * dy) ** 0.5
        v = (dvx * dvx + dvy * dvy) ** 0.5
        doing = (f"adrift, was bound for {s.dest}" if _adrift(s) else f"{s.phase or 'burn'} → {s.dest}") + f"|d {_km(d)}|v {v / 1000:.1f} km/s"
        ahead = _ahead(world, s)
        if ahead:
            doing += f"|docks in {ahead[0]:.1f} h" + (f" with {ahead[1] / 1000:,.0f} kg of D" if ahead[1] is not None else "")
        elif s.kind == "drone":
            doing += ("|dry tanks: it can't steer or brake, and no order reaches its torch, so don't count on it to dock again"
                       + (". While it drifts it isn't lost, so the spare stays in its crate" if world.spare else "") if _adrift(s) else
                      f"|won't dock on what it carries within {forecast.TRIP_MAX_H} h")
        if s.route:
            doing += "|round the giant " + ("prograde" if s.route > 0 else "retrograde")
    fuel = ""
    if s.fuel is not None:  # 5.4
        waits = s.at == "RING" and s.fuel < cfg.D_RESERVE
        fuel = f"|D {int(s.fuel // 1000) if waits else s.fuel / 1000:,.0f}/{cfg.D_TANK / 1000:,.0f} kg"  # round 29: "D 250, waits for 250"
        if s.dry_fuel and s.at is None:
            fuel += ", dry: ballistic"
        elif s.at == "RING" and s.fuel < cfg.D_RESERVE and task["do"] in ("haul", "guard"):
            fuel += f", waits for {cfg.D_RESERVE / 1000:,.0f} kg to leave" + _floor_wait(world, s)
    if s.hull is not None and s.hull == fight.HULL and _fired_on(world):  # 5.24
        fuel += "|hull whole"
    elif s.hull is not None and s.hull < fight.HULL:
        left = -(-(fight.HULL - s.hull) * world.k("FIGHT")["mend_h"] // fight.HULL)
        fuel += f"|hull {s.hull * 100 // fight.HULL}%" + (f", mending, whole in about {left} h" if s.at == "RING" else "")
    crew = f"|foreman: {foreman_words(world, s)}" if s.heard is not None else ""
    if s.shift is not None and task.get("pay") and world.since("5.21"):
        mo = world.k("MORALE")
        on = (world.t - s.shift) / cfg.HOUR
        off = mo["tired_per_h"] * min(task["pay"], mo["wage_kg"] * 1000) // (mo["wage_kg"] * 1000)
        crew += (f"|paid {task['pay'] / 1000:g} kg Ni an hour past {mo['shift_h']} h, buys off {off} of "
                 f"{mo['tired_per_h']} wear" + (" (paying now)" if on > mo["shift_h"] else ""))
    if s.shift is not None and s.pace < 4 and not s.out:  # round 19: a work-to-rule at 107 h went unnamed
        crew += (f"|crew working to rule: the saw at {s.pace}/4 pace, chunks of "
                 f"{_t(world.k('CHUNK_MAX') * s.pace // 4)} at most, until rest")
    return (f"&status:{s.id}|{doing}|prop {_t(s.prop)}/{_t(s.tank)}{fuel}{cargo}{crew}|"
            f"standing: {order}|{_cruise_words(world, s)}" + (f"{_cap_words(world, s)}|" if _cap_words(world, s) else ""))


def _cap_words(world, s, task=None):
    """5.29: a cap ordered for a drone in flight, or taken off one, waits for its next leg. Say so, or a seat is
    left guessing; most of all one that calls a slow drone home and hopes it hurries."""
    cap = float((task or s.task).get("cruise", 0.0))
    if not world.since("5.29") or s.at is not None or s.kind != "drone" or cap == s.cruise or _adrift(s):
        return ""
    return ((f"cruise[{cap / 1000:g}]" if cap else "full drive") + " starts when it next leaves a dock; until it docks it flies "
            + (f"under the cruise[{s.cruise / 1000:g}] it left with" if s.cruise else "without a cap, as it left"))


def order_notes(world, orders):
    """What the table says back to a reply it takes: orders that don't do at once what they seem to. With the hour,
    since on a full table the rouse has run by the time it is read."""
    out = []
    for sid, task in sorted(orders.get("tasks", {}).items()):
        if sid in world.ships:
            words = _cap_words(world, world.ships[sid], task)
            if words:
                out.append(f"&status:{sid}|in flight at h{world.t / cfg.HOUR:.0f}|{words}|")
    return out


def _guard_words(world, s):
    """5.28: what a guard is doing, or what it waits for."""
    rid = s.task["rock"]
    here = rig.at(world, rid)
    if s.at == rid and here:
        q = here[0]
        return f"stands by {q.id}, " + ("its saw on what lives there" if world.fights is not None and fight.fighting(world, s) else
                                       f"its saw idle: {q.why}" if q.why else "its saw feeding it")
    if s.at == "RING" and rig.expected(world, rid) and not rig.post(world, rid):
        return f"waits for the rig that is being built for {rid}, and takes it out"
    q = next((q for q in world.rigs.values() if q.at == "RING" and q.want == rid), None)
    if s.at == "RING" and q:
        return f"takes {q.id} out to {rid}" + (f", but {q.why}" if q.why else "")
    return f"on its way to stand by the rig at {rid}" if rig.post(world, rid) else f"no rig at {rid} to guard"


def _adrift(s):
    return s.at is None and (s.prop <= 0 or (s.fuel is not None and s.fuel <= 0))


def _ahead(world, s):
    """A drone in flight, flown on to its dock: (hours, D aboard then), or None."""
    return None if s.at is not None or _adrift(s) else forecast.leg_left(world, s)


def _floor_wait(world, s):
    """How long a docked drone waits for the launch floor, by the engine's own order at the pump:
    drones fill in id order, each to the brim, and one with an order to fly leaves at the floor."""
    made = len(world.columns) * cfg.COLUMN_G_PER_H
    need = cfg.D_RESERVE - s.fuel - world.stock["d"]
    first = []
    for sid in sorted(world.ships):
        x = world.ships[sid]
        if sid == s.id:
            break
        if x.at == "RING" and x.fuel is not None:
            brim = cfg.D_RESERVE if x.task["do"] in ("haul", "tug", "guard") else cfg.D_TANK
            if x.fuel < brim:
                need += brim - x.fuel
                first.append(sid)
    if need <= 0:
        return ""
    return ((f", ≈{need / made:,.0f} h at the columns' rate" if made else ", and no column makes any")
            + (f" ({', '.join(first)} drink{'s' if len(first) == 1 else ''} first)" if first else ""))


def _trip_words(world, rid, cruise=0.0, chunk=None):
    """Round 22's most asked figure: what a round trip burns. Flown ahead from RING now."""
    r = forecast.round_trip(world, rid, cruise, chunk)
    if r is None:
        return None, f"no way home on one tank within {forecast.TRIP_MAX_H} h"
    return r, (f"≈{r['out_h']:.1f} h out, {r['back_h']:.1f} h back"
               + (f", ≈{r['d_kg']:,.0f} kg of D" if world.since("5.4") else ""))


def _cruise_words(world, s):
    """Round 18: seven seats asked what a cruise costs in hours. A rough empty leg to the
    ordered rock at today's range: accelerate to the cap, coast, brake, against flip-and-burn."""
    task = s.task
    if task["do"] != "haul" or not task.get("cruise") or s.kind != "drone":
        return ""
    if _adrift(s) or world.prock(task["rock"]).mass <= 0:
        return ""
    v = task["cruise"]
    d, full, _, far = trip_estimate(world, task["rock"])
    a = cfg.DRONE["a_cap"] * 0.5
    if v * v / a >= d:  # never reaches the cap: the cruise doesn't bind on this leg
        return f"cruise[{v / 1000:g}] doesn't bind at today's range ({_km(d)})|"
    _, slow = _trip_words(world, task["rock"], v, task.get("chunk"))
    _, fast = _trip_words(world, task["rock"], 0.0, task.get("chunk"))
    return f"a round trip from RING to {task['rock']} now ({_km(d)}): cruise[{v / 1000:g}] {slow}; full drive {fast}|"


def foreman_words(world, s):
    """5.9: what the foreman at RING says of a crew: their mood when last docked,
    rounded up. Never the crew's own number, and never fresher than that dock."""
    m, h = s.heard
    if m >= 900:
        mood = "crew in good heart"
    elif m >= 700:
        mood = "crew grumbling, nothing in it"
    elif m >= 500:
        mood = "crew sore, still working"
    else:
        mood = "crew slow on the saw"
    ago = int(world.t / cfg.HOUR) - h
    out = mood + (f", as of {ago} h ago" if ago > 1 else "")
    if s.shift is not None:  # 5.10: the station logs dockings; how long a shift has run is a fact
        mo = world.k("MORALE")
        if s.out:  # a crew that won't fly is no secret, whatever the foreman says
            return "crew won't fly: they sit at RING until rested"
        if s.at == "RING" and s.stood:
            done = min(s.stood * cfg.DT / cfg.HOUR, mo["stand_h"])
            leaving = s.task["do"] in ("haul", "tug", "guard") and done < mo["stand_h"]
            out += (f"; docked {done:.1f} h: its order flies it as soon as it's fuelled"
                    + (" and its hull mended" if s.hull is not None and s.hull < fight.HULL else "") + ", stood down or not" if leaving else
                    f"; standing down {done:.1f} of {mo['stand_h']} h" if done < mo["stand_h"]
                    else "; stood down, fresh shift")
        else:
            on = (world.t - s.shift) / cfg.HOUR
            # round 20: three seats couldn't tell whether `rest then haul` had stood the crew down
            out += f"; on shift {on:.0f} h (since h{s.shift / cfg.HOUR:.0f})" + (f", past {mo['shift_h']} h it wears them" if on > mo["shift_h"] * 0.75 else "")
    return out


def _tug_words(world, s):
    """5.8: where a tug has its rock, where it is taking it, and what that costs."""
    rock = world.prock(s.at)
    r = rock.rail.radius
    bits = [f"{s.at} at r {_km(r)}", f"slag left {_t(rock.pool['slag'])}"]
    if s.task["do"] == "tug" and s.task["rock"] == s.at:
        want = s.task["r"]
        m = (rock.mass + s.dry + s.prop + (s.fuel or 0)) / 1000.0
        thrust = cfg.TUG_G_PER_STEP / 1000.0 / cfg.DT * cfg.TUG["ve"]
        rate = 2.0 * thrust / m / rock.rail.n  # m/s of radius while driving
        need = abs(want - r)
        burn_h = need / rate / cfg.HOUR
        slag = burn_h * cfg.HOUR / cfg.DT * cfg.TUG_G_PER_STEP
        bits.append(f"to r {_km(want)}: about {burn_h:,.0f} h of sunlit driving, "
                    f"{_t(slag)} of slag" + (" (more than it has: it stops when the slag does; "
                                             "a tug never throws metal)" if slag > rock.pool["slag"] else ""))
    if s.phase in ("shadow", "no slag", "done"):
        bits.append({"shadow": "driver idle in shadow", "no slag": "stopped: no slag left",
                     "done": "there"}[s.phase])
    return "|".join(bits)


def _build_left(world, b):
    """Seconds of work left on one build: all of it while waiting, the rest once it has started."""
    spec = world.k("BUILDS")[b["kind"]]
    if b["stage"] == "wait":
        return (spec["cast_h"] + spec["assemble_h"]) * cfg.HOUR
    return b["left"] + (spec["assemble_h"] * cfg.HOUR if b["stage"] == "cast" else 0)


def _build_done(world, more=()):
    """Seconds until each queued build stands if the metal is always there: `slots` at a time,
    in line order, a slot build opening its line as it lands. In the builds' own order."""
    builds = [*world.builds, *more]
    left = [_build_left(world, b) for b in builds]
    order = sorted(range(len(left)), key=lambda i: builds[i]["stage"] == "wait")  # what is under way keeps its slot
    done, busy, slots, t, nxt = [0.0] * len(left), {}, world.slots, 0.0, 0
    if any(world.bare_hub(b) for b in world.builds):
        return _build_done_530(world, builds, left)
    while nxt < len(left) or busy:
        while nxt < len(left) and len(busy) < slots:
            busy[order[nxt]] = t + left[order[nxt]]
            nxt += 1
        i = min(busy, key=lambda k: (busy[k], k))
        t = done[i] = busy.pop(i)
        if builds[i]["kind"] == "slot":
            slots += 1
    return done


def _build_done_530(world, builds, left):
    """The same with a scoop or loop in line whose furnace has yet to stand: passed over until it does."""
    done, busy, slots, t = [0.0] * len(left), {}, world.slots, 0.0
    wait, stand = sorted(range(len(left)), key=lambda i: builds[i]["stage"] == "wait"), len(world.furnaces)
    while wait or busy:
        for i in [i for i in wait if not world.bare_hub(builds[i]) or int(builds[i]["target"][1:]) <= stand]:
            if len(busy) < slots:
                busy[i] = t + left[i]
                wait.remove(i)
        if not busy:  # an orphan: `drop_orphans` leaves none, a report must not hang on one
            break
        i = min(busy, key=lambda k: (busy[k], k))
        t = done[i] = busy.pop(i)
        slots += builds[i]["kind"] == "slot"
        stand += builds[i]["kind"] == "furnace"
    return done


def _column_h(world):
    """Hours until a column ordered now would stand: the line ahead of it, then its own build.
    Round 22: "in about 9 h" came too late, with a column 36 h and a furnace away."""
    if any(world.bare_hub(b) for b in world.builds):  # 5.30: it may go past those
        return _build_done(world, [{"kind": "column", "stage": "wait", "left": 0.0}])[-1] / cfg.HOUR
    spec = world.k("BUILDS")["column"]
    slots = world.slots + sum(1 for b in world.builds if b["kind"] == "slot")
    done = sorted(_build_done(world))
    free = done[-slots] if len(done) >= slots else 0.0
    return free / cfg.HOUR + spec["cast_h"] + spec["assemble_h"]


def _fills(world):
    """Grams of D the stock owes: (to drones still being built, to drones and tugs docked at RING and not full yet).
    Round 29: a new drone at 180 of 400 kg was in neither the queue nor the draw, and "about 58 h" was under 24."""
    return (sum(cfg.D_TANK for b in world.builds if b["kind"] == "drone"),
            sum(cfg.D_TANK - s.fuel for s in world.ships.values() if s.at == "RING" and s.fuel is not None))


def _d_line(world, psnap=None):
    """5.4: the torch's fuel: stock at RING, what the columns send up, what a full-thrust hour costs."""
    made = len(world.columns) * cfg.COLUMN_G_PER_H / 1000
    burn = cfg.DRONE["thrust"] / cfg.DRONE["ve"] * 3600 * cfg.D_PER_ICE_G
    cols = (f"{len(world.columns)} column{' sends' if len(world.columns) == 1 else 's send'} up {made:,.2f} kg/h"
            if world.columns else "no column yet: what you burn is gone")
    line = (f"&status:deuterium|stock {world.stock['d'] / 1000:,.0f} kg|{cols}|"
            f"a full-thrust hour burns {burn:,.1f} kg; coasting burns none|")
    # rounds 5 and 6: every probe seat met the D wall unwarned. The wall is the launch floor:
    # say what is aboard, what the burn has been, and how long the columns take to fill one floor
    aboard = sum(s.fuel or 0 for s in world.ships.values())
    hours = world.t / cfg.HOUR
    burned = sum(s.d_burned for s in list(world.ships.values()) + world.lost)
    floor = cfg.D_RESERVE / 1000
    bits = [f"{aboard / 1000:,.0f} kg more aboard ships"]
    stock = world.stock["d"] / 1000
    if hours >= 12 and burned:
        avg = burned / 1000 / hours
        bits.append(f"burned {avg:,.1f} kg/h on average so far, columns make {made:,.2f}")
        # round 7b: seven of eight seats asked for a forecast, not a postmortem
        rate = d_burn_rate(world, psnap) / 1000
        # round 22: five seats read "about 93 h" here with a drone queued to drink 400 kg of it
        queued, docked = _fills(world)
        fills = (queued + docked) / 1000
        if stock >= floor and rate > made:
            bits.append(f"at the recent draw ({rate:,.1f} kg/h{f' and the queued fills, {queued / 1000:,.0f} kg' if queued else ''}"
                        f"{f', and {docked / 1000:,.0f} kg to fill what is docked now' if docked >= 1000 else ''}) "
                        f"the stock reaches the {floor:,.0f} kg "
                        f"launch floor in about {max(0.0, stock - floor - fills) / (rate - made):,.0f} h")
        elif stock < floor:  # CHOFF SPACE 5.13: the forecast vanished just as the stock fell under the floor
            away = "; ".join(f"{sid} has {sh.fuel / 1000:,.0f} kg aboard"
                             for sid, sh in sorted(world.ships.items()) if sh.at != "RING" and sh.fuel is not None)
            bits.append(f"under the {floor:,.0f} kg launch floor now: a drone that docks fills from the stock "
                        f"and leaves once it holds {floor:,.0f} kg" + (f" ({away})" if away else ""))
    elif stock > 0:
        bits.append(f"the stock is {stock / burn:,.0f} full-thrust hours")
    if any(b["kind"] == "drone" for b in world.builds):
        bits.append(f"each new drone fills {cfg.D_TANK / 1000:,.0f} kg from the stock")
    if made:
        bits.append(f"a drone leaves RING with {floor:,.0f} kg aboard; from dry, the columns make that in {floor / made:,.0f} h")
    line += "|".join(bits) + "|"
    return line


ROCKS_FLOWN = 12  # of the ranking, how many get their trip flown ahead
ROCKS_SHOWN = 8  # best rocks by Ni per round-trip hour, plus any a drone is tasked to
SINCE_MAX = 15
PASS_H = 72  # how far ahead a rock's nearest pass is looked for (view only)
CRUISE_EG = 10_000.0  # m/s: the cruise the rocks table prices beside full drive (view only)
LOOK_H = 12.0  # round 18: where a rock will be half a rouse on (view only)
CUT_H = 2.0  # rough hours to cut a 400 t chunk, for ranking rocks only (GUESS, view only)
DUSK_WARN_H = 3.0  # a chunk spun up this close to dusk will likely melt into the shadow
DUSK_MELT_H = 1.0  # a melt this close to dusk is at risk now


def _rank(world):
    """Live rocks with their trip estimate, best Ni per round-trip hour first."""
    rows = []
    for rid, rock in world.probe_rocks().items():
        if rock.mass <= 0 or (rock.odd and not world.odd_read(rid)):  # 5.11: its grades are unknown, so is its rank
            continue
        d, out, back, far = trip_estimate(world, rid)
        per = min(cfg.DEFAULT_CHUNK, rock.mass) * rock.metal * rock.ni  # round 22: 0.2 t of rock ranked first for days
        rows.append((per / G_PER_T / (out + back + CUT_H), d, rid, rock, out, back, far, per))
    rows.sort(key=lambda r: (-r[0], r[2]))
    return rows


def _flown(world, rows, keep=()):
    """The likeliest rows again, on hours flown ahead instead of the rough estimate, best first."""
    out = []
    for i, r in enumerate(rows):
        if i < ROCKS_FLOWN or r[2] in keep:
            trip = forecast.round_trip(world, r[2])
            if trip:
                r = (r[7] / G_PER_T / (trip["out_h"] + trip["back_h"] + CUT_H), *r[1:4], trip["out_h"], trip["back_h"], *r[6:])
        out.append(r)
    out.sort(key=lambda r: (-r[0], r[2]))
    return out


ODD_WORDS = {"ataxite": "an iron-meteorite core, nearly all metal and rich in Ni",
             "dud": "a rubble pile of slag glass, almost no metal"}


def _odd_read_words(world, rid):
    """5.11: at the end of a read oddity's row (review: the same columns as every rock), what the docking drone found."""
    got = world.odd_read(rid)
    if not got:
        return ""
    return f"read by {got['ship']} at h{got['t'] / cfg.HOUR:.0f}: {ODD_WORDS[world.prock(rid).odd]}|"


def _odd_unread_lines(world, ranked=()):
    """5.11: the body the survey couldn't explain, until a drone docks with it. Always listed,
    whatever the ranking. Hooks §3 survey step 1 (round 9: nobody flies to a blank "?"):
    passive reads that may disagree, and what it would be worth if it is the rich kind."""
    from . import survey
    rouse = max(0, int(world.t / cfg.HOUR + 0.5) // cfg.ROUSE_H)  # rouses watched before this one
    out = []
    for rid, rock in world.probe_rocks().items():
        if not rock.odd or rock.mass <= 0 or world.odd_read(rid):
            continue
        d, _, _, far = trip_estimate(world, rid)
        mass = f"about {round(rock.mass / G_PER_T, -2) / 1000:.1f} kt"  # the survey's guess, not the scale
        out.append(f"{rid}|?|{_km(d)}{'|far side' if far else ''}|{_trip_words(world, rid)[1]}|{mass}|"
                   f"radar-bright, unlike any rock here: the survey can't say what it is|"
                   f"a drone that docks with it will find out|")
        out.extend(survey.passive_lines(world, rid, rouse))
        out.append(survey.stakes(world, rid, [r[0] for r in ranked]))
    return out


def d_burn_rate(world, psnap=None):
    """Grams of D an hour drawn from the stock before the columns, for forecasts: the largest of the
    match's average burn, the rouse just run's burn, and what the stock actually lost over that rouse
    (new drones fill their tanks from it). Round 8: the average alone read 73 h of runway with 26 left."""
    hours = world.t / cfg.HOUR
    if hours < 12:
        return None
    burned = sum(s.d_burned for s in list(world.ships.values()) + world.lost)
    rate = burned / hours
    if psnap and world.t - psnap["t"] >= 12 * cfg.HOUR:
        dt = (world.t - psnap["t"]) / cfg.HOUR
        made = psnap.get("cols", len(world.columns)) * cfg.COLUMN_G_PER_H  # columns that ran all rouse
        # a new drone's first fill is a lump, not a rate: take it back out (review, PR 41 follow-up)
        born = sum((x.fuel or 0) + x.d_burned for sid, x in world.ships.items() if sid not in psnap.get("ships", ()))
        rate = max(rate, (burned - psnap["d_burned"]) / dt,
                   (psnap["d_stock"] - world.stock["d"] - born) / dt + made)
    return rate


def _leaves_alone(world, s):
    """Round 29: a crew was sent to rest at 41 h, and the rig it stood by was broken six hours later with nobody there."""
    if s.task["do"] != "guard" or not rig.at(world, s.task["rock"]):
        return ""
    rid = s.task["rock"]
    others = [x for x in world.ships.values() if x is not s and rid in (x.at, x.dest) and x.task["do"] == "guard" and x.task["rock"] == rid]
    if others:
        worn = all(x.shift is not None and (world.t - x.shift) / cfg.HOUR > world.k("MORALE")["shift_h"] * 0.75 for x in others)
        return f"; rest its guards one at a time, or nobody stands by the rig on {rid}" if worn else ""
    return f"; while it is away nobody stands by the rig on {rid}"


def _attention(world, end_t, to_dusk, shade, since=(), psnap=None):
    out = []
    low = {}  # rock -> (chunks left at the smallest chunk ordered on it, drones on it)
    # round 4: two drones cut 6 chunks a day from M-13, so "2 chunks left" came after it was gone;
    # warn when a rock has no more chunks than half again what was cut from it over the rouse just run
    pace = {}
    for e in since:
        if e["kind"] == "chunk_cut":
            pace[e["rock"]] = pace.get(e["rock"], 0) + 1
    ran = {}
    for e in since:  # 5.24
        if e["kind"] == "driven_off":
            ran.setdefault(e["ship"], []).append(e)
    for sid, es in sorted(ran.items()):
        if sid in world.ships:
            e = es[-1]
            out.append(f"&status:attention|{sid} was driven off {e['rock']} at h{e['t'] / cfg.HOUR:.0f} with {e['hull_pct']}% of its "
                       f"hull" + (f", {len(es)} times this rouse" if len(es) > 1 else "")
                       + f"|{_fire_words(world, e)}|"
                       + ("" if world.ships[sid].task.get("then") or world.ships[sid].task.get("rock") != e["rock"] else "with no `then` rock in its order it goes back there "
                          "each time it is mended; with one it would go there instead|") + f"standing: {order_words(world.ships[sid].task)}|")
    for sid in sorted(world.ships, key=lambda k: int(k[1:])):
        s = world.ships[sid]
        t = s.task
        if t["do"] == "haul":
            rock = world.prock(t["rock"])
            chunk = t.get("chunk", cfg.DEFAULT_CHUNK)
            if rock.mass <= 0 and _backup(world, t):
                pass  # moves on to its backup next step
            elif rock.mass <= 0:
                out.append(f"&status:attention|{sid} idles: {t['rock']} is spent|re-task it|")
            elif rock.mass <= max(2, -(-3 * pace.get(t["rock"], 0) // 2)) * chunk:
                n, who = low.get(t["rock"], (None, []))
                k = -(-rock.mass // chunk)
                low[t["rock"]] = (k if n is None else max(n, k), who + [sid])
            if rock.mass > 0 and s.kind == "drone":  # round 18: nine seats lost days to a rock that swung away
                d0, o0, b0, far0 = trip_estimate(world, t["rock"])
                worst = max((trip_estimate(world, t["rock"], world.t + h * cfg.HOUR) for h in (6, 12, 18, 24)),
                            key=lambda x: x[1] + x[2])
                if worst[1] + worst[2] >= max(2.0 * (o0 + b0), (o0 + b0) + 3.0):
                    out.append(f"&status:attention|{t['rock']} swings out within the rouse: {_km(d0)} now"
                               f"{' (far side)' if far0 else ''}, up to {_km(worst[0])}"
                               f"{' and far side' if worst[3] else ''}|{sid}'s round trip goes from "
                               f"≈{o0 + b0:.0f} h to ≈{worst[1] + worst[2]:.0f} h; re-pick (`then` moves on only when a rock is spent)|")
        elif t["do"] == "hold" and s.at == "RING":
            short = (s.fuel is not None and not world.columns and not any(b["kind"] == "column" for b in world.builds)
                   and s.fuel + world.stock["d"] < 2 * cfg.D_RESERVE)
            grounded = s.fuel is not None and s.fuel + world.stock["d"] < cfg.D_RESERVE
            out.append(f"&status:attention|{sid} holds at RING|" + (
                f"it can't leave: {(s.fuel + world.stock['d']) / 1000:,.0f} kg of D for it, and a drone needs {cfg.D_RESERVE / 1000:,.0f} kg"
                + (", so it waits for the columns|" if world.columns else "|")
                if grounded else "give it a haul|") + (
                f"but with {(s.fuel + world.stock['d']) / 1000:,.0f} kg of D for it and no column, see what the trip burns: "
                f"it needs {cfg.D_RESERVE / 1000:,.0f} kg to leave RING again|" if short and not grounded else ""))
        if s.shift is not None and not s.out and t["do"] != "rest" and not (s.at == "RING" and s.stood):
            # rounds 7 and 7b: "nothing needs you" beside a crew 71 h on shift
            mo = world.k("MORALE")
            on = (world.t - s.shift) / cfg.HOUR
            if on > mo["shift_h"] * 0.75:
                past = on > mo["shift_h"]
                # round 18: "past 48 h it wears them" beside "crew in good heart" read as a contradiction.
                # Both were true: chunks home and hours docked give back what the shift takes. Say so.
                out.append(f"&status:attention|{sid} on shift {on:.0f} h|from {mo['shift_h']} h every hour wears "
                           f"the crew" + (f" ({mo['tired_per_h']} of {mo['max']} an hour; "
                                          + (f"each chunk home gives back {mo['home']}, " if mo["home"] else "")
                                          + f"each whole hour docked at RING gives back {mo['rest_per_h']})"
                                          if past else "")
                           + f"; {sid} → rest stands it down {mo['stand_h']} h at RING, then it takes up its order"
                           + (" (or `rest then haul ROCK ...` for a new one)" if past else "")
                           + (f", or pay[kg] on its haul buys the wear off with banked Ni"
                              if past and world.since("5.21") and not t.get("pay") else "")
                           + _leaves_alone(world, s) + "|")
            if s.pace < 4:  # round 19: the crew's slowdown is the saw's speed, a fact the drone sees
                out.append(f"&status:attention|{sid}'s crew works to rule|the saw at {s.pace}/4 pace and chunks "
                           f"of {_t(world.k('CHUNK_MAX') * s.pace // 4)} at most; rest brings it back|")
    for rid, (n, who) in sorted(low.items()):
        # 5.3: a drone with a backup rock moves on; only the rest go idle
        idle = [sid for sid in who if not _backup(world, world.ships[sid].task)]
        if idle:
            cut = (f", {pace[rid]} were cut last rouse" if pace.get(rid, 0) > 2 else "")
            out.append(f"&status:attention|{rid} has ≈{n} chunk{'' if n == 1 else 's'} left{cut}|"
                       f"{','.join(idle)} idle{'s' if len(idle) == 1 else ''} when it is spent|")
    out.extend(_rig_attention(world, since))
    if world.since("5.3") and world.slots == 1 and len(world.builds) >= 2:
        spec = world.k("BUILDS")["slot"]
        line_h = sum(_build_left(world, b) for b in world.builds) / cfg.HOUR
        under = sum(1 for b in world.builds if b["stage"] != "wait")
        # rounds 5 and 6: "seats who bought it early ran a day ahead" read as a pitch; say the queue instead
        # CHOFF SPACE 5.13: "3 builds wait" while #1 was casting read as if nothing had started
        head = (f"{len(world.builds)} builds wait in one line, about {line_h:.0f} h of work end to end"
                if not under else
                f"{len(world.builds)} builds in one line, {under} under way and {len(world.builds) - under} "
                f"waiting, about {line_h:.0f} h of work left end to end")
        # round 22: 14 seats took "runs two at once" for a second line today; it is a build like any other
        done = _build_done(world)
        slot = next((i for i, b in enumerate(world.builds) if b["kind"] == "slot"), None)
        out.append(f"&status:attention|{head}|" + (
            f"build → slot (Ni {_t(spec['ni'])} Fe {_t(spec['fe'])}) opens a second line, but waits its turn in this one: "
            f"ordered now it stands in about {max(done) / cfg.HOUR + spec['cast_h'] + spec['assemble_h']:.0f} h|"
            if slot is None else f"the slot is #{slot + 1}; two run at once from about {done[slot] / cfg.HOUR:.0f} h on|"))
    wall_said = False
    if world.since("5.4") and world.ships and world.stock["d"] >= cfg.D_RESERVE:
        rate = d_burn_rate(world, psnap)
        net = (rate or 0) - len(world.columns) * cfg.COLUMN_G_PER_H
        # round 18: a new drone's 400 kg fill took the stock from 639 kg to 28 kg in one rouse, unforecast
        fills, docked = _fills(world)
        stock = world.stock["d"] - fills - docked
        wall = (stock - cfg.D_RESERVE) / net if rate and net > 0 else None
        if fills + docked and stock < cfg.D_RESERVE:
            wall = 0.0
        if wall is not None and wall < 48:  # drones strand under the launch floor, not at zero
            wall_said = True
            coming = world.columns or any(b["kind"] == "column" for b in world.builds)
            when = (f"in about {wall:,.0f} h at the recent draw" if wall > 0
                    else "as soon as the queued drone fills" if fills else "as soon as what is docked has filled")
            out.append(f"&status:attention|deuterium under {cfg.D_RESERVE / 1000:,.0f} kg at RING {when}"
                       + (f", counting the {fills / 1000:,.0f} kg queued drones fill" if fills else "")
                       + "|then a drone that docks waits for "
                       + ("the columns; " if coming else "a column, and none is coming; ")
                       + f"build → column adds {cfg.COLUMN_G_PER_H / 1000:g} kg/h, "
                       + f"and ordered now it stands in about {_column_h(world):.0f} h|")
    if world.since("5.4") and world.ships and not wall_said:
        aboard = sum(s.fuel for s in world.ships.values())
        coming = world.columns or any(b["kind"] == "column" for b in world.builds)
        if not coming and world.stock["d"] + aboard < 2 * cfg.D_RESERVE * len(world.ships):
            out.append(f"&status:attention|deuterium {(world.stock['d'] + aboard) / 1000:,.0f} kg in all, "
                       f"no column|a drone needs {cfg.D_RESERVE / 1000:,.0f} kg to leave RING; "
                       f"without a column the fleet strands; build → column|")
    if world.since("5.4") and world.ships:
        if (world.columns or any(b["kind"] == "column" for b in world.builds)) \
                and world.stock["d"] < cfg.D_RESERVE and any(s.at == "RING" and s.fuel < cfg.D_RESERVE
                                                              for s in world.ships.values()):
            # tournament: KESTREL ran D to 0 with a column up and no word from the report
            rate = len(world.columns) * cfg.COLUMN_G_PER_H
            out.append(f"&status:attention|deuterium low: {world.stock['d'] / 1000:,.0f} kg at RING|"
                       f"a drone waits there for {cfg.D_RESERVE / 1000:,.0f} kg"
                       + "".join(f", and {sid} is {max(1, -(-(cfg.D_RESERVE - s.fuel) // 1000)):,} kg short" for sid, s in sorted(world.ships.items())
                                 if s.at == "RING" and s.fuel is not None and s.fuel < cfg.D_RESERVE) + "; "
                       + (f"{len(world.columns)} column{' sends' if len(world.columns) == 1 else 's send'} "
                          f"{rate / 1000:g} kg an hour; another column adds {cfg.COLUMN_G_PER_H / 1000:g}|"
                          if rate else "the column is still building|"))
        elif world.stock["d"] < cfg.D_RESERVE:
            # CHOFF SPACE 5.13: stock 168 kg and no word; would D1, docking with 334 kg, fly again?
            # the deuterium line says what each drone has aboard; attention only for one that docks short
            # round 22: "nothing needs you" beside a drone due home with less than the floor; count the leg
            due = {sid: (_ahead(world, s) or (0, s.fuel))[1] if s.dest == "RING" else s.fuel
                   for sid, s in world.ships.items() if s.at != "RING" and s.fuel is not None and not _adrift(s)}
            short = [(sid, g) for sid, g in sorted(due.items()) if g + world.stock["d"] < cfg.D_RESERVE]
            if short:
                out.append(f"&status:attention|deuterium {world.stock['d'] / 1000:,.0f} kg at RING, under the "
                           f"{cfg.D_RESERVE / 1000:,.0f} kg launch floor|"
                           + "; ".join(f"{sid} docks with {g / 1000:,.0f} kg aboard at most and waits at RING"
                                       for sid, g in short)
                           + f"; build → column adds {cfg.COLUMN_G_PER_H / 1000:g} kg/h{' more' if world.columns else ''}, "
                           f"and ordered now it stands in about {_column_h(world):.0f} h|")
    idle = [f.id for f in world.furnaces if f.stage == IDLE]
    stranded = world.since("5.4") and any(  # a drone waiting on D: the fix is deuterium, not drones
        x.kind == "drone" and x.at == "RING" and x.fuel is not None and x.fuel < cfg.D_RESERVE
        and x.task["do"] == "haul" for x in world.ships.values())
    hauling = [x for x in world.ships.values() if x.kind == "drone" and x.task["do"] == "haul"]
    inbound = any(x.cargo and x.at is None for x in world.ships.values())  # a chunk on its way feeds them
    if idle and not world.yard and world.t >= 24 * cfg.HOUR and hauling and not stranded and not inbound:
        # rounds 7 and 7b: idle furnaces and an empty yard read as "nothing needs you"
        out.append(f"&status:attention|hauling binds: {', '.join(idle)} idle, nothing in the yard|"
                   f"nearer rocks or full chunks feed them"
                   + (", or build → drone" if world.stock.get("d", cfg.D_TANK) >= cfg.D_TANK else
                      "; a new drone would wait on deuterium first") + "|")
    alloy = world.stock["alloy_fe"] + world.stock["alloy_ni"]
    warm = sum(1 for c in getattr(world, "coupled", ()) if not c["cold"])  # review: cold loops refine nothing
    rate = world.k("REFINE_T_PER_H") * G_PER_T * (len(world.refineries) + warm)
    if rate and alloy > 24 * rate:
        # tournament: every probe ended with 575-1,119 t of alloy it never refined
        spec = world.k("BUILDS")["refinery"]
        hrs = alloy / rate
        fits = None if end_t is None else rate * max(0.0, end_t - world.t) / cfg.HOUR
        left = f"; only {_t(fits)} of it refines before the match ends, if it runs all its rouses" \
            if fits is not None and fits < alloy else ""
        cold = len(getattr(world, "coupled", ())) - warm
        out.append(f"&status:attention|refining binds: {_t(alloy)} of alloy waits, {hrs:,.0f} h at the loops you have"
                   + (f" running now ({cold} coupled {'loop is' if cold == 1 else 'loops are'} cold)" if cold else "")
                   + f"{left}|" + ("a refinery is already in the build line; another " if any(
                       b["kind"] == "refinery" for b in world.builds) else "build → refinery ") + f"adds {world.k('REFINE_T_PER_H') * 24:,.0f} t a day "
                   f"(Ni {_t(spec['ni'])} Fe {_t(spec['fe'])})|")
    if world.lit:
        for f in world.furnaces:
            if f.stage == SPIN and f.start == "now" and to_dusk < DUSK_WARN_H * cfg.HOUR:
                out.append(f"&status:attention|{f.id} spinning up with dusk in {_h(to_dusk)}|"
                           f"its melt may meet the shadow; start[dawn] would wait for sunrise|")
            elif f.stage in (HEAT, STRATIFY) and to_dusk < DUSK_MELT_H * cfg.HOUR:
                out.append(f"&status:attention|{f.id} {f.stage} with dusk in {_h(to_dusk)}|"
                           f"shadow lasts {_h(shade)}; a melt it catches freezes and is cooked again|")
    if end_t is not None:
        clock = 0.0
        for b in world.builds:
            spec = world.k("BUILDS")[b["kind"]]
            if b["stage"] == "wait":
                clock += (spec["cast_h"] + spec["assemble_h"]) * cfg.HOUR
            elif b["stage"] == "cast":
                clock += b["left"] + spec["assemble_h"] * cfg.HOUR
            else:
                clock += b["left"]
            if world.t + clock > end_t:
                out.append(f"&status:attention|{b['kind']} in the queue finishes after the match ends|"
                           f"even with metal on hand; it and everything behind it are wasted metal|")
                break
    out.sort(key=lambda x: "|deuterium" not in x)  # what strands the fleet first; the rest keep their order
    return out


def _rig_day(world, rid, guards=()):
    """5.27: what a rig on this rock would send home, as words; with the saws of the guards beside it."""
    ni, on = rig.day(world, rid)
    rock, r = world.prock(rid), world.k("RIG")
    fed = r.get("feed_step", 0) * sum(s.pace for s in guards) // 4
    ni += ni * fed // r["saw_step"]
    days = rock.mass / ((r["saw_step"] + fed) * cfg.STEPS_PER_H * 24 * on) if on else 0
    return (f"{rid} ≈{_t(ni)} of Ni a day (sunlit {on * 100:.0f}% of the time, slugs {rig.flight_h(world, rid):.0f} h in flight, "
            f"rock enough for {days:.1f} days{', ' + ' and '.join(s.id for s in guards) + ' sawing for it too' if fed else ''})")


def _affords(world, spec):
    return all(world.stock.get(k, 0) >= spec[k] for k in ("ni", "fe"))


def _rig_first(world, rid, spec):
    """The hour a rig ordered now would have its first bundle at RING: built, carried out, sawn, flown."""
    rock, on = world.prock(rid), rig.day(world, rid)[1]
    metal = (rock.pool["fe"] + rock.pool["ni"]) / rock.mass * world.k("RIG")["saw_step"] * cfg.STEPS_PER_H * on  # g an hour, night and day
    out = forecast.round_trip(world, rid)
    sent = (world.t / cfg.HOUR + spec["cast_h"] + spec["assemble_h"] + (out["out_h"] if out else 3.0)
            + world.k("RIG")["bundle_g"] / max(1.0, metal))
    return sent + rig.flight_h(world, rid, sent * cfg.HOUR)  # where the rock will be by then, not where it is


def _rig_attention(world, since):
    """5.27: a rig that needs something, or what one would bring while there is none."""
    if world.rigs is None:
        return []
    out = []
    for e in since:
        if e["kind"] == "rig_lost":
            shot = next((x for x in reversed(world.events) if x["kind"] == "rig_under_fire" and x["rig"] == e["rig"]), None)
            why = f"something on {shot['rock']} spat slag at it from h{shot['t'] / cfg.HOUR:.0f} until its hull gave out" if shot else e["cause"]
            out.append(f"&status:attention|{e['rig']} is gone: {why}|what it had slung is still on its way; "
                       + (f"its metal lies there, {_t(world.k('RIG')['dry_fe'] + world.k('RIG')['dry_ni'])} when it fell, and a drone that hauls from that rock picks it up before it cuts|"
                          if shot else ""))
    for q in world.rigs.values():
        if q.at == "RING":
            hauler = any(s.kind == "drone" and (s.task["do"] == "haul" or s.task["do"] == "guard" and s.task["rock"] == q.want and s.at != q.want)
                         for s in world.ships.values())
            why = (f"it has no rock|{q.id} → plant ROCK names one, and the next drone that leaves RING on a haul takes it out|"
                   if q.want is None else f"{q.why}|{q.id} → plant ROCK names another|" if q.why else
                   f"it goes to {q.want} with the next drone that leaves RING on a haul|" + ("" if hauler else "no drone has a haul order|"))
            out.append(f"&status:attention|{q.id} stands at RING: {why}")
        elif q.why == "the rock is spent":
            out.append(f"&status:attention|{q.id} has nothing left to saw: {q.at} is spent|it can't be moved|")
        elif q.up and q.hull < q.whole:
            shot = [e for e in since if e["kind"] == "rig_under_fire" and e["rig"] == q.id]
            if shot or q.at in (world.fights or {}):
                f = world.k("FIGHT")
                hit = (f"something on {q.at} spits slag at {q.id}" if q.at in (world.fights or {}) else  # round 31: read as still going on
                       f"something on {q.at} spat slag at {q.id} from h{shot[-1]['t'] / cfg.HOUR:.0f}, and has stopped")
                out.append(f"&status:attention|{hit}: {q.hull * 100 // q.whole}% of its hull left"
                           f"|in sunlight its own saw gets through {f['saw_g_h'] / G_PER_T:g} t of them an hour, in shadow it can't; "
                           f"a drone there draws the fire off it, and one told to stand ("
                           + (f"guard {q.at}" if world.since("5.28") else f"haul {q.at} nerve[0.3]") + ") saws too, sun or no sun|")
    out += _guard_attention(world, since)
    if not world.rigs and not any(b["kind"] == "rig" for b in world.builds):
        spec = world.k("BUILDS")["rig"]
        live = [r for r, rock in world.probe_rocks().items() if rock.mass >= 2000 * G_PER_T and (not rock.odd or world.odd_read(r))]
        best = sorted(live, key=lambda r: (-rig.day(world, r)[0], r))[:3]
        shot = {x["rig"]: x["rock"] for x in world.events if x["kind"] == "rig_under_fire"}
        broke = {shot[x["rig"]]: x["rig"] for x in world.events if x["kind"] == "rig_lost" and x["rig"] in shot}  # round 29
        # A drone that is away burns some of its tank on the way home, so only a docked one's counts as sure.
        drones, stock = [s for s in world.ships.values() if s.kind == "drone"], world.stock.get("d", 0)
        carrier = any(s.fuel is None or stock + (s.fuel if s.at == "RING" else 0) >= cfg.D_RESERVE for s in drones)
        need = f"|but a drone has to carry it out once, on {cfg.D_RESERVE // 1000} kg of D or more, and "
        if best:
            out.append(f"&status:offer|no rig {'standing' if any(e['kind'] == 'rig_up' for e in world.events) else 'yet'}: build → rig ROCK (Ni {_t(spec['ni'])} Fe {_t(spec['fe'])}, "
                       f"{spec['cast_h'] + spec['assemble_h']:g} h) slings a rock's metal to RING with no drone and no deuterium|"
                       + "; ".join(_rig_day(world, r) + (f", but {broke[r]} was broken there" if r in broke else "") for r in best)
                       + (f"|{'' if _affords(world, spec) else 'the bank is short of the price; were it '}paid for now and taken straight out by a drone, its first {_t(world.k('RIG')['bundle_g'])} chunk from {best[0]} is at "
                          f"RING about h{_rig_first(world, best[0], spec):.0f}; all metal, so nothing to skim|" if carrier else
                          need + ("that hangs on what the ones away bring home in their tanks|" if any(s.at != "RING" for s in drones) else
                                  "none here has it|")))
    return out


def _guard_attention(world, since):
    """5.28: a rig nobody stands by, with what a guard would bring and what it would take on; and a guard with no rig."""
    if not world.since("5.28"):
        return []
    out, spec, f = [], world.k("BUILDS")["drone"], world.k("FIGHT")
    for e in since:
        if e["kind"] == "guard_over" and e["ship"] in world.ships and world.ships[e["ship"]].task["do"] == "hold":
            out.append(f"&status:attention|{e['ship']} has no rig to guard at {e['rock']} any more: it goes home and holds|")
    kept = {s.task["rock"] for s in world.ships.values() if s.task["do"] == "guard"} | {
        b["task"]["rock"] for b in world.builds if b.get("task", {}).get("do") == "guard"}
    spots = {q.at if q.up else q.want for q in world.rigs.values()} | {b.get("target") for b in world.builds if b["kind"] == "rig"}
    for rid in sorted(r for r in spots if r and r not in kept and world.prock(r).mass > 0):
        met = world.fog is not None and any(c["kind"] == "touch" for c in world.fog["P"]["contacts"]) or _fired_on(world)
        hurt = min((q.hull for q in rig.at(world, rid)), default=None)  # round 27: the sum was a whole rig's, and this one had a third left
        need = [rig.gang_t(world, n, v, hurt) for n, v in ((0, None), (1, None), (1, 0), (2, None))]
        state = " as hurt as this one" if hurt is not None and hurt < world.k("RIG")["hulls"] * rig.HULL else ""
        risk = (f"what spits slag out there needs about {need[0]:.0f} t of bodies landing together to break a rig{state} in sunlight, "
                f"{need[1]:.0f} t with one fresh guard beside it (nerve[0]: {need[2]:.0f} t, and a wreck if they are more) "
                f"and {need[3]:.0f} t with two" + ("; nothing mends a rig" if state else "") if met else
                f"and if anything comes for the rig, the saw turns on that: {f['saw_g_h'] / G_PER_T:g} t of it an hour")
        out.append(f"&status:offer|nobody stands by the rig for {rid}|a drone told guard {rid} stays there and its saw feeds the rig, about "
                   f"{_t(rig.day(world, rid)[0] * world.k('RIG')['feed_step'] // world.k('RIG')['saw_step'])} of Ni a day more while its crew is fresh, on no ice and no D|{risk}|"
                   f"past {world.k('MORALE')['shift_h']} h on shift the crew wears, and in time saws at a quarter of the pace until it has rested: rest then guard {rid}|"
                   f"it hauls nothing meanwhile; a new one is build → drone guard {rid} (Ni {_t(spec['ni'])} Fe {_t(spec['fe'])}, "
                   f"{spec['cast_h'] + spec['assemble_h']:g} h, and {cfg.D_RESERVE // 1000} kg of D before it can leave)|")
    return out


def _rig_lines(world):
    """5.27: each rig, and what is in the air and on the track."""
    if not world.rigs and not getattr(world, "sling", None) and not getattr(world, "track", None):
        return []
    out = []
    for q in world.rigs.values():
        if not q.up:
            out.append(f"&status:{q.id}|{'at RING' if q.at == 'RING' else 'aboard ' + q.at}|for {q.want or 'no rock yet'}|")
            continue
        rock = world.prock(q.at)
        out.append(f"&status:{q.id}|bolted to {q.at}|" + (f"idle: {q.why}" if q.why else "sawing and slinging")
                   + "".join(f", {s.id} beside it" for s in rig.beside(world, q.at))
                   + f"|hull {q.hull * 100 // q.whole}%|slung {_t(sum(q.slung.values()))} of metal so far, Ni {_t(q.slung['ni'])}"
                   + f"|{q.at} has {_t(rock.mass)} left|" + (f"{_rig_day(world, q.at, rig.beside(world, q.at))}|" if rock.mass > 0 else ""))
    if world.sling:
        g = [sum(b[k] for b in world.sling) for k in ("fe", "ni")]
        out.append(f"&status:slugs|{_t(sum(g))} of metal in flight, Ni {_t(g[1])}|the next hour's worth lands in "
                   f"{_h(max(0.0, min(b['due'] for b in world.sling) - world.t))}|")
    if world.track:
        g = [sum(b[k] for b in world.track.values()) for k in ("fe", "ni")]
        out.append(f"&status:track|{_t(sum(g))} of metal caught, Ni {_t(g[1])}|a rig's slugs go to the yard as one chunk each "
                   f"{_t(world.k('RIG')['bundle_g'])}|")
    return out


def _pipeline(world):
    """Nickel already won and not yet banked, by where it is: the figure a seat sums by hand
    to know when to stop hauling. None of it counts until a loop has refined it."""
    ships = list(world.ships.values())
    parts = [("slugs and track", sum(b["ni"] for b in [*world.sling, *world.track.values()]) if world.rigs is not None else 0),
             ("drones", sum(c["ni"] for s in ships for c in (s.cargo, s.cutting) if c)),
             ("yard", sum(c["ni"] for c in world.yard)), ("furnaces", sum(f.ni for f in world.furnaces)),
             ("alloy", world.stock["alloy_ni"]),
             ("loops", sum(r["ni"] for r in world.refineries if r)
              + sum(c["batch"]["ni"] for c in getattr(world, "coupled", ()) if c["batch"]))]
    parts = [(k, g) for k, g in parts if g]
    if not parts:
        return []
    return [f"&status:pipeline|{_t(sum(g for _, g in parts))} of Ni on its way to the bank|"
            + "|".join(f"{k} {_t(g)}" for k, g in parts) + "|"]


def _flow(world, since):
    """What moved through the works over the rouse just run, and what is waiting."""
    st = world.stock
    got = [e for e in since if e["kind"] == "chunk_delivered"]
    # chunk_delivered carries its mass only in moves: [[ship, "yard", grams]]
    rock_t = sum(m[2] for e in got for m in e.get("moves", ())) / G_PER_T
    bundles = [e for e in since if e["kind"] == "bundle_caught"]  # 5.27
    harv = [e for e in since if e["kind"] == "nickel_harvested"]
    rim_t = sum(e["ni_t"] + e["fe_t"] for e in harv)
    ref = [e for e in since if e["kind"] == "refined"]
    ref_t = sum(e["ni_t"] + e["fe_t"] for e in ref)
    lines = [f"&status:flow|hauled {len(got)} chunk{'' if len(got) == 1 else 's'} ({rock_t:,.0f} t)|"
             + (f"caught {len(bundles)} of 200 t of slugs|" if bundles else "") +
             f"harvested {len(harv)} rim{'' if len(harv) == 1 else 's'} ({rim_t:,.0f} t alloy)|"
             f"refined {ref_t:,.0f} t alloy|"]
    cuts = {}
    for e in since:
        if e["kind"] == "chunk_cut":
            n, g = cuts.get(e["rock"], (0, 0.0))
            cuts[e["rock"]] = (n + 1, g + e["t_"])
    if cuts:
        # round 4: "M-02 3 chunks (1,143 t)" read as what was left; say cut, and say spent
        lines.append("&status:cut|" + "|".join(f"{r} {n} chunk{'' if n == 1 else 's'} cut ({g:,.0f} t)"
                                               + (", now spent" if world.prock(r).mass <= 0 else "")
                                               for r, (n, g) in sorted(cuts.items())) + "|")
    loops = len(world.refineries)
    rate = world.k("REFINE_T_PER_H") * loops
    alloy = (st["alloy_fe"] + st["alloy_ni"]) / G_PER_T
    cycles = [f.last_cycle for f in world.furnaces if f.last_cycle]
    cyc = f"last cycles {min(cycles) / cfg.HOUR:.1f}–{max(cycles) / cfg.HOUR:.1f} h" if cycles else "no cycle yet (about 9 h for a 400 t chunk, most of it the disc cooling)"
    ni_share = (f"|that alloy came out {100 * sum(e['ni_t'] for e in ref) / ref_t:.1f}% Ni"
                if ref_t else "")
    coupled = len(getattr(world, "coupled", ()))
    loop_words = f"{loops} loop{'' if loops == 1 else 's'}"
    if coupled:  # round 4: the capacity line left coupled loops out while refined counted them
        loop_words += (f" refine{'s' if loops == 1 else ''} {rate * 24:,.0f} t alloy a day, plus {coupled} coupled "
                       f"({world.k('REFINE_T_PER_H') * coupled * 24:,.0f} t a day while their furnaces are hot)")
    else:
        loop_words += f" refine{'s' if loops == 1 else ''} {rate * 24:,.0f} t alloy a day"
    lines.append(f"&status:capacity|{loop_words}"
                 f"{ni_share}|{len(world.furnaces)} furnace{'' if len(world.furnaces) == 1 else 's'}, {cyc}|")
    full = rate + world.k("REFINE_T_PER_H") * coupled  # review: count coupled loops here too
    hot = rate + world.k("REFINE_T_PER_H") * sum(1 for c in getattr(world, "coupled", ()) if not c["cold"])
    back = [f"alloy {alloy:,.0f} t" + (f" ≈ {alloy / full:.1f} h of refining"
                                        + (" with coupled loops hot" if coupled else "") if full and alloy else "")
            + ((f", {alloy / hot:.1f} h with those hot now" if hot else ", none while they are cold") if alloy and hot < full else "")]
    back.append(f"yard {len(world.yard)} chunk{'' if len(world.yard) == 1 else 's'}")
    if world.yard:  # round 22: which chunk melts next, and what the poor ones hold up
        back.append("next into a furnace: " + ", ".join(
            f"{c['id']} from {c['rock']} (Ni {_t(c['ni'])})" for c in world.yard[:4])
            + (f", then {len(world.yard) - 4} more" if len(world.yard) > 4 else ""))
    lines.append("&status:backlog|" + "|".join(back) + "|")
    lines.extend(_pipeline(world))
    return lines


def report(world, seat, note=None, refusals=None, end_t=None, snap=None, psnap=None):
    if seat == "H":
        from . import hive_dialect
        return hive_dialect.report(world, note, refusals, snap=snap)
    return _probe_names(world, _probe_report(world, seat, note, refusals, end_t, snap, psnap))


_NEST_WORD = re.compile(r"\bNEST\b")


def _probe_names(world, text):
    """5.15: the probe's survey lists NEST as a rock under its own name; the word never shows."""
    if world.hive is None or not world.since("5.15"):
        return text
    return _NEST_WORD.sub(world.nest_alias, text)


def _probe_report(world, seat, note, refusals, end_t, snap, psnap):
    st = world.stock
    lines = []
    h = world.t / cfg.HOUR
    lines.append(f"{{state:report|probe|h{h:.0f}|}}")
    to_dusk, shade = next_shadow(world)
    if world.lit:
        sun = f"sunlit|dusk in {_h(to_dusk)}, shadow lasts {_h(shade)}"
    else:
        sun = f"in the giant's shadow|dawn in {_h(shade)}"
    rail = world.station
    lines.append(f"[context:RING|orbit r {_km(rail.radius)}|period {_h(rail.period)}|{sun}]")
    lines.append(f"&status:clock|each rouse runs {cfg.ROUSE_H} game hours|")  # tournament: asked twice
    if world.mode == "race":
        lines.append(f"&status:goal|bank {_t(world.k('TARGET_NI'))} refined Ni|banked {_t(st['ni'])}|builds spend from it|")
    lines.append(f"&status:stock|Ni {_t(st['ni'])}|Fe {_t(st['fe'])}|alloy {_t(st['alloy_fe'] + st['alloy_ni'])}"
                 f"|slag heap {_t(st['slag'])}|ice {_t(st['ice'])}|")
    if world.since("5.4"):
        lines.append(_d_line(world, psnap))
    if refusals:
        lines.append("{branch:refused|last reply}")
        lines.extend(refusals)
        lines.append("{branch_end:refused}")

    # fog: the probe never reads the hive's own events, only what its instruments could see
    since = [e for e in world.events if e["t"] >= rouse_start(world) and not hive_event(e)
             and e["kind"] not in CREW]
    lines.append("{branch:attention|act on these first}")
    att = _attention(world, end_t, to_dusk, shade, since, psnap)
    lines.extend(att or ["&status:attention|nothing needs you|"])
    lines.append("{branch_end:attention}")
    # a match can end an hour into a rouse; the chord match's last flow block didn't say so
    ran = (world.t - psnap["t"]) / cfg.HOUR if psnap else cfg.ROUSE_H
    lines.append("{branch:flow|the " + ("rouse" if ran == cfg.ROUSE_H else f"{ran:.1f} h") + " just run, and what waits}")
    lines.extend(_flow(world, since))
    lines.append("{branch_end:flow}")

    lines.append("{branch:works|now}")
    for sid in sorted(world.ships, key=lambda k: int(k[1:])):
        lines.append(ship_line(world, world.ships[sid]))
    for f in world.furnaces:
        if f.stage == IDLE:
            why = "no chunk in the yard|" if not world.yard else ""
            lines.append(f"&status:{f.id}|idle|{why}start[{f.start}]|{_last_cycle(f)}")
        else:
            temp, fs, fm = f.state()
            lines.append(f"&status:{f.id}|{f.stage}|{f.chunk_id}|T {temp:,.0f} K|"
                         f"slag {_t(f.slag)}|metal {_t(f.fe + f.ni)}|start[{f.start}]|{_last_cycle(f)}")
        if world.since("5.3"):
            lines.extend(_furnace_kit(world, f))
    if getattr(world, "spare", 0):
        lines.append(f"&status:spare|{world.spare} hull mothballed at RING|it rolls out on its own, dry, "
                     f"if the last drone is lost|")
    # CHOFF SPACE 5.13: "idle R1" beside 980 t of alloy was a loop caught between two batches;
    # a loop that takes its next batch on the next step is working, so say busy
    alloy = st["alloy_fe"] + st["alloy_ni"]
    # World.step loads an idle furnace from the yard before _refine looks, so count that as melting too
    melting = any(f.stage != IDLE for f in world.furnaces) or (bool(world.yard) and any(
        f.stage == IDLE for f in world.furnaces))
    busy, idle, left = [], [], alloy
    for i, r in enumerate(world.refineries):  # the same test World._refine makes, loop by loop
        if not r and left > 0 and not (left < cfg.REFINE_BATCH and melting):
            left -= min(left, cfg.REFINE_BATCH)
            r = True
        (busy if r else idle).append(f"R{i + 1}")
    bits = []
    if busy:
        bits.append(f"busy {','.join(busy)}")
    if idle:
        why = (", no alloy to refine" if not alloy else
               f", waits for a {cfg.REFINE_BATCH // G_PER_T} t batch while the furnaces work")
        bits.append(f"idle {','.join(idle)}{why}")
    lines.append(f"&status:loops|{'|'.join(bits)}|{world.k('REFINE_T_PER_H'):g} t/h each|")
    if world.since("5.3"):
        lines.append(f"&status:slots|{world.slots} of {cfg.SLOTS_MAX}|"
                     f"{world.slots} build{'' if world.slots == 1 else 's'} at once|")
    waiting = False
    ready = _build_done(world)
    ahead = sum(b["stage"] != "wait" for b in world.builds)  # builds that take a slot before this one can
    for i, b in enumerate(world.builds):
        spec = world.k("BUILDS")[b["kind"]]
        name = build_words(b)
        if world.since("5.5"):
            name = f"#{i + 1} {name}"  # cancel → #n drops this one
        if world.bare_hub(b):  # 5.30
            lines.append(f"&status:build|{name}|waits for {b['target']} to stand, and the line goes past it till then|"
                         f"will cost Ni {_t(spec['ni'])} Fe {_t(spec['fe'])}|stands in {_h(ready[i])} at the soonest|")
            continue
        ahead += b["stage"] == "wait"
        if b["stage"] == "wait" and (waiting or ahead > world.slots):
            lines.append(f"&status:build|{name}|queued, {ahead - 1} ahead|will cost Ni {_t(spec['ni'])} "
                         f"Fe {_t(spec['fe'])}|stands in {_h(ready[i])} at the soonest|")
        elif b["stage"] == "wait":
            waiting = True
            lines.append(f"&status:build|{name}|waiting for metal|needs Ni {_t(spec['ni'])} "
                         f"Fe {_t(spec['fe'])}|stands in {_h(ready[i])} at the soonest|")
        else:
            doing = {"cast": "casting", "assemble": "assembling"}.get(b["stage"], b["stage"])
            # round 4: "4.0 h left" while casting read as the whole build; give time to done
            done = _build_left(world, b)
            lines.append(f"&status:build|{name}|{doing}|done in {_h(done)}|")
    unpaid = [world.k("BUILDS")[b["kind"]] for b in world.builds if b["stage"] == "wait"]
    if len(unpaid) > 1:
        lines.append(f"&status:queue|{len(world.builds)} builds, {world.slots} at a time|{len(unpaid)} not started "
                     f"will cost Ni {_t(sum(w['ni'] for w in unpaid))} Fe {_t(sum(w['fe'] for w in unpaid))}"
                     f" in all|")
    lines.extend(_rig_lines(world))
    lines.append("{branch_end:works}")

    tasked = {s.task["rock"] for s in world.ships.values() if s.task["do"] in ("haul", "tug", "guard")}
    ranked = _flown(world, _rank(world), tasked)
    shown = [r for i, r in enumerate(ranked) if i < ROCKS_SHOWN or r[2] in tasked]
    spent = sum(1 for r in world.probe_rocks().values() if r.mass <= 0)
    lines.append(f"{{branch:rocks|best Ni per round-trip hour first; trips are flown ahead from RING, leaving now with "
                 f"full tanks: out empty at full drive, back with 400 t; "
                 f"trip-hours count {CUT_H:g} h at the rock for the cut}}")
    for score, d, rid, rock, out, back, far, per in shown:
        flag = "|far side" if far else ""
        left_n = -(-rock.mass // cfg.DEFAULT_CHUNK)
        dens = f"density {rock.density:.1f}|" if rock.hollow is not None else ""  # 5.12: mass over outline
        flag += "|" + _look_words(world, rid, d)
        ran = [e for e in world.events if e["kind"] == "driven_off" and e["rock"] == rid]
        if ran:  # 5.24, round 23: the table went on ranking first the rock that had just driven a drone off
            flag += f"|drove {ran[-1]['ship']} off at h{ran[-1]['t'] / cfg.HOUR:.0f}"
            calm = [e for e in world.events if e["kind"] == "rock_quiet" and e["rock"] == rid and e["t"] > ran[-1]["t"]]
            if calm:  # round 31: still there a day after the same drone had won the fight
                flag += f", quieted at h{calm[-1]['t'] / cfg.HOUR:.0f}"
        broke = [e for e in world.events if e["kind"] == "rig_under_fire" and e["rock"] == rid and e["rig"] not in world.rigs]
        if broke:  # 5.27, round 26: a probe read the rock as quiet two days after its rig was broken there
            flag += f"|something there broke {broke[-1]['rig']} after h{broke[-1]['t'] / cfg.HOUR:.0f}"
        last = rock.mass % cfg.DEFAULT_CHUNK
        trip, words = _trip_words(world, rid)
        if trip and world.since("5.4"):  # what a cruise saves near RING it loses on the far side; say which
            slow = forecast.round_trip(world, rid, CRUISE_EG)
            words += (f" (cruise[{CRUISE_EG / 1000:g}] ≈{slow['out_h'] + slow['back_h']:.0f} h, {slow['d_kg']:,.0f} kg)" if slow
                      else f" (cruise[{CRUISE_EG / 1000:g}] would run dry on the way)")
        # round 22b: a Haiku won by ranking rocks on nickel per kilogram of D, by hand, once D ran short
        per_d = f", {per / 1000 / trip['d_kg']:,.0f} kg of Ni per kg of D" if trip and world.since("5.4") else ""
        lines.append(f"{rid}|{_km(d)}{flag}|{words}|left {_t(rock.mass)}, "
                     f"≈{left_n} chunk{'' if left_n == 1 else 's'}"
                     + (f", the last of {_t(last)}" if 0 < last < cfg.DEFAULT_CHUNK // 2 else "") + f"|{dens}metal {rock.metal:.2f}|"
                     f"Ni {rock.ni:.3f} of metal|≈{_t(per)} Ni in a {_t(min(cfg.DEFAULT_CHUNK, rock.mass) * rock.metal)} "
                     f"rim per {'400 t chunk' if rock.mass >= cfg.DEFAULT_CHUNK else 'chunk of all that is left'}|≈{score:.1f} t Ni per trip-hour{per_d}|{_odd_read_words(world, rid)}")
    lines.extend(_odd_unread_lines(world, ranked))
    hidden = len(ranked) - len(shown)
    if hidden or spent:
        lines.append(f"&status:rocks_not_shown|{hidden} live, ranked lower|{spent} spent|"
                     f"any rock id still takes a haul|")
    lines.append("{branch_end:rocks}")

    trips = {}
    shown_ev = []
    for e in since:
        if e["kind"] == "wages":  # 5.21: one line sums them
            continue
        if e["kind"] in FLIGHT:
            if e["kind"] == "arrive":
                trips[e["ship"]] = trips.get(e["ship"], 0) + 1
            continue
        if e["kind"] in ("dawn", "dusk", "refined", "refining"):
            continue
        shown_ev.append(e)
    refined = [e for e in since if e["kind"] == "refined"]
    if world.fog is not None:  # 5.6: first contact, from the probe's own book of what it caught
        lines.append("{branch:contacts|heat the telescope and drones caught since the last rouse; "
                     "a contact is a heat source, not a who}")
        lines.extend(senses.probe_lines(world, int(rouse_start(world) / cfg.HOUR + 0.5)))
        lines.append("{branch_end:contacts}")
    lines.append("{branch:since|last rouse}")
    if trips:
        lines.append("&status:legs_flown|" + "|".join(f"{k} {v}" for k, v in sorted(trips.items())) + "|")
    if refined:
        lines.append(f"&status:refined|{len(refined)} batches|Ni {sum(e['ni_t'] for e in refined):.1f} t|"
                     f"Fe {sum(e['fe_t'] for e in refined):.1f} t|")
    wages = [e for e in since if e["kind"] == "wages"]
    if wages:  # 5.21: hours past the shift the crews were paid for, out of banked Ni
        lines.append(f"&status:wages|{len(wages)} crew-hours past the shift paid|"
                     f"Ni {sum(e['ni_kg'] for e in wages) / 1000:.1f} t out of the bank|")
    paid = [e for e in since if e["kind"] == "casting"]
    if paid:
        lines.append(f"&status:paid_for_builds|{len(paid)}|Ni {sum(e['ni_t'] for e in paid):.1f} t|"
                     f"Fe {sum(e['fe_t'] for e in paid):.1f} t|")
    keep = {i for i, e in enumerate(shown_ev) if e["kind"] in NOTABLE  # round 31: 45 t of found nickel was trimmed as routine
            or e["kind"] == "chunk_cut" and e.get("loose_metal_t", 0) + e.get("salvage_t", 0) >= 1}
    for i in range(len(shown_ev) - 1, -1, -1):
        if len(keep) >= SINCE_MAX:
            break
        keep.add(i)
    if len(keep) < len(shown_ev):
        lines.append(f"&status:trimmed|{len(shown_ev) - len(keep)} routine events not shown|"
                     f"losses, dry tanks, spent rocks and finished builds always are|")
    for e in (shown_ev[i] for i in sorted(keep)):
        rest = "|".join(f"{k} {_fmt(v)}" for k, v in e.items() if k not in ("t", "kind", "moves", "wear"))
        lines.append(f"h{e['t'] / cfg.HOUR:.1f} {STAGE_WORD.get(e['kind'], e['kind'])}|{rest}|")
    lines.append("{branch_end:since}")
    if note:
        lines.append("{branch:note|from your last waking self}")
        lines.append(note)
        lines.append("{branch_end:note}")
    lines.append("{branch:reply|shape; the standing lines echo what holds now, and an order you leave out stays as it is}")
    lines.extend(reply_shape(world))
    lines.append("{branch_end:reply}")
    return "\n".join(lines)


def _look_words(world, rid, d):
    """Where a rock will be, and when it is nearest. Round 22: "opening: 98,984 km in 12 h" read
    as a rate, and hid a rock that first swung past RING at 5,000 km. The rails are exact."""
    d12, _, _, far12 = trip_estimate(world, rid, world.t + LOOK_H * cfg.HOUR)
    way = "closing" if d12 < d * 0.9 else "opening" if d12 > d * 1.1 else "holding"
    out = f"{way}: at {_km(d12)}{', far side' if far12 else ''} {LOOK_H:g} h from now"
    ring, rail = world.station, world.prock(rid).rail
    km = [world.dist(ring.pos(t), rail.pos(t)) for t in (world.t + k * cfg.HOUR for k in range(PASS_H + 1))]
    # the next pass, not the closest one in the window: a Sonnet read the later one as the one coming up
    h = next((k for k in range(1, PASS_H) if km[k] < 0.9 * d and km[k - 1] >= km[k] < km[k + 1]), None)
    if h:
        out += f", next pass in {h} h at {_km(km[h])}"
    return out


def _last_cycle(f):
    return f"last cycle {f.last_cycle / cfg.HOUR:.1f} h|" if f.last_cycle else ""


def _fmt(v):
    if isinstance(v, float):
        return f"{v:,.1f}"
    return str(v)


def _furnace_kit(world, f):
    """5.3: what hangs on a furnace: its scoops, and the loops that drink its heat."""
    out = []
    loops = [c for c in world.coupled if c["furnace"] == f.id]
    if f.scoops > 1:
        out.append(f"&status:{f.id} scoops|{f.scoops}|skims {60 * f.scoops:g} t/h|")
    if not loops:
        return out
    temp = f.state()[0]
    watts = 0.0
    for c in loops:
        if c["cold"]:
            why = f"{f.id} has no chunk" if f.stage == IDLE else f"{f.id} at {temp:,.0f} K, under {cfg.COUPLED_T:.0f}"
            state = f"cold, {why}"
        elif c["batch"]:
            b = c["batch"]
            watts += b["ni"] * cfg.MOND_J_PER_G_NI / b["dur"]
            state = f"refining {_t(b['fe'] + b['ni'])}|{_h(b['left'])} left"
        else:
            state = "warm, waiting for alloy"
        out.append(f"&status:{c['id']}|coupled to {f.id}|{state}|")
    running = [c["id"] for c in loops if c["batch"] and not c["cold"]]
    if running:
        out.append(f"&status:{f.id} heat|drawn by {', '.join(running)}|{watts / 1e6:.1f} MW|")
    return out


def reply_shape(world):
    out = ["{state:intensity|<your register>|}"]
    for sid in sorted(world.ships, key=lambda k: int(k[1:])):
        out.append(f"{sid} → {order_words(world.ships[sid].task)}")
    starts = {f.start for f in world.furnaces}
    if world.since("5.5") and len(starts) > 1:
        out.extend(f"{f.id} → start[{f.start}]" for f in world.furnaces)
    else:
        out.append(f"furnace → start[{world.furnaces[0].start}]")
    if world.since("5.3"):
        queue = ", ".join(build_words(b) for b in world.builds) or "empty"
        col = "|column" if world.since("5.4") else ""
        out.extend(f"{q.id} → plant {q.want or 'ROCK'}" for q in (world.rigs or {}).values() if q.at == "RING")
        col += "|rig ROCK" if world.since("5.27") else ""
        guard = "|drone guard ROCK" if world.since("5.28") else ""
        out.append(f"build → <drone|drone haul ROCK ...{guard}|furnace|refinery|slot|scoop F#|coupled F#{col}>, ...   "
                   f"(each line queues one more build; already queued or building: {queue}; omit to add nothing)")
        num = "|#n" if world.since("5.5") else ""
        out.append(f"cancel → <drone|furnace|refinery|slot|scoop|coupled{col.replace(' ROCK', '')}{num}|all>   (omit to cancel nothing)")
    else:
        queue = ", ".join(b["kind"] for b in world.builds) or "empty"
        out.append(f"build → <drone|furnace|refinery>, ...   (adds to the queue, now {queue}; omit to add nothing)")
        if world.since("5.1"):
            out.append("cancel → <drone|furnace|refinery|all>   (omit to cancel nothing)")
    out.append("log → <CHOFF for the spectator>")
    out.append("note → <CHOFF for your next waking self>")
    out.append("{branch:F} <optional playtester feedback, plain words ok> {branch_end:F}")
    top = world.k("CHUNK_MAX") / G_PER_T
    eg = 300 if world.since("5.1") else 600
    if world.since("5.3"):
        out.append(f"legend: haul ROCK [then ROCK ...] [chunk[t]] [cruise[km/s]] | home | hold, "
                   f"e.g. D1 → haul M-03 then M-05 chunk[{eg}]. "
                   f"chunk default 400 t, at most {top:g} t; no cruise = flip-and-burn at full drive. "
                   + ("When a hauled rock is spent, or the drone has to run from it, it moves on to the next rock after then "
                      if world.fights is not None and _fired_on(world) else
                      "When a hauled rock is spent the drone moves on to the next rock after then ") +
                   f"(up to {cfg.THEN_MAX}); with none left it idles at RING until you re-task it. "
                   "hold stays where the drone is; a cut in progress pauses. Any other order mid-cut keeps the part-cut "
                   "chunk aboard: a haul tops it up at the next rock, rest or home brings it along to RING and out again. "
                   "A finished chunk goes home first, whatever you order. Furnaces take the yard's chunks oldest "
                   "first; none can be skipped or thrown away. A new drone rolls out at RING "
                   "on hold, or on the order you build it with: build → drone haul M-03 then M-05.")
    else:
        out.append(f"legend: haul ROCK [chunk[t]] [cruise[km/s]] | home | hold, e.g. D1 → haul M-03 chunk[{eg}]. "
                   f"chunk default 400 t, at most {top:g} t; no cruise = flip-and-burn at full drive. "
                   "A standing haul on a spent rock idles at RING until you re-task it. "
                   "hold stays where the drone is; a cut in progress pauses. A new drone rolls out at RING on hold.")
    out.append("legend: laden drive " + ", ".join(
        f"{c:g} t chunk ≈ {_laden_g(c):.2f} g" for c in (200, 300, 400, 600, 800, 1200) if c <= top)
        + f"; the giant pulls {_pull_g(cfg.STATION_R):.2f} g at RING and {_pull_g(cfg.SAFE_R):.2f} g "
        f"at {cfg.SAFE_R / 1e6:,.0f},000 km, where routes round it pass.")
    cancel = (("cancel → #3 drops build #3 as the report numbers them, " if world.since("5.5") else "")
              + "cancel → a kind drops the newest build of that kind still waiting for metal, cancel → all "
              "drops every waiting build, and several cancel lines are fine; a build that has started "
              "casting stands" if world.since("5.1")
              else "a queued build cannot be cancelled")
    slots = (f"builds run in queue order, as many at once as the works has slots (now {world.slots}, "
             f"each slot build adds one, up to {cfg.SLOTS_MAX}), and" if world.since("5.3")
             else "builds run one at a time in queue order and")
    out.append(f"legend: {slots} are paid from banked Ni and Fe when "
               f"they start; {cancel}. "
               + "; ".join(f"{k} Ni {v['ni'] / G_PER_T:g} t Fe {v['fe'] / G_PER_T:g} t, "
                           f"{v['cast_h'] + v['assemble_h']:g} h"
                           + (f", then {cfg.D_TANK / 1000:g} kg of D from stock as it fills"
                              if k == "drone" and "d" in world.stock else "")
                           for k, v in world.k('BUILDS').items()) + ".")
    out.append("legend: rocks ride their own orbits, so distances change by the hour. "
               "Drones refuel ice at RING; a dry tank in flight is a drift. "
               f"A skimmer adds ice at RING, up to {cfg.ICE_CAP / G_PER_T:g} t.")
    out.append("legend: a furnace melts, holds the melt 0.5 h so metal settles to the rim, then "
               "scoops slag and cuts the rim. A melt caught by dusk can freeze and must be "
               "cooked again; start[dawn] waits for sunrise before heating"
               + ("; start[fit] waits until the melt can finish before dusk, and F2 → start[...] sets "
                  "one furnace (furnace → sets them all)" if world.since("5.5") else "")
               + ". The rim (nickel_harvested) is "
               "still Ni-Fe alloy; "
               f"each Mond loop refines {world.k('REFINE_T_PER_H'):g} t/h of it into banked Ni and Fe.")
    if world.since("5.3"):
        out.append(f"legend: every furnace starts with one scoop; scoop F# adds an arm to its hub (up to {cfg.SCOOPS_MAX}); each skims "
                   "60 t/h of slag, so scoops pay on slag-rich chunks. "
                   f"coupled F# is a Mond loop built onto that furnace (up to {cfg.COUPLED_MAX}): it refines "
                   f"{world.k('REFINE_T_PER_H'):g} t/h like any loop but splits the carbonyl on the melt's heat "
                   f"(2.73 GJ per t of Ni), so it runs only while that furnace holds a chunk at "
                   f"{cfg.COUPLED_T:.0f} K or hotter, works through shadow on stored heat, and cools the melt faster. "
                   + ("Both can be queued behind the furnace they go on, in one line even (build → furnace, coupled F2): they wait for it "
                      "to stand, the line goes past them meanwhile, and they are dropped if it is cancelled." if world.since("5.30") else
                      "Both go on a furnace that stands: neither can be queued behind the one still being built."))
    if world.since("5.4"):
        burn = cfg.DRONE["thrust"] / cfg.DRONE["ve"] * 3600 * cfg.D_PER_ICE_G
        out.append(f"legend: the torch burns deuterium as well as ice: {burn:,.1f} kg of D a full-thrust hour, "
                   f"none while coasting. A cruise[km/s] cap costs hours and saves D on a short trip; on a long or "
                   f"far-side one the drone burns to hold its road round the giant, and a slow trip can burn more "
                   f"than a fast one. The rocks table prices both. "
                   + ("A cap you order for a drone in flight, or take off one, counts from the next time it leaves a dock. " if world.since("5.29") else "")
                   + f"A drone carries "
                   f"{cfg.D_TANK / 1000:,.0f} kg, fills at RING from the D stock (docked drones drink in id order, D1 first, on hold or not), and waits there until it has "
                   f"{cfg.D_RESERVE / 1000:,.0f} kg; a new drone rolls out dry. A drone that runs out in flight "
                   f"goes ballistic (fuel_dry). The match starts with what the crossing left; after that, "
                   f"build → column puts a column in the ring that sieves ice it never lifts and sends up "
                   f"{cfg.COLUMN_G_PER_H / 1000:g} kg of D an hour.")
    if world.fog is not None:
        out.append("legend: something else is out here. The station telescope and every drone see heat, never "
                   "names: a burn too dim for a torch is caught field-wide past the giant, and a single sensor "
                   "knows its brightness, not its power, so range comes as a band. A contact keeps its X number "
                   f"only while it is tracked; unseen for {senses.TRACK_GAP_H} h, the next sighting is new. "
                   "A drone docked at a rock where something warm lives says so.")
    if world.since("5.8"):
        spec = world.k("BUILDS")["tug"]
        out.append(f"legend: build → tug (Ni {_t(spec['ni'])} Fe {_t(spec['fe'])}) makes a slag tug, T1 and on. "
                   "T1 → tug M-07 r[105000] flies it to M-07 on a drone's torch, then a mass driver on a film "
                   f"mirror throws the rock's own slag ({cfg.TUG_G_PER_STEP / cfg.DT * 3.6:,.0f} kg an hour, "
                   "sunlit hours only) to spiral its orbit to r 105,000 km, about 2,400 km a day for a 10 kt "
                   "rock. A rock's phase drifts against RING by its radius, so time the last stretch to park "
                   "it close. A tug never cuts and never throws metal: it stops when the slag does. A driver "
                   "sheds heat but shows no plume.")
    if world.since("5.27"):
        r, spec = world.k("RIG"), world.k("BUILDS")["rig"]
        out.append(f"legend: build → rig M-07 makes a rig, S1 and on, for that rock (S1 → plant M-09 changes the rock while it stands at RING). "
                   "The next drone that leaves RING on a haul takes it there first and bolts it on; if its own rock is another it then "
                   "comes home to fill up. A rig can't be moved again. In sunlight it saws "
                   f"{r['saw_step'] * cfg.STEPS_PER_H / G_PER_T:.0f} t of rock an hour, leaves the slag there, and slings the metal to RING as slugs of a few "
                   f"kg, one a second; RING's track catches them {r['flight_h'][0]:g} to {r['flight_h'][1]:g} h later and passes them to the yard as "
                   f"{_t(r['bundle_g'])} chunks of pure metal, which a furnace melts like any other. It needs no crew, no ice and no "
                   f"deuterium. Its hull is worth {r['hulls']} drones' and is never mended, and it glows while it works.")
    if world.since("5.28"):
        r = world.k("RIG")
        out.append(f"legend: D2 → guard M-07 (or build → drone guard M-07) stands a drone by the rig there, or takes the rig out itself if it still "
                   f"stands at RING. While the rig works the guard's saw feeds it, {r['feed_step'] * cfg.STEPS_PER_H / G_PER_T:.0f} t of rock an hour more to cast and "
                   "sling, and burns no ice and no D. If anything comes for the rig, the saw turns on that, and the fire goes to the drone before the rig. "
                   f"It runs for RING at {world.k('FIGHT')['nerve'] / fight.HULL if world.fights is not None else 0.5:g} of its hull, or at guard M-07 nerve[x], and goes back when it's mended. Its crew's shift "
                   "runs on out there, and nothing sends it home: a worn crew saws slower, for the rig and at ants, down to a quarter, until it has rested (D2 → rest then guard M-07). When the rig is gone it comes home and holds.")
    if world.since("5.9"):
        mend = ("Only rest makes up for it: whole hours docked at RING in a row, so a refuel stop's minutes "
                "don't count, and a chunk brought home is the job, not a rest." if world.since("5.19") else
                "Rest at RING and a chunk brought home make up for some of it.")
        out.append("legend: every drone has a crew, and crews keep score: a drift on dry tanks, a leg that "
                   f"crawls past a day, a rock cut down to nothing under them. {mend} A sore enough crew cuts "
                   "slower. You hear of them through the "
                   "foreman at RING, who sees a crew only when it docks and likes to say it's fine.")
    if world.since("5.10"):
        mo = world.k("MORALE")
        out.append(f"legend: a crew's shift runs from its last stand-down, {mo['stand_h']} h in a row docked at RING "
                   f"(a quick refuel is not one). Past {mo['shift_h']} h on shift every hour wears them, and a leg "
                   f"past {mo['crawl_h']:g} h is a long crawl. D1 → rest flies it home, stands it down "
                   f"{mo['stand_h']} h, then takes up the order it had (D1 → rest then haul M-05 gives it a new one); a drone on hold at RING stands down too, and its next shift starts at the end of those {mo['stand_h']} h, docked or not. A sore crew works "
                   "to rule: it cuts slower and brings home only part of the chunk you ask. A crew worn far enough "
                   "won't fly at all until rest at RING brings it round.")
    if world.since("5.21"):
        mo = world.k("MORALE")
        out.append(f"legend: haul ... pay[kg] pays the crew that much banked Ni each hour past its "
                   f"{mo['shift_h']} h shift, out of the bank for good; {mo['wage_kg']:g} kg an hour buys off the "
                   f"hour's wear ({mo['tired_per_h']} of {mo['max']}), less buys off its share. No Ni in the "
                   "bank, no pay. Pay buys off the shift's wear, not a grievance.")
    if world.fights is not None and _fired_on(world):  # learned by meeting it: the brief says nobody else is here
        f = world.k("FIGHT")
        out.append(f"legend: whatever lives on some rocks spits slag at a ship docked there, and the hull wears. A drone "
                   f"goes on cutting and breaks off at {f['nerve'] / fight.HULL:g} of its hull, its part-cut chunk left "
                   f"in the rock; RING mends a whole hull in {f['mend_h']} h, then it takes up its order, starting with "
                   "its next `then` rock if it has one. haul ... nerve[x] stands and fights: while anything is at its hull "
                   "the saw goes to that and not to the rock, until it is gone or the hull is down to x. nerve[0] stands to "
                   "the end, and a hull at 0 is a wreck.")
    if world.since("5.20"):
        mo = world.k("MORALE")
        out.append("legend: crews talk when a drone docks at RING. A sore crew's grievance spreads to every "
                   "crew docked there with it, each taking on part of the gap between them; good heart doesn't "
                   "spread. One crew run into the ground wears the fleet down at the dock.")
    if world.since("5.18"):
        lo = world.k("LOAD")
        out.append(f"legend: before it cuts, a crew flies the leg home in its head, from where the rock will be "
                   f"when the cut is done. If the tanks won't bring your chunk home with {lo['spare_ice_t']:g} t of "
                   f"ice and {lo['spare_d_kg']:g} kg of D to spare, it cuts only what they will, in "
                   f"{lo['step_t']:g} t steps (short_load), and holds the order against you; if not even "
                   f"{lo['step_t']:g} t would get home, it flies home empty to fill up."
                   + (" A new order, or a new cap, at the rock has a part-cut load sized again, but what is cut comes along: "
                      "too_much_cut_t is a load the tanks won't bring home with that spare left." if world.since("5.29") else ""))
    if world.since("5.12"):
        out.append(f"legend: density is a rock's mass over its outline, in g/cm3; solid field rock reads "
                   f"{cfg.SOLID_G_PER_L / 1000:g}. Cutting takes a rock's outside, so a solid rock shrinks and "
                   "keeps its density; one that reads lighter than solid has lost mass from inside.")
    if any(r.odd and not world.odd_read(rid) for rid, r in world.probe_rocks().items()):  # hooks §3 survey, step 1
        out.append("legend: &survey gives what RING's instruments read of a body the survey can't explain, "
                   "each as a range that holds the true value; the ranges narrow the longer you watch, down to "
                   "what the instrument's own bias allows. A read seldom decides it alone, and a read can point "
                   "the wrong way. &stakes says what it would hold if "
                   "it is the rich kind. Docking settles it.")
    return out


# -- reading a reply

_WORDY = re.compile(r"[A-Za-z0-9{}\[\]|→<>-]")


def signoff(line):
    """A line with no letter, digit or CHOFF mark (a 🥔, a ✨) is a sign-off, not an
    order; the arbor tournament refused two whole replies over one potato."""
    return not _WORDY.search(line)


_CHOFF_MARK = re.compile(r"^(?:\[[a-z_]+:[^\]]*\]|&[a-z_]+:\S*)\s*$")


def choff_mark(line):
    """A bare CHOFF context or pattern line ([context:...], &pattern:...|) frames a reply
    and orders nothing. PROTEGE's whole match 8 bounced on one [context:...] line."""
    return bool(_CHOFF_MARK.match(line))


_ORDER = re.compile(r"^([A-Za-z][\w,\s]*?)\s*(?:→|->)\s*(.*)$")
# FENNEC (match 9) wrote «log: h192. Rested D1 …» and lost a rouse twice: a log or note line
# with a colon is still prose for the spectator or the next waking self, never an order.
_PROSE = re.compile(r"^(log|note)\s*:\s*(.*)$", re.I)


# a log/note whose prose is itself an order (`note: D1 → haul M-03`) is refused, not filed:
# an order the door didn't read must never pass quietly (Sonnet review, PR 65)
_ORDER_WHO = re.compile(r"^\s*(?:[DTFS]\d+|build|furnace|cancel|R\d+)\s*(?:→|->)", re.I)


def _not_an_order(line):
    """The refusal for a line that is not WHO → WHAT, saying what the door looked for."""
    if "→" in line or "->" in line:
        return (f"&refused|{line}|WHO must be a unit or a verb the report names (D1, F2, build, cancel), "
                f"alone before the arrow|fix: e.g. D1 → haul M-03|")
    if re.match(r"^[A-Za-z][\w ]{0,20}:", line):
        return (f"&refused|{line}|this line has a colon where an order has an arrow, so it was not "
                f"read as an order|fix: WHO → WHAT, e.g. D1 → haul M-03; prose goes after log → or note →|")
    return f"&refused|{line}|fix: write WHO → WHAT, e.g. D1 → haul M-03|"
_HAUL = re.compile(r"^haul\s+((?:[MQ]-\d+|NEST))((?:\s+\w+\[[^\]]*\])*)\s*$", re.I)
_HAUL_53 = re.compile(r"^haul\s+((?:[MQ]-\d+|NEST))((?:\s+then\s+(?:[MQ]-\d+|NEST))*)((?:\s+\w+\[[^\]]*\])*)\s*$", re.I)
_GUARD = re.compile(r"^guard\s+([A-Za-z]+-?\d*)(?:\s+nerve\[([^\]]*)\])?\s*$", re.I)
_THEN = re.compile(r"then\s+((?:[MQ]-\d+|NEST))", re.I)
_OPT = re.compile(r"(\w+)\[([^\]]*)\]")


def parse(world, text, seat="P"):
    """Return (orders, refusals). Orders is a JSON-able dict; refusals are CHOFF lines."""
    if seat == "H":
        from . import hive_dialect
        return hive_dialect.parse(world, text)
    orders, refusals = _parse(world, text)
    if world.hive is not None and world.since("5.15"):  # a fix line may name NEST; the echoed line stays theirs
        refusals = [_refusal_names(world, r) for r in refusals]
    return orders, refusals


def _refusal_names(world, r):
    head, sep, rest = r.partition("|")
    line, sep2, fix = rest.partition("|")
    if fix.startswith("fix: no rock "):  # names what they typed, whatever it was
        return r
    return head + sep + line + sep2 + _probe_names(world, fix) if sep2 else _probe_names(world, r)


def _rid(world, typed):
    """A rock the probe named: 5.15 reads the survey's name for NEST as NEST, and the word
    NEST itself as no rock at all (None)."""
    rid = typed.upper()
    if world.hive is None or not world.since("5.15"):
        return rid
    if rid == "NEST":
        return None
    return "NEST" if rid == world.nest_alias else rid


def _parse(world, text):
    orders = {"tasks": {}, "builds": [], "furnace": None, "log": [], "note": None,
              "register": None, "feedback": None}
    if world.since("5.1"):
        orders["cancel"] = []
    refusals, guards = [], []  # guards: 5.28, orders to stand by a rig, checked once the whole reply is read
    lines = text.replace("\r", "").split("\n")
    in_fb, fb = False, []
    for raw in lines:
        line = raw.strip()
        if in_fb:
            if "{branch_end:F}" in line:
                fb.append(line.split("{branch_end:F}")[0])
                in_fb = False
            else:
                fb.append(line)
            continue
        if not line or line.startswith("#") or signoff(line) or choff_mark(line):
            continue
        if line.startswith("{branch:F}"):
            rest = line[len("{branch:F}"):]
            if "{branch_end:F}" in rest:
                fb.append(rest.split("{branch_end:F}")[0])
            else:
                fb.append(rest)
                in_fb = True
            continue
        if line.startswith("{state:"):
            orders["register"] = line
            continue
        if line.startswith("legend:"):
            continue
        m = _PROSE.match(line) or _ORDER.match(line)
        if m and m.re is _PROSE and _ORDER_WHO.match(m.group(2)):
            refusals.append(f"&refused|{line}|this reads as a {m.group(1).lower()}, so the order in it "
                            f"was not taken|fix: put the order on its own line, e.g. "
                            f"{m.group(2).strip()}|")
            continue
        if not m:
            refusals.append(_not_an_order(line))
            continue
        who, what = m.group(1).strip(), m.group(2).strip()
        key = who.lower()
        if key == "log":
            orders["log"].append(what)
        elif key == "note":
            orders["note"] = (orders["note"] + "\n" if orders["note"] else "") + what
        elif key == "build":
            for item in [x.strip() for x in what.split(",") if x.strip()]:
                if world.since("5.3") and item.lower() in ("scoop", "coupled", "slot"):
                    b = _build_item(world, item, orders["builds"], refusals)
                    if b:
                        orders["builds"].append(b)
                elif item.lower() in world.k("BUILDS"):
                    orders["builds"].append(item.lower())
                elif world.since("5.3") and item.split()[0].lower() in world.k("BUILDS"):
                    b = _build_item(world, item, orders["builds"], refusals)
                    if b:
                        orders["builds"].append(b)
                        if isinstance(b, dict) and "task" in b:
                            guards += _guarded(f"build → {item}", b["task"])
                elif not item.startswith("<") and item != "...":
                    refusals.append(f"&refused|build {item.lower()}|fix: one of {', '.join(world.k('BUILDS'))}|")
        elif key == "cancel":
            if not world.since("5.1"):
                refusals.append(f"&refused|{line}|fix: cancel arrives in rules 5.1; this match is "
                                f"{world.rules}|")
                continue
            for item in [x.strip().lower() for x in what.split(",") if x.strip()]:
                if item in world.k("BUILDS") or item == "all":
                    orders["cancel"].append(item)
                elif world.since("5.5") and re.fullmatch(r"#\d+", item):
                    orders["cancel"].append(item)  # 5.5: one build, by its number in the report
                elif not item.startswith("<"):
                    kinds = ", ".join(world.k("BUILDS"))
                    refusals.append(f"&refused|cancel {item}|fix: cancel → a kind ({kinds}) or all, "
                                    f"no furnace or order after it (only builds still waiting for metal)|")
        elif key == "furnace" or (world.since("5.5") and re.fullmatch(r"f\d+", key)):
            policies = ("now", "dawn", "fit") if world.since("5.5") else ("now", "dawn")
            fm = _OPT.fullmatch(what.replace(" ", ""))
            if key != "furnace" and world.furnace(key.upper()) is None:
                refusals.append(f"&refused|{line}|fix: no furnace {key.upper()}; furnaces are "
                                f"{','.join(f.id for f in world.furnaces)}|")
            elif fm and fm.group(1) == "start" and fm.group(2) in policies:
                if key == "furnace":
                    orders["furnace"] = {"start": fm.group(2)}
                else:  # 5.5: one furnace's own policy
                    orders.setdefault("furnaces", {})[key.upper()] = fm.group(2)
            else:
                who_ = "furnace" if key == "furnace" else key.upper()
                refusals.append(f"&refused|{who_} → {what}|fix: {who_} → "
                                + ", ".join(f"start[{p}]" for p in policies) + "|")
        elif world.rigs is not None and re.fullmatch(r"s\d+", key):
            _plant(world, key.upper(), what, line, orders, refusals)
        else:
            ids = [x.strip().upper() for x in who.split(",") if x.strip()]
            bad = [x for x in ids if x not in world.ships]
            if bad:
                units = ','.join(sorted(world.ships, key=lambda k: int(k[1:])))
                coming = bad == [f"D{world.next_ship}"] and any(b["kind"] == "drone" for b in world.builds)
                refusals.append(f"&refused|{line}|fix: no unit {','.join(bad)}; units are {units}"
                                + (f" ({bad[0]} is still being built and takes orders once it stands)" if coming else "")
                                + "|")
                continue
            tugs = [x for x in ids if world.ships[x].kind == "tug"]
            if what.lower().startswith("tug") and world.since("5.8"):
                task = _tug_task(world, what, line, refusals, ids, tugs)
            elif tugs and what.strip().lower() == "rest":  # 5.10: a tug has no crew to stand down
                refusals.append(f"&refused|{line}|fix: a tug has no crew to rest: {tugs[0]} → hold, or home|")
                continue
            elif tugs and re.search(r"\bguard\b", what, re.I) and world.since("5.28"):
                refusals.append(f"&refused|{line}|fix: a tug has no saw to guard with; a drone does: D1 → guard M-03|")
                continue
            elif tugs and what.lower().startswith("haul"):
                refusals.append(f"&refused|{line}|fix: a tug moves rocks, it doesn't cut them: "
                                f"{tugs[0]} → tug M-03 r[100000] (km), or home, or hold|")
                continue
            else:
                task = _task(world, what, line, refusals)
            if task:
                guards += _guarded(line, task)
                for sid in ids:
                    if sid in orders["tasks"]:  # round 18: the first was silently replaced, and cost a day
                        refusals.append(f"&refused|{line}|{sid} already has an order in this reply "
                                        f"({order_words(orders['tasks'][sid])}); one line per unit, so the "
                                        f"earlier stands|")
                        continue
                    orders["tasks"][sid] = task
    for line, rid in guards:  # 5.28: whatever this reply builds, plants or cancels, will there be a rig?
        sent = orders.get("rigs", {})
        if not (any(isinstance(b, dict) and b["kind"] == "rig" and b["target"] == rid for b in orders["builds"])
                or any((q.at if q.up else sent.get(q.id, q.want)) == rid for q in world.rigs.values())
                or any(b["kind"] == "rig" and b.get("target") == rid for b in _uncancelled(world, orders["cancel"]))):
            refusals.append(f"&refused|{line}|fix: no rig stands on {rid} or is meant for it, so there is nothing to guard; "
                            f"build → rig {rid} in the same reply makes one|")
    if fb:
        orders["feedback"] = "\n".join(fb).strip()
    return orders, refusals


_TUG = re.compile(r"^tug\s+((?:[MQ]-\d+|NEST))\s+r\[\s*([\d,_.]+)\s*\]\s*$", re.I)


def _tug_task(world, what, line, refusals, ids, tugs):
    """5.8: `T1 → tug M-07 r[105000]` drives M-07's orbit to that radius in km."""
    drones = [x for x in ids if x not in tugs]
    if drones:
        refusals.append(f"&refused|{line}|fix: only a tug can tug; {', '.join(drones)} "
                        f"{'is a drone' if len(drones) == 1 else 'are drones'} (build → tug)|")
        return None
    m = _TUG.match(what)
    if not m:
        refusals.append(f"&refused|{line}|fix: tug ROCK r[km], e.g. {ids[0]} → tug M-07 r[105000]|")
        return None
    rid, km = _rid(world, m.group(1)), m.group(2).replace(",", "").replace("_", "")
    if rid not in world.probe_rocks():
        refusals.append(f"&refused|{line}|fix: no rock {m.group(1).upper()}|")
        return None
    if world.since("5.15") and world.prock(rid).mass > cfg.ROCK_MASS_T[1] * G_PER_T:  # 5.15: NEST, at 40 kt, is past what a tug moves
        refusals.append(f"&refused|{line}|fix: {m.group(1).upper()} is {world.prock(rid).mass / G_PER_T / 1000:.0f} kt, "
                        f"more than a tug can move; tug a rock under {cfg.ROCK_MASS_T[1] / 1000:.0f} kt|")
        return None
    try:
        r = float(km) * 1000.0
    except ValueError:
        r = -1.0
    lo, hi = cfg.SAFE_R * 1.2, cfg.FIELD_R[1] * 1.2
    if not lo <= r <= hi:
        refusals.append(f"&refused|{line}|fix: r between {lo / 1e3:,.0f} and {hi / 1e3:,.0f} km|")
        return None
    return {"do": "tug", "rock": rid, "r": r}


def _rig_rock(world, typed, line, refusals):
    """5.27: a rock a rig can go to, or None after a refusal."""
    rid = _rid(world, typed)
    if rid not in world.probe_rocks():
        refusals.append(f"&refused|{line}|fix: no rock {typed.upper()}|")
        return None
    if world.prock(rid).mass <= 0:
        refusals.append(f"&refused|{line}|fix: {typed.upper()} is spent; name a rock with something left in it|")
        return None
    return rid


def _guarded(line, task):
    """5.28: [(the seat's line, rock)] if this order is to guard, now or after a rest."""
    task = task.get("then") if task["do"] == "rest" else task
    return [(line, task["rock"])] if isinstance(task, dict) and task["do"] == "guard" else []


def _uncancelled(world, items):
    """The queued builds that will be left once `apply` has cancelled these."""
    left = [b for i, b in enumerate(world.builds, 1) if f"#{i}" not in items or b["stage"] != "wait"]
    for kind in (x for x in items if not x.startswith("#")):
        waiting = [b for b in left if b["stage"] == "wait" and kind in ("all", b["kind"])]
        for b in waiting if kind == "all" else waiting[-1:]:
            left = [x for x in left if x is not b]
    return left


def _plant(world, qid, what, line, orders, refusals):
    """5.27: `S1 → plant M-07`: the rock a rig that still stands at RING is meant for."""
    q = world.rigs.get(qid)
    m = re.fullmatch(r"plant\s+([A-Za-z]+-?\d*)", what.strip(), re.I)
    coming = [(n, b) for n, b in enumerate(world.builds, 1) if b["kind"] == "rig"]
    if q is None and qid in [f"S{world.next_rig + i}" for i in range(len(coming))]:  # balance test: seven seats were told to build another
        n, b = coming[int(qid[1:]) - world.next_rig]
        refusals.append(f"&refused|{line}|fix: {qid} is " + (
            f"still waiting in the line; cancel → #{n} and build → rig ROCK sends it to another rock|" if b["stage"] == "wait" else
            "being built; its rock can be changed only if a report finds it still at RING, and the next drone to leave takes it out|"))
    elif q is None:
        refusals.append(f"&refused|{line}|fix: no rig {qid}" + (f"; rigs are {', '.join(world.rigs)}" if world.rigs else
                        "; build → rig ROCK makes one") + "|")
    elif q.at != "RING":
        refusals.append(f"&refused|{line}|fix: {qid} is {'bolted to ' + q.at if q.up else 'on its way'} and can't be moved; "
                        f"build → rig ROCK makes another|")
    elif not m:
        refusals.append(f"&refused|{line}|fix: {qid} → plant ROCK, e.g. {qid} → plant M-07|")
    else:
        rid = _rig_rock(world, m.group(1), line, refusals)
        if rid:
            orders.setdefault("rigs", {})[qid] = rid


def _build_item(world, item, pending, refusals):
    """5.3: a build with words after its kind: `scoop F2`, `coupled F2`,
    `drone haul M-03 then M-05`. Returns the build, or None after a refusal."""
    kind, _, rest = item.partition(" ")
    kind, rest = kind.lower(), rest.strip()
    if kind == "drone" and rest.startswith("[") and rest.endswith("]"):  # the template once showed optional words so
        rest = rest[1:-1].strip()
    queued = list(world.builds) + [b if isinstance(b, dict) else {"kind": b} for b in pending]
    if kind == "drone":
        task = _task(world, rest, f"build → {item}", refusals)
        return {"kind": "drone", "task": task} if task else None
    if kind == "rig":
        rid = _rig_rock(world, rest, f"build → {item}", refusals)
        return {"kind": "rig", "target": rid} if rid else None
    if kind == "slot" and not rest:
        more = sum(1 for b in queued if b["kind"] == "slot")
        if world.slots + more >= cfg.SLOTS_MAX:
            refusals.append(f"&refused|build slot|fix: a works runs at most {cfg.SLOTS_MAX} slots; "
                            f"{world.slots} stand with {more} queued|")
            return None
        return "slot"
    if kind in ("scoop", "coupled") and not rest:
        refusals.append(f"&refused|build {item}|fix: name the furnace it goes on, e.g. build → {kind} F1|")
        return None
    if kind in ("scoop", "coupled"):
        fid = rest.upper()
        f = world.furnace(fid)
        nth = len(world.furnaces) + sum(1 for b in queued if b["kind"] == "furnace")
        if f is None and world.since("5.30") and re.fullmatch(r"F[1-9]\d*", fid):
            if int(fid[1:]) > nth:
                refusals.append(f"&refused|build {item}|fix: {kind} goes on a furnace that stands or is ahead of it in the line, "
                                f"one of {', '.join(f'F{n + 1}' for n in range(nth))}; a new one goes first: "
                                f"build → furnace, {kind} F{nth + 1}|")
                return None
        elif f is None:
            nxt = f"F{len(world.furnaces) + 1}"
            coming = [i + 1 for i, b in enumerate(world.builds) if b["kind"] == "furnace"]
            if coming and fid == nxt:  # KESTREL (tournament) and FENNEC (match 9) both did this
                refusals.append(f"&refused|build {item}|{fid} is not standing yet: it is the furnace "
                                f"queued as #{coming[0]}|fix: {kind} goes on a furnace that stands, "
                                f"one of {', '.join(g.id for g in world.furnaces)}; order {kind} {fid} "
                                f"after the report says {fid} stands|")
            else:
                refusals.append(f"&refused|build {item}|fix: {kind} goes on a furnace that stands, "
                                f"one of {', '.join(g.id for g in world.furnaces)}|")
            return None
        more = sum(1 for b in queued if b["kind"] == kind and b.get("target") == fid)
        if kind == "scoop":
            have, top = f.scoops if f else 1, cfg.SCOOPS_MAX
        else:
            have, top = sum(1 for c in world.coupled if c["furnace"] == fid), cfg.COUPLED_MAX
        if have + more >= top:
            refusals.append(f"&refused|build {item}|fix: {fid} has room for {top} {kind}"
                            f"{'s' if kind == 'scoop' else ' loops'}, and {have} stand"
                            f"{'s' if have == 1 else ''} with {more} queued|")
            return None
        return {"kind": kind, "target": fid}
    refusals.append(f"&refused|build {item}|fix: only drone takes an order (drone haul M-03), "
                    f"and scoop or coupled a furnace (scoop F1); {kind} takes nothing|")
    return None


def _task(world, what, line, refusals):
    w = what.strip()
    low = w.lower()
    if low in ("home", "hold") or (low == "rest" and world.since("5.10")):
        return {"do": low}
    rm = re.match(r"rest\s+then\s+(.+)$", w, re.I)
    if rm and world.since("5.10"):  # round 19: stand down, then a new order instead of the old one
        then = _task(world, rm.group(1), line, refusals)
        if then is None:
            return None
        if then["do"] not in ("haul", "guard"):
            refusals.append(f"&refused|{line}|fix: only a haul follows rest: rest then haul ROCK ..., e.g. rest then haul M-03; for a drone that "
                            f"stays in after its rest, order hold at RING: it stands down there just the same|")
            return None
        return {"do": "rest", "then": then}
    gm = _GUARD.match(w) if world.since("5.28") else None
    if gm:
        rid = _rig_rock(world, gm.group(1), line, refusals)
        if rid is None:
            return None
        task = {"do": "guard", "rock": rid}
        if gm.group(2) is not None:
            try:
                x = float(gm.group(2))
            except ValueError:
                x = -1.0
            if not 0.0 <= x <= 0.9:
                refusals.append(f"&refused|{line}|fix: nerve between 0 and 0.9 of a hull, e.g. guard {rid} nerve[0.3]|")
                return None
            task["nerve"] = int(round(x * fight.HULL))
        return task
    if low.startswith("guard") and world.since("5.28"):
        refusals.append(f"&refused|{line}|fix: guard ROCK [nerve[x]], the rock a rig stands on or is meant for, e.g. guard M-07|")
        return None
    hm = (_HAUL_53 if world.since("5.3") else _HAUL).match(w)
    if not hm:
        refusals.append(f"&refused|{line}|fix: haul ROCK [chunk[t]] [cruise[km/s]], or home, or hold"
                        + (", or guard ROCK" if world.since("5.28") else "")
                        + (", or rest" if world.since("5.10") else "") + ", "
                        f"e.g. haul M-03 chunk[400]|")
        return None
    rid = _rid(world, hm.group(1))
    if rid not in world.probe_rocks():
        refusals.append(f"&refused|{line}|fix: no rock {hm.group(1).upper()}|")
        return None
    task = {"do": "haul", "rock": rid}
    opts = hm.group(2) or ""
    if world.since("5.3"):
        typed = _THEN.findall(hm.group(2) or "")
        then = [_rid(world, r) for r in typed]
        opts = hm.group(3) or ""
        bad = [t.upper() for t, r in zip(typed, then) if r not in world.probe_rocks()]
        if bad:
            refusals.append(f"&refused|{line}|fix: no rock {','.join(bad)}|")
            return None
        if len(then) > cfg.THEN_MAX or len(set([rid] + then)) != len(then) + 1:
            refusals.append(f"&refused|{line}|fix: then names up to {cfg.THEN_MAX} other rocks, "
                            f"each once, e.g. haul M-03 then M-05 then M-08|")
            return None
        if then:
            task["then"] = then
    for k, v in _OPT.findall(opts):
        k = k.lower()
        try:
            x = float(v)
        except ValueError:
            refusals.append(f"&refused|{line}|fix: {k}[number]|")
            return None
        if k == "chunk":
            top = world.k("CHUNK_MAX") / G_PER_T
            if not 10.0 <= x <= top:
                why = ""
                if world.since("5.1") and x > top:
                    why = (f"; above {top:g} t a laden drive ({_laden_g(x):.2f} g at {x:g} t) "
                           f"can't hold itself off the giant ({_pull_g(cfg.SAFE_R):.2f} g "
                           f"where routes pass it)")
                refusals.append(f"&refused|{line}|fix: chunk between 10 and {top:g} t{why}|")
                return None
            task["chunk"] = int(round(x * G_PER_T))
        elif k == "cruise":
            if x < 0.0:
                refusals.append(f"&refused|{line}|fix: cruise ≥ 0 km/s (0 = no cap)|")
                return None
            if x > 0.0:
                task["cruise"] = x * 1000.0
        elif k == "pay" and world.since("5.21"):
            top = world.k("MORALE")["wage_kg"]
            if not 0.0 < x <= top:
                refusals.append(f"&refused|{line}|fix: pay between 1 and {top:g} kg of Ni an hour past "
                                f"the shift ({top:g} buys off the whole hour's wear)|")
                return None
            task["pay"] = int(round(x * 1000))
        elif k == "nerve" and world.since("5.24"):
            if not 0.0 <= x <= 0.9:
                refusals.append(f"&refused|{line}|fix: nerve between 0 and 0.9 of a hull, e.g. nerve[0.3]|")
                return None
            task["nerve"] = int(round(x * fight.HULL))
        else:
            refusals.append(f"&refused|{line}|fix: options are chunk[t] and cruise[km/s]"
                            + (" and pay[kg]" if world.since("5.21") else "") + "|")
            return None
    return task


def apply(world, orders):
    if "hive" in orders:
        from . import hive_dialect
        hive_dialect.apply(world, orders)
        return
    for sid, task in sorted(orders["tasks"].items()):
        if sid in world.ships:
            world.set_task(sid, dict(task))
    numbered = sorted({int(i[1:]) for i in orders.get("cancel", ()) if i.startswith("#")}, reverse=True)
    for n in numbered:  # last first, so the numbers the seat read still hold
        world.cancel_at(n)
    for item in orders.get("cancel", ()):
        if not item.startswith("#"):
            world.cancel_build(item)
    for item in orders["builds"]:
        if isinstance(item, dict):
            world.queue_build(item["kind"], target=item.get("target"), task=item.get("task"))
        else:
            world.queue_build(item)
    if world.since("5.30"):
        world.drop_orphans()
    if orders["furnace"]:
        for f in world.furnaces:
            f.start = orders["furnace"]["start"]
    for qid, rid in sorted(orders.get("rigs", {}).items()):  # 5.27
        q = (world.rigs or {}).get(qid)
        if q and q.at == "RING":
            q.want, q.why = rid, None
    for fid, start in sorted(orders.get("furnaces", {}).items()):  # 5.5
        world.furnace(fid).start = start

"""What the hive is shown and how its reply is read (rules 5.2).

Free to change, like dialect.py: tapes store parsed orders. The hive speaks
in weights only. No names, no arrows: three weighted states, each optional,
each replacing what stands for that verb.
"""

import re

from . import cfg, flight, rig
from .hive import BODY, CASTES, NEST, ORE, reach_kms, gap_to, hive_event, shares
from . import senses
from .forecast import crawl_h, hours_words
from .detmath import log, sqrt
from .mass import G_PER_T, total

VERBS = {"forage": "worker", "guard": "soldier"}
BROOD = ("worker", "soldier", "bank")
_BARE = re.compile(r"^\{state:(forage|guard|raid|brood|bank|hollow|stow|foul|carry)(?=[|\s}\[])", re.I)
_W = re.compile(r"^(forage|guard|raid|brood|bank|hollow|stow|foul)(?:\s+([A-Za-z][\w-]*))?\s*\[\s*([^\]]*)\]$", re.I)
_FROM = re.compile(r"^stow\s+from\s+([A-Za-z][\w-]*)\s+to\s+([A-Za-z][\w-]*)\s*\[\s*([^\]]*)\]$", re.I)  # 5.30
_HOLD = re.compile(r"^([A-Za-z][\w-]*)\s+until\s+h?\s*(\d+)$", re.I)
_MARCH = re.compile(r"^([A-Za-z][\w-]*)\s+gather\s+(\d+(?:\.\d+)?)\s*t?\s*,\s*workers\s+"
                    r"(?:(\d+)\s*h\s+behind|(once\s+it\s+holds))(?:\s*,\s*back\s+at\s+(\d+(?:\.\d+)?)\s*t?)?$", re.I)
_CARRY = re.compile(r"^([A-Za-z][\w-]*)\s+carry\s+(\d+(?:\.\d+)?)\s*t?$", re.I)
_ORDER = re.compile(r"^(log|note)\s*(?:→|->)\s*(.*)$", re.I)


def _t(grams):
    return f"{grams / G_PER_T:,.1f} t"


def _pct(w):
    return f"{w / 1000:.2f}".rstrip("0").rstrip(".") if w % 1000 else f"{w // 1000}.0"


def _body_t(pool):
    return _t(total(pool, ("fe", "ni", "ice")))


# NEST's larder Ni under this means brood and bank drained it: they wait on income, not on the split
PACE_NI_G = 500_000


def snapshot(world):
    """What the hive held as a rouse began, so the next report can say what
    the day did. Report-side only: kept on the Match, never hashed."""
    hv = world.hive
    rock = {rid: _seen(world, rid)[1] for rid in world.rocks}
    rock[NEST] = hv.nest.mass
    return {"t": world.t, "bank": hv.bank,
            "worker": hv.caste_total("worker"), "soldier": hv.caste_total("soldier"),
            "unseen": sorted(r for r in world.rocks if _seen(world, r)[0] < int(world.t / cfg.HOUR)),
            "rock": rock, "ni_held": _ni_held(hv), "lost": len(hv.lost), "cut": dict(world.rock_cut),
            "cached": _ni_cached(world), "lifting": _lifting(world), "lifting_by": _lifting_by(world),
            "stowed": {rid: total(r.cache) for rid, r in world.rocks.items() if r.cache},
            "slain": dict(hv.slain) if hv.slain else {},
            "miners": sorted(sid for sid, s in hv.sites.items() if s.grams("worker"))}


def _seen(world, rid):
    """5.25: (the hour it was last in sight of a site, its mass then). Exact and now before that."""
    book, s = (world.fog or {}).get("H", {}).get("rocks"), world.hive.sites.get(rid)
    if s is not None and any(s.grams(c) for c in CASTES):  # ants know what they stand on
        book = None
    return book[rid] if book and rid in book else [int(world.t / cfg.HOUR + 0.5), world.rocks[rid].mass]


HOURS_SHOWN = 10  # rocks that get their crawl flown ahead; each costs about 30 ms


def _lifting(world):
    """Nickel off the ants' piles in chunks still under the probe's saws. The `lifted` event
    comes only when a chunk is finished, so without this a theft under way read as "Ni won -4.4 t"."""
    return sum(g for _, g in _lifting_by(world).values())


def _lifting_by(world):
    """The same per drone: {ship: (the site it is lifting from, grams of Ni)}."""
    out = {}
    for s in list(world.ships.values()) + world.lost:
        g = s.cutting.get("lifted_ni", 0) if s.cutting else 0
        if g:
            at = _begun_at(world, s.id)
            out[s.id] = (at if at in world.hive.sites else s.at if s.at in world.hive.sites else NEST, g)
    return out


def _cut_before(world, e):
    """The `chunk_cut` a `lifted` event follows; it names the drone, which `lifted` doesn't."""
    return world.events[next(i for i, x in enumerate(world.events) if x is e) - 1]


def _lifted_at(world, e):
    """Where the metal in a `lifted` event lay. The event names the rock where the chunk was
    finished; a drone sent on mid-cut finishes it elsewhere, so nine hives read of a theft at a
    rock no ant had seen. The pile was at one of their own sites on that drone's way."""
    evs = world.events
    i = next(i for i, x in enumerate(evs) if x is e)
    cut = evs[i - 1]
    path = [cut["rock"]]
    for x in reversed(evs[:i - 1]):
        if x.get("ship") != cut["ship"]:
            continue
        if x["kind"] == "arrive" and x["at"] not in path:
            path.append(x["at"])
        if x["kind"] == "cutting":
            if x["rock"] not in path:
                path.append(x["rock"])
            break
    mine = [r for r in path if r in world.hive.sites and _held_by(world, r, e["t"])]
    return " or ".join(sorted(mine)) or e["rock"]


def _held_by(world, sid, t):
    """Had ants reached this site by time `t`?"""
    first = next((x["t"] for x in world.events if x["kind"] == "cohort_arrive" and x["at"] == sid), None)
    if sid == NEST or (first is None or sid in _camps(world)):
        return True  # NEST and 5.22's camps are held from the start
    return first <= t


def _camps(world):
    hv = world.hive
    rich = sorted(hv.home, key=lambda r: (-world.rocks[r].metal * world.rocks[r].ni, r))
    return rich[:world.k("HIVE").get("camps", 0)]


def _soldiers_at(world, sid, t):
    """Soldiers standing at a rock at time `t`, walked back from now through the launches and
    landings since. None at NEST, whose brood isn't in the events."""
    if sid not in world.rocks or sid not in world.hive.sites:
        return None
    now = world.hive.sites[sid].grams("soldier") / G_PER_T
    for e in world.events:
        if e["t"] > t and e["kind"] == "cohort_launch" and e["frm"] == sid:
            now += e["soldiers_t"]
        elif e["t"] > t and e["kind"] == "cohort_arrive" and e["at"] == sid:
            now -= e["soldiers_t"]
        elif e["kind"] == "fought" and e["at"] == sid and e["t"] - e["hours"] * cfg.HOUR >= t:
            now += e["soldiers_lost_t"]  # 5.24: a saw takes the soldiers first, so a theft mid-fight came after them
    rec = (world.fights or {}).get(sid)
    if rec is not None and rec["t0"] >= t:
        now += rec["soldier"] / G_PER_T
    return max(0.0, now)


def _stranded(world, sid):
    """A spent rock whose pellets can't move the ants on it: not on the best day the field can
    offer (no phase gap at all, to the nearest rail). Only a cohort landing with pellets left helps."""
    hv, s = world.hive, world.hive.sites.get(sid)
    if sid == NEST or s is None or world.rocks[sid].mass > 0:
        return False
    crew = [g for g in (s.grams(c) for c in CASTES) if g > 0]
    if not crew:
        return False
    # review of PR 101: a site sends a part of its ants when that is all another one lacks, so 30 t
    # of pellets under 500 t of ants still launched 43 t. Ask it of a party of 1 t, not of them all.
    dry = min(G_PER_T, *crew)
    pile = min(total(s.pellets, ORE), dry * world.k("HIVE")["pellet_pct"] // 100)
    have = world.k("HIVE")["ve"] * log((dry + pile) / dry)
    return have < _least_dv(world, sid)


def _least_dv(world, sid):
    """m/s for the shortest crawl from a rock on its best day: the nearest rail, no phase gap."""
    rails = [world.hive.nest.rail.radius] + [r.rail.radius for rid, r in world.rocks.items() if rid != sid]
    return min(flight.crawl_dv(world.rocks[sid].rail.radius, r, 0.0) for r in rails)


def _movable(world, sid):
    """The most ants a spent rock's pellets could carry off, in one party, on that best day."""
    x, term, ratio = _least_dv(world, sid) / world.k("HIVE")["ve"], 1.0, 0.0
    for n in range(1, 30):  # e^x - 1 by its series: x is under 1, and detmath has no exp
        term *= x / n
        ratio += term
    return total(world.hive.sites[sid].pellets, ORE) / ratio


def _ni_cached(world):
    """Nickel stowed inside rocks (5.13 caches)."""
    return sum(r.cache["ni"] for r in world.rocks.values() if r.cache)


def _begun_at(world, sid):
    for e in reversed(world.events):
        if e["kind"] == "cutting" and e.get("ship") == sid:
            return e["rock"]
    return None


def _probe_took(world, snap):
    """What the probe's drones and rigs took from each rock since the snapshot, by the engine's own
    tally, less what a drive-off put back. Metal lifted off an ant pile or a wreck never was rock and
    isn't in it. (Until round 27 this was pieced together from events; rigs were not in it.)"""
    then = snap.get("cut", {})
    return {rid: g - then.get(rid, 0) for rid, g in world.rock_cut.items() if g != then.get(rid, 0)}


def _rock(world, sid):
    return world.hive.nest if sid == NEST else world.rocks[sid]


def _ni_held(hv):
    """Larder nickel at every site plus nickel carried in cohorts."""
    return sum(s.larder["ni"] for s in hv.sites.values()) + sum(k.cargo["ni"] for k in hv.cohorts)


def _cap(world, sid):
    """Ore a site can eat an hour (5.3: NEST's rich faces are worked out)."""
    h = world.k("HIVE")
    return h.get("nest_eat_max", h["site_eat_max"]) if sid == NEST else h["site_eat_max"]


def _eat_h(world, sid):
    """Ore a site eats in the next hour, by the engine's rule."""
    h = world.k("HIVE")
    s = world.hive.sites[sid]
    if not s.bored:
        return 0
    ore = s.grams("worker") * h["eat_permille"] // 1000
    ore = min(ore, _cap(world, sid))
    ore = world.hive.foul_eat(world, sid, ore)  # 5.17: the engine's own rule, so the estimate can't drift
    ore = min(ore, _rock(world, sid).mass)
    hollow = world.hive.weights.get("hollow", {}).get(sid, 0)
    if hollow and _rock(world, sid).hollow is not None and not (sid != NEST and world.rocks[sid].cache
                                                                and total(world.rocks[sid].cache)):
        part = ore * hollow // 1000  # round 22: "eats 6.3 of 10 t/h" while tunnelling at half pace
        ore = ore - part + part * world.k("HIVE")["tunnel_pct"] // 100
    return ore


def _flow(world, snap):
    """The day just run, from the rouse-start snapshot: ore eaten, where the
    kept nickel went, and what set the pace."""
    hv = world.hive
    h = world.k("HIVE")
    hours = (world.t - snap["t"]) / cfg.HOUR
    if hours <= 0:
        return []
    # ore eaten: every site the hive held at the rouse start, against its rock then, less
    # what the probe's drones cut from it (round 5, SEDGE: "ate 1,307.6 t" while M-02 ate
    # 4.4 t/h; the rest was the probe's saw). Clamped: a rock can't lose less than was cut.
    # round 15: metal stowed into a rock today made it heavier; that is not ore uneaten
    stowed = {}
    for e in world.events:
        if e["t"] >= snap["t"] and e["kind"] == "stowed" and e.get("t_"):
            stowed[e["rock"]] = stowed.get(e["rock"], 0) + round(e["t_"] * G_PER_T)
    shrank = {sid: snap["rock"][sid] - (_rock(world, sid).mass if sid == NEST else _seen(world, sid)[1]) + stowed.get(sid, 0)
              for sid in hv.sites if sid in snap["rock"] and sid not in snap.get("unseen", ())}
    took = _probe_took(world, snap) if world.probe else {}
    sawn = {sid: max(0, min(shrank[sid], took.get(sid, 0))) for sid in shrank
            if sid != NEST or world.since("5.15")}  # round 15: from 5.15 the stranger cuts NEST too
    ate = sum(shrank.values()) - sum(sawn.values())
    came = {e["at"] for e in world.events if e["t"] >= snap["t"] and e["kind"] == "cohort_arrive"}
    fed = {e["at"] for e in world.events if e["t"] >= snap["t"] and e["kind"] == "cohort_arrive" and e.get("workers_t", 1)} | set(snap.get("miners", hv.sites)) | {sid for sid, s in hv.sites.items() if s.grams("worker")}
    blind = [sid for sid in snap.get("unseen", ()) if sid in came and hv.sites[sid].bored]
    blind = f" (not counting {', '.join(blind)}, out of sight when the rouse began)" if blind else ""
    banked = hv.bank - snap["bank"]
    gone = hv.lost[snap["lost"]:]  # cohorts lost to the giant today: their bodies and cargo were kept, then lost
    lost_w = sum(total(k.castes["worker"], BODY) for k in gone)
    lost_s = sum(total(k.castes["soldier"], BODY) for k in gone)
    slain = {c: (hv.slain or {}).get(c, 0) - snap.get("slain", {}).get(c, 0) for c in CASTES}  # 5.24
    dw = hv.caste_total("worker") + lost_w + slain["worker"] - snap["worker"]
    ds = hv.caste_total("soldier") + lost_s + slain["soldier"] - snap["soldier"]
    bodies_ni = (dw + ds) * h["body_ni"] // 1000
    held = _ni_held(hv) + sum(k.cargo["ni"] for k in gone) - snap["ni_held"]
    cached = _ni_cached(world) - snap.get("cached", _ni_cached(world))
    thefts = [e for e in world.events if e["t"] >= snap["t"] and e["kind"] == "lifted" and e.get("ni_t")]
    under_saw = _lifting(world)
    lifted = max(0, sum(round(e["ni_t"] * G_PER_T) for e in thefts) - snap.get("lifting", 0) + under_saw)
    # round 15: stowed Ni moved out of "larders and carriers" without showing up anywhere, and a
    # theft read as the hive's own loss; both now have their own column, and the total adds up
    came = banked + bodies_ni + held + cached + lifted
    lines = [f"&status:flow|{hours:.0f} h|ate {_t(ate)} of ore{blind}|Ni won {_t(came)} ({came / G_PER_T / hours:.2f} t/h)"
             f"|bank {_signed(banked)}" + (f"|stowed in rocks {_signed(cached)}" if cached or snap.get("cached") else "")
             + f"|new bodies: workers {_signed(dw)} soldiers {_signed(ds)} (Ni {_t(bodies_ni)})"
             f"|larders and carriers {_signed(held)} Ni" + (f"|taken off your piles −{_t(lifted)} Ni" if lifted else "")
             + "|"]
    if lifted:  # round 22: "taken off your piles" named no site, and seats hunted the event list for it
        by, told = {}, {ship: g for ship, (_, g) in snap.get("lifting_by", {}).items()}
        parts = [(_cut_before(world, e)["ship"], _lifted_at(world, e), round(e["ni_t"] * G_PER_T)) for e in thefts]
        for ship, at, g in parts + [(ship, at, g) for ship, (at, g) in _lifting_by(world).items()]:
            g -= told.pop(ship, 0)  # in the last report already, before this drone's chunk was done
            by[at] = by.get(at, 0) + max(0, g)
        lines.append("&status:taken|" + "|".join(f"{at} {_t(g)} Ni" for at, g in sorted(by.items()) if g)
                     + ("|some of it is going as this is written" if under_saw else "") + "|")
    eaten_back = {rid: g for rid, g in ((rid, snap.get("stowed", {}).get(rid, 0) + stowed.get(rid, 0)
                                         - sum((world.rocks[rid].cache or {}).values()))
                                        for rid in hv.sites if rid != NEST) if g >= G_PER_T and not sawn.get(rid)}
    gone_stow = {rid: eaten_back.pop(rid) for rid in sorted(eaten_back) if rid not in fed}
    if gone_stow:  # round 31: a drone cut a shut rock open, and the report said the hive had eaten it
        lines.append("&status:stow_lost|stowed metal gone from a rock none of your workers were on: "
                     + ", ".join(f"{rid} {_t(g)}" for rid, g in gone_stow.items()) + "|")
    if eaten_back:  # a hive read "ate 262 t of ore" for its own stow going in and out of the rock
        lines.append("&status:eaten_back|of that ore, metal you had stowed: "
                     + ", ".join(f"{rid} {_t(g)}" for rid, g in sorted(eaten_back.items())) + "|")
    lost_rock = {sid: g for sid, g in sawn.items() if g > 0}
    if lost_rock:  # a rock can be weighed; who cut it is not said
        lines.append("&status:rock_lost|ore gone from rocks you have dug into that your ants did not eat; something cut it away|" + "|".join(
            f"{sid} {_t(g)}" for sid, g in sorted(lost_rock.items())) + "|")
    if gone:
        lines.append("&status:lost|" + "|".join(
            f"{k.id} fell into the giant with {_t(total(k.castes['worker'], BODY) + total(k.castes['soldier'], BODY))}"
            f" of bodies and {_t(k.cargo_mass)} of cargo (counted above as kept, then lost)" for k in gone) + "|")
    if any(slain.values()):
        lines.append("&status:slain|a saw got " + " and ".join(f"{_t(g)} of {c}s" for c, g in slain.items() if g)
                     + "; what was made this rouse is counted above|")
    lines.extend(_pace(world, h, hours, banked, bodies_ni, dw + ds, held, cached, lifted))
    return lines


def _pace(world, h, hours, banked, bodies_ni, bodies, held, cached, lifted):
    """What held brood and bank back over the rouse. Round 22: the line named ore whenever the
    larder was low, so hives short of ice, robbed, or with 10 t on the road were told to dig."""
    hv = world.hive
    lar, brood = hv.sites[NEST].larder, hv.weights["brood"]
    cap = h["brood_g_h"] / G_PER_T
    lines = []
    ants = sum(brood.get(c, 0) for c in CASTES) * h["brood_g_h"] // sum(brood.values())  # g/h its share allows
    ice_pm = 1000 - h["body_fe"] - h["body_ni"]
    hungry = ants and lar["ice"] * 1000 < ants * ice_pm  # not one hour's brood of ice in the larder
    if hungry and lar["ni"] * 1000 >= ants * h["body_ni"] and bodies < ants * hours * 0.95:
        w = hv.sites[NEST].grams("worker")
        lines.append(f"&status:pace|brood waits on ice: it made {_t(max(0, bodies))} of the {_t(ants * hours)} its "
                     f"share allows, and the larder holds {_t(lar['ice'])}; a t of body takes {ice_pm / 1000:g} t of "
                     f"ice, and the {_t(w)} of workers at NEST graze {w * h['graze_permille'] / 1000 / G_PER_T:.2f} t "
                     f"an hour ({h['graze_permille'] / 1000:g} t per t, idle ones too)|")
    at_nest = (banked + bodies_ni) / G_PER_T / hours
    if lar["ni"] < PACE_NI_G and at_nest < cap and not lines:
        # CHOFF SPACE 5.13: 0.12 t/h three rouses running while "Ni kept" rose to 0.40; the rest was
        # piling up in larders and carriers away from NEST, so ore eaten was not what held the pace
        piled, taken, put = (g / G_PER_T / hours for g in (held, lifted, cached))
        won = at_nest + piled + taken + put
        road = sum(k.cargo["ni"] for k in hv.cohorts) + sum(
            s.larder["ni"] for sid, s in hv.sites.items() if sid != NEST)
        away = max(piled, taken)
        if away > 0 and away >= won / 3:
            why = (f"; {taken:.2f} t an hour more was taken off your piles, so theft and ore eaten set the pace" if taken > piled else
                   f"; {piled:.2f} t an hour more piled up in larders and carriers on the way, so carrying it to NEST "
                   f"sets the pace{' of brood and bank (Ni stowed in a rock none of your workers eat counts as kept without the walk)' if world.since('5.15') else ''}")
        else:
            why = ", so ore eaten sets the pace"
        lines.append(f"&status:pace|brood and bank can take {cap:g} t an hour; nickel reached them at "
                     f"{max(0.0, at_nest):.2f} t an hour{why}, not the brood split"
                     + (f"; {_t(road)} of Ni is on the road or in rock larders now" if road >= PACE_NI_G else "") + "|")
    share = brood.get("bank", 0) * h["brood_g_h"] // sum(brood.values())
    if share and lar["ni"] >= max(2 * G_PER_T, 4 * share):  # it saw bank sit flat for days under a full larder
        lines.append(f"&status:bank|{_t(lar['ni'])} of Ni waits in NEST's larder: bank[{_pct(brood['bank'])}] moves "
                     f"at most {share / G_PER_T:g} t an hour|")
    return lines


def _signed(g):
    return f"{'+' if g >= 0 else '−'}{abs(g) / G_PER_T:,.1f} t"


def _forage(world):
    """Where each caste is wanted against where it is, and why a share waits."""
    hv = world.hive
    h = cfg.HIVE
    lines = []
    for caste, kind in (("worker", "forage"), ("soldier", "guard")):
        weights = hv.weights[kind]
        live = {t: w for t, w in weights.items()
                if t == NEST or (t in world.rocks and (kind == "guard" or world.rocks[t].mass > 0))}
        want = shares(hv.caste_total(caste), live)
        spare = {sid: hv.sites[sid].grams(caste) - want.get(sid, 0) for sid in hv.sites}
        bits = []
        for tgt in sorted(set(want) | {s for s in hv.sites if hv.sites[s].grams(caste) > 0},
                          key=lambda k: (k != NEST, k)):
            have = hv.sites[tgt].grams(caste) if tgt in hv.sites else 0
            coming = hv.inbound(caste, tgt)
            bit = f"{tgt} wants {_t(want.get(tgt, 0))} has {_t(have)}"
            if coming:
                bit += f" (+{_t(coming)} crawling in, carriers and all)"
            short = want.get(tgt, 0) - have - coming
            if short > 0:
                bit += _why_waits(world, caste, tgt, short, spare, coming, want)
            bits.append(bit)
        stuck = sorted(sid for sid in hv.sites if hv.sites[sid].grams(caste) > 0 and _stranded(world, sid))
        if stuck:  # round 22: 12 hives had ants on a dead rock, and every share was reckoned on them too
            bits.append("stranded, and still counted in the shares: " + ", ".join(
                f"{_t(hv.sites[sid].grams(caste))} at {sid}" for sid in stuck))
        lines.append(f"&status:{kind}|{caste}s|" + "|".join(bits) + "|")
    return lines


def _why_waits(world, caste, tgt, short, spare, coming, want):
    """Mirror Hive._allocate: a donor sends min(its spare, the shortfall), and only
    if that is a cohort's worth or the donor's whole (never NEST's since 5.4; 5.7: or
    the donor's share is 0 and it holds HIVE_ZERO_MIN); a launch can still be out of reach."""
    hv = world.hive
    if hv.sent is not None and (hv.gathering(tgt) if caste == "soldier" else hv.column_waits(world, tgt)):
        return ", waits: see its march"
    floor = world.k("HIVE")["cohort_g"]
    if caste == "soldier":  # 5.24
        floor = world.k("HIVE").get("soldier_cohort_g", floor)
    donors = [sid for sid, d in spare.items() if sid != tgt and d > 0 and not _stranded(world, sid)]
    movers = [sid for sid in donors if min(spare[sid], short) >= floor
              or (min(spare[sid], short) >= hv.sites[sid].grams(caste)
                  and not (sid == NEST and world.since("5.4")))
              or (world.since("5.7") and want.get(sid, 0) == 0
                  and hv.sites[sid].grams(caste) >= cfg.HIVE_ZERO_MIN)]
    if not movers:
        if coming:
            return ""  # the rest is rounding behind a cohort already on its way
        if short < G_PER_T // 20:  # "waits: it is 0.0 t short"
            return ""
        if short < floor:
            top = max(donors, key=lambda k: (spare[k], k), default=None)
            return (f", waits: it is {_t(short)} short, and a cohort is at least {_t(floor)} unless a site "
                    f"moves out whole" + (f" ({top} has {_t(spare[top])} spare; it launches once {tgt} is "
                                          f"{_t(floor)} short)" if top and spare[top] >= floor else ""))
        most = max([spare[sid] for sid in donors] + [0])
        return f", waits: a cohort leaves only with {_t(floor)} spare (most spare anywhere {_t(most)})"
    if all([sid, tgt] in hv.stuck for sid in movers):
        return f", waits: out of reach from {', '.join(movers)} (pellets or phase); tried each hour"
    return ""


def _hard(world, sid):
    """Does anything of the probe's stand on this site's rock? The ants there would know."""
    return world.probe and (any(s.at == sid for s in world.ships.values()) or bool(rig.at(world, sid)))


def _rig_sum(world, rid):
    """5.27: what it takes to break a rig, by the engine's own rates, and what it is worth."""
    f, r = world.k("FIGHT"), world.k("RIG")
    saw = f["saw_g_h"] / G_PER_T
    hull = r["hulls"] * f["hull_slag"] / (f["spit_permille"] / 1000) / G_PER_T  # t of soldiers times hours that use it up
    need = rig.gang_t(world)
    ni = r["dry_ni"] / G_PER_T
    day, on = _rock(world, rid).rail.period / cfg.HOUR, rig.day(world, rid)[1]
    one, two = ((rig.gang_t(world, n), rig.gang_t(world, n, 0)) for n in (1, 2))
    return (f"in sunlight its saw gets through {saw:g} t of ants an hour and its hull wears out under {hull:.0f} t-hours of soldiers, "
            f"so alone it takes about {need:.0f} t arriving together to break it; in the giant's shadow, {(1 - on) * day:.1f} h of every {day:.1f} there, it can't saw at all. "
            f"A drone that stands by it saws as fast, sun or no sun, and is spat at first: one of them makes it {one[0]:.0f} to {one[1]:.0f} t, two {two[0]:.0f} to {two[1]:.0f} t, "
            f"by how long they stand before they run, and less if they are hurt or worn out. A gang too small dies there. Its wreck is "
            f"{(r['dry_fe'] + r['dry_ni']) / G_PER_T:.0f} t of metal, {ni:g} t of it Ni, and workers dug in there keep "
            f"{ni * world.k('HIVE')['ni_keep_pct'] / 100:g} t of that")


def _rig_seen(world, rid, since):
    """5.28: what the hive has felt of drones beside a rig, and what the last fight there says. Never a count."""
    felt = [e for e in world.fog["H"]["felt"] if e["last_h"] >= since]
    glow, touch = [e for e in felt if e["kind"] == "glow" and e["rock"] == rid], [e for e in felt if e["kind"] == "touch" and e["site"] == rid]
    out = (f"felt there besides, by the ants on it: something else hard, last at h{touch[-1]['last_h']}, one drone or more, and a drone can leave" if touch else
           f"felt there besides: another saw at work, last at h{glow[-1]['last_h']}, one or more, and a drone's can leave" if glow else
           "felt there besides: no other saw since the last rouse. A drone whose saw is idle is dark, so that isn't proof")
    last = next((e for e in reversed(world.events) if e["kind"] == "fought" and e["at"] == rid and e["soldiers_lost_t"] > 0), None)
    if last:
        out += (f". Your last fight there ended h{last['t'] / cfg.HOUR:.0f}: {last['soldiers_lost_t']:.1f} t of soldiers lost in {last['hours']:.1f} h, "
                f"{last['soldiers_lost_t'] / last['hours']:.0f} t an hour")
    return out


OFFER_KMS = 1.2  # a march worth offering is a walk among neighbours
OFFER_T = 1000


def _army_words(hv, army):
    """Round 29: "you have 41.0 t", and no word that they stood at two sites, of which a gang never forms. It cost a day."""
    at = [(s.grams("soldier"), sid) for sid, s in sorted(hv.sites.items()) if s.grams("soldier") > 0]
    if not at:
        return " (all on the way)" if army else ""
    if len(at) == 1 and at[0][0] == army:
        return ""
    road = army - sum(g for g, _ in at)
    return " (" + ", ".join([f"{_t(g)} at {sid}" for g, sid in at] + ([f"{_t(road)} on the way"] if road > 0 else [])) + "; a gang leaves from one site)"


def _march_offer(world):
    """Round 24: the march was in the legend, and none of four hives ever wrote one. So say it where
    it is wanted: a rock a saw was felt on this rouse, or one the hive is about to dig into."""
    hv = world.hive
    if hv.weights.get("march") is None or world.fog is None or any(hv.gathering(r) and hv.weights["guard"].get(r) for r in hv.weights["march"]):
        return []  # one gang at a time: the guard state offered would starve the one that is gathering
    since = world.t / cfg.HOUR - cfg.ROUSE_H
    saw = {}
    for e in world.fog["H"]["felt"]:
        if e["kind"] in ("glow", "touch", "rig") and e["last_h"] >= since and not (e["kind"] == "rig" and senses.broken_h(world, e) is not None):
            saw[e["site"] if e["kind"] == "touch" else e["rock"]] = e["last_h"]
    bolted = {e["rock"]: e["first_h"] for e in world.fog["H"]["felt"] if e["kind"] == "rig" and e["last_h"] >= since and senses.broken_h(world, e) is None}
    army, out = hv.caste_total("soldier"), []
    for rid in sorted(world.rocks):
        s = hv.sites.get(rid)
        if hv.standing(rid) or hv.inbound("soldier", rid):
            continue  # soldiers are there or on their way already
        if rid in hv.weights["march"] or (s is not None and s.bored and rid not in bolted) or _seen(world, rid)[1] < OFFER_T * G_PER_T:
            continue
        wanted = hv.weights["forage"].get(rid, 0) > 0
        if not wanted and rid not in saw or reach_kms(world, NEST, rid)[0] > OFFER_KMS:
            continue
        hours = crawl_h(world, NEST, rid)
        out.append((rid not in bolted, rid not in saw, hours or 999, rid, wanted))
    if not out:
        return []
    _, cold, hours, rid, wanted = min(out)
    why = (f"something bolted to {rid} saws there since h{bolted[rid]} and doesn't leave: {_rig_sum(world, rid)}" if rid in bolted else
           f"your workers are bound for {rid} and have yet to dig in" if cold else
           f"a saw was at work on {rid} at h{saw[rid]}, and none of your ants has dug in there")
    dig = world.k("HIVE")["bore_g_h"] / G_PER_T
    say = (f"&status:offer|{why}|a crawl there from NEST is {hours_words(hours if hours < 999 else float('inf'))}, and workers "
           f"stand in the open until they have dug in, {dig / 30:g} h for 30 t of them; a saw that turns on them gets through "
           f"{world.k('FIGHT')['saw_g_h'] / G_PER_T:g} t an hour|")
    if rid in bolted:  # 5.28: what is felt and what it costs; how many go is the hive's to judge (round 26 copied the number offered)
        old = _guards_but(world, rid)
        guard = sorted(({k: g for k, g in shares(10, old).items() if g} | {rid: 90}).items())
        fed = {k: g for k, g in hv.weights["forage"].items() if k != rid and g > 0} or {NEST: 1}
        crew = max(25, min(60, -int(-3000 * G_PER_T // max(1, hv.caste_total("worker")))))  # 30 t of them, a cohort and a bit
        crew = max(crew, hv.weights["forage"].get(rid, 0) * 100 // (sum(hv.weights["forage"].values()) or 1))
        forage = sorted(({k: g for k, g in shares(100 - crew, fed).items() if g} | {rid: crew}).items())
        brood = world.k("HIVE")["brood_g_h"] / G_PER_T
        return [say + f"{_rig_seen(world, rid, since)}|you have {_t(army)} of soldiers{_army_words(hv, army)}; 10 t more is {10 / brood:.0f} h of all NEST's brood, "
                f"{world.k('HIVE')['body_ni'] / 100:.1f} t of Ni and {(1000 - world.k('HIVE')['body_fe'] - world.k('HIVE')['body_ni']) / 100:.1f} t of ice|how many to send is yours to judge. To go, put your own tonnes for N (5 or more) and write: "
                "{state:weighted|" + "".join(f"forage {k}[{g / 100:g}]|" for k, g in forage) + "}, {state:weighted|"
                + "".join(f"guard {k}[{g / 100:g}]|" for k, g in guard) + f"}} and {_march_echo(world, f'{rid} gather N t, workers once it holds')}; "
                "if you have too few, also {state:weighted|brood soldier[0.6]|brood worker[0.3]|bank[0.1]|}. The gang gathers at home and leaves by itself once one site can spare "
                "N, which takes about a ninth more than N in all|"]
    gang, guard = _gang_for(hv, rid, _guards_but(world, rid))
    if not gang:
        return [say + f"soldiers can go first and workers behind them, but no site can spare a gang of {OFFER_GANGS_T} t yet: that takes "
                f"one site with about {OFFER_GANGS_T * 21 / 20:g} t to spare, and {OFFER_GANGS_T * 4 / 3:.0f} t or more in all. You have "
                f"{_t(army)} of soldiers{_army_words(hv, army)}|"]
    return [say + "to send soldiers first, give it a share of forage and write these two lines: {state:weighted|"
            + "".join(f"guard {k}[{g / 100:g}]|" for k, g in guard) + f"}} and {_march_echo(world, f'{rid} gather {gang} t, workers 6 h behind')}. "
            f"Both are committed before you know how it went. With `workers once it holds` in place of `6 h behind` they wait "
            f"to see. You have {_t(army)} of soldiers|"]


def _piecemeal(world):
    """Round 27: two hives sent guards of 5 t one after another to a rock with a rig on it, and the sum above is not
    offered while soldiers stand there or walk there. So say what they walk into, and how to go together."""
    hv, out = world.hive, []
    if world.fog is None or hv.weights.get("march") is None:
        return []
    for e in world.fog["H"]["felt"]:
        if e["kind"] != "rig" or e["last_h"] < world.t / cfg.HOUR - cfg.ROUSE_H or senses.broken_h(world, e) is not None:
            continue
        rid, need = e["rock"], rig.gang_t(world)
        there, coming = hv.standing(rid), hv.inbound("soldier", rid)
        most = max((total(k.castes["soldier"], BODY) for k in hv.cohorts if k.dest == rid), default=0)
        if not there + coming or there + most >= need * G_PER_T:  # what is strung out over a day doesn't add up
            continue
        few = (f"{_t(there)} of your soldiers stand on {rid}" + (f" and {_t(coming)} are on the way there" if coming else "")
               if there else f"{_t(coming)} of your soldiers are on the way to {rid}")
        gang, m = hv.gathering(rid), hv.weights["march"].get(rid)
        if hv.gone is None:
            together = (f"To go together, first take {rid} off guard{' and clear its march ({state:march|none|} clears them all)' if m else ''}: with none of them there or on the way, "
                        "this report offers the order for one gang. A `gather` ordered while some are there or on the way may hold nobody back")
        elif gang:
            together = f"Its march holds the rest back until {_t(gang)} can leave together"
        else:
            together = (f"To hold the rest back until they can go together, write {_march_echo(world, f'{rid} gather N t, workers once it holds')} with your own tonnes for N"
                        + f": more than {_t(max(there + coming, hv.gone.get(rid, 0)))}, or those there and on the way count as the gang")
        out.append(f"&status:attention|{few}, and something is bolted to it since h{e['first_h']}: "
                   f"{_rig_sum(world, rid)}|{_rig_seen(world, rid, world.t / cfg.HOUR - cfg.ROUSE_H)}|a guard share alone sends soldiers as they are bred, 5 t and up at a time, and each "
                   f"such gang fights alone. {together}|")
    return out


OFFER_GANGS_T = 10


def _spent(world, rid):
    return rid != NEST and _seen(world, rid)[1] <= 0


def _guards_but(world, rid):
    """The guard shares that stand, without `rid` and without rocks that are spent: an offer that copied those
    kept soldiers on a bare spot (round 28)."""
    return {k: g for k, g in world.hive.weights["guard"].items() if k != rid and g > 0 and not _spent(world, k)} or {NEST: 1}


def _gang_for(hv, rid, old):
    """The biggest gang, in fives, that one site could send to `rid`, at most
    three quarters of the army, and the guard state that lets it go: (tonnes, [(target, hundredths), ...]) or (0, None)."""
    army = hv.caste_total("soldier")
    for gang in range(army * 3 // 4 // (5 * G_PER_T) * 5, OFFER_GANGS_T - 1, -5):
        for pct in range(min(100, -(-gang * G_PER_T * 105 // army)), 101, 3):  # a little over: the army grows, and shares with it
            guard = {k: g for k, g in shares(100 - pct, old).items() if g} | {rid: pct}
            want = shares(army, guard)
            if want[rid] >= gang * G_PER_T and any(s.grams("soldier") - want.get(sid, 0) >= gang * G_PER_T * 21 // 20
                                                   for sid, s in hv.sites.items() if sid != rid):
                return gang, sorted(guard.items())
    return 0, None


GANG_ARMY_T = 500


def _gang_army(hv, rid, gang):
    """5.31: about how big the army must be before a gang leaves for `rid`, if all that is missing hatches at NEST and
    the guards elsewhere fill up meanwhile; None if GANG_ARMY_T doesn't do it."""
    out = {s: hv.standing(s) + hv.inbound("soldier", s) for s in {*hv.sites, *hv.weights["guard"], *(k.dest for k in hv.cohorts)} - {NEST}}
    army = hv.caste_total("soldier")
    for a in range(army, GANG_ARMY_T * G_PER_T, G_PER_T // 2):
        want = shares(a, hv.weights["guard"])
        if want.get(rid, 0) - out.get(rid, 0) < gang:
            continue
        spare = a - want.get(NEST, 0) - sum(max(g, want.get(s, 0)) for s, g in out.items() if s != rid) - out.get(rid, 0)
        if max([spare] + [g - want.get(s, 0) for s, g in out.items() if s != rid]) >= gang:  # or those a rock no longer wants, once landed
            return a
    return None


def _gang_waits(world, rid, gang, want):
    """5.31: a gather waits for as long as it takes, so say what it lacks, whether that comes by itself, and the
    three ways out: a smaller gang, a bigger share, no march."""
    hv = world.hive
    there, road = hv.standing(rid), hv.inbound("soldier", rid)
    few = " and ".join([f"{_t(there)} there"] * bool(there) + [f"{_t(road)} on the way"] * bool(road))
    bit = f" to leave together, and no soldier leaves for {rid} before that" + (f" ({few} already, not counted)" if few else "")
    most, site = hv.spare(rid)
    lack = want - there - road  # what guard still wants there
    now = max(0, min(lack, most))
    army, w = hv.caste_total("soldier"), hv.weights["guard"]
    bit += (f"; guard wants {_t(max(0, lack))} more there" if lack < gang else "") + (
        f"; no site can spare that many, the most is {_t(max(0, most))} at {site}, and a gang doesn't form out of several sites" if most < gang else "")
    shut = (f"a hold keeps those at {site} there" if hv.held(world, site, rid) else
            f"{site} has too few pellets for the way" if now and not hv.reaches(world, site, rid, now) else "")
    if min(lack, most) >= gang:
        bit += f"; {site} has them, and " + (shut or "they leave within the hour")
    else:
        ever = _gang_army(hv, rid, gang)
        bred = hv.weights["brood"].get("soldier", 0) > 0
        bit += ("; guard sends nobody there, so it never leaves" if not w.get(rid) else
                f"; as guard stands even {GANG_ARMY_T} t of soldiers in all would not do, so it never leaves" if ever is None else
                "; you have enough in all, once those who are on the road or stand where guard no longer wants them have come together" if ever <= army else
                f"; as guard stands it leaves once you have about {_t(ever)} of soldiers in all, and you have {_t(army)}"
                + ("" if bred else ", with none being bred, so it never leaves")) + (f"; and {shut}" if shut else "")
    if min(lack, most) >= gang and not shut:
        return bit
    now //= G_PER_T
    least, few = world.k("HIVE")["soldier_cohort_g"], there + road
    ways = []
    if min(lack, most) < gang:
        if now * G_PER_T > max(few, least - 1):
            ways.append(f"gather {now} t, which " + (f"{site} can spare" if shut else "could leave at once"))
        elif few >= least:
            ways.append(f"gather {few // G_PER_T} t or less, and those there or on the way count as the gang")
        if w.get(rid, 0) < sum(w.values()):
            ways.append(f"give {rid} a bigger share of guard")
    ways.append(f"leave {rid} out of the march state and its soldiers go as they can be spared")
    return bit + "; or change it: " + ", ".join(ways)


def _march_lines(world):
    """5.25: how each march stands, and what keeps it."""
    hv, out = world.hive, []
    for rid, m in sorted((hv.weights.get("march") or {}).items()):
        want = {c: shares(hv.caste_total(c), hv.weights[k]).get(rid, 0) for c, k in (("soldier", "guard"), ("worker", "forage"))}
        gang = hv.gathering(rid)
        if gang:
            most, site = hv.spare(rid)
            bit = f"gathering {_t(gang)} of soldiers"
            if hv.gone is not None:
                bit += _gang_waits(world, rid, gang, want["soldier"])
            elif want["soldier"] < gang:
                bit += f", and guard wants only {_t(want['soldier'])} at {rid}: too few for this gang, which leaves once a bigger share or more brood fills it"
            elif most < gang:
                bit += (f"; as guard stands no site can spare that many, the most is {_t(max(0, most))} at {site}, and a gang "
                        f"doesn't form out of several sites: bring them together first, or gather fewer")
        else:
            bit = f"{_t(hv.standing(rid))} of soldiers stand there" + (
                f", {_t(hv.inbound('soldier', rid))} on the way" if hv.inbound("soldier", rid) else "")
        if _seen(world, rid)[1] <= 0:
            col = "the rock is spent, so no workers go"
        elif not want["worker"]:
            col = "forage sends no workers there"
        elif not hv.column_waits(world, rid):
            col = "the way is open for its workers"
        elif m["behind"] is None:
            col = "its workers wait until it holds"
            if not gang and 2 * want["soldier"] < m["gather"]:
                col += f", which takes {_t((m['gather'] + 1) // 2)} standing there, and guard wants only {_t(want['soldier'])}"
        elif rid in hv.sent:
            col = f"its workers may leave from h{hv.sent[rid][0] + m['behind']}"
        else:
            col = f"its workers wait for the gang, then {m['behind']} h more"
        out.append(f"&status:march|{rid}|{bit}|{col}|")
    return out


def report(world, note=None, refusals=None, snap=None):
    from .dialect import rouse_start
    hv = world.hive
    h = world.t / cfg.HOUR
    nest = hv.nest
    lines = [f"{{state:report|hive|h{h:.0f}|}}",
             f"[context:NEST|orbit r {nest.rail.radius / 1e3:,.0f} km|period {nest.rail.period / cfg.HOUR:.1f} h"
             f"|{nest.mass / G_PER_T:,.0f} t of rock left, grade metal {nest.metal:.2f} of ore, Ni {nest.ni:.3f} of metal"
             + (f"|hollowed {nest.hollow / G_PER_T:,.0f} t inside" if nest.hollow else "") + "]"]
    if world.since("5.15"):  # poachers: what counts is Ni the hive keeps, at NEST or stowed in a rock
        kept = hv.kept(world)
        goal = (f"keep {_t(world.k('HIVE')['target_bank'])} Ni" if world.mode == "race" else "sandbox: keep all the Ni you can")
        lines.append(f"&status:goal|{goal}, banked at NEST or stowed in rocks|kept {_t(kept)}"
                     f" (banked {_t(hv.bank)}, stowed {_t(kept - hv.bank)})|")
    elif world.mode == "race":
        lines.append(f"&status:goal|bank {_t(world.k('HIVE')['target_bank'])} Ni at NEST|banked {_t(hv.bank)}|")
    else:
        lines.append(f"&status:goal|sandbox: bank all the Ni you can at NEST|banked {_t(hv.bank)}|")
    if refusals:
        lines.append("{branch:refused|last reply}")
        lines.extend(refusals)
        lines.append("{branch_end:refused}")
    if snap:
        lines.append("{branch:flow|the rouse just run}")
        lines.extend(_flow(world, snap))
        lines.append("{branch_end:flow}")
    lines.append("{branch:works|now}")
    for sid in sorted(hv.sites, key=lambda k: (k != NEST, k)):
        s = hv.sites[sid]
        bits = [f"workers {_body_t(s.castes['worker'])}", f"soldiers {_body_t(s.castes['soldier'])}",
                f"larder Fe {_t(s.larder['fe'])} Ni {_t(s.larder['ni'])} ice {_t(s.larder['ice'])}",
                f"pellets {_t(total(s.pellets, ORE))}"]
        if s.foul or world.hive.weights.get("foul", {}).get(sid):  # 5.17
            bits.append(f"pile fouled with {_t(s.foul)} of slag"
                        + (f", spitting {_pct(world.hive.weights['foul'][sid])} of new slag on it"
                           if world.hive.weights.get("foul", {}).get(sid) else ""))
        if not s.bored:
            bits.append(f"boring {s.bore / s.depth * 100:.0f}%")
        elif s.grams("worker") > 0:
            eat = _eat_h(world, sid)
            cap = _cap(world, sid)
            full = cap * 1000 // world.k("HIVE")["eat_permille"]
            idle = s.grams("worker") - full
            slow = [w for w, on in (("spitting", world.hive.weights.get("foul", {}).get(sid)),
                                    ("tunnelling", world.hive.weights.get("hollow", {}).get(sid))) if on]
            bits.append(f"eats {eat / G_PER_T:.1f} of {cap / G_PER_T:g} t/h"
                        + (f" ({' and '.join(slow)} slows it, and more workers don't make that up)"
                           if slow and idle >= 0 else f" ({' and '.join(slow)} slows it)" if slow else "")
                        + (f", workers past {_t(full)} " + (f"add no ore here, but they graze ice like the rest ({_t(idle)} past it now)"
                                                            if sid == NEST else f"add nothing here ({_t(idle)} now)")
                           if idle > 0 else ""))
        dead = _rock(world, sid).debris if world.since("5.27") else None
        if dead and dead["fe"] + dead["ni"] >= G_PER_T // 10:
            keep = dead["ni"] * world.k("HIVE")["ni_keep_pct"] // 100
            bits.append(f"a wreck lies here: {_t(dead['fe'] + dead['ni'])} of metal, Ni {_t(dead['ni'])}, but the rock is spent, and there is "
                        "nothing left for workers to dig in to" if sid != NEST and _seen(world, sid)[1] <= 0 else
                        f"a wreck lies here: {_t(dead['fe'] + dead['ni'])} of metal, Ni {_t(dead['ni'])}, of which workers dug in here keep "
                        f"{_t(keep)}; they eat it before any ore" + (", once nothing hard stands on the rock" if _hard(world, sid) else ""))
        if sid != NEST:
            r = world.rocks[sid]
            at_h, mass = _seen(world, sid)
            bits.append(f"rock left {_t(mass)}" + (f" when last in sight, h{at_h}" if at_h < int(world.t / cfg.HOUR) else "") + (f" ({_t(total(r.cache))} of it stowed"
                                                     + ("" if hv.sealed(world, sid) else
                                                        ", not kept while your workers eat here, and eaten back before any new ore") + ")"
                                                     if r.cache and total(r.cache) else ""))
            if r.cache is not None and r.room >= G_PER_T:
                bits.append(f"room hollowed for {_t(r.room)} of metal")
            H = world.k("HIVE")
            if _stranded(world, sid):
                bits.append(f"stranded: the rock is spent and {_t(total(s.pellets, ORE))} of pellets can't move even 1 t of them; "
                            f"only pellets left over from a cohort that lands here could")
            elif sid != NEST and world.rocks[sid].mass <= 0 and _movable(world, sid) < sum(s.grams(c) for c in CASTES):
                bits.append(f"the rock is spent, and {_t(total(s.pellets, ORE))} of pellets can carry off at most "
                            f"{_t(_movable(world, sid))} of the ants here")
            elif s.grams("worker") > 0 and "carry_ni" in H:  # 5.5; 5.14 sets it per site
                at = hv.weights.get("carry", {}).get(sid, H["carry_ni"])
                own = hv.stow_split(sid).get(sid, 0)
                if _held_until(world, sid):  # round 24: "then half its workers carry it home", of a held site
                    bits.append(f"larder Ni {_t(s.larder['ni'])}, carry line {_t(at)}: no carry leaves while the hold stands")
                elif own >= 1000:
                    bits.append(f"larder Ni {_t(s.larder['ni'])} of {_t(at)}: then it is stowed here, in the rock")
                else:
                    bits.append(f"larder Ni {_t(s.larder['ni'])} of {_t(at)}: then up to "
                                f"{H['carry_keep_pct']}% of its workers carry it home and the rest keep mining"
                                + (f", less the {own / 10:g}% you stow in this rock" if own else ""))
                home = crawl_h(world, sid, NEST, max(at, G_PER_T))
                if home is not None:  # round 22: the trip home was the pace for days, and nothing said how long it was
                    bits.append(f"a carry leaving now crawls {hours_words(home)} to NEST")
                bearers = s.grams("worker") * H["carry_keep_pct"] // 100
                if bearers < max(at, total(s.larder, BODY)):  # round 15: a 44 t carry line, 20 t of bearers
                    bits.append(f"one carry moves at most {_t(bearers)} of larder (Ni in proportion with "
                                f"the rest); what is left waits for the next")
            elif s.grams("worker") > 0:
                bits.append(f"at {_t(cfg.HIVE['cohort_g'])} of larder its workers carry it home, "
                            f"up to their own mass, and whatever is left waits for the next carry")
        until = _held_until(world, sid)
        if until:
            bits.append(f"held: nothing leaves for here or from here before h{until}")
        lines.append(f"&status:{sid}|" + "|".join(bits) + "|")
    lines.extend(_forage(world))
    lines.extend(_march_lines(world))
    lines.extend(_march_offer(world))
    lines.extend(_piecemeal(world))
    for k in hv.cohorts:
        cargo = (f"carrying {_t(k.cargo_mass)} (Ni {_t(k.cargo['ni'])})" if k.cargo_mass else "carrying 0.0 t")
        lines.append(f"&status:{k.id}|{k.frm} to {k.dest} ({k.why})|workers {_body_t(k.castes['worker'])}"
                     f"|soldiers {_body_t(k.castes['soldier'])}|{cargo}"
                     f"|pellets {_t(k.prop)}|{'spitting' if k.crawl_burn else 'drifting'}"
                     f"|{(world.t - k.leg_start) / cfg.HOUR:.0f} h since launch"
                     + (f"|{_eta(world, k)}" if world.since("5.5") else "")
                     + (f"|{k.dest} is spent: they land on a dead rock, and can't be turned"
                        if k.dest != NEST and _seen(world, k.dest)[1] <= 0 else "") + "|")
    lines.append("{branch_end:works}")
    lines.append("{branch:rocks|from NEST now (positions drift as both orbit): delta-v a crawl needs, "
                 "against what a full pellet load buys, and, for the "
                 f"{HOURS_SHOWN} easiest, the hours it would take from NEST leaving now (the way home is its own crawl: see the works)}}")
    reach = {rid: reach_kms(world, NEST, rid) for rid in world.rocks if _seen(world, rid)[1] > 0}
    timed = sorted((rid for rid, (need, full) in reach.items() if need <= full), key=lambda k: (reach[k][0], k))[:HOURS_SHOWN]
    for rid in sorted(world.rocks):
        r = world.rocks[rid]
        at_h, mass = _seen(world, rid)
        if mass <= 0:
            continue
        need, full = reach[rid]
        gap = gap_to(world, NEST, rid)
        side = "ahead" if gap >= 0 else "behind"
        old = f" when last in sight, h{at_h}" if at_h < int(world.t / cfg.HOUR) else ""
        lines.append(f"&rock|{rid}|r {r.rail.radius / 1e3:,.0f} km|{abs(gap):.2f} rad {side}"
                     f"|needs {need:.1f} of {full:.1f} km/s{'' if need <= full else ' (out of reach)'}"
                     + (f"|{hours_words(crawl_h(world, NEST, rid))}" if rid in timed else "")
                     + f"|metal {r.metal:.2f} of ore, Ni {r.ni:.3f} of metal|{mass / G_PER_T:,.0f} t{old}|"
                     + (f"hollowed {r.hollow / G_PER_T:,.0f} t inside|" if r.hollow else "")
                     + (f"stowed {total(r.cache) / G_PER_T:,.1f} t, room for {r.room / G_PER_T:,.1f} t|"
                        if r.cache is not None and (r.hollow or total(r.cache)) else "")
                     + ("workers here|" if rid in hv.sites and total(hv.sites[rid].castes["worker"], BODY) > 0
                        else "")
                     + (f"held until h{_held_until(world, rid)}|" if _held_until(world, rid) else ""))
    if snap:  # round 22: a rock eaten or cut to nothing just dropped off this list
        gone = [rid for rid in sorted(world.rocks) if snap["rock"].get(rid, 0) > 0 and _seen(world, rid)[1] <= 0]
        if gone:
            lines.append(f"&status:gone|spent since the last rouse, nothing left to eat: {', '.join(gone)}|")
    lines.extend(_windows(world))
    lines.append("{branch_end:rocks}")
    if world.fog is not None:  # 5.6: first contact, from the hive's own book of what it felt
        lines.append("{branch:felt|what the ring told your sites since the last rouse}")
        lines.extend(senses.hive_lines(world, int(rouse_start(world) / cfg.HOUR + 0.5)))
        lines.append("{branch_end:felt}")
    lines.append("{branch:since|what happened}")
    start = rouse_start(world)
    # fog, both ways: with a probe on the map the hive reads only its own events
    shown = [e for e in world.events if e["t"] >= start and e["kind"] != "spit"
             and (not world.probe or hive_event(e))]
    # round 13: a stow that can't land repeats every hour; say it once per rock, with a count
    nroom = {}
    for e in shown:
        if e["kind"] == "stowed" and e.get("why") == "no room":
            nroom[e["rock"]] = nroom.get(e["rock"], 0) + 1
    last = {e["rock"]: i for i, e in enumerate(shown) if e["kind"] == "stowed" and e.get("why") == "no room"}
    shown = [e for i, e in enumerate(shown)
             if not (e["kind"] == "stowed" and e.get("why") == "no room") or last[e["rock"]] == i]
    thefts = [e for e in shown if e["kind"] == "lifted"]
    told = dict((snap or {}).get("lifting_by", {}))  # round 29: a theft under way at the last report read as a second one
    early = {id(e): told.pop(_cut_before(world, e)["ship"], (None, 0))[1] for e in thefts}
    for e in shown[-30:]:
        rest = "|".join(f"{k} {_fmt(v)}" for k, v in e.items() if k not in ("t", "kind", "moves"))
        if e["kind"] == "lifted":
            at = _lifted_at(world, e)
            rest = (f"{at}|{e['t_']:,.1f} t of metal, {e['ni_t']:,.1f} t of it Ni"
                    + (f", and {e['slag_t']:,.1f} t of slag with it" if e.get("slag_t") else ""))
            guard = _soldiers_at(world, at, e["t"])
            if guard:
                rest += f"|{guard:,.1f} t of soldiers stood there"
        if e["kind"] == "out_of_reach":  # round 3: "have 0.0" read as a cohort still speeding up
            rest += ("|the site has no pellets to load" if not e["have_kms"]
                     else "|short of pellets for this phase; it tries again each hour")
            if _stranded(world, e["frm"]):
                rest += "|stranded: see the works"
        if e["kind"] == "lifted":  # 5.15: a poacher at a site
            rest += "|something docked there took it " + ("off the pile" if at == NEST else "out of the larder") + (
                "; what is stowed inside a rock goes only as the rock is cut"
                if e is thefts[-1] and world.since("5.13") else "") + (
                f"; {_t(early[id(e)])} of that Ni was under its saw at the last report, and counted there" if early[id(e)] else "")
        if e["kind"] == "stowed":  # balance test: `left_t 0.0` read as an empty larder, not as a load that all went in
            rest = f"rock {e['rock']}|{e['t_']:,.1f} t of metal went in" + (
                f"|{e['left_t']:,.1f} t of that load found no room" if e.get("why") else "")
        if e["kind"] == "stowed" and e.get("why") == "no room" and nroom[e["rock"]] > 1:
            rest += f"|{nroom[e['rock']]} times since the last rouse, this one the latest"
        lines.append(f"h{e['t'] / cfg.HOUR:.1f} {e['kind']}|{rest}|")
    if not shown:
        lines.append("&status:quiet|no cohort left, landed or stalled; eating and brooding go on, see flow|")
    elif len(shown) > 30:
        lines.append(f"&status:trimmed|{len(shown) - 30} earlier events not shown|")
    lines.append("{branch_end:since}")
    if note:
        lines.append("{branch:note|from your last waking self}")
        lines.append(note)
        lines.append("{branch_end:note}")
    lines.append("{branch:reply|shape; the weighted states echo what stands now, and a line you leave out stays as it is}")
    lines.extend(reply_shape(world))
    lines.append("{branch_end:reply}")
    return "\n".join(lines)


def _held_until(world, sid):
    """5.14: the hour a standing hold on this site ends, or None."""
    until = (world.hive.weights.get("hold") or {}).get(sid)
    return until if until and until * cfg.HOUR > world.t + cfg.DT else None


WINDOW_STEP_H, WINDOW_H = 6, 48


def _windows(world):
    """5.14 (report only): for each held rock and each crawl that waits for pellets, the
    delta-v the crawl needs now and at 6 h steps ahead, against what a full load buys.
    Positions on the rails are exact, so this is the window, not a guess at it."""
    hv = world.hive
    if hv.weights.get("hold") is None:
        return []
    pairs = []
    for rid in sorted(world.rocks):
        if _held_until(world, rid) and _seen(world, rid)[1] > 0:
            pairs += [(NEST, rid), (rid, NEST)]
    for frm, to in hv.stuck:
        if _stranded(world, frm):  # no window opens for a site that can load nothing
            continue
        if (frm, to) not in pairs and to in (NEST, *world.rocks) and (to == NEST or _seen(world, to)[1] > 0):
            pairs.append((frm, to))
    out = []
    for frm, to in pairs:
        now, full = reach_kms(world, frm, to)
        ahead = [f"+{dh} h {reach_kms(world, frm, to, world.t + dh * cfg.HOUR)[0]:.1f}"
                 for dh in range(WINDOW_STEP_H, WINDOW_H + 1, WINDOW_STEP_H)]
        out.append(f"&window|{frm} to {to}|needs km/s now {now:.1f}|" + "|".join(ahead)
                   + f"|a full pellet load buys {full:.1f}|" + _short_pile(world, frm))
    return out


def _short_pile(world, sid):
    """Beside a window: the pile, when it is what holds the ants and not the phase."""
    s = world.hive.sites.get(sid)
    if s is None:
        return ""
    big = max(s.grams(c) for c in CASTES)
    pile, want = total(s.pellets, ORE), big * world.k("HIVE")["pellet_pct"] // 100
    return f"{sid}'s pile is {_t(pile)}, a full load for all its ants {_t(want)}|" if pile < want else ""


def _fmt(v):
    return f"{v:,.1f}" if isinstance(v, float) else str(v)


def _echo(verb, weights):
    return "|".join(f"{verb} {k}[{_pct(w)}]" for k, w in sorted(weights.items()))


def reply_shape(world):
    H = world.k("HIVE")
    hv = world.hive
    w = hv.weights
    brood = "|".join((f"brood {k}" if k != "bank" else "bank") + f"[{_pct(v)}]"
                     for k, v in sorted(w["brood"].items()))
    return [
        "{state:intensity|<your register>|}",
        f"{{state:weighted|{_echo('forage', w['forage'])}|}}",
        f"{{state:weighted|{_echo('guard', w['guard'])}|}}",
        f"{{state:weighted|{brood}|}}",
    ] + ([f"{{state:weighted|{_echo('hollow', w['hollow'])}|}}"] if w.get("hollow") else []) + (
        [f"{{state:weighted|{_echo('foul', w['foul'])}|}}"] if w.get("foul") else []) + (
        [f"{{state:weighted|{_stow_echo(w)}|}}"] if w.get("stow") or w.get("stow_at") else []) + (
        [_hold_echo(world)] if _hold_echo(world) else []) + (
        [_march_echo(world)] if w.get("march") else []) + [
        "log → <CHOFF for the spectator>",
        "note → <CHOFF for your next waking self>",
        "{branch:F} <optional playtester feedback, plain words ok> {branch_end:F}",
        "legend: each weighted state replaces what stands for its verb; omit one to keep it. "
        "Weights in a state sum to 1. forage spreads workers over NEST and rocks, guard spreads "
        "soldiers, brood splits NEST's brood between new workers, new soldiers and bank. Every item repeats "
        "its verb (forage NEST[0.6]|forage M-05[0.4]); bank takes no target.",
        f"legend: brood and bank share NEST's {cfg.HIVE['brood_g_h'] / G_PER_T:g} t an hour and both wait on "
        f"larder Ni: a new body costs {cfg.HIVE['body_ni'] / 1000:g} t of Ni per t, bank moves Ni into the bank "
        "one for one, with brood served first each hour and bank from what Ni is left. "
        + ("The score is Ni kept, banked at NEST or stowed in rocks. " if world.since("5.15") else "The bank is the score. ") +
        "Iron goes only into bodies, and the hive has more than it can use.",
        f"legend: a site holding {H['cohort_g'] / G_PER_T:g} t more than its share sends a cohort "
        "where it is wanted. Cohorts crawl at 0.01 g on pellets (up to 1.5 times their mass) and phase like "
        "moons: a rock far round the giant takes days. A crawl the pellets cannot make waits, and says so. "
        + ("A site whose share drops to 0 moves its whole caste out once it holds "
           f"{cfg.HIVE_ZERO_MIN / G_PER_T:g} t, in any split, NEST too" if world.since("5.7") else
           "A site whose share drops to 0 moves its whole caste out, whatever its size" + (
               " (NEST waits for a whole cohort)" if world.since("5.4") else ""))
        + " and leaves its larder behind; otherwise an outbound cohort is at least "
        f"{H['cohort_g'] / G_PER_T:g} t. Short targets are served in id order. A cohort in flight can't be turned. A crawler is spitting "
        "while its drivers fire (only at an apsis) and drifting between; "
        + ("a crawler in flight shows its arrival time, flown ahead on its own guidance, and "
           if world.since("5.5") else "no arrival time is known in advance, and ")
        + ("trips among NEST's own rocks take about 10 to 60 h (an hour or less as one "
           "passes close), longer as they drift apart; farther rocks have "
           "taken 26 to 200 h, and the same trip can take twice as long a day later." if world.since("5.22") else
           "trips have run about 26 to 200 h in play, and the same trip can take twice as long a day later."
           if world.since("5.14") else "trips have run about 26 to 126 h in play."),
        f"legend: workers bore a new rock first ({H['bore_g_h'] / G_PER_T:g} worker-t-h), then eat "
        f"{H['eat_permille'] / 1000:g} t of ore an hour per t (at most {H['site_eat_max'] / G_PER_T:g} t/h a site"
        + (f", {H['nest_eat_max'] / G_PER_T:g} t/h at NEST, whose rich faces are worked out" if "nest_eat_max" in H
           else "") + f"), keep {H['ni_keep_pct']}% of its nickel "
        + ("and all its iron" if H.get("forage_keeps_fe", True)
           else "(and its iron only at NEST; a rock site throws its iron as pellets)")
        + (", throw the rest as pellets, and graze ring ice. When a rock site's larder reaches "
           f"{H['cohort_g'] / G_PER_T:g} t (grazed ice counts), the miners themselves carry it home (each t of "
           "workers carries a t), so a small site empties of miners until the allocation sends them back out."
           if "carry_ni" not in H else
           ", and throw the rest as pellets; only NEST grazes ring ice "
           f"({H['graze_permille'] / 1000:g} t an hour per t of workers there). When a rock site's larder holds "
           f"{H['carry_ni'] / G_PER_T:g} t of Ni, up to {H['carry_keep_pct']}% of its workers carry it home "
           "(each t of workers carries a t) and the rest keep mining.")
        + " Bodies are 50% Fe, 10% Ni, 40% ice; NEST broods "
        f"{H['brood_g_h'] / G_PER_T:g} t an hour.",
    ] + ([
        "legend: soldiers fight for the rock they stand on. They spit slag from its pellet pile at anything that "
        f"docks there, {world.k('FIGHT')['spit_permille'] / 1000:g} t an hour per t of soldiers, until it runs, breaks up or the "
        "pile is gone; what they spit is not there for the walk home. It can turn its saw on them. Workers inside a bored "
        "rock are out of its reach; workers landing on a rock it holds are not, and can't bore while it is after them. "
        f"Soldiers walk in gangs of {H['soldier_cohort_g'] / G_PER_T:g} t or more."]
        if world.fights is not None else []) + ([
        "legend: dead metal is dinner. A wreck lies on the rock where it broke up; workers dug in there eat it before any ore, over and "
        f"above what the faces of the bore give, and keep {H['ni_keep_pct']}% of its nickel. They gather loose slag there back onto the pellet pile "
        "too. None of it while something hard stands on the rock. Whatever cuts that rock takes a wreck's metal first as well."]
        if world.since("5.27") else []) + ([
        "legend: weights say how many go to a rock, march says how they go. {state:march|M-05 gather 20 t, workers 6 h behind, "
        "back at 5 t|} keeps the soldiers guard wants at M-05 where they are until one site can spare 20 t of them to leave "
        "together" + (" (20 t already there or on the way are that gang; fewer are not, and nobody follows them until 20 t more leave as one. Once a gang has gone, others follow as they can be spared, until none of yours stands there. Asking for more t than it was called for calls a new one)" if hv.gone is not None else
        " (only while none are there or on the way: those count as the gang, however few, and the rest then leave as they can be spared or hatch, in whatever sizes)") + ", sends the workers forage wants there 6 h after they left, whatever they met (if the gang is gone and something keeps them, they try for a day), and walks the soldiers home "
        "if a saw gets them down to 5 t (leave `back at` out and they stay; the workers part has to be there, even with none to send; a hold on the rock, or too few pellets for the way, keeps "
        "them there too). A gang is filled before the guards elsewhere are. `workers once it holds` in place of `6 h behind` "
        "keeps the workers until at least half the gang stands there and nothing is docked. Nobody can be called back on the "
        "way, and workers who land under a saw can't dig in and die in the open. A march state replaces all the marches that "
        "stand, and none clears them. A gang that is wiped out or walks home is gathered again and goes again for as long as guard "
        "wants it there; workers after the first column wait for the next gang."]
        if w.get("march") is not None else []) + ([
        f"legend: NEST rides with {', '.join(r if _seen(world, r)[1] > 0 else r + ' (spent)' for r in hv.home)} on nearly the same rail, so they slide past it slowly; "
        "every other rock comes and goes. "
        + ("They are one family and richer than most of the field, which is why you settled here. " if world.since("5.23") else "")
        + f"Your workers opened the {'richest' if H.get('camps') == 1 else 'two richest'} of them before the match began."]
        if hv.home else []) + ([
        "legend: the ring is not only yours. " + ("A saw at work glows: a site within about 63 Mm, and not behind the giant, can tell which rock it is on. " + ("A drone's saw beside something bolted down is felt as well, but not how many, and an idle one is dark. " if world.since("5.28") else "") + "The same sites tell you what a rock weighs; for one out of sight the list gives its weight when last seen. " if world.since("5.25") else "") + "Your sites feel heat on the ring: a burn far brighter than any "
        "spitter, from a bearing, faint or bright or blinding, never how many. Ants at a rock feel touch when "
        "something hard settles among them."] if world.fog is not None else []) + ([
        "legend: sometimes the ring holds a big spitter that is not one of yours: radiator heat and no "
        "plume, felt to about 19 Mm. It reads as kin from afar (kin? 0.8). Ants burn and coast; the longer "
        "it burns without resting, the less it reads as kin. Felt up close on a rock you hold, it is no ant."]
        if world.fog is not None and world.since("5.8") else []) + ([
        f"legend: hollow sets how a site eats: {{state:weighted|hollow M-05[0.7]|}} has its workers take 0.7 of their ore from "
        f"inside, tunnelling at {world.k('HIVE')['tunnel_pct']}% of the pace, and the rest from the outside. "
        f"Only what is eaten from inside makes room: at hollow[0.1] about {_room_per_100(world):.0f} t for every 100 t of ore eaten there. "
        "Eaten from outside a rock shrinks; eaten from inside it keeps its shape and its crust, and weighs "
        "less for its size. Each site's share is its own and the shares need not sum to 1; a state replaces "
        "what stands, and a site left out eats from outside."]
        if hv.weights.get("hollow") is not None else []) + ([
        f"legend: foul sets how much of a site's new slag its spitters throw onto that site's loose pile "
        f"instead of the pellet pile: {{state:weighted|foul NEST[0.5]|}} spits half. Anything that lifts metal off a pile lifts "
        f"the slag on it in the same bites. Slag is not Ni, so what you keep is unchanged; spitting costs "
        f"eating, up to {world.k('HIVE')['foul_eat_pct']}% less at a site fouling all its slag. Each site's "
        "share is its own and need not sum to 1; a state replaces what stands, and foul X[0] stops it."]
        if hv.weights.get("foul") is not None else []) + ([
        "legend: stow splits every carry: {state:weighted|stow M-05[0.5]|stow NEST[0.5]|} sends half of each carry home and "
        "half to M-05, where the metal goes into the room its hollow leaves (a rock never holds more than "
        "was eaten out of it). What doesn't fit, and the ice, stays in that site's larder. Ants foraging a "
        "rock eat its stowed metal first, whole, before any new ore. " + ("That split is for every site; "
        "from gives one site its own instead, in the same state: {state:weighted|stow NEST[1]|stow from M-05 to M-05[1]|stow from M-07 to M-07[0.6]|"
        "stow from M-07 to NEST[0.4]|} has M-05 stow all it has into itself, M-07 keep 0.6, and the rest send home. " if world.since("5.30") else
        "The split is one for the hive: every site's "
        "carry follows it, wherever it stands, so only one rock at a time can stow all it has into itself. ") + "A share for the site's own rock goes in on the spot, with no crawl, once its larder reaches the same carry line, and "
        f"it is one carry like any other: at most {world.k('HIVE')['carry_keep_pct']}% of what the site's workers weigh, the larder's Fe and ice counted in, then again the next hour if the line is still reached; "
        "within an hour carries and stows go before ants move out" + ("; so stowed Ni counts as kept only in a rock no workers of "
        "yours are eating, and a hold on a site stops it stowing into its own rock too"
        if world.since("5.16") else "") + ". Weights sum to 1" + (", each site's own too; a new stow state replaces every split that stands" if world.since("5.30") else "")
        + "; omit the state to keep what stands, and "
        "stow NEST[1] sends everything home as before."]
        if hv.weights.get("stow") is not None else []) + ([
        "legend: hold waits for a window. {state:hold|Q-1 until h83|M-05 carry 12 t|} keeps every cohort "
        "and carry bound for Q-1 or leaving it where it is until hour 83 (those ants keep working; only a rock can be held, not NEST), and has "
        f"M-05 carry home once its larder holds 12 t of Ni instead of {world.k('HIVE')['carry_ni'] / G_PER_T:g} t. "
        f"A hold reaches at most {HOLD_MAX_H} h ahead and ends by itself. Each item is its own site's; a hold "
        "state replaces every hold and carry line that stands, and none clears them; a site can have both, as two "
        "items, and a carry line runs from 1 to 100 t. &window lines give the "
        "delta-v a crawl needs now and in 6 h steps, for each held rock and each crawl that waits."]
        if hv.weights.get("hold") is not None else [])


def _room_per_100(world, share=0.1):
    """Balance test: tonnes of room a site gets for every 100 t it eats at that hollow share. Five seats expected twice as much."""
    inside = share * world.k("HIVE")["tunnel_pct"] / 100
    return 100 * inside / (1 - share + inside)


def _stow_echo(w):
    """The hive's split, and 5.30 each site's own, as the items to send back unchanged."""
    return "|".join(([_echo("stow", w["stow"])] if w["stow"] else []) + [
        _echo(f"stow from {sid} to", split) for sid, split in sorted(w.get("stow_at", {}).items())])


def _march_echo(world, *more):
    """5.25: the marches that stand, as a state to send back unchanged (or with one more)."""
    items = [f"{k} gather {m['gather'] / G_PER_T:g} t, workers "
             + ("once it holds" if m["behind"] is None else f"{m['behind']} h behind")
             + (f", back at {m['back'] / G_PER_T:g} t" if m["back"] else "")
             for k, m in sorted(world.hive.weights["march"].items())
             if not more or not _spent(world, k) and not any(x.startswith(f"{k} ") for x in more)] + list(more)
    return f"{{state:march|{'|'.join(items)}|}}"


def _hold_echo(world):
    """5.14: the holds and carry lines that stand, as a state to send back unchanged."""
    w = world.hive.weights
    if w.get("hold") is None:
        return None
    items = [f"{k} until h{_held_until(world, k)}" for k in sorted(w["hold"]) if _held_until(world, k)]
    items += [f"{k} carry {v / G_PER_T:g} t" for k, v in sorted(w["carry"].items())]
    return f"{{state:hold|{'|'.join(items)}|}}" if items else None


def _eta(world, k, horizon_h=240):
    """5.5: fly a copy of the cohort ahead on its own guidance. A crawl touches
    nothing but itself, so the estimate is the arrival, to the step."""
    import copy

    from . import flight
    c = copy.deepcopy(k)
    rail = world.body(c.dest)
    t = world.t
    for _ in range(int(horizon_h * cfg.HOUR / cfg.DT)):
        arrived, *_ = flight.crawl_step(c, rail, t, cfg.DT)
        t += cfg.DT
        if arrived:
            return f"arrives in {(t - world.t) / cfg.HOUR:.1f} h"
        if c.x * c.x + c.y * c.y < cfg.R_GIANT * cfg.R_GIANT:
            return "on course for the giant"
    return f"not there within {horizon_h} h"


def parse(world, text):
    from .dialect import _PROSE, choff_mark, signoff
    orders = {"hive": {}, "log": [], "note": None, "register": None, "feedback": None}
    refusals = []
    in_fb, fb, stow_bad = False, [], False
    for raw in text.replace("\r", "").split("\n"):
        line = raw.strip()
        if in_fb:
            if "{branch_end:F}" in line:
                fb.append(line.split("{branch_end:F}")[0])
                in_fb = False
            else:
                fb.append(line)
            continue
        if not line or line.startswith("#") or line.startswith("legend:") or signoff(line) or choff_mark(line):
            continue
        if line.startswith("{branch:F}"):
            rest = line[len("{branch:F}"):]
            if "{branch_end:F}" in rest:
                fb.append(rest.split("{branch_end:F}")[0])
            else:
                fb.append(rest)
                in_fb = True
            continue
        if line.startswith("{state:weighted|"):
            n = len(refusals)
            _weighted(world, line, orders, refusals)
            stow_bad = stow_bad or (len(refusals) > n and re.search(r"\bstow\b", line, re.I) is not None)
            continue
        if line.startswith("{state:march|"):
            _march(world, line, orders, refusals)
            continue
        if line.startswith("{state:hold|"):
            _hold(world, line, orders, refusals)
            continue
        bare = _BARE.match(line)
        if bare:  # round 15: five seats wrote {state:hollow|Q-1|} and it was kept as their register
            v = bare.group(1).lower()
            if v == "carry":
                refusals.append(f"&refused|{line}|fix: a carry line goes in a hold state, e.g. "
                                f"{{state:hold|M-05 carry 12 t|}}; nothing in this line was set|")
            else:
                eg = {"brood": "brood worker[0.8]|brood soldier[0.1]|bank[0.1]", "bank": "brood worker[0.8]|bank[0.2]",
                      "hollow": "hollow M-05[0.5]", "foul": "foul NEST[0.5]", "stow": "stow M-05[0.5]|stow NEST[0.5]",
                      "raid": "guard NEST[1.0]"}.get(v, f"{v} NEST[0.6]|{v} M-05[0.4]")
                refusals.append(f"&refused|{line}|fix: {v} is set with weights, e.g. "
                                f"{{state:weighted|{eg}|}}; nothing in this line was set|")
            continue
        if line.startswith("{state:"):
            orders["register"] = line
            continue
        m = _ORDER.match(line) or _PROSE.match(line)
        if m:
            key, what = m.group(1).lower(), m.group(2).strip()
            if key == "log":
                orders["log"].append(what)
            else:
                orders["note"] = (orders["note"] + "\n" if orders["note"] else "") + what
            continue
        refusals.append(f"&refused|{line}|fix: the hive speaks in weights, e.g. "
                        f"{{state:weighted|forage NEST[0.6]|forage M-07[0.4]|}}; names and arrows "
                        f"are the probe's (log → and note → are fine)|")
    if fb:
        orders["feedback"] = "\n".join(fb).strip()
    if stow_bad and world.since("5.30"):  # a reply's stow states are one whole: with one refused, what stands goes on standing
        orders["hive"].pop("stow", None)
        orders["hive"].pop("stow_at", None)
    return orders, refusals


HOLD_MAX_H = 240  # 5.14: a hold reaches at most ten rouses ahead


def _hold(world, line, orders, refusals):
    """5.14: {state:hold|Q-1 until h83|M-05 carry 12 t|}. Not weights: each item is its own
    site's. A hold state replaces every hold and carry line that stands; `none` clears them."""
    hv = world.hive
    if hv.weights.get("hold") is None:
        refusals.append(f"&refused|{line}|fix: hold arrives in rules 5.14; this match is {world.rules}|")
        return
    body = line[len("{state:hold|"):]
    if not body.endswith("}"):
        refusals.append(f"&refused|{line}|fix: close the state with |}}|")
        return
    items = [x.strip() for x in body[:-1].split("|") if x.strip()]
    now_h = int(world.t / cfg.HOUR + 0.5)
    hold, carry = {}, {}
    for item in items:
        if item.lower() == "none":
            continue
        m, c = _HOLD.match(item), _CARRY.match(item)
        if not (m or c):
            refusals.append(f"&refused|{item}|fix: SITE until hHOUR or SITE carry N t, e.g. "
                            f"Q-1 until h{now_h + 12} or M-05 carry 12 t; none clears them all|")
            return
        key = (m or c).group(1).upper()
        if key != NEST and key not in world.rocks:
            ids = sorted(world.rocks)
            refusals.append(f"&refused|{item}|fix: NEST or a rock id ({ids[0]} to {ids[-1]})|")
            return
        if m:
            if key == NEST:  # review, 5.14: it would stop every carry home and every cohort out
                refusals.append(f"&refused|{item}|fix: hold a rock, not NEST; NEST's own share in forage "
                                f"decides what leaves it|")
                return
            until = int(m.group(2))
            if until <= now_h:
                refusals.append(f"&refused|{item}|fix: it is already h{now_h}; hold until a later hour|")
                return
            if until > now_h + HOLD_MAX_H:
                refusals.append(f"&refused|{item}|fix: a hold reaches at most {HOLD_MAX_H} h ahead "
                                f"(h{now_h + HOLD_MAX_H}); set it again later|")
                return
            if key in hold:
                refusals.append(f"&refused|{item}|fix: {key} is held twice in one state|")
                return
            hold[key] = until
        else:
            if key == NEST:
                refusals.append(f"&refused|{item}|fix: NEST banks its own Ni; carry is for rock sites|")
                return
            t_ = float(c.group(2))
            if not 1.0 <= t_ <= 100.0:
                refusals.append(f"&refused|{item}|fix: a carry starts at 1 to 100 t of larder Ni|")
                return
            if key in carry:
                refusals.append(f"&refused|{item}|fix: {key} has two carry lines in one state|")
                return
            carry[key] = int(round(t_ * G_PER_T))
    orders["hive"]["hold"] = hold
    orders["hive"]["carry"] = carry


BEHIND_MAX_H = 96  # 5.25: a column this far behind its gang is another march


def _march(world, line, orders, refusals):
    """5.25: {state:march|M-05 gather 20 t, workers 6 h behind, back at 5 t|}, one item a rock."""
    eg = "M-05 gather 20 t, workers 6 h behind, back at 5 t"
    if world.hive.weights.get("march") is None:
        refusals.append(f"&refused|{line}|fix: march arrives in rules 5.25; this match is {world.rules}|")
        return
    body = line[len("{state:march|"):]
    if not body.endswith("}"):
        refusals.append(f"&refused|{line}|fix: close the state with |}}|")
        return
    got = {}
    for item in [x.strip() for x in body[:-1].split("|") if x.strip()]:
        if item.lower() == "none":
            continue
        m = _MARCH.match(item)
        if not m:
            refusals.append(f"&refused|{item}|fix: {eg}; or `workers once it holds`; `back at` may be left out, "
                            f"the workers part may not, even with none to send; none clears them all|")
            return
        rid, gather = m.group(1).upper(), int(round(float(m.group(2)) * G_PER_T))
        behind = None if m.group(4) else int(m.group(3))
        back = int(round(float(m.group(5) or 0) * G_PER_T))
        least = world.k("HIVE")["soldier_cohort_g"]
        if rid not in world.rocks:
            why = "a march goes to a rock" + (", not NEST" if rid == NEST else f" id ({min(world.rocks)} to {max(world.rocks)})")
        elif rid in got:
            why = f"{rid} has two marches in one state"
        elif gather < least:
            why = f"a gang is at least {least / G_PER_T:g} t"
        elif back >= gather:
            why = "the line to turn back at is below what was gathered"
        elif behind is not None and behind > BEHIND_MAX_H:
            why = f"workers follow at most {BEHIND_MAX_H} h behind"
        else:
            got[rid] = {"gather": gather, "behind": behind, "back": back}
            continue
        refusals.append(f"&refused|{item}|fix: {why}|")
        return
    orders["hive"]["march"] = got


def _stow_from(world, items, orders, refusals):
    """5.30: take the `stow from M-05 to NEST[0.4]` items out of a state and keep them as each site's own split.
    Returns the items for `_weighted` if none is of that kind, else None: they are dealt with here. A reply's stow states add up
    (five sites are easily five lines), and together they replace every split that stands. Nothing of a state
    is kept unless all of it can be."""
    eg = "e.g. stow from M-05 to M-05[0.6]|stow from M-05 to NEST[0.4]"
    own, rest = {}, []
    for item in items:
        m = _FROM.match(item)
        if not m:
            if re.match(r"stow\s+(from|self)\b", item, re.I):
                refusals.append(f"&refused|{item}|fix: name the site and where its carries go, {eg}|")
                return None
            rest.append(item)
            continue
        sid, dest, w = m.group(1).upper(), m.group(2).upper(), m.group(3)
        if sid not in world.rocks:
            refusals.append(f"&refused|{item}|fix: " + ("NEST sends no carries, a rock does" if sid == NEST else
                            f"from takes a rock id ({min(world.rocks)} to {max(world.rocks)})") + f", {eg}|")
            return None
        if dest in own.get(sid, {}):
            refusals.append(f"&refused|{item}|fix: {dest} appears twice for {sid} in one state|")
            return None
        own.setdefault(sid, {})[dest] = f"stow {dest}[{w}]"
    splits = {}
    for sid, its in own.items():
        one, bad = {"hive": {}}, []
        _weighted(world, f"{{state:weighted|{'|'.join(its.values())}|}}", one, bad)
        if bad:
            refusals.append(bad[0].replace("|fix: ", f"|fix: (in what you gave {sid}) ", 1))
            return None
        splits[sid] = one["hive"]["stow"]
    if not splits:
        return rest
    if any(not re.match(r"stow\b", x, re.I) for x in rest):
        refusals.append(f"&refused|{{state:weighted|{'|'.join(items)}|}}|fix: one verb per state; stow gets its own {{state:weighted|...|}}|")
        return None
    whole = {"hive": {}}
    if rest:
        n = len(refusals)
        _weighted(world, f"{{state:weighted|{'|'.join(rest)}|}}", whole, refusals)
        if len(refusals) > n:
            return None
    orders["hive"]["stow"] = whole["hive"].get("stow", orders["hive"].get("stow", {}))
    orders["hive"].setdefault("stow_at", {}).update(splits)
    return None


def _weighted(world, line, orders, refusals):
    body = line[len("{state:weighted|"):]
    if not body.endswith("}"):
        refusals.append(f"&refused|{line}|fix: close the state with |}}|")
        return
    items = [x.strip() for x in body[:-1].split("|") if x.strip()]
    if world.since("5.30") and any(re.match(r"stow\b", x, re.I) for x in items):
        items = _stow_from(world, items, orders, refusals)
        if items is None:
            return
    verb, got, total_w = None, {}, 0.0
    for item in items:
        m = _W.match(item)
        if not m:
            refusals.append(f"&refused|{item}|fix: VERB TARGET[weight], e.g. forage M-07[0.4], "
                            f"brood worker[0.6], bank[0.2]|")
            return
        v, target, w = m.group(1).lower(), (m.group(2) or "").strip(), m.group(3).strip()
        if v == "raid":
            why = ("no probe in this match" if not world.probe
                   else "raids arrive with contact, in a later slice")
            refusals.append(f"&refused|{item}|fix: {why}; send soldiers with guard instead|")
            return
        if v == "hollow" and world.hive.weights.get("hollow") is None:
            refusals.append(f"&refused|{item}|fix: hollow arrives in rules 5.12; this match is {world.rules}|")
            return
        if v == "foul" and world.hive.weights.get("foul") is None:
            refusals.append(f"&refused|{item}|fix: foul arrives in rules 5.17; this match is {world.rules}|")
            return
        if v == "stow" and world.hive.weights.get("stow") is None:
            refusals.append(f"&refused|{item}|fix: stow arrives in rules 5.13; this match is {world.rules}|")
            return
        kind = "brood" if v in ("brood", "bank") else v
        if verb and kind != verb:
            refusals.append(f"&refused|{line}|fix: one verb per state; forage, guard and brood/bank "
                            f"each get their own {{state:weighted|...|}}"
                            + (", and so does hollow" if world.hive.weights.get("hollow") is not None else "")
                            + (" and stow" if world.hive.weights.get("stow") is not None else "")
                            + (" and foul" if world.hive.weights.get("foul") is not None else "") + "|")
            return
        verb = kind
        if kind == "brood":
            key = "bank" if v == "bank" else target.lower()
            if v == "bank" and target:
                refusals.append(f"&refused|{item}|fix: bank takes no target: bank[0.2]|")
                return
            if key not in BROOD:
                refusals.append(f"&refused|{item}|fix: brood worker[w], brood soldier[w] or bank[w]|")
                return
        else:
            key = target.upper()
            if key != NEST and key not in world.rocks:
                ids = sorted(world.rocks)
                refusals.append(f"&refused|{item}|fix: {v} NEST or a rock id ({ids[0]} to {ids[-1]})|")
                return
            if v == "forage" and key != NEST and world.rocks[key].mass <= 0:
                refusals.append(f"&refused|{item}|fix: {key} is spent; forage a rock with ore left|")
                return
            if v == "stow" and key != NEST and world.rocks[key].mass <= 0:  # review, 5.13: it can hold nothing
                refusals.append(f"&refused|{item}|fix: {key} is spent and holds nothing; stow in a rock you hollowed|")
                return
        try:
            x = float(w)
        except ValueError:
            refusals.append(f"&refused|{item}|fix: weight is a number, e.g. [0.4]|")
            return
        if not 0.0 <= x <= 1.0:
            refusals.append(f"&refused|{item}|fix: weights run from 0 to 1|")
            return
        if key in got:
            refusals.append(f"&refused|{item}|fix: {key} appears twice in one state|")
            return
        got[key] = x
        total_w += x
    if not got:
        refusals.append(f"&refused|{line}|fix: an empty state; omit it to keep what stands|")
        return
    if verb in ("hollow", "foul"):  # 5.12/5.17: each share is its own site's, so they need not sum to 1
        orders["hive"][verb] = {k: int(round(x * 1000)) for k, x in got.items() if round(x * 1000) > 0}
        return
    if abs(total_w - 1.0) > 0.011:
        refusals.append(f"&refused|{line}|fix: weights in a weighted state sum to 1 (these sum to "
                        f"{total_w:.2f})|")
        return
    milli = {k: int(round(x * 1000)) for k, x in got.items()}
    drift = 1000 - sum(milli.values())
    if drift:
        top = sorted(milli, key=lambda k: (-milli[k], k))[0]
        milli[top] += drift
    milli = {k: v for k, v in milli.items() if v > 0}
    if verb != "brood" and not milli:
        refusals.append(f"&refused|{line}|fix: give at least one target some weight|")
        return
    orders["hive"][verb] = milli
    if verb == "stow" and world.since("5.30"):
        orders["hive"].setdefault("stow_at", {})  # a new hive's split replaces the sites' own too


def apply(world, orders):
    for verb in ("forage", "guard", "brood", "hollow", "foul", "stow", "stow_at", "hold", "carry", "march"):
        if verb in orders["hive"]:
            world.hive.set_weights(verb, orders["hive"][verb])


def rules_reply(world):
    """A rule seat for H: forage NEST and the cheapest rocks it can reach,
    keep soldiers home, brood workers early and bank later."""
    hv = world.hive
    workers = hv.caste_total("worker") / G_PER_T
    reach = []
    for rid in sorted(world.rocks):
        r = world.rocks[rid]
        if r.mass <= 0 or r.odd:  # 5.11, round 9: a rule hive that ate the ataxite won seed 7 at h271, not h353
            continue  # rule seats set the pace; they don't chase the oddity on either side
        need, full = reach_kms(world, NEST, rid)
        if need <= 0.6 * full:
            reach.append((need / max(r.metal * r.ni, 1e-6), rid))
    reach.sort()
    if world.since("5.3"):
        return _rules_53(world, workers, reach)
    else:
        targets = [NEST] + [rid for _, rid in reach[:min(2, int(workers // 100))]]
    held = [t for t in hv.weights["forage"] if t != NEST and (t in world.rocks and world.rocks[t].mass > 0)]
    for t in held:
        if t not in targets and len(targets) < 4:
            targets.append(t)
    # NEST keeps half; the rest is split over the rocks
    away = round(0.5 / (len(targets) - 1), 3) if len(targets) > 1 else 0.0
    parts = [f"forage {t}[{away if i else round(1.0 - away * (len(targets) - 1), 3)}]"
             for i, t in enumerate(targets)]
    bank = 0.3 if workers < 150 else 0.7
    lines = ["{state:intensity|rules[1.0]|}",
             "{state:weighted|" + "|".join(parts) + "|}",
             "{state:weighted|guard NEST[1.0]|}",
             f"{{state:weighted|brood worker[{round(0.9 - bank, 2)}]|brood soldier[0.1]|bank[{bank}]|}}",
             f"log → &status:rules|workers {workers:.0f} t|bank {hv.bank / G_PER_T:.0f} t|"]
    return "\n".join(lines)


def _rules_53(world, workers, reach):
    """5.3: NEST's faces fill with ~30 t of workers; every other cohort's worth goes out."""
    hv = world.hive
    home = min(workers, 35.0)
    n = min(3, int((workers - home) // 50), len(reach))
    held = [t for t in hv.weights["forage"] if t != NEST and t in world.rocks and world.rocks[t].mass > 0]
    if world.since("5.22"):  # it starts with two rocks open: don't call either camp home
        n = max(n, min(2, len(held)))
    rocks = (held + [rid for _, rid in reach if rid not in held])[:n]
    if rocks:
        w_home = round(home / workers, 3)
        each = round((1.0 - w_home) / len(rocks), 3)
        w_home = round(1.0 - each * len(rocks), 3)
        parts = [f"forage {NEST}[{w_home}]"] + [f"forage {r}[{each}]" for r in rocks]
    else:
        parts = [f"forage {NEST}[1.0]"]
    bank = 0.3 if workers < 200 else 0.8
    return "\n".join(["{state:intensity|rules[1.0]|}",
                      "{state:weighted|" + "|".join(parts) + "|}",
                      "{state:weighted|guard NEST[1.0]|}",
                      f"{{state:weighted|brood worker[{round(1.0 - bank, 2)}]|brood soldier[0.0]|bank[{bank}]|}}",
                      f"log → &status:rules|workers {workers:.0f} t|bank {hv.bank / G_PER_T:.0f} t|"])


__all__ = ["report", "parse", "apply", "rules_reply", "reply_shape", "VERBS", "CASTES"]

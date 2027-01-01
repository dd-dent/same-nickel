"""The hive (rules 5.2): space ants who were in the field first.

{state:intensity|building[0.8]|plain[0.7]|} The hive is populations in
grams, not ants with names: workers and soldiers at NEST and at each rock
they have bored, larders of what they ate, piles of the pellets they throw.
A mind steers it with weights only. Each hour the engine splits every caste
across the weighted targets by largest remainder, and when a site holds
50 t more than its share, a cohort crawls across the field to where it is
wanted, spitting pellets at 0.01 g (`flight.crawl_step`).

Every gram is booked, as for the probe: a body is iron, nickel and ice;
eating moves a rock's grams into a larder and a pellet pile; grazing lifts
ring ice into the larder (and the ledger counts it, as it counts the
skimmer's); brood turns larder into bodies; `bank` moves larder nickel into
NEST's bank. Pellets thrown in flight go to the cohort's exhaust.

Economy ticks once an hour of sim time; cohorts fly every step.
"""

from . import cfg, fight, flight, rig
from .detmath import atan2, log, sqrt
from .mass import take, tonnes, total

NEST = "NEST"
CASTES = ("worker", "soldier")
BODY = ("fe", "ni", "ice")
ORE = ("slag", "fe", "ni")
G = 9.80665


def empty(keys):
    return {k: 0 for k in keys}


def body_of(grams):
    """A body of `grams`, split by the recipe in whole grams (ice takes the rest)."""
    fe = grams * cfg.HIVE["body_fe"] // 1000
    ni = grams * cfg.HIVE["body_ni"] // 1000
    return {"fe": fe, "ni": ni, "ice": grams - fe - ni}


def shares(grams, weights):
    """Split integer grams by integer weights (thousandths) by largest
    remainder; ties go to the earlier sorted key. Conserving and fixed."""
    keys = sorted(weights)
    tot = sum(weights[k] for k in keys)
    if tot <= 0 or grams <= 0:
        return {k: 0 for k in keys}
    out = {k: grams * weights[k] // tot for k in keys}
    left = grams - sum(out.values())
    order = sorted(keys, key=lambda k: (-((grams * weights[k]) % tot), k))
    for k in order[:left]:
        out[k] += 1
    return out


class Site:
    """Where ants are: NEST, or a rock they have reached."""

    def __init__(self, sid, bored=False, depth=None):
        self.id = sid
        self.depth = depth or cfg.HIVE["bore_g_h"]  # worker-gram-hours that make a bore (5.25 deepens it)
        self.castes = {c: empty(BODY) for c in CASTES}
        self.larder = empty(BODY)
        self.pellets = empty(ORE)
        self.foul = 0  # 5.17: grams of slag spat onto the loose pile, a poacher's rubbish
        self.bore = self.depth if bored else 0  # worker-gram-hours spent boring

    @property
    def bored(self):
        return self.bore >= self.depth

    def grams(self, caste):
        return total(self.castes[caste], BODY)

    def to_json(self):
        return {"id": self.id, "castes": self.castes, "larder": self.larder,
                "pellets": self.pellets, "bore": self.bore, **({"foul": self.foul} if self.foul else {})}


class Cohort:
    """A crawling body of ants with its own pellets: flies `crawl_step`."""

    kind = "cohort"

    def __init__(self, cid, frm, dest, castes, cargo, pellets, why):
        self.id, self.frm, self.dest, self.why = cid, frm, dest, why
        self.castes, self.cargo, self.pellets = castes, cargo, pellets
        self.prop = total(pellets, ORE)
        self.exhaust = 0  # flight's gram count; the books use `thrown`, which knows its nickel
        self.thrown = empty(ORE)
        m = (self.dry + self.cargo_mass + self.prop) / 1000.0
        self.thrust = cfg.HIVE["thrust_g"] * G * m  # fixed at launch: the spitters it carries
        self.a_cap = cfg.HIVE["a_cap_g"] * G
        self.ve = cfg.HIVE["ve"]
        self.x = self.y = self.vx = self.vy = 0.0
        self.phase = None
        self.cruise = cfg.CRAWL_CHASE
        self.route = 0.0
        self.crawl_burn = False
        self.crawl_band = None
        self.leg_start = 0.0
        self.thrust_a = (0.0, 0.0)

    @property
    def dry(self):
        return sum(total(p, BODY) for p in self.castes.values())

    @property
    def cargo_mass(self):
        return total(self.cargo, BODY)

    def to_json(self):
        return {k: getattr(self, k) for k in (
            "id", "frm", "dest", "why", "castes", "cargo", "pellets", "prop", "thrown",
            "x", "y", "vx", "vy", "phase", "route", "crawl_burn", "crawl_band", "leg_start")}


class Hive:
    def __init__(self, nest_rock):
        h = cfg.HIVE
        self.nest = nest_rock  # a Rock with id NEST; ants eat it from the start
        self.sites = {NEST: Site(NEST, bored=True)}
        home = self.sites[NEST]
        for c in CASTES:
            home.castes[c] = body_of(h["start"][c])
        home.larder = dict(h["start"]["larder"])
        home.pellets = body_pellets(h["start"]["pellets"])
        self.bank = 0
        self.thrown = empty(ORE)  # pellets thrown by cohorts that have since landed
        self.cohorts = []
        self.lost = []
        self.next_cohort = 1
        self.weights = {
            "forage": {NEST: 1000},
            "guard": {NEST: 1000},
            "brood": dict(h["brood0"]),
        }
        self.stuck = []  # [from, to] pairs reported out of reach today; cleared each rouse so it is said again
        self.clock = 0  # steps since the last hourly tick
        self.hours = 0  # hourly ticks so far
        self.home = []  # 5.22: the rocks NEST rides with
        self.sent = None  # 5.25: {rock: [the hour its gang left, has its column left?]}, see _muster
        self.gone = None  # 5.31: {rock: the gather its gang left under}, while any soldier of the hive's is there or on the way
        self.slain = None  # 5.24: grams of each caste a saw has got

    def open_camps(self, world, home):
        """5.22: the richest rocks of the home cluster are open at h0, each with a camp of
        workers and a pellet pile. Forage starts at the split that stands."""
        h = world.k("HIVE")
        self.home = list(home)  # for the report; drawn, so not in to_json
        rich = sorted(home, key=lambda r: (-world.rocks[r].metal * world.rocks[r].ni, r))[:h["camps"]]
        for rid in rich:
            s = self.sites[rid] = Site(rid, bored=True, depth=h["bore_g_h"])
            s.castes["worker"] = body_of(h["camp_worker"])
            s.pellets = body_pellets(h["camp_pellets"])
        self.weights["forage"] = shares(1000, {sid: s.grams("worker") // cfg.G_PER_T for sid, s in self.sites.items()})

    # -- bookkeeping
    def holdings(self):
        for sid in sorted(self.sites):
            s = self.sites[sid]
            for c in CASTES:
                yield f"{sid}:{c}", s.castes[c]
            yield f"{sid}:larder", s.larder
            yield f"{sid}:pellets", s.pellets
            if s.foul:
                yield f"{sid}:foul", {"slag": s.foul}
        yield NEST, self.nest.pool
        yield "bank", {"ni": self.bank}
        yield "thrown", self.thrown
        for k in self.cohorts + self.lost:
            for c in CASTES:
                yield k.id, k.castes[c]
            yield k.id, k.cargo
            yield k.id, k.pellets
            yield k.id, k.thrown

    def to_json(self):
        return {"nest": self.nest.to_json(), "sites": [self.sites[s].to_json() for s in sorted(self.sites)],
                "bank": self.bank, "thrown": self.thrown, "cohorts": [k.to_json() for k in self.cohorts],
                "lost": [k.to_json() for k in self.lost], "next_cohort": self.next_cohort,
                "weights": self.weights, "clock": self.clock, "stuck": self.stuck, "hours": self.hours} | (
            {"slain": self.slain} if self.slain is not None else {}) | (
            {"sent": self.sent} if self.sent is not None else {}) | (
            {"gone": self.gone} if self.gone is not None else {})

    def foul_eat(self, world, sid, ore):
        """5.17: ore a site eats this hour once its spitters' time on the pile is taken out."""
        foul = self.weights.get("foul", {}).get(sid, 0)
        if not foul:
            return ore
        return ore - ore * foul // 1000 * world.k("HIVE")["foul_eat_pct"] // 100

    def held(self, world, *sids):
        """5.14: is anything leaving for or from one of these sites held until a later hour?"""
        hold = self.weights.get("hold")
        return bool(hold) and any(hold.get(sid, 0) * cfg.HOUR > world.t + cfg.DT for sid in sids)  # the h-tick lands DT early

    def caste_total(self, caste):
        n = sum(s.grams(caste) for s in self.sites.values())
        return n + sum(total(k.castes[caste], BODY) for k in self.cohorts)

    def inbound(self, caste, dest):
        return sum(total(k.castes[caste], BODY) for k in self.cohorts if k.dest == dest)

    # -- orders
    def set_weights(self, kind, weights):
        self.weights[kind] = dict(weights)

    # -- the clock
    def step(self, world, dt):
        t = world.t
        for k in list(self.cohorts):
            self._fly(world, k, t, dt)
        self.clock += 1
        if self.clock >= cfg.STEPS_PER_H:
            self.clock = 0
            self.hours += 1
            if self.hours % cfg.ROUSE_H == 0:
                self.stuck = []
            self._hour(world)

    def _fly(self, world, k, t, dt):
        rail = world.body(k.dest)
        burning = k.crawl_burn
        arrived, phase, d, v = flight.crawl_step(k, rail, t, dt)
        thrown = total(k.pellets, ORE) - k.prop
        if thrown > 0:  # gone out the back, nickel and all, and still on the books
            for key, g in take(k.pellets, thrown, ORE).items():
                k.thrown[key] += g
        if k.crawl_burn and not burning:
            world.emit("spit", cohort=k.id, to=k.dest, d_km=d / 1000.0)
        if k.x * k.x + k.y * k.y < cfg.R_GIANT * cfg.R_GIANT:
            self.cohorts.remove(k)
            self.lost.append(k)
            world.emit("lost", cohort=k.id, cause="fell into the giant",
                       moves=[[k.id, "giant", k.dry + k.cargo_mass + k.prop]])
            return
        if not arrived:
            return
        self.cohorts.remove(k)
        site = self.sites.get(k.dest)
        if site is None:
            site = self.sites[k.dest] = Site(k.dest, depth=world.k("HIVE")["bore_g_h"])
        for c in CASTES:
            for key in BODY:
                site.castes[c][key] += k.castes[c][key]
        if k.why == "stow":  # 5.13: the metal goes into the rock's hollow, as much as fits
            self._stow(world, world.rocks[k.dest], k.cargo)
        for key in BODY:
            site.larder[key] += k.cargo[key]
        for key in ORE:
            site.pellets[key] += k.pellets[key]
        for key in ORE:
            self.thrown[key] += k.thrown[key]
        world.emit("cohort_arrive", cohort=k.id, at=k.dest, hours=(t - k.leg_start) / cfg.HOUR,
                   workers_t=tonnes(total(k.castes["worker"], BODY)),
                   soldiers_t=tonnes(total(k.castes["soldier"], BODY)),
                   cargo_t=tonnes(k.cargo_mass), pellets_left_t=tonnes(k.prop),
                   moves=[[k.id, k.dest, k.dry + k.cargo_mass + k.prop]])

    def _hour(self, world):
        h = world.k("HIVE")
        for sid in sorted(self.sites):
            s = self.sites[sid]
            w = s.grams("worker")
            if w <= 0:
                continue
            rock = self.nest if sid == NEST else world.rocks[sid]
            if not s.bored:
                if fight.armed(world) and fight.pinned(world, sid):  # 5.24
                    continue
                s.bore += w
                if s.bored:
                    world.emit("bored", site=sid)
                continue
            # eat: workers chew the rock's pool, capped by the faces a bore offers
            ore = w * h["eat_permille"] // 1000
            if world.since("5.27"):
                ore -= self._scavenge(world, h, s, rock, ore, w)
            cap = h.get("nest_eat_max", h["site_eat_max"]) if sid == NEST else h["site_eat_max"]
            if ore > cap:
                ore = cap
            foul = self.weights.get("foul", {}).get(sid, 0)
            ore = self.foul_eat(world, sid, ore)  # 5.17: spitters spitting on the pile are not chewing
            if ore > rock.mass:
                ore = rock.mass
            if rock.cache and total(rock.cache) > 0:  # 5.13: a stocked rock is eaten from its cache first
                got = take(rock.cache, ore if ore < total(rock.cache) else total(rock.cache))
                s.larder["fe"] += got["fe"]
                s.larder["ni"] += got["ni"]
                ore -= got["fe"] + got["ni"] + got["slag"]
                s.pellets["slag"] += got["slag"]
            inside = 0
            hollow = self.weights.get("hollow", {}).get(sid, 0)
            if hollow and rock.hollow is not None:  # 5.12: part of the eating tunnels, slower
                inside = ore * hollow // 1000 * h["tunnel_pct"] // 100
                ore = ore - ore * hollow // 1000 + inside
            if ore > 0:
                bite = take(rock.pool, ore, ORE)
                if inside:
                    rock.hollow += inside
                rock.emptied()
                keep = bite["ni"] * h["ni_keep_pct"] // 100
                s.larder["ni"] += keep
                s.pellets["ni"] += bite["ni"] - keep
                spat = bite["slag"] * foul // 1000  # 5.17: onto the loose pile, not the pellet pile
                s.pellets["slag"] += bite["slag"] - spat
                s.foul += spat
                if sid == NEST or h.get("forage_keeps_fe", True):
                    s.larder["fe"] += bite["fe"]
                else:
                    s.pellets["fe"] += bite["fe"]
                if rock.mass <= 0:
                    world.emit("rock_spent", rock=sid, by="hive")
            # graze: ring ice, booked like the skimmer's (5.5: at NEST only)
            if sid != NEST and not h.get("forage_grazes", True):
                continue
            ice = w * h["graze_permille"] // 1000
            s.larder["ice"] += ice
            world.ledger["ice_grazed"] += ice
        self._brood(world)
        if "carry_ni" in h:
            self._carry_ni(world, h)
        else:
            self._haul_home(world)
        if self.sent is not None:
            self._muster()
        for caste, kind in (("worker", "forage"), ("soldier", "guard")):
            self._allocate(world, caste, kind)
        if world.mode == "race" and self.kept(world) >= h["target_bank"] and not world.over:
            world.over = {"winner": "H", "by": "target", "t": world.t + cfg.DT}
            world.emit("hive_target", bank_t=tonnes(self.bank),
                       **({"cached_t": tonnes(self.kept(world) - self.bank)} if world.since("5.15") else {}))

    def _scavenge(self, world, h, s, rock, jaws, w):
        """5.27: dead metal lying on the rock is dinner, before any ore and not at the bore's faces, so
        its cap doesn't bind. It is kept as ore's metal is. Slag spat or dropped there goes back on the
        pellet pile, a tonne of ants a tonne an hour, and ice into the larder. Nobody comes out for it
        while something of the probe's stands there. Returns the grams chewed."""
        d = rock.debris
        if not total(d, fight.DEBRIS) or world.probe and (any(x.at == s.id for x in world.ships.values()) or rig.at(world, s.id)):
            return 0
        got = take(d, min(jaws, d["fe"] + d["ni"]), ("fe", "ni"))
        keep = got["ni"] * h["ni_keep_pct"] // 100
        s.larder["ni"] += keep
        s.pellets["ni"] += got["ni"] - keep
        (s.larder if s.id == NEST or h.get("forage_keeps_fe", True) else s.pellets)["fe"] += got["fe"]
        loose = take(d, min(w, d["slag"] + d["ice"]), ("slag", "ice"))
        s.pellets["slag"] += loose["slag"]
        s.larder["ice"] += loose["ice"]
        return got["fe"] + got["ni"]

    def kept(self, world):
        """The hive's score: Ni banked at NEST, and (5.15, poachers) Ni stowed in rock caches."""
        if not world.since("5.15"):
            return self.bank
        return self.bank + sum(r.cache["ni"] for r in world.rocks.values() if r.cache and self.sealed(world, r.id))

    def sealed(self, world, rid):
        """5.16 (round 15): a rock's cache counts only while no workers eat there. Ants eat a
        stocked rock's cache first, so a cache under working mandibles is a pile, not a store
        (two rematches won by stowing into the rock they were eating, then eating it back)."""
        if not world.since("5.16"):
            return True
        s = self.sites.get(rid)
        return s is None or s.grams("worker") <= 0

    def _brood(self, world):
        h = cfg.HIVE
        home = self.sites[NEST]
        split = shares(h["brood_g_h"], self.weights["brood"])
        for caste in CASTES:
            want = split.get(caste, 0)
            lar = home.larder
            can = min(want, lar["fe"] * 1000 // h["body_fe"], lar["ni"] * 1000 // h["body_ni"],
                      lar["ice"] * 1000 // (1000 - h["body_fe"] - h["body_ni"]))
            if can <= 0:
                continue
            b = body_of(can)
            if b["fe"] > lar["fe"] or b["ni"] > lar["ni"] or b["ice"] > lar["ice"]:
                continue
            for key in BODY:
                lar[key] -= b[key]
                home.castes[caste][key] += b[key]
        bank = split.get("bank", 0)
        if bank > home.larder["ni"]:
            bank = home.larder["ni"]
        if bank > 0:
            home.larder["ni"] -= bank
            self.bank += bank

    def _haul_home(self, world):
        """A foraging site's larder walks home once there is a cohort's worth:
        workers carry their own mass of it, and the allocation sends them back."""
        h = cfg.HIVE
        for sid in sorted(self.sites):
            if sid == NEST:
                continue
            s = self.sites[sid]
            load = total(s.larder, BODY)
            if load < h["cohort_g"]:
                continue
            carriers = s.grams("worker")
            if carriers <= 0:
                continue
            cargo_g = load if load < carriers else carriers
            bearers = cargo_g
            castes = {c: empty(BODY) for c in CASTES}
            castes["worker"] = take(s.castes["worker"], bearers, BODY)
            cargo = take(s.larder, cargo_g, BODY)
            if not self._launch(world, s, NEST, castes, cargo, "carry"):
                for key in BODY:
                    s.castes["worker"][key] += castes["worker"][key]
                    s.larder[key] += cargo[key]

    def _carry_ni(self, world, h):
        """5.5: a rock site sends its nickel home once there is a load of it,
        borne by at most half its workers, so the rest keep mining."""
        for sid in sorted(self.sites):
            if sid == NEST:
                continue
            s = self.sites[sid]
            if s.larder["ni"] < self.weights.get("carry", {}).get(sid, h["carry_ni"]):  # 5.14: per site
                continue
            bearers = s.grams("worker") * h["carry_keep_pct"] // 100
            load = total(s.larder, BODY)
            cargo_g = load if load < bearers else bearers
            if cargo_g <= 0:
                continue
            if self.stow_split(sid):  # 5.13: the carry splits by the stow state
                self._carry_split(world, s, cargo_g)
                continue
            castes = {c: empty(BODY) for c in CASTES}
            castes["worker"] = take(s.castes["worker"], cargo_g, BODY)
            cargo = take(s.larder, cargo_g, BODY)
            if not self._launch(world, s, NEST, castes, cargo, "carry"):
                for key in BODY:
                    s.castes["worker"][key] += castes["worker"][key]
                    s.larder[key] += cargo[key]

    def stow_split(self, sid):
        """Where this site's carries go: 5.30 its own split if it has one, else the hive's; {} is all to NEST."""
        return self.weights.get("stow_at", {}).get(sid) or self.weights.get("stow") or {}

    def _carry_split(self, world, s, cargo_g):
        """5.13: one carry, split by the stow state's shares: NEST's share goes home as a
        carry, a rock's share crawls there and is stowed in its hollow. A share for the
        site's own rock is stowed where it stands. A share that can't leave stays put."""
        split = shares(cargo_g, self.stow_split(s.id))
        for dest in sorted(split):
            g = split[dest]
            if g <= 0:
                continue
            if dest == s.id:
                if world.since("5.16") and self.held(world, s.id):  # round 15: hold said nothing leaves, and the stow went on
                    continue
                part = take(s.larder, g, BODY)
                self._stow(world, world.rocks[dest], part)
                for key in BODY:
                    s.larder[key] += part[key]
                continue
            if dest != NEST and (dest not in world.rocks or world.rocks[dest].cache is None):
                continue
            castes = {c: empty(BODY) for c in CASTES}
            castes["worker"] = take(s.castes["worker"], g, BODY)
            cargo = take(s.larder, g, BODY)
            if not self._launch(world, s, dest, castes, cargo, "carry" if dest == NEST else "stow"):
                for key in BODY:
                    s.castes["worker"][key] += castes["worker"][key]
                    s.larder[key] += cargo[key]

    def _stow(self, world, rock, cargo):
        """5.13: move a carry's metal into a rock's cache, up to the room its hollow leaves,
        checked when the carry lands. Ice and what doesn't fit stay in `cargo`, for the larder."""
        metal = cargo["fe"] + cargo["ni"]
        room = rock.room
        put = metal if metal < room else room
        if put > 0:
            got = take(cargo, put, ("fe", "ni"))
            rock.cache["fe"] += got["fe"]
            rock.cache["ni"] += got["ni"]
        world.emit("stowed", rock=rock.id, t_=tonnes(put), left_t=tonnes(metal - put),
                   **({"why": "no room"} if put < metal else {}))

    # -- 5.25: the march
    def standing(self, rid):
        return self.sites[rid].grams("soldier") if rid in self.sites else 0

    def gathering(self, rid):
        """Grams of soldiers a march still waits for before its gang leaves, or 0: no march, or gone.
        5.31: only a gang that left together is gone, or one there already; see _muster."""
        m = (self.weights.get("march") or {}).get(rid)
        if self.gone is not None:
            return m["gather"] if m and rid not in self.gone else 0
        return m["gather"] if m and not self.standing(rid) and not self.inbound("soldier", rid) else 0

    def _muster(self):
        """Keep `sent`: rock -> [the hour a march's gang left, has its column left?]. Soldiers already
        there or on the way when the march is given are its gang, however few. A gang that is gone, sawn
        or turned back, is still owed its column, from the hour promised until a day after it (a hold or
        an empty pellet pile may stand in the way); then the next column waits for the next gang.
        5.31: `gone` says whose gang has left together, or needn't: as many as it asks for are there or on
        the way. Fewer are no gang, and nobody follows them before it leaves. It is gone until none of them
        stands there; a few still walking after it don't keep it. A march taken back, or one that asks for
        more than the gang that left (kept in `sent` too), gathers afresh, and its column waits with it."""
        march = self.weights.get("march") or {}
        if self.gone is not None:
            for rid in sorted({*self.gone, *self.sent}):
                if rid not in march or march[rid]["gather"] > (self.gone[rid] if rid in self.gone else self.sent[rid][2]):
                    self.gone.pop(rid, None)
                    self.sent.pop(rid, None)
            asked = {r: self.gone.get(r, march[r]["gather"]) for r in sorted(march)}
            self.gone = {r: g for r, g in asked.items() if r in self.gone and self.standing(r) > 0
                         or self.standing(r) + self.inbound("soldier", r) >= g}
        for rid in sorted(march):
            if rid not in self.sent and not self.gathering(rid):
                self.sent[rid] = [self.hours, False] + ([] if self.gone is None else [self.gone[rid]])
        if self.gone is not None:
            for rid in self.gone:  # the last gang's number, for when it is dead
                self.sent[rid][2] = self.gone[rid]
        self.sent = {r: v for r, v in self.sent.items()
                     if (self.standing(r) + self.inbound("soldier", r) > 0 if self.gone is None else r in self.gone)
                     or (r in march and march[r]["behind"] is not None and not v[1]
                         and self.hours < v[0] + march[r]["behind"] + 24)}

    def spare(self, rid):
        """(grams, site): the most soldiers one site could give a gang for this rock, as guard stands."""
        want = shares(self.caste_total("soldier"), self.weights["guard"])
        return max(((s.grams("soldier") - want.get(sid, 0), sid) for sid, s in self.sites.items() if sid != rid),
                   default=(0, NEST))

    def reaches(self, world, sid, dest, dry):
        """Would `dry` grams leave `sid` for `dest` with the pellets that lie there now? `_launch`'s own sum."""
        h = cfg.HIVE
        mass = min(dry * h["pellet_pct"] // 100, total(self.sites[sid].pellets, ORE))
        x, y, *_ = world.body(sid).state(world.t)
        dst = world.body(dest)
        tx, ty = dst.pos(world.t)
        need = flight.crawl_dv(sqrt(x * x + y * y), dst.radius, atan2(x * ty - y * tx, x * tx + y * ty))
        return dry > 0 and mass > 0 and h["ve"] * log((dry + mass) / dry) >= need

    def column_waits(self, world, rid):
        """Do the workers meant for this rock stay where they are for now?"""
        m = (self.weights.get("march") or {}).get(rid)
        if not m:
            return False
        if m["behind"] is not None:  # so many hours behind the gang, whatever has become of it by then
            return rid not in self.sent or self.hours < self.sent[rid][0] + m["behind"]
        docked = world.probe and (any(s.at == rid for s in world.ships.values()) or bool(rig.at(world, rid)))
        return docked or rid in (world.fights or {}) or 2 * self.standing(rid) < m["gather"]

    def turn_back(self, world, rid):
        """What is left of a guard walks home to NEST, if its pellets reach."""
        site = self.sites[rid]
        left, site.castes["soldier"] = site.castes["soldier"], empty(BODY)
        if self._launch(world, site, NEST, {"worker": empty(BODY), "soldier": left}, empty(BODY), "back"):
            return True
        site.castes["soldier"] = left
        return False

    def _allocate(self, world, caste, kind):
        h = cfg.HIVE
        weights = self.weights[kind]
        # a rock eaten out stops drawing workers; soldiers may still guard it
        live = {t: w for t, w in weights.items()
                if t == NEST or (t in world.rocks and (kind == "guard" or world.rocks[t].mass > 0))}
        want = shares(self.caste_total(caste), live)
        floor = world.k("HIVE")["cohort_g"]  # 5.7 lowers it; the same 50 t before
        if caste == "soldier":  # 5.24: soldiers walk in smaller gangs
            floor = world.k("HIVE").get("soldier_cohort_g", floor)
        have = {sid: self.sites[sid].grams(caste) if sid in self.sites else 0 for sid in set(want) | set(self.sites)}
        deficit = {}
        for tgt in sorted(want):
            d = want[tgt] - have.get(tgt, 0) - self.inbound(caste, tgt)
            if d > 0:
                deficit[tgt] = d
        surplus = {}
        for sid in sorted(self.sites):
            d = have[sid] - want.get(sid, 0)
            if d > 0:
                surplus[sid] = d
        # 5.25: a gang is filled before the guards elsewhere are, or they would nibble it short
        for tgt in sorted(deficit, key=lambda k: (not (caste == "soldier" and self.gathering(k)), k)):
            gang = self.gathering(tgt) if caste == "soldier" else 0
            if caste == "worker" and self.column_waits(world, tgt):
                continue
            went = refused = False
            for sid in sorted(surplus, key=lambda k: (-surplus[k], k)):
                if sid == tgt or deficit[tgt] <= 0:
                    continue
                g = min(surplus[sid], deficit[tgt])
                site = self.sites[sid]
                whole = site.grams(caste)
                # 5.7: a site whose share is 0 empties in any split once it holds HIVE_ZERO_MIN
                if g < gang:  # 5.25: a march's gang leaves together or not at all
                    continue
                zero = world.since("5.7") and want.get(sid, 0) == 0 and whole >= cfg.HIVE_ZERO_MIN
                if zero:
                    pass
                elif g < floor and (g < whole or (sid == NEST and world.since("5.4"))):
                    # no 10 kg cohorts; a site moves out whole, though. 5.4: not NEST, whose
                    # brood trickle at share 0 launched a 1 t cohort an hour (playtest r4, tape 27)
                    continue
                castes = {c: empty(BODY) for c in CASTES}
                castes[caste] = take(site.castes[caste], g, BODY)
                if self._launch(world, site, tgt, castes, empty(BODY), kind):
                    surplus[sid] -= g
                    deficit[tgt] -= g
                    if gang and self.gone is not None:
                        self.gone[tgt] = gang
                    if gang:  # a column still owed to the last gang goes on time
                        # 5.26: unless that one is late already: a second gang must not put it off (review of PR 105)
                        late = tgt in self.sent and self.hours >= self.sent[tgt][0] + (self.weights["march"][tgt]["behind"] or 0)
                        if tgt not in self.sent or late and (self.sent[tgt][1] or not world.since("5.26")):
                            self.sent[tgt] = [self.hours, False] + ([] if self.gone is None else [gang])
                        gang = 0
                    elif caste == "worker" and self.sent and tgt in self.sent:
                        went = True
                        if not world.since("5.26"):
                            self.sent[tgt][1] = True
                else:
                    refused = True
                    for key in BODY:
                        site.castes[caste][key] += castes[caste][key]

            if went and (deficit[tgt] <= 0 or not refused):  # 5.26: gone when all have gone, or no site was kept from sending its own
                self.sent[tgt][1] = True

    def _launch(self, world, site, dest, castes, cargo, why):
        """Load pellets (up to PELLET_RATIO of dry, less if the pile is short)
        and go, if the pellets can make the trip. Else put it all back."""
        h = cfg.HIVE
        dry = sum(total(p, BODY) for p in castes.values()) + total(cargo, BODY)
        if dry <= 0:
            return False
        if self.held(world, site.id, dest):  # 5.14: waiting for a window; it stays and works
            return False
        pile = total(site.pellets, ORE)
        want = dry * h["pellet_pct"] // 100
        pel = take(site.pellets, want if want < pile else pile, ORE)
        src, dst = world.body(site.id), world.body(dest)
        t = world.t
        x, y, vx, vy = src.state(t)
        tx, ty = dst.pos(t)
        gap = atan2(x * ty - y * tx, x * tx + y * ty)
        need = flight.crawl_dv(sqrt(x * x + y * y), dst.radius, gap)
        mass = total(pel, ORE)
        have = h["ve"] * log((dry + mass) / dry) if mass > 0 else 0.0
        if have < need:
            for key in ORE:
                site.pellets[key] += pel[key]
            pair = [site.id, dest]
            if pair not in self.stuck:
                self.stuck.append(pair)
                world.emit("out_of_reach", frm=site.id, to=dest, why=why,
                           need_kms=need / 1000.0, have_kms=have / 1000.0)
            return False
        if [site.id, dest] in self.stuck:
            self.stuck.remove([site.id, dest])
        k = Cohort(f"K{self.next_cohort}", site.id, dest, castes, cargo, pel, why)
        self.next_cohort += 1
        k.x, k.y, k.vx, k.vy = x, y, vx, vy
        k.leg_start = t
        self.cohorts.append(k)
        world.emit("cohort_launch", cohort=k.id, frm=site.id, to=dest, why=why,
                   workers_t=tonnes(total(castes["worker"], BODY)),
                   soldiers_t=tonnes(total(castes["soldier"], BODY)),
                   cargo_t=tonnes(total(cargo, BODY)), pellets_t=tonnes(mass),
                   moves=[[site.id, k.id, dry + mass]])
        return True


# fog (slice 2b, first cut): which events are the hive's own. A seat's report shows its
# own side's events only; the arbor tournament found cohort_launch lines, purpose and all,
# in the probe's report. Report text is free under the tape rule, so this needs no gate.
HIVE_KINDS = frozenset({"spit", "cohort_arrive", "cohort_launch", "bored", "hive_target", "out_of_reach",
                        "stowed", "lifted", "fought"})


def hive_event(e):
    return e["kind"] in HIVE_KINDS or "cohort" in e or e.get("by") == "hive"


def body_pellets(grams):
    """A starting pellet pile: slag and iron, half and half."""
    fe = grams // 2
    return {"slag": grams - fe, "fe": fe, "ni": 0}


def gap_to(world, frm, to, t=None):
    """Phase gap (rad, + ahead) from body `frm` to body `to`, now (or at game time t)."""
    t = world.t if t is None else t
    x, y = world.body(frm).pos(t)
    tx, ty = world.body(to).pos(t)
    return atan2(x * ty - y * tx, x * tx + y * ty)


def reach_kms(world, frm, to, t=None):
    """Delta-v a crawler needs from `frm` to `to` now (or at game time t), and what a full
    pellet load (PELLET_RATIO of dry) buys, both km/s. A view for reports and seats."""
    need = flight.crawl_dv(world.body(frm).radius, world.body(to).radius, gap_to(world, frm, to, t))
    full = cfg.HIVE["ve"] * log(1.0 + cfg.HIVE["pellet_pct"] / 100.0)
    return need / 1000.0, full / 1000.0


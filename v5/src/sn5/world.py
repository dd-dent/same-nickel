"""The world: one station in the rings, a field of M-type moonlets, drones,
and the industry that turns rock into drones. Everything here is driven by
the step clock; minds only ever change standing orders between rouses.

Events are the evidence. Every physical thing that happens worth seeing
(a burn, a turnover, a dawn, a disc forming, slag scooped, a drone rolled
out) is appended to `events` with its time, so a spectator can be shown the
world rather than told about it.
"""

import copy

from . import KNOWN_RULES, RULES, cfg, fight, flight, rig, rules_key, senses
from .detmath import PI, TAU, sqrt
from .mass import G_PER_T, take, tonnes, total
from .furnace import HARVEST, IDLE, Furnace
from .hive import NEST, Hive
from .rng import Rng
from .system import Rail, sunlit

HOME = "RING"


class Rock:
    def __init__(self, rid, rail, grams, metal, ni, odd=None):
        self.id, self.rail = rid, rail
        self.odd = odd  # 5.11: "ataxite" or "dud" for the body the survey couldn't explain
        self.hollow = None  # 5.12: grams eaten from inside, so the outline keeps their room
        self.debris = None  # 5.24: slag spat, ants sawn and wrecks, lying on the rock; not part of `mass`
        self.cache = None  # 5.13: metal stowed in that room, {"slag": 0, "fe", "ni"} grams
        m = int(grams * metal)
        n = int(m * ni)
        self.pool = {"slag": grams - m, "fe": m - n, "ni": n}
        self.metal, self.ni = metal, ni  # survey grades, as drawn

    @property
    def mass(self):
        """Everything in the rock: its own pools, and from 5.13 what was stowed inside it."""
        return total(self.pool) + (total(self.cache) if self.cache else 0)

    @property
    def room(self):
        """5.13: grams of metal the hollow can still hold, so a stocked rock never reads denser than solid."""
        return max(0, self.hollow - total(self.cache)) if self.cache is not None else 0

    def cut(self, g):
        """Take g grams from the rock as a saw would: own pools and cache in proportion.
        Returns (share, grams of it that were cache)."""
        c = total(self.cache) if self.cache else 0
        if not c:
            return take(self.pool, g), 0
        whole = total(self.pool) + c
        from_cache = g * c // whole if g < whole else c
        got = take(self.pool, g - from_cache)
        for k, v in take(self.cache, from_cache).items():
            got[k] += v
        return got, from_cache

    @property
    def solid(self):
        """5.12: what a litre of this rock weighs, solid, in grams."""
        return cfg.ODD_G_PER_L[self.odd] if self.odd else cfg.SOLID_G_PER_L

    @property
    def outline_l(self):
        """5.12: the rock's outline in litres: its own solid, plus the room eaten from inside."""
        return -(-(total(self.pool) + self.hollow) // self.solid)  # the cache sits inside, in the hollow

    @property
    def density(self):
        """5.12: g/cm3 as a mass read over the outline would give it. A husk reads light."""
        v = self.outline_l
        return self.mass / v / 1000.0 if v else 0.0

    def emptied(self):
        """5.12: a spent rock keeps no hollow; its crust is gone with the rest of it."""
        if self.hollow is not None and self.mass <= 0:
            self.hollow = 0

    def to_json(self):
        return {"id": self.id, "rail": self.rail.to_json(), "pool": self.pool,
                "metal": self.metal, "ni": self.ni} | ({"odd": self.odd} if self.odd else {}) | (
            {"hollow": self.hollow} if self.hollow is not None else {}) | (
            {"cache": self.cache} if self.cache is not None else {}) | (
            {"debris": self.debris} if self.debris is not None else {})


def chunk_mass(c):
    return c["slag"] + c["fe"] + c["ni"]


class Ship:
    def __init__(self, sid, kind="drone"):
        spec = cfg.DRONE
        self.id, self.kind = sid, kind
        self.dry_fe, self.dry_ni = spec["dry_fe"], spec["dry_ni"]
        self.thrust, self.a_cap, self.ve = spec["thrust"], spec["a_cap"], spec["ve"]
        self.tank, self.cut_step = spec["tank"], spec["cut_step"]
        self.prop = 0  # grams of ice
        self.exhaust = 0  # grams thrown out the back, ever
        self.cargo = None  # a chunk: {"slag","fe","ni"} grams, plus "id", "rock"
        self.x = self.y = self.vx = self.vy = 0.0
        self.at = HOME  # docked body id, or None in flight
        self.dest = None
        self.phase = None
        self.cruise = 0.0
        self.task = {"do": "hold"}
        self.cutting = None  # the chunk being cut, grams so far
        self.dry_tanks = False
        self.leg_start = 0.0
        self.phase_seen = None
        self.route = 0.0  # +1 prograde, -1 retrograde when riding round the giant
        self.phase_since = 0.0
        self.thrust_a = (0.0, 0.0)  # last commanded acceleration; a view, not in to_json
        self.fuel = None  # 5.4: grams of D aboard; None before the torch paid for its energy
        self.d_burned = 0  # 5.4: grams of D ever burned (its mass defect is d_burned * 0.38%)
        self.ice_torched = 0  # 5.4: grams of ice thrown while the torch ran on D
        self.dry_fuel = False
        self.morale = None  # 5.9: the crew's, per mille; None for a hull with no crew
        self.heard = None  # 5.9: what the foreman last said of them: (per mille, hour)
        self.rest = 0  # 5.9: steps docked at RING toward the next hour's rest
        self.shift = None  # 5.10: when this crew's shift began (its last stand-down ended), s
        self.stood = 0  # 5.10: steps docked at RING in a row
        self.out = False  # 5.10: the crew refuses to fly
        self.warned = False  # 5.10: this shift's "long shift" has been said
        self.hull = None  # 5.24: points of fight.HULL; None where nothing can wear it
        self.sawn = None  # 5.24: where the chunk being cut came from, {rock: {place: {component: grams}}}

    @property
    def pace(self):
        """5.9: quarters of a full cut step this crew will give."""
        m = self.morale
        if m is None or m >= cfg.MORALE["slow_at"]:
            return 4
        return 2 if m >= cfg.MORALE["slow_at"] // 2 else 1

    @property
    def dry(self):
        return self.dry_fe + self.dry_ni

    @property
    def cargo_mass(self):
        c = self.cargo
        return chunk_mass(c) if c else 0

    def to_json(self):
        return {k: getattr(self, k) for k in (
            "id", "kind", "dry_fe", "dry_ni", "prop", "exhaust", "cargo", "x", "y",
            "vx", "vy", "at", "dest", "phase", "cruise", "task", "cutting",
            "dry_tanks", "leg_start", "phase_seen", "phase_since", "route")} | (
            {"fuel": self.fuel, "d_burned": self.d_burned, "ice_torched": self.ice_torched,
             "dry_fuel": self.dry_fuel}
            if self.fuel is not None else {}) | (
            {"morale": self.morale, "heard": self.heard, "rest": self.rest} if self.morale is not None else {}) | (
            {"shift": self.shift, "stood": self.stood, "out": self.out, "warned": self.warned} if self.shift is not None else {}) | (
            {"hull": self.hull, "sawn": self.sawn} if self.hull is not None else {})

    @property
    def defect(self):
        """5.4: grams of D that became energy, exactly, by telescoping."""
        return self.d_burned * cfg.D_DEFECT_PER_10K // 10_000


class World:
    def __init__(self, seed, mode="race", rules=RULES, seats=("P",)):
        if rules not in KNOWN_RULES:
            raise ValueError(f"unknown rules {rules!r}; this engine knows {', '.join(KNOWN_RULES)}")
        self.rules = rules
        seats = tuple(seats)
        if "H" in seats and rules_key(rules) < (5, 2):
            raise ValueError(f"the hive arrives in rules 5.2; this match is {rules}")
        # H is the hive; any other seat speaks for the probe (a table may share it)
        self.probe = any(s != "H" for s in seats)
        self.seed, self.mode = seed, mode
        self.t = 0.0
        self.events = []
        self.over = None
        rng = Rng(seed)
        self.station = Rail(cfg.STATION_R, 0.0)
        self.rocks = {}
        n = 0
        for c in range(cfg.CLUSTERS):
            cr = rng.uniform(*cfg.FIELD_R)
            cphase = rng.uniform(0.0, TAU)
            for _ in range(cfg.ROCKS_PER_CLUSTER):
                n += 1
                rid = f"M-{n:02d}"
                rail = Rail(cr + rng.uniform(-400e3, 400e3), cphase + rng.uniform(-0.01, 0.01))
                lo, hi = cfg.ROCK_MASS_T
                grams = rng.randint(int(lo), int(hi)) * G_PER_T
                self.rocks[rid] = Rock(rid, rail, grams, rng.uniform(*cfg.ROCK_METAL),
                                       rng.uniform(*cfg.ROCK_NI))
        # 5.2: the hive's home, drawn after the rocks so their draws stand
        self.hive = None
        if "H" in seats:
            nr = rng.uniform(*cfg.FIELD_R)
            nph = self.station.phase0 + 3.141592653589793 + rng.uniform(-0.5, 0.5)
            grams = cfg.HIVE["nest_t"] * G_PER_T
            home = None
            if self.since("5.22"):  # the same draws, read as a place among a cluster's rocks
                home, nr, nph = self._home_cluster(nr, nph)
                if self.since("5.23"):
                    self._enrich(home)
            self.hive = Hive(Rock(NEST, Rail(nr, nph), grams, rng.uniform(*cfg.ROCK_METAL),
                                  rng.uniform(*cfg.ROCK_NI)))
            if home:
                self.hive.open_camps(self, home)
        # 5.11: the oddity, drawn after the last earlier draw so every rock and NEST stand.
        # The same six draws whatever the kind, so the kind can't shift anything after it.
        if self.since("5.11"):
            r, ph = rng.uniform(*cfg.FIELD_R), rng.uniform(0.0, TAU)
            kind = "ataxite" if rng.uniform(0.0, 1.0) < cfg.ODD_ATAXITE_P else "dud"
            lo, hi = cfg.ODD_MASS_T
            grams = rng.randint(int(lo), int(hi)) * G_PER_T
            g = cfg.ODD[kind]
            self.rocks[cfg.ODD_ID] = Rock(cfg.ODD_ID, Rail(r, ph), grams, rng.uniform(*g["metal"]),
                                          rng.uniform(*g["ni"]), odd=kind)
        # 5.12: every rock has an outline, derived from what was drawn: no new draw
        if self.since("5.12"):
            for r in list(self.rocks.values()) + ([self.hive.nest] if self.hive else []):
                r.hollow = 0
            if self.hive:
                self.hive.weights["hollow"] = {}  # site: permille of its eating done from inside
        if self.since("5.13"):  # rocks can hold a cache; NEST's larder is its own
            for r in self.rocks.values():
                r.cache = {"slag": 0, "fe": 0, "ni": 0}
            if self.hive:
                self.hive.weights["stow"] = {}  # where carries go; empty means all to NEST
                if self.since("5.30"):
                    self.hive.weights["stow_at"] = {}  # site: its own split, in place of the hive's (balance test)
        if self.since("5.14") and self.hive:  # the hive can wait for a window (playtest r12)
            self.hive.weights["hold"] = {}  # site: game hour before which nothing leaves for it or from it
            self.hive.weights["carry"] = {}  # site: grams of larder Ni that start a carry home
        if self.since("5.17") and self.hive:  # the hive can foul its own piles (Ambi, 2026-12-07)
            self.hive.weights["foul"] = {}  # site: permille of its slag spat onto the loose pile
        self.fights = None  # 5.24: {rock: what the fight there has cost so far}
        if fight.armed(self):
            self.fights = {}
            self.hive.slain = {"worker": 0, "soldier": 0}
            for r in [*self.rocks.values(), self.hive.nest]:
                r.debris = dict.fromkeys(fight.DEBRIS, 0)
        self.rock_cut = {}  # {rock: grams the probe's saws took off it}: a tally for the hive's report, not matter, not hashed
        self.rigs = None  # 5.27: {id: Rig} still in one piece
        if self.since("5.27"):
            self.rigs, self.sling, self.track = {}, [], {}  # and its slugs in flight, and caught ones by rig
            self.next_rig = 1
            for r in self.rocks.values():  # a rig drops its slag here, ants or no ants
                r.debris = r.debris or dict.fromkeys(fight.DEBRIS, 0)
        if self.since("5.25") and self.hive:  # soldiers first, workers behind
            self.hive.weights["march"] = {}  # rock: {"gather": g, "behind": hours or None, "back": g}
            self.hive.sent = {}
            if self.since("5.31"):  # a gang always gathers
                self.hive.gone = {}
        self.ships = {}
        self.lost = []  # the giant keeps their nickel; the ledger still counts it
        for i in range(self.k("START")["drones"] if self.probe else 0):
            s = Ship(f"D{i + 1}")
            s.prop = s.tank
            self.ships[s.id] = s
            self._crew(s)
        self.next_ship = self.k("START")["drones"] + 1
        self.stock = {"ice": self.k("START")["ice"], "ni": self.k("START")["ni"], "fe": self.k("START")["fe"],
                      "alloy_fe": 0, "alloy_ni": 0, "slag": 0}
        self.yard = []  # chunks waiting for the furnace
        self.stock_built = {"ni": 0, "fe": 0}  # metal standing as furnaces and loops
        # 5.7: a mothballed hull stands at RING (booked as built metal) and rolls out on its
        # own if the fleet is lost, so a day-one loss is not a dead position (tape 41)
        self.spare = cfg.SPARE_HULLS if self.since("5.7") and self.probe else 0
        if self.spare:
            hull = Ship("spare")
            self.stock_built["fe"] += self.spare * hull.dry_fe
            self.stock_built["ni"] += self.spare * hull.dry_ni
        self.furnaces = [Furnace("F1", ledger=self.since("5.3"))]
        self.refineries = [None]  # Mond loops: None idle, or {"fe","ni","left"}
        self.builds = []  # queue of {"kind","stage","left"} (5.3: maybe "target", "task")
        # 5.3: build slots, and Mond loops coupled to a furnace's heat
        self.slots = 1
        self.coupled = []  # {"id","furnace","batch": None or {"fe","ni","left","dur"},"cold"}
        self.chunks_cut = 0
        self.ledger = {"ice_skimmed": 0}
        self.columns = []  # 5.4: deuterium columns in the ring, {"id","steps","made"}
        # 5.6: first contact. Each seat's book of what it sensed of the other; None unless both are here
        self.fog = senses.new_book() if self.since("5.6") and self.hive and self.probe else None
        if self.since("5.4"):
            # what is left of the crossing's deuterium; the starting drones fill from it
            self.stock["d"] = self.k("START")["d"]
            self.ledger["d_sieved"] = 0
            for s in self.ships.values():
                s.fuel = min(cfg.D_TANK, self.stock["d"])
                self.stock["d"] -= s.fuel
        if self.hive:
            self.ledger["ice_grazed"] = 0
        self.lit = sunlit(*self.station.pos(0.0))
        self.ni0 = self.nickel_total()
        self.mass0 = self.mass_total()
        self.observer = None  # a view hook, called after every step; not state

    def _home_cluster(self, nr, nph):
        """5.22: NEST rides with the cluster nearest to opposite RING. Its two placement draws
        keep their place in the stream; the first sets which way its rail differs from the
        cluster's middle, the second how far ahead or behind it starts."""
        h = self.k("HIVE")
        ids = sorted(self.rocks)
        clusters = [ids[i:i + cfg.ROCKS_PER_CLUSTER] for i in range(0, len(ids), cfg.ROCKS_PER_CLUSTER)]
        opposite = self.station.phase0 + PI

        def off(c):
            d = (self.rocks[c[0]].rail.phase0 - opposite) % TAU
            return min(d, TAU - d)
        home = min(clusters, key=lambda c: (off(c), c[0]))
        radius = phase = 0.0
        for r in home:  # not sum(): Python 3.12 made it compensated, so 3.11 would differ in the last bit
            radius += self.rocks[r].rail.radius
            phase += self.rocks[r].rail.phase0  # a cluster's phases never wrap
        radius, phase = radius / len(home), phase / len(home)
        lo, hi = cfg.FIELD_R
        radius += h["home_dr"] * (2.0 * (nr - lo) / (hi - lo) - 1.0)
        u = nph - opposite  # drawn from -0.5..0.5
        near, far = h["home_gap"]
        gap = near + (far - near) * 2.0 * (u if u > 0.0 else -u)
        return home, radius, phase + (gap if u > 0.0 else -gap)

    def _enrich(self, home):
        """5.23: the hive settled the rich family. Each home rock keeps its mass, its rail and its
        standing in the field's bands; the bands themselves are richer. No new draw."""
        h = self.k("HIVE")

        def lift(x, old, new):
            return new[0] + (new[1] - new[0]) * (x - old[0]) / (old[1] - old[0])
        for rid in home:
            r = self.rocks[rid]
            self.rocks[rid] = Rock(rid, r.rail, r.mass, lift(r.metal, cfg.ROCK_METAL, h["home_metal"]),
                                   lift(r.ni, cfg.ROCK_NI, h["home_ni"]))

    # -- bookkeeping
    def emit(self, kind, **fields):
        ev = {"t": self.t, "kind": kind}
        ev.update(fields)
        self.events.append(ev)

    def prock(self, rid):
        """A body a probe drone can work: a rock, or (5.15) NEST, which the survey lists as one."""
        return self.hive.nest if rid == NEST and self.hive is not None else self.rocks[rid]

    def probe_rocks(self):
        """5.15: the rocks as the probe's survey knows them, NEST among them (under nest_alias)."""
        if self.hive is None or not self.since("5.15"):
            return self.rocks
        return dict(self.rocks, **{NEST: self.hive.nest})

    @property
    def nest_alias(self):
        """5.15: the name the probe's survey gives NEST, next in the field's own numbering."""
        return f"M-{sum(1 for r in self.rocks if r.startswith('M-')) + 1:02d}"

    def body(self, bid):
        if bid == HOME:
            return self.station
        if bid == NEST:
            return self.hive.nest.rail
        return self.rocks[bid].rail

    def _holdings(self):
        """Every pool of matter in the world, as (where, {component: grams})."""
        for r in self.rocks.values():
            yield r.id, r.pool
            if r.cache is not None:
                yield f"{r.id}:cache", r.cache
        for r in [*self.rocks.values()] + ([self.hive.nest] if self.hive else []):
            if r.debris is not None:
                yield f"{r.id}:debris", r.debris
        if self.rigs is not None:
            for q in self.rigs.values():
                if q.at not in self.ships and not any(q.at == s.id for s in self.lost):  # aboard, it's in the drone's hull
                    yield q.id, {"fe": q.fe, "ni": q.ni}
                yield q.id, q.slugs
            for b in self.sling:
                yield "sling", {"fe": b["fe"], "ni": b["ni"]}
            for b in self.track.values():
                yield "track", {"fe": b["fe"], "ni": b["ni"]}
        for c in self.yard:
            yield "yard", c
        for s in list(self.ships.values()) + self.lost:
            yield s.id, {"fe": s.dry_fe, "ni": s.dry_ni, "ice": s.prop, "exhaust": s.exhaust}
            if s.fuel is not None:
                yield s.id, {"d": s.fuel}
            if s.cargo:
                yield s.id, s.cargo
            if s.cutting:
                yield s.id, s.cutting
        for f in self.furnaces:
            yield f.id, {"slag": f.slag, "fe": f.fe, "ni": f.ni}
        for i, r in enumerate(self.refineries):
            if r:
                yield f"R{i + 1}", r
        for c in self.coupled:
            if c["batch"]:
                yield c["id"], {"fe": c["batch"]["fe"], "ni": c["batch"]["ni"]}
        yield "stock", {k: v for k, v in self.stock.items()}
        yield "built", self.stock_built
        for b in self.builds:
            yield "foundry", {"fe": b.get("fe", 0), "ni": b.get("ni", 0)}
        if self.hive:
            yield from self.hive.holdings()

    def nickel_total(self):
        return sum(p.get("ni", 0) + p.get("alloy_ni", 0) for _, p in self._holdings())

    MASS_KEYS = ("slag", "fe", "ni", "ice", "exhaust", "alloy_fe", "alloy_ni", "d")

    def mass_total(self):
        """All matter, less the ice the skimmer has lifted from the ring.
        Counts only the named mass keys, so a new field can't hide a leak:
        a pool holding an unknown key fails loudly instead."""
        n = 0
        for where, p in self._holdings():
            for k, v in p.items():
                if k in self.MASS_KEYS:
                    n += v
                elif k not in ("left", "id", "rock", "packed", "lifted", "lifted_ni", "lifted_slag", "cap", "salvage", "sized"):  # 5.13/5.15/5.18: tallies or a limit of grams already counted
                    raise KeyError(f"unclassified key {k!r} in {where}")
        n -= self.ledger["ice_skimmed"] + self.ledger.get("ice_grazed", 0)
        n += self.ledger.get("wages_ni", 0)  # 5.21: Ni paid to crews left the books, not the world
        if "d_sieved" in self.ledger:  # 5.4: D up from the columns in; D turned to energy out
            n += sum(s.defect for s in list(self.ships.values()) + self.lost) - self.ledger["d_sieved"]
        return n

    # -- orders
    def set_task(self, sid, task):
        ship = self.ships[sid]
        top = self.k("CHUNK_MAX")
        if self.since("5.1") and task.get("chunk", 0) > top:
            # the parser refuses these with the reason; only direct API callers reach here
            task = dict(task, chunk=top)
        if task["do"] == "rest" and "then" not in task:  # 5.10: back to this order after
            prev = ship.task.get("then") if ship.task["do"] == "rest" else ship.task
            if prev and prev["do"] in ("haul", "tug", "guard"):
                task = dict(task, then=prev)
        ship.task = task
        if self.since("5.29") and ship.cutting:  # 5.29: another rock or another hour, so a part-cut load is sized again
            ship.cutting.pop("sized", None)
        if ship.at is not None or not self.since("5.29"):  # 5.29: a leg is flown out under the cap it left with
            self._cap(ship)
        if ship.at is None:  # retarget in flight
            if task["do"] in ("home", "rest"):
                ship.dest = HOME
            elif task["do"] == "haul" and ship.cargo is None and ship.dest != HOME:
                ship.dest = self._bound(ship, task["rock"])
            elif task["do"] == "tug":
                ship.dest = task["rock"]
        elif ship.kind == "tug":
            ship.phase = None  # a fresh order speaks afresh: drive or idle, said once

    def cancel_build(self, kind):
        """5.1: drop the newest build of `kind` (or every one, for 'all') that is
        still waiting for metal. Casting has spent the metal; that one stands."""
        n = 0
        for i in range(len(self.builds) - 1, -1, -1):
            b = self.builds[i]
            if b["stage"] == "wait" and kind in ("all", b["kind"]):
                self.builds.pop(i)
                self.emit("build_cancelled", item=b["kind"])
                n += 1
                if kind != "all":
                    break
        if not n:
            self.emit("cancel_missed", item=kind, why="nothing of that kind is waiting for metal; "
                      "a build that has started casting stands")
        return n

    def bare_hub(self, b):
        """5.30: a scoop or loop ordered for a furnace that doesn't stand yet. The line passes it over."""
        return "target" in b and b["kind"] in ("scoop", "coupled") and self.furnace(b["target"]) is None

    def drop_orphans(self):
        """5.30: once a reply's cancels and builds are in, a scoop or loop goes too if its furnace no longer comes."""
        last = len(self.furnaces) + sum(1 for b in self.builds if b["kind"] == "furnace")
        for b in [b for b in self.builds if self.bare_hub(b) and int(b["target"][1:]) > last]:
            self.builds = [x for x in self.builds if x is not b]
            self.emit("build_cancelled", item=f"{b['kind']} {b['target']}", why=f"no {b['target']} is in the line for it any more")

    def queue_build(self, kind, target=None, task=None):
        """5.3: `target` names the furnace a scoop or coupled loop goes on;
        `task` is the standing order a new drone rolls out with."""
        b = {"kind": kind, "stage": "wait", "left": 0.0}
        if target is not None:
            b["target"] = target
        if task is not None:
            b["task"] = dict(task)
        self.builds.append(b)

    def _bound(self, ship, rock):
        """Where an outbound drone goes: 5.27, with a rig aboard, to the rig's rock first."""
        q = rig.aboard(self, ship)
        return q.want if q else rock

    def furnace(self, fid):
        for f in self.furnaces:
            if f.id == fid:
                return f
        return None

    def _next_haul(self, ship):
        """5.3: a haul whose rock is spent moves on to its first backup that isn't."""
        task = ship.task
        if task["do"] != "haul" or self.prock(task["rock"]).mass > 0 or not task.get("then"):
            return False
        if ship.cutting is not None:  # finish the chunk under the saw; it goes home first
            return False
        rest = list(task["then"])
        while rest and self.prock(rest[0]).mass <= 0:
            rest.pop(0)
        if not rest:
            return False
        new = {k: v for k, v in task.items() if k != "then"}
        new["rock"] = rest[0]
        if rest[1:]:
            new["then"] = rest[1:]
        self.emit("haul_next", ship=ship.id, spent=task["rock"], to=rest[0])
        ship.task = new
        return True

    # -- the clock
    def run_hours(self, hours):
        steps = int(round(hours * cfg.HOUR / cfg.DT))
        for _ in range(steps):
            if self.over:
                return
            self.step()
            if self.observer:
                self.observer(self)

    def step(self):
        dt = cfg.DT
        t = self.t
        if self.hive:
            self.hive.step(self, dt)
        if not self.probe:
            self.t = t + dt
            return
        for sid in sorted(self.ships):
            self._ship(self.ships[sid], t, dt)
        if self.fights is not None:
            fight.step(self)
        if self.rigs is not None and (self.rigs or self.sling or self.track):
            rig.step(self)
        if self.spare and not any(sh.kind == "drone" for sh in self.ships.values()):
            self._roll_spare()
        lit = sunlit(*self.station.pos(t))
        if lit != self.lit:
            self.lit = lit
            self.emit("dawn" if lit else "dusk", at=HOME)
        for f in self.furnaces:
            if f.stage == IDLE and self.yard:
                chunk = self.yard.pop(0)
                f.load(chunk)
                self.emit("chunk_loaded", furnace=f.id, chunk=chunk["id"],
                          moves=[["yard", f.id, chunk_mass(chunk)]])
            if f.start == "fit" and f.stage == "spin":
                f.go = lit and self._to_dusk(t) >= f.melt_s()
            f.step(dt, lit, self.emit, self.stock)
        self._refine(dt)
        if self.coupled:
            self._couple(dt)
        self._build(dt)
        if self.columns:
            self._sieve()
        ice = cfg.ICE_STEP
        room = cfg.ICE_CAP - self.stock["ice"]
        if ice > room:
            ice = room if room > 0 else 0
        self.stock["ice"] += ice
        self.ledger["ice_skimmed"] += ice
        self.t = t + dt
        if self.fog is not None and self.hive.clock == 0:
            senses.sense(self)
        if self.mode == "race" and not self.over and self.stock["ni"] >= self.k("TARGET_NI"):
            self.over = {"winner": "P", "by": "target", "t": self.t}
            self.emit("target_reached", ni_t=tonnes(self.stock["ni"]))

    # -- drones
    def _cap(self, ship):
        """The standing order's cap. From 5.29 a drone at a dock always has it, so that what is sized there (a load,
        a rig's reach) is sized for the leg it will fly; in flight it keeps the one it left with."""
        ship.cruise = float(ship.task.get("cruise", 0.0))

    def _depart(self, ship, dest, t):
        x, y, vx, vy = self.body(ship.at).state(t)
        ship.x, ship.y, ship.vx, ship.vy = x, y, vx, vy
        self.emit("depart", ship=ship.id, frm=ship.at, to=dest,
                  cargo_t=tonnes(ship.cargo_mass), prop_t=tonnes(ship.prop))
        ship.at, ship.dest, ship.phase, ship.phase_seen = None, dest, None, None
        if self.since("5.29"):
            self._cap(ship)
        ship.route = 0.0
        ship.leg_start = t
        if ship.shift is not None:
            ship.stood = 0
        if self.since("5.19"):  # 5.19: a refuel's minutes don't carry to the next dock as rest
            ship.rest = 0

    def _ship(self, ship, t, dt):
        if self.since("5.3") and self._next_haul(ship):
            if ship.at is None and ship.cargo is None and ship.dest != HOME:
                ship.dest = self._bound(ship, ship.task["rock"])
        task = ship.task
        if task["do"] == "guard":
            self._guard(ship)
        if ship.shift is not None and ship.at != HOME and self.t % cfg.HOUR == 0:  # 5.10: the shift
            mo = self.k("MORALE")
            over = int((self.t - ship.shift) / cfg.HOUR) - mo["shift_h"]
            if over > 0:  # one grievance said when the shift runs long; every hour after it still wears
                wear = mo["tired_per_h"]
                if self.since("5.21") and ship.task.get("pay") and self.stock["ni"] > 0:
                    wear -= self._pay(ship, wear)
                if wear > 0:
                    self._gripe(ship, None if ship.warned else "long shift", wear)
                    ship.warned = True
        if ship.at is None:
            used0 = ship.exhaust
            arrived, phase, d, v = flight.step(ship, self.body(ship.dest), t, dt,
                                                heavy_aware=self.since("5.1"), guard=self.since("5.7"))
            if arrived:
                ship.at, ship.phase = ship.dest, None
                ship.thrust_a = (0.0, 0.0)
                if self.since("5.29"):
                    self._cap(ship)
                hours = (t - ship.leg_start) / cfg.HOUR
                self.emit("arrive", ship=ship.id, at=ship.at, hours=hours, prop_t=tonnes(ship.prop))
                mo = self.k("MORALE")
                if ship.morale is not None and hours > mo["crawl_h"]:
                    self._gripe(ship, "long crawl", min(mo["crawl_cap"], int(hours - mo["crawl_h"]) * mo["crawl_per_h"]))
                if self.since("5.20") and ship.at == HOME and ship.morale is not None:
                    self._talk(ship)
                return
            if ship.prop <= 0 and not ship.dry_tanks:
                ship.dry_tanks = True
                self.emit("tanks_dry", ship=ship.id, d_km=d / 1000.0, v_kms=v / 1000.0)
                if not ship.dry_fuel:  # one drift, one grievance, whichever ran out first
                    self._gripe(ship, "dry drift", self.k("MORALE")["dry"])
            if ship.fuel is not None and ship.fuel <= 0 and not ship.dry_fuel:
                ship.dry_fuel = True
                self.emit("fuel_dry", ship=ship.id, d_km=d / 1000.0, v_kms=v / 1000.0)
                if not ship.dry_tanks:
                    self._gripe(ship, "dry drift", self.k("MORALE")["dry"])
            x, y = ship.x, ship.y
            if x * x + y * y < cfg.R_GIANT * cfg.R_GIANT:
                self.emit("lost", ship=ship.id, cause="fell into the giant",
                          moves=[[ship.id, "giant", ship.dry + ship.cargo_mass + ship.prop + (ship.fuel or 0)]])
                self.lost.append(self.ships.pop(ship.id))
                return
            # a phase is evidence only once it has held for PHASE_HOLD
            if phase != ship.phase_seen:
                ship.phase_seen, ship.phase_since = phase, t
            elif phase != ship.phase and t - ship.phase_since >= cfg.PHASE_HOLD:
                if phase == flight.DECEL and ship.phase is not None:
                    kind = "turnover"
                else:
                    kind = "coast" if phase == flight.COAST else "burn"
                self.emit(kind, ship=ship.id, to=ship.dest, d_km=d / 1000.0, v_kms=v / 1000.0)
                ship.phase = phase
            return

        q = rig.aboard(self, ship)
        if q and (not rig.set_down(self, ship, q) or ship.at != HOME and task.get("rock") != ship.at):
            self._depart(ship, HOME, t)  # the rig's rock is spent, or its own is another: home first, to fill up
            return

        if ship.at == HOME:
            if ship.cargo:
                c = ship.cargo
                self.yard.append(c)
                ship.cargo = None
                self.emit("chunk_delivered", ship=ship.id, chunk=c["id"],
                          moves=[[ship.id, "yard", chunk_mass(c)]])
                if self.k("MORALE")["home"]:  # 5.19: a chunk home is the job, not a rest
                    self._gripe(ship, "home with a chunk", -self.k("MORALE")["home"])
            if ship.morale is not None:  # 5.9: rest by time docked; the foreman is here to see them
                mo = self.k("MORALE")
                ship.rest += 1
                if ship.rest * dt >= cfg.HOUR:
                    ship.rest = 0
                    self._gripe(ship, None, -mo["rest_per_h"])
                ship.heard = [min(mo["max"], ship.morale + mo["shade"]), int(self.t / cfg.HOUR)]
                if ship.shift is not None:  # 5.10: a stand-down is hours in a row at RING
                    ship.stood += 1
                    if ship.stood * dt == mo["stand_h"] * cfg.HOUR:
                        ship.shift = self.t + dt  # the shift clock starts again
                        ship.warned = False
                        self.emit("stood_down", ship=ship.id, morale=ship.morale)
                    if ship.out and ship.morale >= mo["refuse_until"]:
                        ship.out = False
                        self.emit("refusal_over", ship=ship.id, morale=ship.morale)
            if ship.hull is not None and ship.hull < fight.HULL:
                fight.mend(self, ship)
            if ship.prop < ship.tank and self.stock["ice"] > 0:
                g = min(cfg.REFUEL_STEP, ship.tank - ship.prop, self.stock["ice"])
                ship.prop += g
                self.stock["ice"] -= g
                ship.dry_tanks = False
                if ship.prop < ship.tank and self.stock["ice"] > 0:
                    return
            if ship.fuel is not None and ship.fuel < cfg.D_TANK and self.stock["d"] > 0:
                g = min(cfg.D_REFUEL_STEP, cfg.D_TANK - ship.fuel, self.stock["d"])
                ship.fuel += g
                self.stock["d"] -= g
                ship.dry_fuel = False
                if ship.fuel < cfg.D_TANK and self.stock["d"] > 0:
                    return
            if task["do"] == "rest":  # 5.10: stand down, then back to the order it had
                if ship.shift is None or ship.stood * dt >= self.k("MORALE")["stand_h"] * cfg.HOUR:
                    ship.task = task.get("then") or {"do": "hold"}
                    if self.since("5.29"):
                        self._cap(ship)
                return
            if task["do"] == "guard" and not rig.post(self, task["rock"]):  # 5.28
                if not rig.expected(self, task["rock"]):
                    rig.stand_easy(self, ship)
                return
            if task["do"] in ("haul", "tug", "guard"):
                rock = self.prock(task["rock"])
                if rock.mass <= 0:
                    return
                if ship.hull is not None and ship.hull < fight.HULL:  # 5.24: not out again until it's mended
                    return
                if ship.shift is not None and self._refuses(ship):
                    return
                if ship.prop >= cfg.RESERVE_PROP and (ship.fuel is None or ship.fuel >= cfg.D_RESERVE):
                    to = self.rigs and rig.pick_up(self, ship, t)
                    if to or task["do"] != "guard" or rig.gone_out(self, rock.id):  # a guard doesn't go ahead of its rig
                        self._depart(ship, to or rock.id, t)
            return

        # at a rock
        if task["do"] == "hold":
            return
        if task["do"] in ("home", "rest") or ship.cargo:
            self._depart(ship, HOME, t)
            return
        if task["do"] == "guard":  # 5.28: stands by the rig, saw idle, until there is no rig to stand by
            if not rig.post(self, task["rock"]) and not rig.expected(self, task["rock"]):
                rig.stand_easy(self, ship)
                self._depart(ship, HOME, t)
            elif not rig.gone_out(self, task["rock"]):  # still on the stand at RING, or being built: fetch it
                self._depart(ship, HOME, t)
            elif task["rock"] != ship.at:
                self._depart(ship, task["rock"], t)
            return
        if task["do"] in ("haul", "tug") and task["rock"] != ship.at:
            self._depart(ship, task["rock"], t)
            return
        if task["do"] == "tug":
            self._tug(ship, self.prock(ship.at), t, dt)
            return
        rock = self.prock(ship.at)
        if self.fights is not None and fight.fighting(self, ship):  # 5.24: the saw is busy with ants
            return
        want = int(task.get("chunk", cfg.DEFAULT_CHUNK))
        if ship.shift is not None and ship.pace < 4:  # 5.10: work-to-rule, the rated chunk and no more
            want = min(want, self.k("CHUNK_MAX") * ship.pace // 4)
        sized = [rock.id, want, ship.cruise]  # 5.29: what a load is sized for
        if ship.cutting is None:
            if rock.mass <= 0:
                return
            ship.cutting = {"slag": 0, "fe": 0, "ni": 0}
            if self.since("5.18") and ship.morale is not None:  # 5.18: the crew sizes the load to the tank
                cap = self._load_home(ship, rock, want, t)
                if cap < want:
                    ship.cutting["cap"] = cap
                    self.emit("short_load", ship=ship.id, rock=rock.id,
                              ordered_t=tonnes(want), carry_t=tonnes(cap))
                    self._gripe(ship, "hopeless load", self.k("MORALE")["hopeless"])
                    want = cap
                if want <= 0:  # not even a step's worth would get home: home empty, to fill the tanks
                    ship.cutting = None
                    self._depart(ship, HOME, t)
                    return
            self.emit("cutting", ship=ship.id, rock=rock.id, chunk_t=tonnes(want))
            if self.since("5.29"):
                ship.cutting["sized"] = sized
        elif self.since("5.29") and ship.cutting.get("sized") != sized and ship.morale is not None:
            # an order or a new pace came with the load half cut, so the crew sizes it again; what is cut comes along
            had, cap = ship.cutting.pop("cap", None), self._load_home(ship, rock, want, t)
            if cap < want:
                ship.cutting["cap"] = cap
                cut = chunk_mass(ship.cutting)
                if had is None or cut > cap:
                    self.emit("short_load", ship=ship.id, rock=rock.id, ordered_t=tonnes(want), carry_t=tonnes(cap),
                              **({"too_much_cut_t": tonnes(cut)} if cut > cap else {}))
                if had is None:
                    self._gripe(ship, "hopeless load", self.k("MORALE")["hopeless"])
            ship.cutting["sized"] = sized
        if "cap" in ship.cutting:
            want = min(want, ship.cutting["cap"])
        so_far = chunk_mass(ship.cutting)
        g = min(ship.cut_step * ship.pace // 4, want - so_far)
        site = self.hive.sites.get(rock.id) if self.hive and self.since("5.15") else None
        if site is not None and g > 0:  # 5.15: metal the ants piled loose at a site goes first, a poacher's take
            pile = {"fe": site.larder["fe"], "ni": site.larder["ni"],
                    "bank": self.hive.bank if rock.id == NEST else 0}  # at NEST the bank is in the pile
            keys = ("fe", "ni", "bank")
            if self.since("5.17"):  # the slag the spitters threw on it comes up in the same bites
                pile["slag"], keys = site.foul, keys + ("slag",)
            lifted = take(pile, min(g, sum(pile.values())), keys)
            site.larder["fe"] -= lifted["fe"]
            site.larder["ni"] -= lifted["ni"]
            self.hive.bank -= lifted["bank"]
            site.foul -= lifted.get("slag", 0)
            fight.note(ship, rock.id, "larder", {"fe": lifted["fe"], "ni": lifted["ni"]})
            fight.note(ship, rock.id, "bank", {"ni": lifted["bank"]})
            fight.note(ship, rock.id, "foul", {"slag": lifted.get("slag", 0)})
            lifted = {"fe": lifted["fe"], "ni": lifted["ni"] + lifted["bank"], "slag": lifted.get("slag", 0)}
            n = lifted["fe"] + lifted["ni"] + lifted["slag"]
            if n:
                for k, v in lifted.items():
                    ship.cutting[k] += v
                ship.cutting["packed"] = ship.cutting.get("packed", 0) + n - lifted["slag"]  # loose metal only
                if lifted["slag"]:
                    ship.cutting["lifted_slag"] = ship.cutting.get("lifted_slag", 0) + lifted["slag"]
                ship.cutting["lifted"] = ship.cutting.get("lifted", 0) + n
                ship.cutting["lifted_ni"] = ship.cutting.get("lifted_ni", 0) + lifted["ni"]
                g -= n
        if self.rigs is not None and g > 0 and (rock.debris["fe"] or rock.debris["ni"]):  # 5.27: wrecks lie on top
            metal = take(rock.debris, min(g, rock.debris["fe"] + rock.debris["ni"]), ("fe", "ni"))
            fight.note(ship, rock.id, "debris", metal)
            n = metal["fe"] + metal["ni"]
            for k, v in metal.items():
                ship.cutting[k] += v
            ship.cutting["packed"] = ship.cutting.get("packed", 0) + n
            ship.cutting["salvage"] = ship.cutting.get("salvage", 0) + n
            g -= n
        if g <= 0 and self.since("5.15"):  # nothing left to cut this step (older rules cut a negative g, kept for their tapes)
            got = {}
        elif rock.cache is not None:  # 5.13: a saw takes what was stowed in the rock too
            had = dict(rock.cache)
            got, packed = rock.cut(g)
            stowed = {k: had[k] - rock.cache[k] for k in had}
            fight.note(ship, rock.id, "cache", stowed)
            fight.note(ship, rock.id, "pool", {k: v - stowed.get(k, 0) for k, v in got.items()})
            if packed:
                ship.cutting["packed"] = ship.cutting.get("packed", 0) + packed
        else:
            got = take(rock.pool, g)
            fight.note(ship, rock.id, "pool", got)
        for k, v in got.items():
            ship.cutting[k] += v
        self.rock_cut[rock.id] = self.rock_cut.get(rock.id, 0) + sum(got.values())
        rock.emptied()  # 5.12: cutting is from outside, so the outline shrinks with the mass
        if chunk_mass(ship.cutting) >= want or rock.mass <= 0:
            self._cut_free(ship, rock.id)
            if rock.mass <= 0:
                self.emit("rock_spent", rock=rock.id)
                self._gripe(ship, "stripped rock", self.k("MORALE")["strip"])
            self._depart(ship, HOME, t)

    def _cut_free(self, ship, rid):
        """What is under the saw comes away as a chunk, and the books of what it took are closed."""
        self.chunks_cut += 1
        chunk = ship.cutting
        packed = chunk.pop("packed", 0)  # 5.13: metal that was stowed in the rock, not grown in it
        lifted, lifted_ni = chunk.pop("lifted", 0), chunk.pop("lifted_ni", 0)  # 5.15: of it, off a site's pile
        lifted_slag = chunk.pop("lifted_slag", 0)  # 5.17: of that, slag the ants spat on it
        salvage = chunk.pop("salvage", 0)  # 5.27: of the loose metal, what was a wreck
        chunk.pop("cap", None)  # 5.18: the load the crew would carry home
        chunk.pop("sized", None)  # 5.29: and the order it was sized for
        chunk["id"] = f"C{self.chunks_cut}"
        chunk["rock"] = rid
        ship.cargo, ship.cutting, ship.sawn = chunk, None, None
        self.emit("chunk_cut", ship=ship.id, rock=rid, chunk=chunk["id"],
                  moves=[[rid, ship.id, chunk_mass(chunk)]],
                  t_=tonnes(chunk_mass(chunk)), ni_t=tonnes(chunk["ni"]),
                  **({"loose_metal_t": tonnes(packed)} if packed else {}),
                  **({"salvage_t": tonnes(salvage)} if salvage else {}))
        if lifted:  # 5.15: the ants feel their pile go; the probe's own line says only "loose metal"
            self.emit("lifted", rock=rid, t_=tonnes(lifted), ni_t=tonnes(lifted_ni),
                      **({"slag_t": tonnes(lifted_slag)} if lifted_slag else {}))

    def _guard(self, ship):
        """5.28: a drone told to stand by a rig. It cuts no further, so what it has goes home first, unless the rig
        is right there: then it stays and brings the part cut home when it leaves. It flies to the rock only
        behind its rig or with it aboard, else to RING, where the rig is or will be."""
        stays = ship.at == ship.task["rock"] and rig.post(self, ship.at) and rig.gone_out(self, ship.at)
        if ship.cutting is not None and not stays:
            if any(ship.cutting[k] for k in ("slag", "fe", "ni")):
                robbed = (r for r, book in (ship.sawn or {}).items() if not {"larder", "bank", "foul"}.isdisjoint(book))
                began = next((e["rock"] for e in reversed(self.events) if e["kind"] == "cutting" and e["ship"] == ship.id), ship.task["rock"])
                self._cut_free(ship, next(robbed, began))
            else:
                ship.cutting = ship.sawn = None
        if ship.at is None and ship.dest != HOME:
            q = rig.aboard(self, ship)
            ship.dest = q.want if q else ship.task["rock"] if not ship.cargo and rig.gone_out(self, ship.task["rock"]) else HOME

    def _load_home(self, ship, rock, want, t):
        """5.18: the biggest load, up to `want` grams, that this drone's tanks bring home from
        `rock` with LOAD's spare left over, in whole steps; 0 if not even one step would."""
        ok = lambda g: self._home_leg_ok(ship, rock, g, t)
        if ok(want):
            return want
        step = self.k("LOAD")["step_t"] * G_PER_T
        lo, hi = 0, (want - 1) // step  # in steps: 0 is nothing, so it stands; hi + 1 is too much
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if ok(mid * step):
                lo = mid
            else:
                hi = mid - 1
        return lo * step

    def _home_leg_ok(self, ship, rock, grams, t):
        """5.18: fly a copy of the drone home with `grams` aboard, from where the rock will be
        when a cut that size is done, under the flight law the real leg will use."""
        lo = self.k("LOAD")
        if grams <= 0:
            return True
        c = copy.copy(ship)
        c.cargo, c.cutting = {"slag": grams, "fe": 0, "ni": 0}, None
        per = ship.cut_step * ship.pace // 4
        exact = self.since("5.29")  # the first bite is this step's, and the torch lights the step after the last one: a
        left = max(0, grams - chunk_mass(ship.cutting)) if ship.cutting else grams
        tt = t + max(0, -(-left // per) - exact) * cfg.DT  # leg past the giant can turn on 10 s, so older rules guessed wrong
        c.x, c.y, c.vx, c.vy = self.body(rock.id).state(tt)
        tt += exact * cfg.DT
        c.route, c.phase, c.phase_seen = 0.0, None, None
        home, end = self.body(HOME), tt + lo["horizon_h"] * cfg.HOUR
        guard, r2 = self.since("5.7"), cfg.R_GIANT * cfg.R_GIANT
        while tt < end:
            arrived = flight.step(c, home, tt, cfg.DT, heavy_aware=True, guard=guard)[0]
            if arrived:
                return c.prop >= lo["spare_ice_t"] * G_PER_T and (
                    c.fuel is None or c.fuel >= lo["spare_d_kg"] * 1000)
            if c.prop <= 0 or (c.fuel is not None and c.fuel <= 0) or c.x * c.x + c.y * c.y < r2:
                return False
            tt += cfg.DT
        return False

    def _tug(self, ship, rock, t, dt):
        """5.8: drive the rock along its orbit on its own slag until its rail
        reaches the ordered radius. Tangential thrust on a near-circular orbit
        spirals it at dr/dt = 2 a / n; the rail is rebuilt each step with the
        same angle, so the rock never jumps. Sunlight only (the driver runs on
        a film mirror). The thrown slag is the tug's exhaust, booked to the gram."""
        rail = rock.rail
        want = ship.task["r"]
        gap = want - rail.radius
        why = None
        if -cfg.TUG_R_TOL < gap < cfg.TUG_R_TOL:
            why = "done"
        elif rock.pool["slag"] <= 0:
            why = "no slag"
        elif not sunlit(*rail.pos(t)):
            why = "shadow"
        if why:
            if ship.phase != why:
                ship.phase = why
                self.emit("tug_idle", ship=ship.id, rock=rock.id, why=why, r_km=rail.radius / 1000.0)
            if why in ("done", "no slag"):
                ship.task = {"do": "hold"}
            return
        if ship.phase != "drive":
            ship.phase = "drive"
            self.emit("tug_drive", ship=ship.id, rock=rock.id, r_km=rail.radius / 1000.0,
                      to_km=want / 1000.0)
        g = cfg.TUG_G_PER_STEP if rock.pool["slag"] >= cfg.TUG_G_PER_STEP else rock.pool["slag"]
        m = (rock.mass + ship.dry + ship.prop + (ship.fuel or 0)) / 1000.0
        thrust = g / 1000.0 / dt * cfg.TUG["ve"]
        dr = 2.0 * thrust / m / rail.n * dt
        if dr > abs(gap):
            dr = abs(gap)
        rock.pool["slag"] -= g
        rock.emptied()
        ship.exhaust += g
        r = rail.radius + (dr if gap > 0.0 else -dr)
        if r < cfg.SAFE_R:
            r = cfg.SAFE_R
        t1 = t + dt
        ang = rail.angle(t1)
        new = Rail(r, 0.0)
        new.phase0 = ang - new.n * t1
        rock.rail = new

    # -- the station's industry
    def _refine(self, dt):
        """Mond carbonyl loops: Ni(CO)4 forms at ~50 C and splits at ~230 C,
        leaving pure nickel; the iron stays behind. Each loop runs a batch."""
        st = self.stock
        for i, r in enumerate(self.refineries):
            loop = f"R{i + 1}"
            if r is None:
                alloy = st["alloy_fe"] + st["alloy_ni"]
                if alloy <= 0:
                    continue
                busy = any(f.stage != IDLE for f in self.furnaces)
                if alloy < cfg.REFINE_BATCH and busy:
                    continue
                g = min(alloy, cfg.REFINE_BATCH)
                share = take(st, g, ("alloy_fe", "alloy_ni"))
                hours = tonnes(g) / self.k("REFINE_T_PER_H")
                self.refineries[i] = {"fe": share["alloy_fe"], "ni": share["alloy_ni"],
                                      "left": hours * cfg.HOUR}
                self.emit("refining", loop=loop, alloy_t=tonnes(g), moves=[["alloy", loop, g]])
                continue
            r["left"] -= dt
            if r["left"] <= 0.0:
                st["fe"] += r["fe"]
                st["ni"] += r["ni"]
                self.emit("refined", loop=loop, ni_t=tonnes(r["ni"]), fe_t=tonnes(r["fe"]),
                          moves=[[loop, "ni", r["ni"]], [loop, "fe", r["fe"]]])
                self.refineries[i] = None

    def _couple(self, dt):
        """5.3: a coupled loop's decomposers split Ni(CO)4 on its furnace's
        heat, not a mirror's. It runs only while that furnace holds a melt
        at COUPLED_T or hotter, and it can't take heat the melt doesn't have."""
        st = self.stock
        for c in self.coupled:
            f = self.furnace(c["furnace"])
            temp = f.state()[0]
            warm = f.stage != IDLE and temp >= cfg.COUPLED_T
            if not warm:
                if not c["cold"]:
                    c["cold"] = True
                    self.emit("loop_cold", loop=c["id"], furnace=f.id,
                              why=(f"{f.id} has no chunk" if f.stage == IDLE
                                   else f"{f.id} at {temp:.0f} K"))
                continue
            if c["cold"]:
                c["cold"] = False
                self.emit("loop_warm", loop=c["id"], furnace=f.id)
            batch = c["batch"]
            if batch is None:
                alloy = st["alloy_fe"] + st["alloy_ni"]
                if alloy <= 0:
                    continue
                busy = any(g.stage != IDLE for g in self.furnaces)
                if alloy < cfg.REFINE_BATCH and busy and f.stage != HARVEST:
                    continue
                g = min(alloy, cfg.REFINE_BATCH)
                share = take(st, g, ("alloy_fe", "alloy_ni"))
                dur = tonnes(g) / self.k("REFINE_T_PER_H") * cfg.HOUR
                c["batch"] = {"fe": share["alloy_fe"], "ni": share["alloy_ni"], "left": dur, "dur": dur}
                self.emit("refining", loop=c["id"], alloy_t=tonnes(g), moves=[["alloy", c["id"], g]])
                continue
            want = batch["ni"] * cfg.MOND_J_PER_G_NI * dt / batch["dur"]
            drawn = want if want < f.h else f.h
            f.h -= drawn
            f.heat["drawn"] += drawn
            batch["left"] -= dt
            if batch["left"] <= 0.0:
                st["fe"] += batch["fe"]
                st["ni"] += batch["ni"]
                self.emit("refined", loop=c["id"], ni_t=tonnes(batch["ni"]), fe_t=tonnes(batch["fe"]),
                          moves=[[c["id"], "ni", batch["ni"]], [c["id"], "fe", batch["fe"]]])
                c["batch"] = None

    def _to_dusk(self, t):
        """5.5: seconds from t to the station's next dusk (0 in shadow). The orbit
        is a fixed rail, so the answer is cached per orbit; a view of t, not state."""
        c = getattr(self, "_dusk_cache", None)
        if c is None or not (c[0] <= t < c[1]):
            rail = self.station
            if not sunlit(*rail.pos(t)):
                return 0.0
            # dusk on a 60 s grid anchored to t = 0, so the answer never depends
            # on when it was first asked (a replay from mid-run gets the same)
            g = (t // 60.0 + 1.0) * 60.0
            while sunlit(*rail.pos(g)) and g < t + rail.period:
                g += 60.0
            c = self._dusk_cache = (t, g)
        return c[1] - t

    def cancel_at(self, n):
        """5.5: drop build number n (1-based, as the report lists them), if it still waits for metal."""
        if 1 <= n <= len(self.builds) and self.builds[n - 1]["stage"] == "wait":
            b = self.builds.pop(n - 1)
            self.emit("build_cancelled", item=b["kind"], n=n)
            return 1
        self.emit("cancel_missed", item=f"#{n}", why="no build of that number is waiting for metal; "
                  "a build that has started casting stands")
        return 0

    def _sieve(self):
        """5.4: each column sieves ring ice it never lifts and sends up its D,
        in whole grams, telescoped from its running time so no fraction is lost."""
        for c in self.columns:
            c["steps"] += 1
            made = c["steps"] * cfg.COLUMN_G_PER_H * int(cfg.DT) // 3600
            g = made - c["made"]
            c["made"] = made
            self.stock["d"] += g
            self.ledger["d_sieved"] += g

    def _build(self, dt):
        """Builds run in queue order, as many at once as the works has slots
        (one before 5.3). A build waiting for metal holds back those behind it;
        5.30: a scoop or loop waiting for its furnace takes no slot and holds back nothing."""
        st = self.stock
        done = []
        line = self.builds
        if self.since("5.30"):  # what is under way keeps its slot when a loop ahead of it stops waiting (review of PR 120)
            line = sorted((b for b in line if not self.bare_hub(b)), key=lambda b: b["stage"] == "wait")
        for b in line[:self.slots]:
            spec = self.k("BUILDS")[b["kind"]]
            if b["stage"] == "wait":
                if st["ni"] >= spec["ni"] and st["fe"] >= spec["fe"]:
                    st["ni"] -= spec["ni"]
                    st["fe"] -= spec["fe"]
                    b.update(stage="cast", left=spec["cast_h"] * cfg.HOUR, ni=spec["ni"], fe=spec["fe"])
                    self.emit("casting", item=b["kind"], ni_t=tonnes(spec["ni"]), fe_t=tonnes(spec["fe"]),
                              moves=[["ni", "foundry", spec["ni"]], ["fe", "foundry", spec["fe"]]])
                    continue
                break
            b["left"] -= dt
            if b["left"] > 0.0:
                continue
            if b["stage"] == "cast":
                b.update(stage="assemble", left=spec["assemble_h"] * cfg.HOUR)
                self.emit("cast", item=b["kind"])
                continue
            done.append(b)
        if done:
            self.builds = [b for b in self.builds if not any(b is d for d in done)]
            for b in done:
                self._assemble(b)

    def _stand(self, b):
        """The build's metal now stands as a machine at RING; the books keep it."""
        self.stock_built["ni"] += b["ni"]
        self.stock_built["fe"] += b["fe"]
        return [["foundry", "built", b["ni"] + b["fe"]]]

    def _assemble(self, b):
        if b["kind"] == "refinery":
            moves = self._stand(b)
            self.refineries.append(None)
            self.emit("assembled", item="refinery", loop=f"R{len(self.refineries)}", moves=moves)
            return
        if b["kind"] == "furnace":
            moves = self._stand(b)
            f = Furnace(f"F{len(self.furnaces) + 1}", ledger=self.since("5.3"))
            f.start = self.furnaces[0].start
            self.furnaces.append(f)
            self.emit("assembled", item="furnace", furnace=f.id, moves=moves,
                      mirror_km=2.0 * cfg.MIRROR_R / 1000.0)
            return
        if b["kind"] == "column":
            moves = self._stand(b)
            cid = f"DC{len(self.columns) + 1}"
            self.columns.append({"id": cid, "steps": 0, "made": 0})
            self.emit("assembled", item="column", column=cid, moves=moves)
            return
        if b["kind"] == "slot":
            moves = self._stand(b)
            self.slots = min(self.slots + 1, cfg.SLOTS_MAX)
            self.emit("assembled", item="slot", slots=self.slots, moves=moves)
            return
        if b["kind"] == "scoop":
            moves = self._stand(b)
            f = self.furnace(b["target"])
            f.scoops = min(f.scoops + 1, cfg.SCOOPS_MAX)
            self.emit("assembled", item="scoop", furnace=f.id, scoops=f.scoops, moves=moves)
            return
        if b["kind"] == "coupled":
            moves = self._stand(b)
            fid = b["target"]
            n = sum(1 for c in self.coupled if c["furnace"] == fid)
            lid = f"{fid}{'abcdefgh'[n]}"
            self.coupled.append({"id": lid, "furnace": fid, "batch": None, "cold": True})
            self.emit("assembled", item="coupled", loop=lid, furnace=fid, moves=moves)
            return
        if b["kind"] == "rig":  # 5.27: it stands at RING until a drone takes it out
            q = rig.Rig(f"S{self.next_rig}", self.k("RIG"), b.get("target"))
            self.next_rig += 1
            self.rigs[q.id] = q
            ni, fe = b["ni"] - q.ni, b["fe"] - q.fe
            self.stock_built["ni"] += ni
            self.stock_built["fe"] += fe
            self.emit("assembled", item="rig", rig=q.id, moves=[["foundry", q.id, q.fe + q.ni], ["foundry", "built", ni + fe]])
            return
        if b["kind"] == "tug":  # 5.8: its own numbering, T1.., and a heavier hull
            n = sum(1 for x in list(self.ships.values()) + self.lost if x.kind == "tug")
            s = Ship(f"T{n + 1}", "tug")
            s.dry_fe, s.dry_ni = cfg.TUG["dry_fe"], cfg.TUG["dry_ni"]
        else:
            s = Ship(f"D{self.next_ship}", b["kind"])
            self.next_ship += 1
        self.ships[s.id] = s
        self._crew(s)
        moves = [["foundry", s.id, s.dry]]
        # 5.1: a drone costs more than its hull; the rest stands as its berth
        # (dock, cradle, tooling) at RING, so every gram stays booked.
        berth_ni, berth_fe = b["ni"] - s.dry_ni, b["fe"] - s.dry_fe
        if berth_ni or berth_fe:
            self.stock_built["ni"] += berth_ni
            self.stock_built["fe"] += berth_fe
            moves.append(["foundry", "built", berth_ni + berth_fe])
        if self.since("5.4"):
            s.fuel = 0  # rolls out dry; RING fills it from the D stock
        if "task" in b:  # 5.3: born with a standing order
            self.set_task(s.id, dict(b["task"]))
        self.emit("assembled", item=b["kind"], ship=s.id, moves=moves)

    def _crew(self, ship):
        """5.9: a new drone comes with a crew in good heart, and the foreman has met them."""
        if self.fights is not None:
            ship.hull = fight.HULL
        if self.since("5.9") and ship.kind == "drone":
            ship.morale = cfg.MORALE["max"]
            ship.heard = [cfg.MORALE["max"], int(self.t / cfg.HOUR)]
            if self.since("5.10"):
                ship.shift, ship.stood = self.t, 0

    def _gripe(self, ship, why, n):
        """5.9: move a crew's morale by -n (a cheer when n < 0). Only a felt
        grievance is an event, and a change of pace; the probe reads neither."""
        if ship.morale is None:
            return
        pace = ship.pace
        ship.morale = max(0, min(self.k("MORALE")["max"], ship.morale - n))
        if why and n > 0:
            self.emit("grievance", ship=ship.id, why=why, morale=ship.morale)
        if ship.pace != pace:
            self.emit("slowdown" if ship.pace < pace else "back_to_work", ship=ship.id,
                      pace=ship.pace, morale=ship.morale)

    def _pay(self, ship, wear):
        """5.21: an hour past the shift, paid. Returns the wear the wage buys off."""
        mo = self.k("MORALE")
        g = min(int(ship.task["pay"]), mo["wage_kg"] * 1000, self.stock["ni"])
        self.stock["ni"] -= g
        self.ledger["wages_ni"] = self.ledger.get("wages_ni", 0) + g
        off = wear * g // (mo["wage_kg"] * 1000)
        self.emit("wages", ship=ship.id, ni_kg=g / 1000.0, wear_off=off,
                  moves=[["stock", "wages", g]])
        return off

    def _talk(self, ship):
        """5.20: a crew docking at RING talks with every crew docked there. A sore one's
        grievance spreads to the better-hearted crew; cheer doesn't spread."""
        mo = self.k("MORALE")
        for sid in sorted(self.ships):
            other = self.ships[sid]
            if other is ship or other.at != HOME or other.morale is None:
                continue
            lo, hi = (ship, other) if ship.morale <= other.morale else (other, ship)
            if lo.morale < mo["catch_below"]:
                n = int((hi.morale - lo.morale) * mo["catch"])
                if n > 0:
                    self._gripe(hi, f"caught it from {lo.id}", n)

    def _refuses(self, ship):
        """5.10: a crew sore enough won't fly out of RING until rest brings it back."""
        mo = self.k("MORALE")
        if not ship.out and ship.morale < mo["refuse_below"]:
            ship.out = True
            self.emit("refusal", ship=ship.id, morale=ship.morale)
        elif ship.out and ship.morale >= mo["refuse_until"]:
            ship.out = False
            self.emit("refusal_over", ship=ship.id, morale=ship.morale)
        return ship.out

    def _roll_spare(self):
        """5.7: the last drone is gone; the mothballed hull rolls out, dry, on hold."""
        s = Ship(f"D{self.next_ship}")
        self.next_ship += 1
        self.spare -= 1
        self.stock_built["fe"] -= s.dry_fe
        self.stock_built["ni"] -= s.dry_ni
        s.fuel = 0  # RING fills it from the D stock
        self.ships[s.id] = s
        self._crew(s)
        self.emit("spare_rolled", ship=s.id, spares_left=self.spare, moves=[["built", s.id, s.dry]])

    # -- views
    def ship_pos(self, ship):
        if ship.at is None:
            return ship.x, ship.y
        return self.body(ship.at).pos(self.t)

    def ship_vel(self, ship):
        if ship.at is None:
            return ship.vx, ship.vy
        return self.body(ship.at).vel(self.t)

    def holders(self):
        """Every pool by holder, summed per holder: a ledger a viewer can fold."""
        out = {}
        for where, pool in self._holdings():
            h = out.setdefault(where, {})
            for k, v in pool.items():
                if k in self.MASS_KEYS and v:
                    h[k] = h.get(k, 0) + v
        return {k: v for k, v in out.items() if v}

    def k(self, name):
        """A rules-dependent constant: the newest override at or before this
        world's rules (so 5.2 inherits 5.1's), else cfg's module constant."""
        mine = rules_key(self.rules)
        for r in reversed(KNOWN_RULES):
            if rules_key(r) <= mine and name in cfg.BY_RULES.get(r, {}):
                return cfg.BY_RULES[r][name]
        return getattr(cfg, name)

    def odd_read(self, rid):
        """5.11: the first arrival at an odd body, {"ship","t"}, or None while the survey's
        guess is all there is. Read off the events, so it is never state of its own."""
        if not self.prock(rid).odd:
            return None
        e = next((e for e in self.events if e["kind"] == "arrive" and e.get("at") == rid), None)
        return e and {"ship": e["ship"], "t": e["t"]}

    def since(self, rules):
        """Gate for behaviour added in `rules`: `if w.since("5.1"): ...`.
        Old tapes replay under the rules they were played on, so the old path stays."""
        return rules_key(self.rules) >= rules_key(rules)

    def to_json(self):
        return {
            "rules": self.rules, "seed": self.seed, "mode": self.mode, "t": self.t,
            "over": self.over, "rocks": [r.to_json() for r in self.rocks.values()],
            "ships": [s.to_json() for s in self.ships.values()],
            "stock": self.stock, "built": self.stock_built, "yard": self.yard, "furnaces": [f.to_json() for f in self.furnaces],
            "refineries": self.refineries, "builds": self.builds, "ledger": self.ledger,
            "lit": self.lit, "n_events": len(self.events),
        } | ({"probe": self.probe, "hive": self.hive.to_json()} if self.hive else {}) | (
            {"slots": self.slots, "coupled": self.coupled} if self.since("5.3") else {}) | (
            {"columns": self.columns} if self.since("5.4") else {}) | (
            {"fog": self.fog} if self.fog is not None else {}) | (
            {"spare": self.spare} if self.since("5.7") else {}) | (
            {"fights": self.fights} if self.fights is not None else {}) | (
            {"rigs": [q.to_json() for q in self.rigs.values()], "sling": self.sling, "track": self.track}
            if self.rigs is not None else {})

    def summary(self):
        import hashlib
        import json
        blob = json.dumps(self.to_json(), sort_keys=True, separators=(",", ":"))
        out = {"h": self.t / cfg.HOUR, "ni_t": tonnes(self.stock["ni"]),
               "drones": sum(1 for s in self.ships.values() if s.kind == "drone"), "over": self.over,
               "hash": hashlib.sha256(blob.encode()).hexdigest()[:16]}
        if self.hive:
            out["hive_bank_t"] = tonnes(self.hive.bank)
        return out

    @staticmethod
    def km(m):
        return m / 1000.0

    def dist(self, a, b):
        ax, ay = a
        bx, by = b
        dx, dy = ax - bx, ay - by
        return sqrt(dx * dx + dy * dy)

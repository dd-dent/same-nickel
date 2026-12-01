"""Mock v5 tape for the tape-theater prototype.

NOT the v5 engine. A small deterministic discrete-time sim, just real enough
to give the spectator page something honest-shaped to draw: bodies on rails
around a Saturn-class giant, torch transfers with turnover, quiet hive pods,
spin-furnace batches that stall in the planet's shadow, fog per seat, and a
nickel ledger kept in integer kilograms so conservation is checkable.

Output: tape.jsonl  (one header, events, hourly keyframes, rouse records,
footer), each line hash-chained.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from dataclasses import dataclass, field

GM = 3.793e7 * 3600**2        # km^3/h^2, Saturn
R_PLANET = 58_232             # km
G = 9.80665e-3 * 3600**2      # km/h^2 per g
DT = 0.25                     # h
HOURS = 192
ROUSE = 24
SENSE_P, PLUME_P = 9_000, 260_000   # probe: coasting bodies / torch plumes
SENSE_A, PLUME_A = 2_500, 70_000    # hive: touch / feels a plume's heat
T = 1000                            # kg per tonne


def w_of(r): return math.sqrt(GM / r**3)


@dataclass
class Body:
    id: str
    r: float
    th0: float
    kind: str = "rock"
    ore: int = 0        # kg of rock left
    ni: int = 0         # kg of nickel in it
    bore: float = 0.0   # hive bore progress 0..1
    pile: list = field(default_factory=lambda: [0, 0])     # cut ore [mass, ni] lying at site
    wreck: int = 0      # kg nickel lying as wreck

    def pos(self, t):
        a = self.th0 + w_of(self.r) * t
        return (self.r * math.cos(a), self.r * math.sin(a))


@dataclass
class Unit:
    id: str
    side: str
    kind: str
    at: str | None = "RING"
    tr: int | None = None       # index of current transit
    hull: float = 0
    body_ni: int = 0            # kg nickel the body is made of
    cargo: list = field(default_factory=lambda: [0, 0])
    job: dict = field(default_factory=dict)
    count: int = 1              # ant skeins
    status: str = "idle"


class Sim:
    def __init__(self, seed, replies):
        self.rng = random.Random(seed)
        self.seed = seed
        self.replies = replies
        self.lines = []
        self.t = 0.0
        self.bodies: dict[str, Body] = {}
        self.units: dict[str, Unit] = {}
        self.transits = []
        self.nid = {"R": 1, "D": 1, "L": 1, "F": 1, "s": 1}
        self.bank = {"P": 80 * T, "A": 30 * T}
        self.store_A = [0, 0]   # ore delivered to NEST, undigested [mass, ni]
        self.slag = 0           # kg, everything not nickel, all sites
        self.queue = []         # probe build queue
        self.building = None
        self.roe = "hold"
        self.brood = {"worker": .7, "soldier": .1, "bank": .2}
        self.brood_acc = 0.0
        self.weights = {}
        self.events_this_rouse = {"P": [], "A": []}
        self.last_seen = {"P": {}, "A": {}}
        self.vis = {"P": set(), "A": set()}
        self.bets = {"P": [], "A": []}
        self.make_world()
        self.total = self.ledger()["total"]

    # ---------------------------------------------------------------- world
    def make_world(self):
        rng = self.rng
        self.bodies["RING"] = Body("RING", 92_000, 0.0, kind="home")
        self.bodies["NEST"] = Body("NEST", 121_000, 2.6, kind="home")
        radii = [78_000, 84_000, 88_500, 97_000, 101_000, 105_000, 110_000, 114_000, 117_000, 125_000, 129_000, 134_000]
        for i, r in enumerate(radii):
            th = rng.uniform(0, 2 * math.pi)
            mass = rng.randrange(260, 900) * T
            grade = rng.uniform(0.32, 0.78)
            b = Body(f"M-{i+1:02d}", r, th, ore=mass, ni=int(mass * grade))
            self.bodies[b.id] = b
        U = self.add_unit
        U("P", "rig"); U("P", "drone"); U("P", "drone")
        f = U("P", "furnace"); f.status = "cold"
        f.job = {"stage": "cold", "hopper": [0, 0], "batch": None, "ingots": 0}
        s = U("A", "workers", count=24, at="NEST")
        s2 = U("A", "soldiers", count=6, at="NEST")

    def add_unit(self, side, kind, count=1, at="RING"):
        if side == "P":
            p = {"rig": "R", "drone": "D", "lancer": "L", "furnace": "F"}[kind]
            uid = f"{p}{self.nid[p]}"; self.nid[p] += 1
            hull = {"rig": 8, "drone": 4, "lancer": 14, "furnace": 10}[kind]
            ni = {"rig": 30, "drone": 12, "lancer": 30, "furnace": 40}[kind] * T
        else:
            uid = f"sk{self.nid['s']}"; self.nid["s"] += 1
            hull = 0
            ni = count * (2 if kind == "workers" else 3) * T
        u = Unit(uid, side, kind, at=at, hull=hull, body_ni=ni, count=count)
        self.units[uid] = u
        return u

    def pos(self, ref, t=None):
        t = self.t if t is None else t
        if ref in self.bodies:
            return self.bodies[ref].pos(t)
        u = self.units[ref]
        if u.tr is not None:
            return self.tpos(self.transits[u.tr], t)
        return self.bodies[u.at].pos(t)

    def tpos(self, tr, t):
        (x0, y0), (x1, y1) = tr["p0"], tr["p1"]
        T_ = tr["t1"] - tr["t0"]; tau = min(max(t - tr["t0"], 0), T_)
        d = math.hypot(x1 - x0, y1 - y0)
        a = 4 * d / T_**2 if T_ > 0 else 0
        s = 0.5 * a * tau**2 if tau < T_ / 2 else d - 0.5 * a * (T_ - tau) ** 2
        f = s / d if d else 1
        return (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f)

    def shadowed(self, ref, t=None):
        x, y = self.pos(ref, t)
        return x < 0 and abs(y) < R_PLANET  # sun far off on +x, ring plane at equinox

    # -------------------------------------------------------------- emit
    def emit(self, k, **kw):
        rec = {"t": round(self.t, 2), "k": k, **kw}
        self.lines.append(rec)
        for S in ("P", "A"):
            if S in kw.get("vis", ()):
                self.events_this_rouse[S].append(rec)
        return rec

    def who_sees(self, ref, burning=False, ant_death=False):
        x, y = self.pos(ref)
        out = []
        for S, sense, plume in (("P", SENSE_P, PLUME_P), ("A", SENSE_A, PLUME_A)):
            rng_ = plume if burning else sense
            if ant_death and S == "A":
                out.append(S); continue
            for o in self.observers(S):
                ox, oy = self.pos(o)
                if math.hypot(x - ox, y - oy) <= rng_:
                    out.append(S); break
        return out

    def observers(self, S):
        home = "RING" if S == "P" else "NEST"
        return [home] + [u.id for u in self.units.values() if u.side == S]

    # -------------------------------------------------------------- moves
    def launch(self, u, dest, g, sig):
        p0 = self.pos(u.id); t0 = self.t; a = g * G
        t1 = t0 + 0.5
        for _ in range(30):
            p1 = self.bodies[dest].pos(t1)
            d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            t1 = t0 + max(0.5, 2 * math.sqrt(d / a))
        p1 = self.bodies[dest].pos(t1)
        tr = {"i": len(self.transits), "u": u.id, "from": u.at, "to": dest, "t0": round(t0, 3), "t1": round(t1, 3),
              "p0": [round(p0[0]), round(p0[1])], "p1": [round(p1[0]), round(p1[1])], "g": g, "sig": sig}
        self.transits.append(tr)
        burning = sig == "torch"
        self.emit("depart", u=u.id, frm=u.at, to=dest, tr=tr["i"], eta=tr["t1"], g=g, sig=sig,
                  vis=self.who_sees(u.id, burning=burning) + ([u.side] if u.side not in self.who_sees(u.id, burning) else []))
        u.tr = tr["i"]; u.at = None
        return tr

    def arrive(self, u):
        tr = self.transits[u.tr]
        u.at = tr["to"]; u.tr = None
        self.emit("arrive", u=u.id, at=u.at, vis=sorted(set(self.who_sees(u.id) + [u.side])))

    # -------------------------------------------------------------- ledger
    def ledger(self):
        L = {"rock": 0, "pile": 0, "cargo": 0, "furnace": 0, "nest_store": self.store_A[1],
             "bank_P": self.bank["P"], "bank_A": self.bank["A"], "bodies_P": 0, "bodies_A": 0, "wreck": 0, "ingots": 0}
        for b in self.bodies.values():
            L["rock"] += b.ni; L["pile"] += b.pile[1]; L["wreck"] += b.wreck
        for u in self.units.values():
            L["bodies_" + u.side] += u.body_ni
            L["cargo"] += u.cargo[1]
            if u.kind == "furnace":
                j = u.job
                L["furnace"] += j["hopper"][1] + (j["batch"][1] if j["batch"] else 0)
                L["ingots"] += j["ingots"]
        if self.building: L["building"] = self.building["paid"]
        L["total"] = sum(v for k, v in L.items())
        return L

    # -------------------------------------------------------------- orders
    def apply(self, S, reply):
        o = reply["orders"]
        if S == "P":
            for op in o.get("assign", []):
                for uid in op["units"]:
                    u = self.units.get(uid)
                    if not u or u.side != "P":
                        self.emit("refused", seat="P", text=f"{uid} not a unit", vis=["P"]); continue
                    u.job = {**({"stage": u.job.get("stage"), "hopper": u.job.get("hopper"), "batch": u.job.get("batch"), "ingots": u.job.get("ingots")} if u.kind == "furnace" else {}), **op["job"]}
            for b in o.get("build", []):
                self.queue.append(b)
            self.roe = o.get("roe", self.roe)
        else:
            self.weights = o.get("weights", self.weights)
            self.brood = o.get("brood", self.brood)
            self.hive_allocate(o)

    def hive_allocate(self, o):
        # split idle pools at NEST per weights
        for kind, key in (("workers", "forage"), ("soldiers", "raid")):
            W = {k: v for k, v in o.get(key, {}).items() if v > 0}
            if kind == "soldiers" and o.get("guard"):
                W["NEST"] = o["guard"]
            pools = [u for u in self.units.values() if u.side == "A" and u.kind == kind and u.at == "NEST" and not u.job.get("to")]
            n = sum(u.count for u in pools)
            for u in pools:
                self.units.pop(u.id); self.ledger_fix(u)
            tot = sum(W.values()) or 1
            left = n
            items = sorted(W.items(), key=lambda kv: -kv[1])
            for i, (tgt, wgt) in enumerate(items):
                c = left if i == len(items) - 1 else int(n * wgt / tot)
                left -= c
                if c <= 0: continue
                sk = self.add_unit("A", kind, count=c, at="NEST")
                if tgt == "NEST":
                    sk.job = {"guard": True}; sk.status = "guard"
                else:
                    sk.job = {"to": tgt}; sk.status = "out"
                    self.launch(sk, tgt, 0.02, "quiet")
            if left > 0:
                self.add_unit("A", kind, count=left, at="NEST")

    def ledger_fix(self, u):
        pass  # pools are re-made with same total count, body nickel preserved via count*rate

    # -------------------------------------------------------------- tick
    def step(self):
        dt = DT
        # arrivals
        for u in list(self.units.values()):
            if u.tr is not None and self.transits[u.tr]["t1"] <= self.t + 1e-9:
                self.arrive(u)
        self.probe_build(dt)
        for u in list(self.units.values()):
            if u.id not in self.units: continue
            if u.side == "P": self.probe_unit(u, dt)
            else: self.hive_unit(u, dt)
        self.hive_nest(dt)
        if abs(self.t - round(self.t)) < 1e-9:
            self.fights()

    def probe_build(self, dt):
        cost = {"rig": 30, "drone": 12, "lancer": 30, "furnace": 40}
        tbuild = {"rig": 6, "drone": 3, "lancer": 5, "furnace": 10}
        if self.building is None and self.queue:
            b = self.queue[0]
            c = cost[b["kind"]] * T
            if self.bank["P"] >= c:
                self.queue.pop(0); self.bank["P"] -= c
                self.building = {**b, "left": tbuild[b["kind"]], "paid": c, "t0": self.t}
                self.emit("build_start", kind=b["kind"], need=tbuild[b["kind"]], vis=["P"])
        if self.building:
            self.building["left"] -= dt
            if self.building["left"] <= 1e-9:
                b = self.building; self.building = None
                u = self.add_unit("P", b["kind"])
                self.bank["P"] += u.body_ni - b["paid"]  # body = cost exactly; keep ledger whole
                if u.kind == "furnace":
                    u.job = {"stage": "cold", "hopper": [0, 0], "batch": None, "ingots": 0}
                if b.get("job"): u.job = {**u.job, **b["job"]}
                self.emit("built", u=u.id, kind=u.kind, then=b.get("job"), vis=["P"])

    def probe_unit(self, u, dt):
        j = u.job
        if u.tr is not None:
            return
        if u.kind == "rig":
            tgt = j.get("rock")
            if not tgt: return
            if u.at != tgt:
                if u.at in ("RING",) or u.at in self.bodies:
                    u.status = "transit"; self.launch(u, tgt, 0.3, "torch")
                return
            b = self.bodies[tgt]
            if j.get("anchor", 0) < 1:
                if j.get("anchor", 0) == 0:
                    self.emit("anchor", u=u.id, at=tgt, vis=["P"] + (["A"] if "A" in self.who_sees(u.id) else []))
                j["anchor"] = j.get("anchor", 0) + dt / 2.0
                u.status = "anchoring"; return
            if b.ore <= 0:
                u.status = "dry"; return
            u.status = "cutting"
            m = min(b.ore, int(7 * T * dt))
            ni = int(b.ni * m / b.ore) if b.ore else 0
            b.ore -= m; b.ni -= ni; b.pile[0] += m; b.pile[1] += ni
        elif u.kind == "drone":
            src = j.get("haul")
            if not src: return
            fur = self.furnace_for(src)
            if fur and fur.at == src and fur.tr is None:
                # forward furnace: shuttle ingots home, feed hopper from pile on the spot
                b = self.bodies[src]
                if u.at == src:
                    if fur.job["ingots"] > 0 and u.cargo[0] == 0:
                        q = min(fur.job["ingots"], 20 * T)
                        fur.job["ingots"] -= q; u.cargo = [q, q]; u.status = "ingots→RING"
                        self.launch(u, "RING", 0.5, "torch"); return
                    take = min(b.pile[0], int(10 * T * dt))
                    if take:
                        ni = int(b.pile[1] * take / b.pile[0]); b.pile[0] -= take; b.pile[1] -= ni
                        fur.job["hopper"][0] += take; fur.job["hopper"][1] += ni
                    u.status = "feeding"
                    return
                if u.at == "RING":
                    if u.cargo[0]:
                        self.bank["P"] += u.cargo[1]; self.slag += u.cargo[0] - u.cargo[1]
                        self.emit("unload", u=u.id, at="RING", ni=u.cargo[1], what="ingots", vis=["P"]); u.cargo = [0, 0]
                    self.launch(u, src, 0.5, "torch"); u.status = "transit"; return
                self.launch(u, src, 0.5, "torch"); return
            b = self.bodies[src]
            if u.at == src:
                if u.cargo[0] < 20 * T:
                    # wreck first, then pile
                    if b.wreck:
                        q = min(b.wreck, 20 * T - u.cargo[0]); b.wreck -= q; u.cargo[0] += q; u.cargo[1] += q
                        self.emit("scoop", u=u.id, at=src, ni=q, vis=["P"])
                    take = min(b.pile[0], 20 * T - u.cargo[0], int(16 * T * dt))
                    if take:
                        ni = int(b.pile[1] * take / b.pile[0]); b.pile[0] -= take; b.pile[1] -= ni
                        u.cargo[0] += take; u.cargo[1] += ni
                    u.status = "loading"
                    if u.cargo[0] >= 20 * T or (b.pile[0] == 0 and u.cargo[0] >= 8 * T):
                        self.launch(u, fur.at if fur else "RING", 0.5, "torch")
                    return
            elif fur and u.at == fur.at and u.cargo[0]:
                fur.job["hopper"][0] += u.cargo[0]; fur.job["hopper"][1] += u.cargo[1]
                self.emit("unload", u=u.id, at=u.at, ni=u.cargo[1], mass=u.cargo[0], what="ore", vis=["P"])
                u.cargo = [0, 0]
                self.launch(u, src, 0.5, "torch"); u.status = "transit"; return
            else:
                self.launch(u, src, 0.5, "torch"); u.status = "transit"; return
        elif u.kind == "furnace":
            if j.get("site") and u.at != j["site"]:
                self.launch(u, j["site"], 0.08, "torch"); return
            self.furnace_step(u, dt)
            u.status = u.job["stage"]
        elif u.kind == "lancer":
            tgt = j.get("escort")
            if tgt and u.at != tgt:
                self.launch(u, tgt, 0.6, "torch"); return
            u.status = f"escort {tgt}" if tgt else "idle"

    def furnace_for(self, src):
        fs = [u for u in self.units.values() if u.kind == "furnace"]
        for f in fs:
            if f.job.get("site") == src and f.at == src: return f
        for f in fs:
            if not f.job.get("site"): return f
        return fs[0] if fs else None

    def furnace_step(self, u, dt):
        j = u.job; dark = self.shadowed(u.id)
        st = j["stage"]
        def go(stage, dur, **kw):
            j["stage"] = stage; j["left"] = dur
            self.emit("furnace", u=u.id, at=u.at, stage=stage, dur=dur, **kw,
                      vis=sorted(set(["P"] + self.who_sees(u.id))))
        if st in ("cold", "idle"):
            if j["hopper"][0] >= 15 * T:
                m = min(j["hopper"][0], 60 * T); ni = int(j["hopper"][1] * m / j["hopper"][0])
                j["hopper"][0] -= m; j["hopper"][1] -= ni
                j["batch"] = [m, ni]
                go("charge", 0.75, mass=m)
            return
        if st == "melt" and dark:
            if not j.get("dark"):
                j["dark"] = True; self.emit("furnace", u=u.id, at=u.at, stage="eclipse", dur=0, vis=["P"])
            return
        if st == "melt" and j.get("dark"):
            j["dark"] = False; self.emit("furnace", u=u.id, at=u.at, stage="sunrise", dur=0, vis=["P"])
        j["left"] -= dt
        if j["left"] > 1e-9: return
        m, ni = j["batch"]
        nxt = {"charge": ("spin", 1.0), "spin": ("melt", 2.5 + m / T / 20), "melt": ("separate", 0.75),
               "separate": ("skim", 0.5), "skim": ("carbonyl", 2.0), "carbonyl": ("cast", 0.75), "cast": ("idle", 0)}[st]
        if st == "skim":
            self.slag += m - ni; j["batch"] = [ni, ni]
            go("carbonyl", 2.0, slag=m - ni, disc=ni)
            return
        if st == "cast":
            j["batch"] = None
            if u.at == "RING":
                self.bank["P"] += ni
            else:
                j["ingots"] += ni
            self.emit("cast", u=u.id, at=u.at, ni=ni, vis=["P"])
            j["stage"] = "idle"; return
        go(*nxt)

    def hive_unit(self, u, dt):
        if u.tr is not None: return
        j = u.job
        if u.kind == "workers":
            tgt = j.get("to")
            if not tgt or u.at == "NEST":
                if u.cargo[0]:
                    pass
                return
            b = self.bodies[tgt]
            if u.at != tgt: return
            if b.bore < 1:
                b.bore = min(1, b.bore + u.count * dt / 24)
                u.status = "boring"
                if b.bore >= 1:
                    self.emit("bored", at=tgt, vis=["A"] + (["P"] if "P" in self.who_sees(u.id) else []))
                return
            # eat pile first (theft), else cut rock
            cap = u.count * 1 * T
            rate = int(u.count * 0.3 * T * dt)
            if b.pile[0]:
                take = min(b.pile[0], rate, cap - u.cargo[0])
                ni = int(b.pile[1] * take / b.pile[0]); b.pile[0] -= take; b.pile[1] -= ni
                u.status = "eating pile"
                if not j.get("thief"):
                    j["thief"] = True
                    self.emit("theft", u=u.id, at=tgt, vis=sorted(set(["A"] + self.who_sees(u.id))))
            elif b.wreck:
                take = min(b.wreck, rate, cap - u.cargo[0]); ni = take; b.wreck -= take; u.status = "eating wreck"
            elif b.ore:
                take = min(b.ore, rate, cap - u.cargo[0]); ni = int(b.ni * take / b.ore) if b.ore else 0
                b.ore -= take; b.ni -= ni; u.status = "cutting"
            else:
                take = ni = 0; u.status = "dry"
            u.cargo[0] += take; u.cargo[1] += ni
            if u.cargo[0] >= cap * 0.5 and self.t - j.get("last_pod", -99) >= 10:
                pod = Unit(f"pod{len(self.transits)}", "A", "pod", at=tgt, cargo=u.cargo[:], count=0)
                self.units[pod.id] = pod; u.cargo = [0, 0]; j["last_pod"] = self.t
                self.launch(pod, "NEST", 0.02, "quiet")
        elif u.kind == "pod":
            if u.at == "NEST":
                self.store_A[0] += u.cargo[0]; self.store_A[1] += u.cargo[1]
                self.emit("pod_in", u=u.id, ni=u.cargo[1], mass=u.cargo[0], vis=["A"])
                del self.units[u.id]
        elif u.kind == "soldiers":
            tgt = j.get("to")
            u.status = "guard" if j.get("guard") else (f"raid {tgt}" if u.at == tgt else u.status)

    def hive_nest(self, dt):
        # digest
        m = min(self.store_A[0], int(5 * T * dt))
        if m:
            ni = int(self.store_A[1] * m / self.store_A[0])
            self.store_A[0] -= m; self.store_A[1] -= ni
            self.bank["A"] += ni; self.slag += m - ni
        # brood
        spend = self.brood.get("worker", 0) + self.brood.get("soldier", 0)
        self.brood_acc += dt * 1.5 * spend
        while self.brood_acc >= 1:
            self.brood_acc -= 1
            tot = spend or 1
            kind = "workers" if self.rng.random() < self.brood.get("worker", 0) / tot else "soldiers"
            cost = (2 if kind == "workers" else 3) * T
            if self.bank["A"] < cost + self.brood.get("bank", 0) * 40 * T: break
            pool = next((x for x in self.units.values() if x.side == "A" and x.kind == kind and x.at == "NEST" and not x.job), None)
            self.bank["A"] -= cost
            if pool: pool.count += 1; pool.body_ni += cost
            else: self.add_unit("A", kind, 1, at="NEST")

    def fights(self):
        sites = {}
        for u in self.units.values():
            if u.at and u.tr is None:
                sites.setdefault(u.at, []).append(u)
        for at, us in sites.items():
            P = [u for u in us if u.side == "P"]
            A = [u for u in us if u.side == "A" and u.kind in ("workers", "soldiers") and u.count > 0]
            if not P or not A: continue
            lanc = [u for u in P if u.kind == "lancer"]
            sold = [u for u in A if u.kind == "soldiers"]
            fire_P = bool(lanc) and (self.roe == "free" or sold)
            fire_A = bool(sold)
            if not (fire_P or fire_A): continue
            lost = []
            b = self.bodies[at]
            if fire_A:
                dmg = sum(s.count for s in sold) * 0.6
                order = sorted(P, key=lambda u: {"lancer": 0, "rig": 1, "furnace": 2, "drone": 3}[u.kind])
                for v in order:
                    if dmg <= 0: break
                    h = min(v.hull, dmg); v.hull -= h; dmg -= h
                    if v.hull <= 0:
                        b.wreck += v.body_ni + v.cargo[1]; self.slag += v.cargo[0] - v.cargo[1]
                        if v.kind == "furnace":
                            j = v.job; b.wreck += j["hopper"][1] + (j["batch"][1] if j["batch"] else 0) + j["ingots"]
                            self.slag += j["hopper"][0] - j["hopper"][1] + ((j["batch"][0] - j["batch"][1]) if j["batch"] else 0)
                        lost.append(v.id); del self.units[v.id]
            kills = {}
            if fire_P:
                k = len([l for l in lanc if l.id in self.units]) * 3
                for s in sorted(A, key=lambda u: u.kind != "soldiers"):
                    if k <= 0: break
                    n = min(s.count, k); k -= n
                    per = (2 if s.kind == "workers" else 3) * T
                    s.count -= n; s.body_ni -= n * per; b.wreck += n * per
                    if s.count == 0:
                        b.wreck += s.cargo[1]; self.slag += s.cargo[0] - s.cargo[1]; s.cargo = [0, 0]
                    kills[s.kind] = kills.get(s.kind, 0) + n
                    if s.count == 0: del self.units[s.id]
            vis = sorted(set(["P"] + (["A"] if (kills or fire_A) else [])))
            self.emit("fire", at=at, p_lost=lost, a_lost=kills,
                      lancers=len(lanc), soldiers=sum(s.count for s in sold), vis=vis)

    # -------------------------------------------------------------- views
    def snapshot(self):
        for S in ("P", "A"):
            seen = set()
            for u in self.units.values():
                if u.side == S: seen.add(u.id); continue
                burning = u.tr is not None and self.transits[u.tr]["sig"] == "torch"
                if S in self.who_sees(u.id, burning=burning):
                    seen.add(u.id)
            seen.add("RING" if S == "P" else "NEST")
            if S == "P" and any(math.dist(self.pos("NEST"), self.pos(x)) < SENSE_P for x in self.observers("P")): seen.add("NEST")
            if S == "A" and any(math.dist(self.pos("RING"), self.pos(x)) < SENSE_A for x in self.observers("A")): seen.add("RING")
            self.vis[S] = seen
            for i in seen: self.last_seen[S][i] = self.t
        U = []
        for u in self.units.values():
            r = {"id": u.id, "s": u.side, "k": u.kind, "st": u.status}
            if u.tr is not None: r["tr"] = u.tr
            else: r["at"] = u.at
            if u.kind in ("workers", "soldiers"): r["n"] = u.count
            if u.side == "P" and u.kind != "furnace": r["hull"] = round(u.hull, 1)
            if u.cargo[0]: r["cargo"] = [u.cargo[0] // T, u.cargo[1] // T]
            if u.kind == "furnace":
                j = u.job
                r["fz"] = {"stage": j["stage"], "hopper": j["hopper"][0] // T, "batch": (j["batch"][0] // T if j["batch"] else 0),
                           "ingots": j["ingots"] // T, "dark": self.shadowed(u.id)}
            U.append(r)
        B = {b.id: {"ore": b.ore // T, "ni": b.ni // T, "pile": b.pile[0] // T, "wreck": b.wreck // T, "bore": round(b.bore, 2)}
             for b in self.bodies.values() if b.kind == "rock"}
        L = self.ledger()
        return {"k": "key", "t": round(self.t, 2), "units": U, "rocks": B, "ledger": L, "slag": self.slag,
                "bank": {"P": self.bank["P"] // T, "A": self.bank["A"] // T},
                "queue": [q["kind"] for q in self.queue] + ([f"{self.building['kind']}*"] if self.building else []),
                "vis": {S: sorted(self.vis[S]) for S in self.vis}}

    def report(self, S):
        """The fogged digest a seat is shown at its rouse (CHOFF, generated)."""
        h = int(self.t)
        own = [u for u in self.units.values() if u.side == S]
        L = [f"[context:same_nickel_v5|you={'probe' if S == 'P' else 'hive'}|rouse {h // ROUSE + 1}|h{h:03d}]"]
        L.append(f"&status:bank|{self.bank[S] // T}t|")
        if S == "P":
            for u in own:
                where = u.at or f"→{self.transits[u.tr]['to']}"
                x = f" hull {u.hull:.0f}" if u.kind != "furnace" else f"{' DARK' if self.shadowed(u.id) else ''} hopper {u.job['hopper'][0] // T}t ingots {u.job['ingots'] // T}t"
                L.append(f"&status:{u.id}|{u.kind}@{where}|{u.status}{x}|")
            if self.queue or self.building:
                L.append(f"&status:queue|{' '.join(([self.building['kind'] + '*'] if self.building else []) + [q['kind'] for q in self.queue])}|")
        else:
            for u in own:
                if u.kind == "pod": continue
                where = u.at or f"→{self.transits[u.tr]['to']}"
                L.append(f"&status:{u.kind}[{u.count}]|@{where}|{u.status}|")
            L.append(f"&status:store|{self.store_A[0] // T}t ore undigested|")
        cs = []
        for i in sorted(self.vis[S]):
            if i in self.units and self.units[i].side != S:
                u = self.units[i]
                nm = (f"{u.kind}[{u.count}]" if S == "P" else {"drone": "picker", "lancer": "stinger", "rig": "tooth", "furnace": "sun-eye"}.get(u.kind, u.kind))
                where = f"@{u.at}" if u.at else f"passing→{self.transits[u.tr]['to']}"
                cs.append(f"{nm} {where}")
        L.append(f"&status:contacts|{len(cs)}|" + (" " + " · ".join(cs) if cs else ""))
        keep = ("built", "anchor", "fire", "theft", "bored", "cast", "scoop", "refused") if S == "P" else ("depart", "fire", "theft", "bored", "pod_in")
        evs = [e for e in self.events_this_rouse[S] if e["k"] in keep or (e["k"] == "furnace" and e["stage"] == "eclipse")]
        fires = {}
        for e in evs:
            if e["k"] == "fire":
                f = fires.setdefault(e["at"], {"h0": e["t"], "h1": e["t"], "pl": [], "al": {}})
                f["h1"] = e["t"]; f["pl"] += e["p_lost"]
                for kk, n in e["a_lost"].items(): f["al"][kk] = f["al"].get(kk, 0) + n
        for at, f in fires.items():
            L.append(f"h{int(f['h0']):03d}–h{int(f['h1']):03d} fire @{at} | we lost {','.join(f['pl']) if S == 'P' else f['al'] or 0} | they lost {f['al'] if S == 'P' else len(f['pl'])} ")
        evs = [e for e in evs if e["k"] != "fire"]
        if S == "A":
            evs = [e for e in evs if e["k"] != "depart" or not e["u"].startswith(("sk", "pod"))]
        for e in evs[-12:]:
            L.append(f"h{int(e['t']):03d} {fmt_event(e, S)}")
        return "\n".join(L)

    # -------------------------------------------------------------- run
    def run(self):
        hdr = {"k": "header", "game": "Same Nickel", "v": "5-mock", "seed": self.seed, "hours": HOURS, "rouse": ROUSE,
               "planet": {"name": "the giant", "R": R_PLANET, "GM_km3_h2": GM, "ring": [74_000, 137_000]},
               "sun": {"dir": [1, 0], "note": "equinox: sun in ring plane, far off on +x"},
               "sense": {"P": {"coast": SENSE_P, "plume": PLUME_P}, "A": {"touch": SENSE_A, "plume": PLUME_A}},
               "bodies": [{"id": b.id, "kind": b.kind, "r": b.r, "th0": round(b.th0, 6), "w": w_of(b.r),
                           "ore0": b.ore // T, "ni0": b.ni // T} for b in self.bodies.values()],
               "seats": {"P": "mock-mind (hand-written replies)", "A": "mock-mind (hand-written replies)"},
               "nickel_total_kg": self.total,
               "note": "MOCK. Not the v5 engine. Positions of bodies are analytic from (r, th0, w); transits are brachistochrone chords."}
        self.lines.append(hdr)
        steps = int(HOURS / DT)
        for i in range(steps + 1):
            self.t = i * DT
            if abs(self.t % 1) < 1e-9:
                self.snapshot()
                if int(self.t) % ROUSE == 0 and int(self.t) < HOURS:
                    r = int(self.t) // ROUSE
                    for S in ("P", "A"):
                        rep = self.report(S)
                        reply = self.replies[S][r] if r < len(self.replies[S]) else {"orders": {}, "state": "", "log": "(standing orders hold)", "note": ""}
                        graded = self.grade(S)
                        self.lines.append({"k": "rouse", "t": self.t, "seat": S, "n": r + 1, "report": rep, "reply": {k: v for k, v in reply.items()}, "graded": graded})
                        self.events_this_rouse[S] = []
                        self.apply(S, reply)
                        if reply.get("bet"): self.bets[S].append({**reply["bet"], "due": self.t + ROUSE})
                self.lines.append(self.snapshot())
            if i < steps:
                self.step()
        self.lines.append({"k": "footer", "t": HOURS, "ledger": self.ledger(), "transits": self.transits,
                           "graded": {S: self.grade(S) for S in ("P", "A")}})
        return self.lines

    def grade(self, S):
        out = []
        for b in self.bets[S]:
            if b.get("done") or b["due"] > self.t + 1e-9: continue
            m = b["metric"]
            if m == "bank": actual = self.bank[S] // T
            elif m.startswith("rock:"): actual = self.bodies[m[5:]].ore // T
            elif m == "contacts": actual = sum(1 for i in self.vis[S] if i in self.units and self.units[i].side != S)
            elif m.startswith("alive:"): actual = 1 if m[6:] in self.units else 0
            else: actual = sum(u.count if u.kind in ("workers", "soldiers") else 1 for u in self.units.values() if u.side == S and u.kind != "pod")
            hit = actual <= b["value"] if b["op"] == "<=" else actual >= b["value"]
            b["done"] = True
            out.append({**b, "actual": actual, "hit": hit, "brier": round((b["p"] - (1 if hit else 0)) ** 2, 3)})
        return out


def fmt_event(e, S):
    k = e["k"]
    if k == "depart" and S == "A": return f"&pattern:plume|{e['frm']}→{e['to']}|"
    if k == "depart": return f"{e['u']} burn {e['frm']}→{e['to']} eta h{e['eta']:.1f}" if e["sig"] == "torch" else f"{e['u']} launched quiet →{e['to']}"
    if k == "arrive": return f"{e['u']} @{e['at']}"
    if k == "furnace": return f"{e['u']} {e['stage']}" + (f" slag {e['slag'] // T}t disc {e['disc'] // T}t" if e.get("slag") else "")
    if k == "cast": return f"{e['u']} cast {e['ni'] // T}t"
    if k == "fire": return f"fire @{e['at']} | lost {','.join(e['p_lost']) or '0'} ⇄ {e['a_lost'] or 0}"
    if k == "theft": return f"&pattern:pile_shrinking|@{e['at']}|" if S == "P" else f"open pile @{e['at']} ↠ eating"
    return k + " " + " ".join(f"{a}={b}" for a, b in e.items() if a not in ("t", "k", "vis"))


def chain(lines):
    h = "0" * 16
    out = []
    for rec in lines:
        body = json.dumps(rec, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
        h = hashlib.sha256((h + body).encode()).hexdigest()[:16]
        out.append(body[:-1] + f',"h":"{h}"}}')
    return out


if __name__ == "__main__":
    from replies import REPLIES
    sim = Sim(5150, REPLIES)
    lines = sim.run()
    out = chain(lines)
    open("tape.jsonl", "w").write("\n".join(out) + "\n")
    L = sim.ledger()
    print(len(out), "lines", sum(len(x) for x in out) // 1024, "KB; total", sim.total, "now", L["total"], file=sys.stderr)

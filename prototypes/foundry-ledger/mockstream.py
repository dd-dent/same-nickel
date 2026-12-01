"""Mock v5 event stream for the foundry-ledger spectator prototype.

Not the engine. A plausible, mass-conserving stand-in so the page has
something real-shaped to draw while the v5 engine is built elsewhere.

Every event that moves mass carries `mv`: a list of [src, dst, tonnes].
The ledger is a fold over those moves, so mass cannot appear or vanish,
only change hands. Every 6 h a `ledger` event carries the full stock
table, so a reader can check its own fold against the writer's.
"""
import json
import math
import random
import sys

DT = 0.25                 # h
HOURS = 240
SEED = 5
G0 = 9.80665

# world numbers (stated, so the page can quote them)
DIST_KM = {"M-07": 14000, "M-11": 21000}
VE = 3.9                  # km/s, steam NTR on ring ice
HULL = 60.0               # t, hauler dry
CHUNK = 400.0             # t, one cut
DV_LEG = 1.2              # km/s per leg, half before turnover
A_EMPTY = 0.06            # m/s^2
A_LOADED = 0.03
MIRROR_D = 120.0          # m
FLUX = 1100.0             # W/m^2 at the giant
MIRROR_EFF = 0.55
ORBIT_H = 20.0            # RING period, h
SHADOW_H = 4.0            # in the giant's shadow each orbit
SPEC_E = 1.83e6           # J/kg to heat and melt
METAL = {"fe": 0.884, "ni": 0.100, "co": 0.007, "pgm": 0.00004}

rng = random.Random(SEED)
out = []
stocks = {}


def r3(x):
    return round(x, 3)


def emit(t, ev, mv=None, **kw):
    e = {"t": round(t, 2), "ev": ev}
    e.update(kw)
    if mv:
        e["mv"] = [[a, b, r3(m)] for a, b, m in mv if m > 1e-9]
        for a, b, m in e["mv"]:
            stocks[a] = r3(stocks.get(a, 0) - m)
            stocks[b] = r3(stocks.get(b, 0) + m)
    out.append(e)


def init(name, m):
    stocks[name] = m


init("rock:M-07", 52000.0)
init("rock:M-11", 38000.0)
init("ice:ring", 9000.0)
init("depot", 600.0)
init("hull:H1", HULL)
init("hull:H2", HULL)
init("hull:D1", 18.0)
init("hull:D2", 18.0)
init("station", 900.0)
for k in ["tank:H1", "tank:H2", "hold:H1", "hold:H2", "yard", "furnace:F1", "furnace:F2",
          "furnace:F3", "slag", "berm", "metal", "refinery", "ni:bank", "ni:stock", "fe", "co",
          "pgm", "plate", "bay", "wreck:M-07", "hive", "exhaust", "hold:D1"]:
    stocks.setdefault(k, 0.0)

emit(0, "world", stocks0=dict(stocks), consts={
    "dist_km": DIST_KM, "ve_kms": VE, "hull_t": HULL, "chunk_t": CHUNK, "dv_leg_kms": DV_LEG,
    "a_empty": A_EMPTY, "a_loaded": A_LOADED, "mirror_d_m": MIRROR_D, "flux_wm2": FLUX,
    "mirror_eff": MIRROR_EFF, "orbit_h": ORBIT_H, "shadow_h": SHADOW_H, "metal": METAL})

policy = {"furnaces": 2, "build": "drone", "ni_bank": 0.5, "haul": "M-07", "escort": 0}
POLICY_CHANGES = [
    (0, "probe", {"furnaces": 2, "build": "drone", "ni_bank": 0.5, "haul": "M-07"}),
    (72, "probe", {"build": "furnace", "ni_bank": 0.3}),
    (120, "probe", {"build": "drone", "haul": "M-07"}),
    (168, "probe", {"build": "lancer", "escort": 1, "ni_bank": 0.2}),
]


def in_shadow(t):
    return (t % ORBIT_H) >= ORBIT_H - SHADOW_H


def mirror_mw():
    return FLUX * math.pi * (MIRROR_D / 2) ** 2 / 1e6


def burn_plan(t0, dist_km, a):
    """constant-accel burn to dv/2, coast, turnover, burn dv/2. returns times in h."""
    v = DV_LEG / 2 * 1000            # m/s
    tb = v / a                       # s
    xb = 0.5 * a * tb * tb           # m
    D = dist_km * 1000
    coast = max(0.0, (D - 2 * xb) / v)
    return {"t0": round(t0, 3), "tb": round(tb / 3600, 3), "coast": round(coast / 3600, 3),
            "flip": round(t0 + (tb + coast / 2) / 3600, 3),
            "arrive": round(t0 + (2 * tb + coast) / 3600, 3), "a": a, "v": v / 1000}


# ---------------------------------------------------------------- haulers
class Hauler:
    def __init__(self, name, start):
        self.n = name
        self.state = "wait"
        self.until = start
        self.dest = None
        self.cargo = []          # list of (mass, metal_frac, kind)
        self.trip = None
        self.alive = True
        self.cut_done = 0.0
        self.salvage = False


H = [Hauler("H1", 0.5), Hauler("H2", 15.0)]
yard = []                        # queue of (mass, metal_frac, kind)


def prop_needed(cargo_t, hull_t=HULL):
    R = math.exp(DV_LEG / VE)
    back = (hull_t + cargo_t) * (R - 1)
    out_ = (hull_t + back) * (R - 1)
    return back, out_


def leg_spend(h, t, phase_frac):
    """spend propellant for one burn phase (half a leg)."""
    tank = "tank:" + h.n
    m_now = stocks["hull:" + h.n] + stocks[tank] + stocks["hold:" + h.n]
    spent = m_now * (1 - math.exp(-(DV_LEG / 2) / VE))
    emit(t, "burn.end" if phase_frac else "burn.half", mv=[(tank, "exhaust", spent)],
         body=h.n, dv=DV_LEG / 2, prop_t=r3(spent))


RAID_T = 150.0
raid_done = False
salvage_wreck = None

# ---------------------------------------------------------------- furnaces
class Furnace:
    def __init__(self, name, online=0.0):
        self.n = name
        self.online = online
        self.phase = "idle"
        self.mass = 0.0
        self.mf = 0.0
        self.kind = "rock"
        self.heat_j = 0.0
        self.need_j = 0.0
        self.t_phase = 0.0
        self.T = 140.0
        self.strat = 0.0
        self.cycle = 0


F = [Furnace("F1"), Furnace("F2"), Furnace("F3", online=None)]

# ---------------------------------------------------------------- refinery / caster / bay
ref = {"busy_until": None, "batch": 0.0}
bay = {"busy_until": None, "kind": None, "n": 0}
built = {"drone": 2, "lancer": 0}
BOM = {"drone": {"plate": 14.0, "ni:stock": 3.6, "co": 0.4, "h": 12},
       "lancer": {"plate": 30.0, "ni:stock": 9.0, "co": 1.0, "h": 20},
       "furnace": {"plate": 40.0, "ni:stock": 2.0, "co": 0.0, "h": 24}}

t = 0.0
pc = list(POLICY_CHANGES)
while t <= HOURS + 1e-9:
    # policy
    while pc and pc[0][0] <= t:
        _, seat, ch = pc.pop(0)
        policy.update(ch)
        emit(t, "policy", seat=seat, set=ch)

    # ice skimmer: 20 t/h, reported every 3 h
    if t > 0 and abs(t % 3) < 1e-9:
        emit(t, "ice.skim", mv=[("ice:ring", "depot", 48.0)], by="S1")

    # haulers
    for h in H:
        if not h.alive:
            continue
        if t + 1e-9 < h.until:
            # mid-leg turnover
            if h.state in ("out", "back") and h.trip and not h.trip.get("flipped") and t >= h.trip["flip"]:
                h.trip["flipped"] = True
                emit(t, "burn.turnover", body=h.n, at_km=round(DIST_KM[h.dest] / 2))
            if h.state in ("out", "back") and h.trip and not h.trip.get("half") and t >= h.trip["t0"] + h.trip["tb"]:
                h.trip["half"] = True
                leg_spend(h, t, 0)
            if h.state in ("out", "back") and h.trip and not h.trip.get("b2") and t >= h.trip["arrive"] - h.trip["tb"]:
                h.trip["b2"] = True
                emit(t, "burn.start", body=h.n, phase=2)
            continue
        if h.state == "wait":
            dest = policy["haul"]
            if salvage_wreck and not h.salvage and stocks["wreck:M-07"] > 0:
                h.salvage = True
            back, out_ = prop_needed(CHUNK if not h.salvage else 300.0)
            need = back + out_ - stocks["tank:" + h.n]
            if stocks["depot"] >= need:
                emit(t, "refuel", mv=[("depot", "tank:" + h.n, need)], body=h.n)
                h.state = "fuel"
                h.until = t + 2
            else:
                h.until = t + 1
        elif h.state == "fuel":
            h.dest = "M-07"
            h.trip = burn_plan(t, DIST_KM[h.dest], A_EMPTY)
            emit(t, "burn.start", body=h.n, phase=1, frm="RING", to=h.dest, plan=h.trip,
                 dv=DV_LEG, loaded=False, escort=("D1" if h.salvage else None))
            h.state = "out"
            h.until = h.trip["arrive"]
        elif h.state == "out":
            leg_spend(h, t, 1)
            emit(t, "arrive", body=h.n, at=h.dest)
            if h.salvage:
                h.state = "salvage"
                h.until = t + 5
            else:
                h.state = "cut"
                h.cut_done = 0.0
                h.until = t + 1
        elif h.state == "cut":
            # rig cuts 400 t in 6 h, reported each hour
            if not raid_done and h.n == "H2" and t >= RAID_T and h.cut_done >= 200:
                raid_done = True
                emit(t, "contact", body=h.n, at=h.dest, kind="many small, warm", n=37)
                emit(t + 0.25, "fire", at=h.dest, target=h.n, by="hive")
                vent = stocks["tank:H2"]
                emit(t + 0.5, "destroyed", body="H2", at=h.dest,
                     mv=[("tank:H2", "exhaust", vent), ("hull:H2", "wreck:M-07", stocks["hull:H2"]),
                         ("hold:H2", "wreck:M-07", stocks["hold:H2"])], vented_t=r3(vent))
                h.alive = False
                salvage_wreck = "M-07"
                continue
            piece = CHUNK / 6
            emit(t, "cut", body=h.n, at=h.dest, mv=[("rock:" + h.dest, "hold:" + h.n, piece)])
            h.cut_done += piece
            if h.cut_done >= CHUNK - 1e-6:
                h.cargo = [(CHUNK, round(rng.uniform(0.52, 0.70), 3), "rock")]
                h.state = "loaded"
                h.until = t + 1
            else:
                h.until = t + 1
        elif h.state == "salvage":
            w = stocks["wreck:M-07"]
            emit(t, "salvage", body=h.n, at="M-07", mv=[("wreck:M-07", "hold:" + h.n, w)])
            hull_part = min(w, 52.0)
            h.cargo = [c for c in [(w - hull_part, 0.6, "rock"), (hull_part, 0.97, "scrap")] if c[0] > 0.5]
            h.state = "loaded"
            h.until = t + 1
        elif h.state == "loaded":
            h.trip = burn_plan(t, DIST_KM[h.dest], A_LOADED)
            emit(t, "burn.start", body=h.n, phase=1, frm=h.dest, to="RING", plan=h.trip,
                 dv=DV_LEG, loaded=True, cargo_t=r3(stocks["hold:" + h.n]),
                 escort=("D1" if h.salvage else None))
            h.state = "back"
            h.until = h.trip["arrive"]
        elif h.state == "back":
            leg_spend(h, t, 1)
            emit(t, "arrive", body=h.n, at="RING")
            emit(t, "unload", body=h.n, mv=[("hold:" + h.n, "yard", stocks["hold:" + h.n])],
                 items=[{"t": r3(m), "metal": mf, "kind": k} for m, mf, k in h.cargo])
            yard.extend(h.cargo)
            h.cargo = []
            h.salvage = False
            h.state = "wait"
            h.until = t + 1

    # hive eats the wreck
    if raid_done and stocks["wreck:M-07"] > 0 and abs(t % 2) < 1e-9 and t < 175:
        bite = min(1.6, stocks["wreck:M-07"])
        emit(t, "wreck.loss", at="M-07", mv=[("wreck:M-07", "hive", bite)], seen=False)

    # furnaces
    mw = mirror_mw()
    for f in F:
        if f.online is None or t < f.online:
            continue
        if f.phase == "idle":
            if yard:
                m, mf, kind = yard.pop(0)
                f.mass, f.mf, f.kind = m, mf, kind
                f.cycle += 1
                f.heat_j = 0.0
                f.need_j = m * 1000 * SPEC_E * (0.8 if kind == "scrap" else 1.0)
                f.T = 140.0
                f.strat = 0.0
                emit(t, "furnace.load", furnace=f.n, mv=[("yard", "furnace:" + f.n, m)],
                     mass_t=r3(m), metal=mf, kind=kind, cycle=f.cycle)
                f.phase = "spinup"
                f.t_phase = t + 1
        elif f.phase == "spinup" and t >= f.t_phase:
            emit(t, "furnace.spin", furnace=f.n, rpm=12, rim_r_m=8.0, rim_g=round((12 * 2 * math.pi / 60) ** 2 * 8 / G0, 2))
            f.phase = "heat"
        elif f.phase == "heat":
            dark = in_shadow(t)
            if not dark:
                f.heat_j += mw * 1e6 * MIRROR_EFF * DT * 3600
            frac = min(1.0, f.heat_j / f.need_j)
            # temperature: sensible to 1450, plateau while melting, then to 1850
            if frac < 0.78:
                f.T = 140 + (1450 - 140) * frac / 0.78
            elif frac < 0.95:
                f.T = 1450 + 50 * (frac - 0.78) / 0.17
            else:
                f.T = 1500 + 350 * (frac - 0.95) / 0.05
            if dark:
                f.T -= 6
            melt = 0.0 if frac < 0.78 else min(1.0, (frac - 0.78) / 0.17)
            if abs(t % 1) < 1e-9:
                emit(t, "furnace.heat", furnace=f.n, T_K=round(f.T), melt=round(melt, 3),
                     mirror_MW=0 if dark else round(mw, 2), shadow=dark)
            if frac >= 1.0:
                f.phase = "strat"
                f.t_phase = t + 3
                emit(t, "furnace.molten", furnace=f.n, T_K=round(f.T))
        elif f.phase == "strat":
            f.strat = min(1.0, f.strat + DT / 3)
            if abs(t % 1) < 1e-9:
                emit(t, "furnace.strat", furnace=f.n, rim_metal=round(f.strat, 2))
            if t >= f.t_phase:
                f.phase = "cool"
                f.t_phase = t + 8
                emit(t, "furnace.cool", furnace=f.n, T_K=round(f.T))
        elif f.phase == "cool":
            f.T = max(420, f.T - 1430 / 8 * DT)
            if abs(t % 1) < 1e-9:
                emit(t, "furnace.heat", furnace=f.n, T_K=round(f.T), melt=0, mirror_MW=0, shadow=in_shadow(t), cooling=True)
            if t >= f.t_phase:
                f.phase = "cut"
                f.t_phase = t + 3
        elif f.phase == "cut" and t >= f.t_phase:
            metal = f.mass * f.mf
            slag = f.mass - metal
            to_berm = slag * 0.3 if t > 60 else 0.0
            emit(t, "furnace.cut", furnace=f.n, metal_t=r3(metal), slag_t=r3(slag),
                 mv=[("furnace:" + f.n, "metal", metal), ("furnace:" + f.n, "slag", slag - to_berm),
                     ("furnace:" + f.n, "berm", to_berm)])
            f.phase = "idle"
            f.T = 140

    # refinery: Mond carbonyl, 120 t batches, 10 h
    if ref["busy_until"] is not None and t >= ref["busy_until"]:
        b = ref["batch"]
        fe, ni, co, pgm = (b * METAL[k] for k in ("fe", "ni", "co", "pgm"))
        dross = b - fe - ni - co - pgm
        nb = ni * policy["ni_bank"]
        emit(t, "refine.out", in_t=r3(b), mv=[("refinery", "fe", fe), ("refinery", "ni:bank", nb),
             ("refinery", "ni:stock", ni - nb), ("refinery", "co", co), ("refinery", "pgm", pgm),
             ("refinery", "slag", dross)], ni_bank_frac=policy["ni_bank"])
        ref["busy_until"] = None
    if ref["busy_until"] is None and stocks["metal"] >= 40:
        b = min(120.0, stocks["metal"])
        ref["batch"] = b
        ref["busy_until"] = t + 10 * b / 120
        emit(t, "refine.in", mv=[("metal", "refinery", b)], in_t=r3(b), process="carbonyl", CO_bar=20)

    # caster: 10 t pours of iron plate, one per hour
    if abs(t % 1) < 1e-9 and stocks["fe"] >= 10:
        emit(t, "cast.pour", mv=[("fe", "plate", 10.0)], alloy="Fe", form="plate 40 mm")

    # assembly bay
    if bay["busy_until"] is not None and t >= bay["busy_until"]:
        k = bay["kind"]
        if k == "furnace":
            emit(t, "assemble.done", kind="furnace", unit="F3", mv=[("bay", "station", stocks["bay"])])
            F[2].online = t
            policy["build"] = "drone"
        else:
            built[k] += 1
            uid = ("D" if k == "drone" else "L") + str(built[k])
            emit(t, "assemble.done", kind=k, unit=uid, mv=[("bay", "hull:" + uid, stocks["bay"])])
        bay["busy_until"] = None
    if bay["busy_until"] is None:
        k = policy["build"]
        if k == "furnace" and F[2].online is not None:
            k = None
        if k:
            bom = BOM[k]
            if all(stocks[s] >= q for s, q in bom.items() if s != "h"):
                emit(t, "assemble.start", kind=k,
                     mv=[(s, "bay", q) for s, q in bom.items() if s != "h"], hours=bom["h"])
                bay["busy_until"] = t + bom["h"]
                bay["kind"] = k

    # ledger checkpoint
    if abs(t % 6) < 1e-9:
        emit(t, "ledger", stocks={k: v for k, v in stocks.items()}, total=r3(sum(stocks.values())))

    t = round(t + DT, 4)

json.dump(out, sys.stdout) if "--json" in sys.argv else None
if "--json" not in sys.argv:
    for e in out:
        print(json.dumps(e, separators=(",", ":")))

"""The spectator stream: evidence of the world, as JSON lines.

One `system` header (everything that moves on rails, so a viewer can draw
orbits itself), then `frame` lines at a fixed cadence (where the ships are,
what each furnace is doing, the stockpiles) interleaved with `event` lines
in time order. Built by replaying a tape, so it costs the server nothing
and any tape can be watched after the fact.
"""

from . import RULES, cfg
from .match import Match
from .world import World


def system_header(world):
    return {
        "type": "system", "rules": RULES, "seed": world.seed, "mode": world.mode,
        "units": {"length": "m", "time": "s", "mass": "g (integers; *_t fields are tonnes for reading)"},
        "giant": {"GM": cfg.GM, "radius": cfg.R_GIANT}, "sun_dir": [1.0, 0.0],
        "station": {"id": "RING", "rail": world.station.to_json()},
        "rocks": [r.to_json() for r in world.rocks.values()],
        "furnace": {"mirror_r": cfg.MIRROR_R, "disc_thick": cfg.DISC_THICK},
    }


def frame(world):
    ships = []
    for s in world.ships.values():
        x, y = world.ship_pos(s)
        ships.append({"id": s.id, "x": x, "y": y, "at": s.at, "to": s.dest, "phase": s.phase,
                      "cargo_g": s.cargo_mass, "prop_g": s.prop})
    furn = []
    for f in world.furnaces:
        temp, fs, fm = f.state()
        furn.append({"id": f.id, "stage": f.stage, "T": temp, "focus": f.focus,
                     "slag_g": f.slag, "metal_g": f.fe + f.ni,
                     "molten": [fs, fm], "disc_r": f.disc_radius() if f.stage != "idle" else 0.0})
    st = dict(world.stock)
    return {"type": "frame", "t": world.t, "lit": world.lit, "ships": ships,
            "furnaces": furn, "stock_g": st, "built_g": dict(world.stock_built),
            "yard": len(world.yard), "mass_g": world.mass_total(), "ni_g": world.nickel_total()}


def stream(tape, every_s=600.0):
    out = []
    state = {"next": 0.0, "ev": 0}

    def observe(w):
        if w.t >= state["next"]:
            for e in w.events[state["ev"]:]:
                out.append({"type": "event", **e})
            state["ev"] = len(w.events)
            out.append(frame(w))
            state["next"] = w.t + every_s

    m, problems = Match.replay(tape, observer=observe)
    if m is None:
        raise ValueError(problems)
    for e in m.world.events[state["ev"]:]:
        out.append({"type": "event", **e})
    out.insert(0, system_header(World(tape["seed"], tape["mode"])))
    out.append({"type": "end", "verified": not problems, "problems": problems, **m.status()})
    return out

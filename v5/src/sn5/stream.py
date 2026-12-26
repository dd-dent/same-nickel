"""The spectator stream: evidence of the world, as JSON lines.

Line types, in time order after the header:

- `system`   once: the giant, its shadow, every rail, rock pools, the works
             layout at RING. A viewer draws orbits itself from rails.
- `report`   at each rouse, per seat: the exact text the seat was shown.
- `reply`    at each rouse, per seat: what it answered (register, parsed
             orders, log, note, feedback, raw).
- `plan`     when a ship departs and after each rouse for ships in flight:
             a dry run of the guidance from the ship's current state, with
             the flip time, the arrival time and the path every 120 s.
- `event`    the world's evidence, with `moves: [[from, to, grams]]` on
             anything that moves mass.
- `frame`    at a fixed cadence: ships (position, velocity, thrust vector,
             phase, cargo, ice), furnaces (stage, T, timers), stocks, and the
             conservation totals.
- `burn`     (rules 5.2) each time a hive cohort's spitters start or stop:
             position, thrust vector, pellets left. The `spit` event marks
             only the start; this line carries both ends so a viewer can
             draw the plume for exactly as long as it burned.
- `frame.rigs`, `frame.sling`, `frame.track_g` (rules 5.27) the probe's rigs,
             each hour's slugs in flight with the time they are `due` at RING,
             and what its track holds.
- `frame.fog` (rules 5.6, both seats on the map) each seat's book of what
             it sensed: `P` contacts (label, kind burn|touch, bearing, range
             band in Mm, first_h/last_h, by; `src` is the true source, for the
             everything layer only) and `H` felt (kind heat|touch, site,
             bearing, strength). The last 12 of each.
- `ledger`   hourly: every holder's pool in grams, plus ice skimmed, so a
             viewer can fold it to the gram.
- `rouse`    after each rouse: the recorded summary with its state hash.
- `end`      whether the replay verified, and how the match ended.

Built by replaying a tape, so it costs the server nothing and any tape can
be watched after the fact. Nothing here is state: changing it needs no
rules bump.
"""

import copy

from . import cfg, flight
from .dialect import report
from .hive import BODY, CASTES, ORE
from .mass import total
from .match import Match, strip_feedback_line
from .world import World

PLAN_EVERY = 120.0
PLAN_MAX_H = 14.0


def works_layout():
    """Where the works sit around RING, in RING's local frame: metres along
    the outward radial and along prograde. Presentational: the engine does
    not use positions inside the station. New furnaces and loops extend the
    pattern."""
    return {
        "frame": "RING local: [radial_out_m, prograde_m]",
        "furnace": {"first": [8_000.0, 0.0], "step": [0.0, 10_000.0],
                    "note": "each cradle sits at its mirror's focus; dish 4 km across"},
        "refinery": {"first": [-3_000.0, -2_000.0], "step": [0.0, -2_000.0]},
        "yard": [0.0, -3_000.0],
        "slag_heap": [0.0, 3_000.0],
        "skimmer": [-6_000.0, 0.0],
        "dock": [0.0, 0.0],
    }


FOCAL_M = 3_000.0


def system_header(world):
    return {
        "type": "system", "rules": world.rules, "seed": world.seed, "mode": world.mode,
        "target_ni_g": world.k("TARGET_NI") if world.mode == "race" and world.probe else None,
        "units": {"length": "m", "time": "s", "mass": "g (integers; *_t fields are tonnes for reading)"},
        "giant": {"GM": cfg.GM, "radius": cfg.R_GIANT}, "sun_dir": [1.0, 0.0],
        "shadow": {"kind": "cylinder", "axis": [-1.0, 0.0], "radius": cfg.R_GIANT},
        "station": {"id": "RING", "rail": world.station.to_json()},
        "rocks": [r.to_json() for r in world.rocks.values()],
        "furnace": {"mirror_r": cfg.MIRROR_R, "disc_thick": cfg.DISC_THICK,
                    "T_slag": cfg.T_SLAG, "T_metal": cfg.T_METAL, "T_harvest": cfg.HARVEST_T,
                    # GUESS, presentational only: the engine has no optics beyond
                    # mirror area x efficiency. A dish focused 3 km down-sun of the disc.
                    "focal_m": FOCAL_M},
        "works": works_layout(),
        "rouse_h": cfg.ROUSE_H, "dt": cfg.DT,
        "probe": world.probe,
    } | ({"hive": {"nest": world.hive.nest.to_json(), "seat": "H",
                   "target_bank_g": world.k("HIVE")["target_bank"]}} if world.hive else {})


def hive_frame(world):
    """The hive at a glance: each site's ants, larder and pellets, the bank, and
    every cohort in flight (position, velocity, thrust, what it carries)."""
    from .system import sunlit
    h = world.hive
    sites = [{"id": s.id, "workers_g": s.grams("worker"), "soldiers_g": s.grams("soldier"),
              "larder_g": total(s.larder, BODY), "pellets_g": total(s.pellets, ORE),
              "bored": s.bored, **({"foul": s.foul} if s.foul else {})}  # 5.17: grams of slag on the pile
             for s in (h.sites[i] for i in sorted(h.sites))]
    cohorts = [{"id": k.id, "x": k.x, "y": k.y, "vx": k.vx, "vy": k.vy,
                "ax": k.thrust_a[0], "ay": k.thrust_a[1], "burn": bool(k.crawl_burn),
                "lit": sunlit(k.x, k.y), "frm": k.frm, "to": k.dest, "why": k.why, "phase": k.phase,
                "workers_g": total(k.castes["worker"], BODY), "soldiers_g": total(k.castes["soldier"], BODY),
                "cargo_g": k.cargo_mass, "pellets_g": k.prop} for k in h.cohorts]
    # a cohort the giant took stays where it crossed the cloud tops: its last position
    lost = [{"id": k.id, "x": k.x, "y": k.y, "vx": k.vx, "vy": k.vy, "frm": k.frm, "to": k.dest,
             "why": k.why} for k in h.lost]
    out = {"bank_g": h.bank, "sites": sites, "cohorts": cohorts, "lost": lost}
    if world.since("5.15"):  # view-only: the hive's score (bank + Ni in caches that count; 5.16 counts sealed ones)
        out["kept_g"] = h.kept(world)
    return out


def frame(world, since=None):
    """`since` maps furnace id -> t its current stage began (view-side bookkeeping)."""
    from .system import sunlit
    since = since or {}
    ships = []
    for s in world.ships.values():
        x, y = world.ship_pos(s)
        vx, vy = world.ship_vel(s)
        ships.append({"id": s.id, "x": x, "y": y, "vx": vx, "vy": vy,
                      "ax": s.thrust_a[0], "ay": s.thrust_a[1], "lit": sunlit(x, y),
                      "at": s.at, "to": s.dest, "phase": s.phase, "route": s.route,
                      "cruise": s.cruise, "task": s.task,
                      "cargo_g": s.cargo_mass, "prop_g": s.prop, **({"hull": s.hull} if s.hull is not None else {})})
        if s.fuel is not None:  # 5.4: deuterium aboard
            ships[-1]["fuel_g"] = s.fuel
        if s.kind != "drone":  # 5.8: a tug, drawn as one
            ships[-1]["kind"] = s.kind
        if s.morale is not None:  # 5.9: crew truth for the spectator; the probe seat never reads it
            ships[-1] |= {"morale": s.morale, "pace": s.pace, "heard": s.heard}
        if getattr(s, "shift", None) is not None:  # 5.10: the shift clock, stand-downs and refusals
            ships[-1] |= {"shift": s.shift, "stood": s.stood, "out": s.out}
    furn = []
    for f in world.furnaces:
        temp, fs, fm = f.state()
        furn.append({"id": f.id, "stage": f.stage, "chunk": f.chunk_id, "T": temp, "focus": f.focus,
                     "slag_g": f.slag, "metal_g": f.fe + f.ni, "molten": [fs, fm],
                     "disc_r": f.disc_radius() if f.stage != "idle" else 0.0,
                     "timer_s": f.timer, "elapsed_s": f.elapsed, "start": f.start,
                     "stage_since_s": since.get(f.id, (None, None))[1]})
        if f.heat is not None:  # 5.3: scoops on the hub, and heat the coupled loops drank
            furn[-1].update(scoops=f.scoops, drawn_j=f.heat["drawn"])
    loops = [{"id": f"R{i + 1}", "busy": bool(r), "left_s": r["left"] if r else 0.0,
              "alloy_g": (r["fe"] + r["ni"]) if r else 0} for i, r in enumerate(world.refineries)]
    frame = {"type": "frame", "t": world.t, "lit": world.lit, "ships": ships,
             "furnaces": furn, "refineries": loops, "builds": world.builds,
             "stock_g": dict(world.stock), "built_g": dict(world.stock_built),
             "yard": len(world.yard), "mass_g": world.mass_total(), "ni_g": world.nickel_total()}
    if "wages_ni" in world.ledger:  # 5.21, view-only: Ni paid to crews has left the books (nickel_total drops)
        frame["wages_ni_g"] = world.ledger["wages_ni"]
    if world.hive:
        frame["hive"] = hive_frame(world)
    if world.fog is not None:  # 5.6: each seat's book; the fog toggle reads these, never world state
        frame["fog"] = {"P": world.fog["P"]["contacts"][-12:], "H": world.fog["H"]["felt"][-12:]}
    if world.since("5.12"):  # rocks wear down and hollow out; the console reads density off these
        bodies = list(world.rocks.values()) + ([world.hive.nest] if world.hive else [])
        frame["rocks"] = [{"id": r.id, "mass_g": r.mass, "hollow_g": r.hollow or 0, "outline_l": r.outline_l}
                          | ({"cache_g": total(r.cache)} if getattr(r, "cache", None) else {}) for r in bodies]
    if world.rigs is not None:  # 5.27: rigs, and each hour's slugs on their way to RING's track
        frame["rigs"] = [q.to_json() | {"whole": q.whole} for q in world.rigs.values()]
        frame["sling"] = [{**b, "from": world.body(b["rock"]).pos(world.t)} for b in world.sling]
        frame["track_g"] = sum(b["fe"] + b["ni"] for b in world.track.values())
    if world.since("5.4"):
        frame["columns"] = [{"id": c["id"], "made_g": c["made"]} for c in world.columns]
    if world.since("5.3"):
        frame["slots"] = world.slots
        frame["coupled"] = [{"id": c["id"], "furnace": c["furnace"], "cold": c["cold"],
                             "busy": bool(c["batch"]), "left_s": c["batch"]["left"] if c["batch"] else 0.0,
                             "alloy_g": (c["batch"]["fe"] + c["batch"]["ni"]) if c["batch"] else 0}
                            for c in world.coupled]
    # a frame is a snapshot: copy it, or books, builds and tasks the engine mutates later leak back into it
    return copy.deepcopy(frame)


def plan(world, ship, t0, every=PLAN_EVERY):
    """Dry-run the guidance on a copy of the ship. Pure view: the world is untouched."""
    s = copy.copy(ship)
    rail = world.body(s.dest)
    t = t0
    pts = [[t, s.x, s.y]]
    seen, since, phase_was, t_flip = None, t, None, None
    nxt = t + every
    while t < t0 + PLAN_MAX_H * cfg.HOUR:
        arrived, phase, d, v = flight.step(s, rail, t, cfg.DT)
        t += cfg.DT
        if arrived:
            pts.append([t, s.x, s.y])
            return {"type": "plan", "t": t0, "ship": ship.id, "to": ship.dest,
                    "t_flip": t_flip, "t_arrive": t, "ice_g": ship.prop - s.prop,
                    "route": s.route, "path": pts}
        if phase != seen:
            seen, since = phase, t
        elif phase != phase_was and t - since >= cfg.PHASE_HOLD:
            if phase == flight.DECEL and phase_was is not None and t_flip is None:
                t_flip = since
            phase_was = phase
        if t >= nxt:
            pts.append([t, s.x, s.y])
            nxt += every
    return {"type": "plan", "t": t0, "ship": ship.id, "to": ship.dest, "t_flip": t_flip,
            "t_arrive": None, "ice_g": ship.prop - s.prop, "route": s.route, "path": pts}


def stream(tape, every_s=600.0, ledger_s=3600.0, plan_s=PLAN_EVERY):
    """`plan_s` spaces a plan's path points; the console thins it for long tapes, or the bundle outgrows a page."""
    out = []
    st = {"next": 0.0, "ledger": 0.0, "ev": 0, "replan": False, "burning": {}}
    since = {}  # furnace id -> (stage, t it began); observed every step, so exact to dt

    def note_stages(w):
        for f in w.furnaces:
            if since.get(f.id, (None,))[0] != f.stage:
                since[f.id] = (f.stage, w.t)

    def flush_events(w):
        planned = set()
        for e in w.events[st["ev"]:]:
            out.append({"type": "event", **e})
            if e["kind"] == "depart" and e["ship"] in w.ships:
                s = w.ships[e["ship"]]
                if s.at is None:
                    out.append(plan(w, s, e["t"], plan_s))
                    planned.add(s.id)
        st["ev"] = len(w.events)
        return planned

    def note_burns(w):
        if not w.hive:
            return
        was, now = st["burning"], {}
        for k in w.hive.cohorts:
            now[k.id] = bool(k.crawl_burn)
            if now[k.id] != was.get(k.id, False):
                out.append({"type": "burn", "t": w.t, "cohort": k.id, "on": now[k.id], "x": k.x, "y": k.y,
                            "ax": k.thrust_a[0], "ay": k.thrust_a[1], "pellets_g": k.prop})
        for cid in was.keys() - now.keys():
            if was[cid]:  # landed or lost mid-burn
                out.append({"type": "burn", "t": w.t, "cohort": cid, "on": False})
        st["burning"] = now

    def observe(w):
        note_stages(w)
        planned = flush_events(w)
        note_burns(w)
        if st["replan"]:
            st["replan"] = False
            for s in w.ships.values():
                if s.at is None and s.id not in planned:
                    out.append(plan(w, s, w.t, plan_s))
        if w.t >= st["next"]:
            out.append(frame(w, since))
            st["next"] = w.t + every_s
        if w.t >= st["ledger"]:
            out.append({"type": "ledger", "t": w.t, "holders": w.holders(),
                        "ice_skimmed_g": w.ledger["ice_skimmed"], "mass_g": w.mass_total()}
                       | ({"ice_grazed_g": w.ledger["ice_grazed"]} if "ice_grazed" in w.ledger else {})
                       # 5.4: D sieved up from the columns comes in from outside the books, and the
                       # mass defect of D burned leaves them as energy; mass_total counts both
                       | ({"d_sieved_g": w.ledger["d_sieved"],
                           "defect_g": sum(s.defect for s in list(w.ships.values()) + w.lost)}
                          if "d_sieved" in w.ledger else {})
                       | ({"wages_ni_g": w.ledger["wages_ni"]} if "wages_ni" in w.ledger else {}))  # 5.21
            st["ledger"] = w.t + ledger_s

    def on_rouse(m, replies):
        w = m.world
        flush_events(w)
        if m.summaries:
            out.append({"type": "rouse", "t": w.t, "rouse": m.rouse, **m.summaries[-1]})
        for r in replies:
            text = report(w, r["seat"], m.notes.get(r["seat"]), end_t=m.rouses * cfg.ROUSE_H * cfg.HOUR, snap=m.snap)
            if not getattr(m, "feedback", True):  # what a quiet table's seat was shown
                text = strip_feedback_line(text)
            out.append({"type": "report", "t": w.t, "rouse": m.rouse, "seat": r["seat"], "text": text})
            o = r["orders"]
            out.append({"type": "reply", "t": w.t, "rouse": m.rouse, "seat": r["seat"],
                        "register": o.get("register"), "orders": {k: o.get(k) for k in
                        ("tasks", "builds", "furnace", "hive")}, "log": o.get("log"),
                        "note": o.get("note"), "feedback": o.get("feedback"), "raw": r["raw"]})
        st["replan"] = True

    m, problems = Match.replay(tape, observer=observe, on_rouse=on_rouse)
    if m is None:
        raise ValueError(problems)
    flush_events(m.world)
    if m.summaries:
        out.append({"type": "rouse", "t": m.world.t, "rouse": m.rouse, **m.summaries[-1]})
    note_stages(m.world)
    if not out or out[-1].get("type") != "frame" or out[-1]["t"] != m.world.t:
        out.append(frame(m.world, since))  # closing frame: the win state, not up to every_s stale
    # the header is the world at t=0 (rock pools as surveyed), not the end state
    out.insert(0, system_header(World(tape["seed"], tape["mode"], tape["rules"], seats=tuple(tape["seats"]))))
    out.append({"type": "end", "verified": not problems, "problems": problems, **m.status()})
    return out

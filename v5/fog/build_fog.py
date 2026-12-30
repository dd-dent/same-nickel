"""Cut a tape into what the fog page draws: each side's sightings, and the truth beside them.

{state:intensity|squinting[0.8]|careful[0.7]|}

Read-only over `tapes/`: it replays a tape through the engine and writes down, at the
moment the engine's own hourly sense runs (`senses.sense`), where each sensor stood,
what it noted, and what was really there. It changes no rules, no tape and no state.
What it writes is a pure function of the tape.

    cd v5 && uv run python fog/build_fog.py          # cut every match in MATCHES
    uv run python fog/build_fog.py 312               # cut one

Writes `fog/data/<tape>.json` and `fog/data/index.json`. Lengths are in Mm.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from sn5 import cfg, senses, signals
from sn5.match import Match

HERE = Path(__file__).resolve().parent
TAPES = HERE.parent / "tapes"
OUT = HERE / "data"
EVERY = 600.0  # s between truth frames; a drone crosses ~10 Mm in one

MATCHES = [
    {"tape": "312-arbor-match9-seed16489783-race-fennec-vs-bard", "slug": "same-rock", "title": "Same rock, two minds"},
    {"tape": "473-r22-seed99-race-opus-v-opus", "slug": "not-alone", "title": "I am not alone"},
    {"tape": "483-r24-seed99834-race-sonnet-v-sonnet", "slug": "it-spat", "title": "Something spat at D1"},
]

# The hive hears `faint`, `bright` or `blinding`, never a distance. These are the engine's
# own cut-offs (senses._strength, signals.FLOOR), as W/m2.
KINDS = {"burn", "touch", "heat", "glow"}  # what the page can draw and word; rigs (5.27) and kin (5.8 tugs) aren't in yet
STRENGTH = {"faint": (signals.FLOOR["ant"], 1e-7), "bright": (1e-7, 1e-5), "blinding": (1e-5, None)}


def mm(x):
    return round(x / 1e6, 2)


def torch_w():
    """The light of a drone's torch at full thrust, which is how the engine always flies one."""
    return signals.plume_w(cfg.DRONE["thrust"], cfg.DRONE["ve"])


def hive_band(strength):
    """Strength to a range in Mm, if the heat was one drone's torch. The page's reading, not the hive's."""
    lo_f, hi_f = STRENGTH[strength]
    return (0.0 if hi_f is None else mm(signals.range_band(hi_f, torch_w(), torch_w())[0]),
            mm(signals.range_band(lo_f, torch_w(), torch_w())[0]))


def _burners(world, last):
    return [s for sid, s in sorted(world.ships.items(), key=lambda kv: int(kv[0][1:])) if s.exhaust > last.get(sid, 0)]


def cut(tape):
    sights, frames = [], []
    sites_log, tracks = [], {}
    st = {"next": 0.0, "sites": None}
    engine_sense = senses.sense

    def sense(world):
        """The engine's sense, then a note of what it wrote this hour and where things truly were."""
        last = dict(world.fog["last"])
        burning = _burners(world, last)
        engine_sense(world)
        h = int(world.t / cfg.HOUR + 0.5)
        ant_sites = senses._ant_sites(world)
        odd = {e["kind"] for e in world.fog["P"]["contacts"] + world.fog["H"]["felt"]} - KINDS
        if odd:
            raise ValueError(f"the fog page can't draw {sorted(odd)} yet")
        cohorts = {k.id: (k.x, k.y) for k in world.hive.cohorts}
        for c in world.fog["P"]["contacts"]:
            if c["last_h"] != h:
                continue
            e = {"h": h, "side": "P", "kind": c["kind"], "id": c["label"], "by": list(c["by"])}
            if c["kind"] == "burn":
                at = world.station.pos(world.t) if c["frm"] == "telescope" else senses._ship_pos(world, world.ships[c["frm"]])
                x, y = cohorts[c["src"]]
                e |= {"frm": "RING" if c["frm"] == "telescope" else c["frm"], "from": [mm(at[0]), mm(at[1])],
                      "bearing": c["bearing"], "lo": c["lo_mm"], "hi": c["hi_mm"], "src": [c["src"]], "true": [[mm(x), mm(y)]]}
            else:
                e |= {"at": c["at"], "warm": c["warm"]}
            sights.append(e)
        for f in world.fog["H"]["felt"]:
            if f["last_h"] != h:
                continue
            e = {"h": h, "side": "H", "kind": f["kind"], "id": f"{f['kind']} {f.get('rock') or f['site']} {f['bearing'] or ''}".strip()}
            if f["kind"] == "heat":
                sx, sy = world.body(f["site"]).pos(world.t) if f["site"] != "NEST" else world.hive.nest.rail.pos(world.t)
                src = []
                for s in burning:  # every torch behind this feeling: the engine credits each to the first site that feels it
                    x, y = senses._ship_pos(world, s)
                    power = signals.plume_w(s.thrust, s.ve)
                    first = next((n for n, ax, ay in ant_sites if signals.sees("ant", power, ax, ay, x, y)), None)
                    if first == f["site"] and senses.bearing(sx, sy, x, y) == f["bearing"]:
                        src.append((s.id, [mm(x), mm(y)]))
                lo, hi = hive_band(f["strength"])
                e |= {"frm": f["site"], "from": [mm(sx), mm(sy)], "bearing": f["bearing"], "strength": f["strength"],
                      "lo": lo, "hi": hi, "src": [s for s, _ in src], "true": [p for _, p in src]}
            else:
                e |= {"at": f.get("rock") or f["site"], "frm": f["site"]}
            sights.append(e)

    def observe(world):
        if world.t < st["next"]:
            return
        i = len(frames)
        st["next"] = world.t + EVERY
        frames.append(round(world.t))
        for s in world.ships.values():
            x, y = world.ship_pos(s)
            tracks.setdefault(s.id, {"side": "P", "i": i, "xy": [], "at": []})
            tracks[s.id]["xy"] += [mm(x), mm(y)]
            tracks[s.id]["at"].append(s.at)
        for k in world.hive.cohorts:
            tracks.setdefault(k.id, {"side": "H", "i": i, "xy": []})
            tracks[k.id]["xy"] += [mm(k.x), mm(k.y)]
        now = {sid: round((s.grams("worker") + s.grams("soldier")) / 1e6) for sid, s in sorted(world.hive.sites.items())}
        now = {k: v for k, v in now.items() if v}
        if now != st["sites"]:
            st["sites"] = now
            sites_log.append([i, now])

    senses.sense = sense
    try:
        m, problems = Match.replay(tape, observer=observe)
    finally:
        senses.sense = engine_sense
    if m is None or problems:
        raise ValueError(problems)
    w = m.world
    for t in tracks.values():  # docked stretches as [first frame offset, rock], not one name a frame
        if "at" in t:
            t["at"] = [[j, a] for j, a in enumerate(t["at"]) if j == 0 or t["at"][j - 1] != a]
    said = [{"h": r["rouse"] * cfg.ROUSE_H, "side": r["seat"], "log": " ".join(r["orders"].get("log") or [])}
            for r in tape["replies"] if r["orders"].get("log")]
    rails = {k: r.rail.to_json() for k, r in w.rocks.items()} | {"NEST": w.hive.nest.rail.to_json(), "RING": w.station.to_json()}
    return {"rules": tape["rules"], "seed": tape["seed"], "verified": True, "hash": tape["hash"],
            "GM": cfg.GM / 1e18, "R": cfg.R_GIANT / 1e6, "rouse_h": cfg.ROUSE_H, "frames": frames,
            "rails": {k: [round(v["radius"] / 1e6, 4), v["phase0"], v["n"]] for k, v in sorted(rails.items())},
            "sites": sites_log, "tracks": tracks, "sights": sights, "said": said,
            "over": m.status().get("over")}


def main(only=(), out=OUT):
    out.mkdir(parents=True, exist_ok=True)
    for m in MATCHES:
        if only and not any(m["tape"].startswith(o + "-") for o in only):
            continue
        d = cut(json.loads((TAPES / f"{m['tape']}.json").read_text()))
        (out / f"{m['tape']}.json").write_text(json.dumps(d, separators=(",", ":"), ensure_ascii=False) + "\n")
    (out / "index.json").write_text(json.dumps(MATCHES, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])

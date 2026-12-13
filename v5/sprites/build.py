"""Cut a compact data file for the sprite view from a verified tape.

    cd v5 && uv run python sprites/build.py tapes/350-*.json

Reads the same `sn5 stream` lines the works console reads and keeps only what the
sprite view draws. Nothing here changes what happened: the stream is a replay of the
tape, and the view only animates over it.
"""
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

from sn5 import cli

HERE = Path(__file__).parent


def r(v, n=0):
    return None if v is None else (round(v) if n == 0 else round(v, n))


def ship(s):
    task = s.get("task") or {}
    return [s["id"], r(s["x"]), r(s["y"]), r(s["vx"], 1), r(s["vy"], 1), r(s["ax"], 4), r(s["ay"], 4),
            s.get("phase"), task.get("do"), task.get("rock"), s.get("at"), s.get("to"),
            s.get("cargo_g", 0), s.get("kind") or "drone"]


def cohort(k):
    return [k["id"], r(k["x"]), r(k["y"]), r(k["vx"], 1), r(k["vy"], 1), r(k["ax"], 5), r(k["ay"], 5),
            1 if k.get("burn") else 0, k.get("frm"), k.get("to"), k.get("why"),
            k.get("workers_g", 0), k.get("soldiers_g", 0), k.get("cargo_g", 0), k.get("pellets_g", 0)]


def furnace(f):
    return [f["id"], f["stage"], r(f["T"]), r(f.get("focus", 0), 2), [r(m, 2) for m in f.get("molten", [0, 0])],
            r(f.get("disc_r", 0), 2), f.get("slag_g", 0), f.get("metal_g", 0), f.get("chunk"), f.get("scoops", 0)]


def frame(f):
    h = f.get("hive") or {}
    return {
        "t": f["t"],
        "s": [ship(s) for s in f.get("ships", [])],
        "f": [furnace(x) for x in f.get("furnaces", [])],
        "r": [[x["id"], 1 if x.get("busy") else 0] for x in f.get("refineries", [])],
        "b": [[b["kind"], b["stage"]] for b in f.get("builds", [])],
        "st": {k: f.get("stock_g", {}).get(k, 0) for k in ("ni", "fe", "slag", "ice", "alloy_ni")},
        "hb": h.get("bank_g", 0),
        "hs": [[x["id"], x.get("workers_g", 0), x.get("soldiers_g", 0), x.get("larder_g", 0),
                x.get("pellets_g", 0)] for x in h.get("sites", [])],
        "hk": [cohort(k) for k in h.get("cohorts", [])],
        "rm": {x["id"]: x["mass_g"] for x in f.get("rocks", [])},
        "y": f.get("yard", 0),
        "lit": 1 if f.get("lit") else 0,
    }


KEEP_EV = {"t", "kind", "ship", "cohort", "furnace", "rock", "frm", "to", "at", "chunk", "site", "item",
           "why", "loop", "t_", "ni_t", "slag_t", "chunk_t", "workers_t", "cargo_t", "pellets_t", "rpm",
           "T", "disc_r", "morale", "mirror_km"}


def main(tape):
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli.main(["stream", str(tape)])
    lines = [json.loads(x) for x in buf.getvalue().splitlines() if x.strip()]
    out = {"tape": Path(tape).stem, "frames": [], "events": [], "burns": [], "replies": [], "rouses": []}
    for L in lines:
        k = L["type"]
        if k == "system":
            out["system"] = {key: L[key] for key in ("rules", "seed", "mode", "target_ni_g", "giant", "sun_dir",
                                                       "station", "furnace", "works", "rouse_h", "hive")
                             if key in L}
            out["system"]["rocks"] = [{"id": x["id"], "rail": x["rail"], "metal": x.get("metal"),
                                       "ni": x.get("ni"), "odd": x.get("odd")} for x in L["rocks"]]
        elif k == "frame":
            out["frames"].append(frame(L))
        elif k == "event":
            out["events"].append({a: b for a, b in L.items() if a in KEEP_EV})
        elif k == "burn":
            out["burns"].append([L["t"], L["cohort"], 1 if L["on"] else 0])
        elif k == "reply":
            out["replies"].append({"t": L["t"], "rouse": L.get("rouse"), "seat": L.get("seat"),
                                   "register": L.get("register"), "log": L.get("log"), "note": L.get("note")})
        elif k == "rouse":
            out["rouses"].append({a: L.get(a) for a in ("t", "rouse", "hash")})
        elif k == "end":
            out["end"] = L
    dst = HERE / "data" / (Path(tape).stem.split("-")[0] + ".json")
    dst.write_text(json.dumps(out, separators=(",", ":")))
    print(dst, dst.stat().st_size, "bytes,", len(out["frames"]), "frames")


if __name__ == "__main__":
    for t in sys.argv[1:]:
        main(t)

"""Turn one rock of a verified tape into a shape history the splat view can draw.

    cd v5 && uv run --with numpy python splats/build.py tapes/497-*.json M-17

{state:intensity|measuring_twice[0.8]|sawing_once[0.7]|} The tape knows how much of the rock went, when,
and to whom: whole chunks to the drone, steady tonnes to the rig, mouthfuls to the hive, and grams
eaten from inside. It doesn't know where. So the places are chosen here, and every one of them is
solved on a voxel grid until the volume that disappears is the volume the tape says. Nothing here
changes what happened: the stream is a replay.
"""
import io
import json
import math
import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from sn5 import cli

HERE = Path(__file__).parent
RHO = 4.5  # t/m3, the engine's SOLID_G_PER_L
VOX = 0.125
LAYER = 0.35  # m, how thick a slice the rig's wire takes
FIELD = np.array([-1.0, 0.10, 0.16])  # the face the hive eats away from outside; the saws work the other side
MOUTH = np.array([-0.68, -0.68, 0.20])  # where its door is: round the corner, so the eating never reaches the tunnel
RIG_AT = np.array([-0.42, -0.10, 1.0])  # which way up the rig stands
CLOSED = 1e4


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


# -- the rock as it was found. shader: `base` in rock.wgsl does the same sums
def shape():
    g = np.random.default_rng(17)
    waves = [[*(unit(g.normal(size=3)) * f), a, g.uniform(0, 6.28)]
             for f, a in ((0.42, 0.42), (0.55, 0.34), (0.8, 0.22), (0.95, 0.2), (1.35, 0.12), (1.7, 0.09))]
    flats = [[*unit(v), s] for v, s in (((0.5, 0.8, 0.35), 6.6), ((-0.3, -0.9, 0.3), 6.3), ((0.2, 0.3, -0.95), 6.0),
                                        ((0.75, -0.5, 0.5), 7.0), ((-0.6, 0.55, -0.55), 6.7))]
    dents = []
    for v, r, deep in (((-0.55, 0.75, 0.5), 2.6, 0.75), ((-0.6, -0.7, 0.1), 1.9, 0.6), ((0.5, -0.2, -0.9), 2.8, 0.8),
                       ((0.9, 0.4, 0.2), 2.2, 0.6), ((-0.5, 0.2, -0.85), 1.7, 0.55), ((-0.8, 0.62, -0.1), 1.0, 0.4),
                       ((0.1, -0.95, -0.3), 1.3, 0.45), ((0.3, 0.9, -0.4), 1.5, 0.5)):
        dents.append([*unit(v), r, deep])
    return {"radii": [8.6, 7.4, 7.1], "waves": waves, "flats": flats, "dents": dents, "scale": 1.0}


def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k * 0.25


def ellipsoid(p, r):
    q = p / r
    k0 = np.sqrt((q * q).sum(-1))
    q = q / r
    return k0 * (k0 - 1) / np.maximum(np.sqrt((q * q).sum(-1)), 1e-6)


def base(p, s):
    p = p / s["scale"]
    r = np.array(s["radii"])
    d = ellipsoid(p, r)
    for *k, a, ph in s["waves"]:
        d = d + a * np.sin(p @ np.array(k) + ph)
    for *n, o in s["flats"]:
        d = smax(d, p @ np.array(n) - o, 0.7)
    for *n, rad, deep in s["dents"]:
        n = np.array(n)
        at = n / math.sqrt(((n / r) ** 2).sum())
        c = at + n * (rad - deep)
        d = smax(d, rad - np.linalg.norm(p - c, axis=-1), 0.35)
    return d * s["scale"]


def hit(s, way):
    """Where a ray from the middle leaves the rock."""
    w = unit(way)
    ts = np.linspace(0, 14, 2800)
    inside = base(ts[:, None] * w, s) < 0
    return w * ts[np.nonzero(inside)[0][-1]]


# -- the tunnels: runs of capsules, dug in the order they are listed
def gallery(door):
    n = unit(door)
    side, up = np.array([-n[1], n[0], 0.0]), np.array([0.0, 0.0, 1.0])
    at = lambda i, a, b: (door - n * i + side * a + up * b)
    main = [at(-0.9, 0, 0), at(0.55, 0.0, -0.03), at(1.5, -0.1, -0.2), at(2.4, -0.5, -0.5), at(3.2, -1.1, -0.6), at(3.9, -1.5, -0.35)]
    runs = [(main[:2], 0.52), (main[1:], 0.42), ([main[5], at(4.25, -1.65, -0.2)], 0.62),
            ([main[2], at(1.9, 0.75, 0.1), at(2.3, 1.4, 0.3)], 0.3)]
    segs, along = [], 0.0
    for pts, r in runs:
        for a, b in zip(pts, pts[1:]):
            ln = float(np.linalg.norm(b - a))
            segs.append([*a, r, *b, along, ln])
            along += ln
    return segs, along


def tunnel_key(p, segs):
    """For each point: how far the digging has to get before it is gone (inf if never)."""
    key = np.full(len(p), np.inf)
    for ax, ay, az, r, bx, by, bz, start, ln in segs:
        a, b = np.array([ax, ay, az]), np.array([bx, by, bz])
        h = np.clip(((p - a) @ (b - a)) / ln ** 2, 0, 1)
        near = np.linalg.norm(p - a - h[:, None] * (b - a), axis=1) < r
        # the digging end is round: a point goes when the end's sphere reaches it
        off = np.linalg.norm(p - a - ((p - a) @ (b - a) / ln ** 2)[:, None] * (b - a), axis=1)
        lead = ((p - a) @ (b - a)) / ln - np.sqrt(np.maximum(r * r - off * off, 0))
        k = start + np.clip(lead, 0, ln)
        key = np.where(near, np.minimum(key, k), key)
    return key


def read(tape, rid):
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli.main(["stream", str(tape)])
    return [json.loads(x) for x in buf.getvalue().splitlines() if x.strip()]


def main(tape, rid):
    L = read(tape, rid)
    system = next(x for x in L if x["type"] == "system")
    frames = [x for x in L if x["type"] == "frame"]
    events = [x for x in L if x["type"] == "event"]
    end = L[-1]
    assert end["type"] == "end" and end["verified"], "the tape doesn't verify"
    rock = [next(r for r in f["rocks"] if r["id"] == rid) for f in frames]
    H = lambda t: t / 3600.0

    # who took what. The drone's saw takes 200 t/h while it cuts, or half that on a light load; the rig 5 t in ten minutes of sun; the rest is teeth
    chunks, sawing = [], []
    for e in events:
        if e["kind"] == "cutting" and e["rock"] == rid:
            sawing.append([e["t"], None])
        if e["kind"] == "driven_off" and e.get("rock") == rid and sawing and sawing[-1][1] is None:
            sawing[-1][1] = e["t"]
        if e["kind"] == "arrive" and e.get("at") == rid and any(c["kind"] == "chunk_cut" and c["rock"] == rid and 0 < c["t"] - e["t"] < 3600 for c in events):
            sawing.append([e["t"], None])  # back to finish a cut it was driven off
        if e["kind"] == "chunk_cut" and e["rock"] == rid:
            sawing[-1][1] = e["t"]
            hours = sum(b - a for a, b in sawing) / 3600
            if len(sawing) > 1:  # driven off, the half-cut stone stayed; it came back to top up a load begun at another rock
                hours = (sawing[-1][1] - sawing[-1][0]) / 3600
                here_t = min(e["t_"], 200.0 * hours)
            else:
                here_t = e["t_"]
            chunks.append({"t": e["t"], "tonnes": here_t, "load": e["t_"], "ni": e["ni_t"], "saw": sawing, "id": e["chunk"], "rate": here_t / hours})
            sawing = []
    rig_v, hive_v, hollow_v, tape_v = [0.0], [0.0], [0.0], [rock[0]["outline_l"] / 1000]
    drone_t = 0.0
    for a, b, f, g in zip(rock, rock[1:], frames, frames[1:]):
        took = (a["outline_l"] - b["outline_l"]) / 1000 * RHO
        by_drone = 0.0
        for c in chunks:
            if any(s0 < g["t"] and f["t"] < s1 + 600 for s0, s1 in c["saw"][:-1]):
                took = 0.0  # what an abandoned cut loosened fell back
            for s0, s1 in c["saw"][-1:]:
                by_drone += max(0.0, min(s1, g["t"]) - max(s0, f["t"])) / 3600 * c["rate"]
        by_drone = min(by_drone, took)
        drone_t += by_drone
        works = any(q["at"] == rid and q["up"] and not q["why"] for x in (f, g) for q in x.get("rigs", []))
        rig = min(5.0, took - by_drone) if works else 0.0
        rig_v.append(rig_v[-1] + rig / RHO)
        hive_v.append(hive_v[-1] + (took - by_drone - rig) / RHO)
        hollow_v.append(b["hollow_g"] / 1e6 / RHO)
        tape_v.append(b["outline_l"] / 1000)
    whole = sum(c["tonnes"] for c in chunks)
    print(f"drone {drone_t:.1f} t of {whole} t in chunks, rig {rig_v[-1] * RHO:.1f} t, hive outside {hive_v[-1] * RHO:.1f} t, inside {hollow_v[-1] * RHO:.1f} t")
    hive_v = [h - (whole - drone_t) / RHO * h / hive_v[-1] for h in hive_v]

    # the grid
    n = int(20 / VOX)
    ax = (np.arange(n) + 0.5) * VOX - 10
    P = np.stack(np.meshgrid(ax, ax, ax, indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    cell = VOX ** 3
    s = shape()
    for _ in range(5):
        v = (base(P, s) < 0).sum() * cell
        s["scale"] *= (tape_v[0] / v) ** (1 / 3)
    solid = base(P, s) < 0
    P = P[solid]
    print(f"drawn {len(P) * cell:.1f} m3, tape {tape_v[0]:.1f} m3")

    door, field, foot = hit(s, MOUTH), hit(s, FIELD), hit(s, RIG_AT)
    segs, _ = gallery(door)
    fine = 0.04  # tunnels are thinner than the grid
    lo = np.array([min(q[i], q[i + 4]) for q in segs for i in range(3)]).reshape(-1, 3).min(0) - 0.8
    hi = np.array([max(q[i], q[i + 4]) for q in segs for i in range(3)]).reshape(-1, 3).max(0) + 0.8
    T = np.stack(np.meshgrid(*[np.arange(a, b, fine) for a, b in zip(lo, hi)], indexing="ij"), -1).reshape(-1, 3)
    T = T[base(T, s) < 0]
    tk = tunnel_key(T, segs)
    tk = np.sort(tk[np.isfinite(tk)])
    room = len(tk) * fine ** 3
    skin = min(-float(base(np.array([q[4:7]]), s)[0]) - q[3] for q in segs[1:])
    print(f"thinnest wall between a gallery's end and the skin {skin:.2f} m")
    assert skin > 0.25, "a gallery comes out through the side"
    print(f"tunnels planned {room:.2f} m3, tape {hollow_v[-1]:.2f} m3")
    assert room >= hollow_v[-1], "dig longer"
    dug = [0.0 if v <= 0 else float(tk[min(len(tk) - 1, int(v / fine ** 3))]) for v in hollow_v]

    # what no saw may take: the galleries with a wall round them, and the rig's footing while it stands
    keep_t = np.zeros(len(P), bool)
    for q in segs:
        if q[7] < dug[-1]:
            for c in np.linspace(q[0:3], q[4:7], 8):
                keep_t |= np.linalg.norm(P - c, axis=1) < q[3] + 0.4
    keep_r = np.linalg.norm(P - foot, axis=1) < 1.7
    rig_up = next(e["t"] for e in events if e["kind"] == "rig_up" and e["rock"] == rid)
    rig_lost = next(e["t"] for e in events if e["kind"] == "rig_lost" and rid in e["cause"])

    # orders in which things are taken
    bowl = np.linalg.norm((P - field), axis=1)
    x_hi = P[:, 0].max() + 0.02
    top = P[:, 2].max() + 0.1
    layer = np.floor((x_hi - P[:, 0]) / LAYER)
    rig_key = layer * 100 + (top - P[:, 2])
    alive = np.ones(len(P), bool)
    rng = np.random.default_rng(5)
    rig_t, bowl_t, cuts = [], [], []
    taken_rig = taken_bowl = 0.0
    o_rig, o_bowl = np.argsort(rig_key), np.argsort(bowl)
    i_rig = i_bowl = 0
    todo = list(chunks)
    drawn = []

    def sweep(order, i, want, got, blocked=None):
        while got < want and i < len(order):
            k = order[i]
            if alive[k]:
                alive[k] = False
                got += cell
            i += 1
        return i, got

    for j, f in enumerate(frames):
        i_rig, taken_rig = sweep(o_rig, i_rig, rig_v[j], taken_rig)
        i_bowl, taken_bowl = sweep(o_bowl, i_bowl, hive_v[j], taken_bowl)
        rig_t.append(float(rig_key[o_rig[i_rig - 1]]) if i_rig else 0.0)
        bowl_t.append(float(bowl[o_bowl[i_bowl - 1]]) if i_bowl else 0.0)
        while todo and todo[0]["t"] <= f["t"]:
            c = todo.pop(0)
            want = int(round(c["tonnes"] / RHO / cell))
            keep = (keep_t | (keep_r if c["t"] < rig_lost else False)) & alive
            best = None
            live = np.nonzero(alive)[0]
            Q = P[live]
            mid = Q.mean(0)
            for _ in range(120):
                d = unit(rng.normal(size=3) * [0.9, 1, 1] + [1.0, 0, 0])
                if d[0] < 0.12 or any(d @ np.array(q["n"]) > 0.93 for q in cuts[-3:]):
                    continue
                h = Q @ d
                cut_at = np.partition(h, len(h) - want)[len(h) - want]
                gone = h > cut_at
                if keep[live][gone].any():
                    continue
                B = Q[gone]
                size = np.sqrt(((B - B.mean(0)) ** 2).sum(1).mean())  # a block that hangs together
                score = size - 0.5 * abs(d[2]) * 0
                if best is None or score < best[0]:
                    best = (score, d, float(cut_at), live[gone], B.mean(0), float(np.linalg.norm(B - B.mean(0), axis=1).max()))
            if best is None:
                raise SystemExit(f"no room for a chunk at h{H(c['t']):.1f}")
            _, d, cut_at, gone, mid, reach = best
            axis = np.linalg.norm((P[gone] - mid) - ((P[gone] - mid) @ d)[:, None] * d, axis=1) < 1.0
            tip = float((P[gone][axis] @ d).max()) if axis.any() else cut_at + 2  # where a drone can sit on it
            alive[gone] = False
            cuts.append({"tip": round(tip - float(mid @ d), 3),"n": [round(float(x), 5) for x in d], "s": round(cut_at, 4), "h": round(H(c["t"]), 3), "t": round(c["tonnes"], 1), "load": c["load"],
                         "ni": round(c["ni"], 1), "id": c["id"], "saw": [[round(H(a), 3), round(H(b), 3)] for a, b in c["saw"]],
                         "mid": [round(float(x), 3) for x in mid], "reach": round(reach, 2)})
        drawn.append(alive.sum() * cell)
    off = [abs(a - b) / b for a, b, f in zip(drawn, tape_v, frames) if not any(s0 <= f["t"] <= s1 + 600 for c in chunks for s0, s1 in [(c["saw"][0][0], c["t"])])]
    print(f"drawn against tape: worst {max(off) * 100:.2f} % off, end {drawn[-1]:.1f} vs {tape_v[-1]:.1f} m3; the rig's last slice stands at x {x_hi - LAYER * (rig_key[o_rig[i_rig - 1]] // 100):.1f}, the deepest gallery at {max(q[4] for q in segs):.1f}")

    # the tape's hollow is whole to the end, so nothing may have opened a gallery from the side
    dug_out = [q for q in segs if q[7] < dug[-1]]
    ends = [(np.array(c), q[3]) for q in dug_out for c in (q[0:3], q[4:7])]
    to_field = min(np.linalg.norm(c - field) - bowl_t[-1] - rad for c, rad in ends)
    to_rig = min(x_hi - LAYER * (rig_key[o_rig[i_rig - 1]] // 100 + 1) - c[0] - rad for c, rad in ends)
    to_cut = min(q["s"] - c @ np.array(q["n"]) - rad for c, rad in ends[1:] for q in cuts)
    print(f"rock left round the tunnel at the end: {to_field:.2f} m to the eaten face, {to_rig:.2f} m to the rig's slices, {to_cut:.2f} m to the nearest cut")
    assert min(to_field, to_rig, to_cut) > 0.3, "a tunnel lies open"

    # everything else the view shows
    g = system["giant"]
    rail = next(r for r in system["rocks"] if r["id"] == rid)["rail"]
    r3 = lambda v: round(float(v), 3)
    site = [next((x for x in f["hive"]["sites"] if x["id"] == rid), {}) for f in frames]
    step = 3
    idx = list(range(0, len(frames), step)) + ([len(frames) - 1] if (len(frames) - 1) % step else [])
    rows = [[r3(H(frames[i]["t"])), r3(rig_t[i]), r3(bowl_t[i]), r3(dug[i]), r3(rock[i]["mass_g"] / 1e6), r3(tape_v[i]), r3(drawn[i]),
             r3(rig_v[i] * RHO), r3(hive_v[i] * RHO), r3(rock[i]["hollow_g"] / 1e6), r3(site[i].get("workers_g", 0) / 1e6), r3(site[i].get("soldiers_g", 0) / 1e6),
             1 if any(q["at"] == rid and q["up"] and not q["why"] for q in frames[i].get("rigs", [])) else 0] for i in idx]
    visits, here = [], None
    for e in events:
        if e["kind"] == "arrive" and e.get("at") == rid:
            here = H(e["t"])
        if e["kind"] == "depart" and e.get("frm") == rid and here is not None:
            visits.append([r3(here), r3(H(e["t"]))])
            here = None
    fights, seen = [], None
    for e in events:
        if rid not in json.dumps(e):
            continue
        if e["kind"] in ("under_fire", "rig_under_fire") and seen is None:
            seen = (H(e["t"]), "rig" if e["kind"].startswith("rig") else "drone")
        if e["kind"] == "rig_under_fire":
            seen = (seen[0], "rig")
        if e["kind"] == "fought":
            fights.append([r3(seen[0]), r3(H(e["t"])), seen[1], e["soldiers_lost_t"]])
            seen = None
    says = []
    for x in L:
        if x["type"] == "reply" and x.get("log"):
            says.append([r3(H(x["t"])), x["seat"], [str(q) for q in x["log"]]])
    out = {"tape": Path(tape).stem, "rock": rid, "rules": system["rules"], "seed": system["seed"], "hours": r3(H(frames[-1]["t"])),
           "winner": end["over"]["winner"], "metal": rail and next(r for r in system["rocks"] if r["id"] == rid)["metal"],
           "ni_of_metal": next(r for r in system["rocks"] if r["id"] == rid)["ni"],
           "rail": {**rail, "giant_r": g["radius"], "sun": system["sun_dir"]},
           "shape": s, "door": [r3(x) for x in door], "field": [r3(x) for x in field], "foot": [r3(x) for x in foot], "x_hi": r3(x_hi), "top": r3(top), "layer": LAYER,
           "segs": [[r3(x) for x in q] for q in segs], "cuts": cuts, "rig": [r3(H(rig_up)), r3(H(rig_lost))], "visits": visits, "fights": fights,
           "says": says, "cols": ["h", "rig_key", "bowl", "dug", "mass_t", "tape_m3", "drawn_m3", "rig_t", "eaten_t", "hollow_t", "workers_t", "soldiers_t", "rig_on"],
           "rows": rows}
    dst = HERE / "data" / f"{Path(tape).stem.split('-')[0]}-{rid}.json"
    dst.write_text(json.dumps(out, separators=(",", ":")))
    print(dst, dst.stat().st_size, "bytes")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

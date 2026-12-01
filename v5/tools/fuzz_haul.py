"""Fuzz homebound loaded trips: how many fall into the giant?

    uv run python tools/fuzz_haul.py CHUNK_T [--heavy-aware] [--seed0 N]

The numbers behind rules 5.1's chunk cap (docs/devlog.md, Rules 5.1): 720
trips per call (5 seeds x 6 start hours x 24 rocks), full tank, loaded.
"""

import argparse

from sn5 import cfg, flight
from sn5.world import Ship, World


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chunk_t", type=int)
    ap.add_argument("--heavy-aware", action="store_true")
    ap.add_argument("--seed0", type=int, default=1)
    a = ap.parse_args()
    fails, n, worst = 0, 0, 0.0
    for seed in range(a.seed0, a.seed0 + 5):
        w = World(seed)
        for t0h in (0, 3, 7, 11, 17, 23):
            for rock in w.rocks.values():
                s = Ship("X")
                s.prop = s.tank
                s.cargo = {"slag": a.chunk_t * 1_000_000, "fe": 0, "ni": 0}
                t = t0h * cfg.HOUR
                s.x, s.y, s.vx, s.vy = rock.rail.state(t)
                n += 1
                ok = False
                for _ in range(int(16 * cfg.HOUR / cfg.DT)):
                    arrived, *_ = flight.step(s, w.station, t, cfg.DT, heavy_aware=a.heavy_aware)
                    t += cfg.DT
                    if s.x * s.x + s.y * s.y < cfg.R_GIANT ** 2:
                        break
                    if arrived:
                        ok = True
                        break
                if ok:
                    worst = max(worst, t / cfg.HOUR - t0h)
                else:
                    fails += 1
    print(f"{a.chunk_t} t heavy_aware={a.heavy_aware}: {n} trips, {fails} failed, worst {worst:.1f} h")


if __name__ == "__main__":
    main()

"""Fuzz hive cohort trips (rules 5.2): does every crawl the launch check allows arrive?

    uv run python tools/fuzz_crawl.py [SEEDS] [--seed0 N]

For each seed, three NEST placements and two start times, it flies a 50 t
cohort with a full pellet load (1.5x dry) from NEST to every rock and back,
skipping trips `flight.crawl_dv` judges out of reach. Slice 2a's run:
seeds 1-9, 2,087 of 2,087 feasible trips arrived.
"""

import argparse
import time

from sn5 import cfg, flight
from sn5.detmath import PI, atan2, log
from sn5.hive import Cohort, body_of
from sn5.mass import G_PER_T
from sn5.system import Rail
from sn5.world import World

DRY_T, PELLETS_T = 50, 75


def trip(src, dst, t):
    k = Cohort("K", "A", "B", {"worker": body_of(DRY_T * G_PER_T), "soldier": body_of(0)},
               body_of(0), {"slag": PELLETS_T * G_PER_T, "fe": 0, "ni": 0}, "fuzz")
    k.x, k.y, k.vx, k.vy = src.state(t)
    t0 = t
    for _ in range(int(240 * cfg.HOUR / cfg.DT)):
        arrived, *_ = flight.crawl_step(k, dst, t, cfg.DT)
        t += cfg.DT
        if k.x * k.x + k.y * k.y < cfg.R_GIANT ** 2:
            return None, "fell"
        if arrived:
            return (t - t0) / cfg.HOUR, k.prop / G_PER_T
    return None, f"still out, {k.prop / G_PER_T:.1f} t of pellets left"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seeds", type=int, nargs="?", default=3)
    ap.add_argument("--seed0", type=int, default=1)
    a = ap.parse_args()
    full = cfg.HIVE["ve"] * log((DRY_T + PELLETS_T) / DRY_T)
    flown, skipped, fails, hours = 0, 0, [], []
    t_start = time.time()
    for seed in range(a.seed0, a.seed0 + a.seeds):
        w = World(seed)
        for nr, nph in ((108e6, PI + 0.3), (95e6, PI - 0.5), (120e6, PI + 0.5)):
            nest = Rail(nr, nph)
            for t0h in (0, 17):
                for rock in w.rocks.values():
                    for src, dst in ((nest, rock.rail), (rock.rail, nest)):
                        t = t0h * cfg.HOUR
                        x, y = src.pos(t)
                        tx, ty = dst.pos(t)
                        need = flight.crawl_dv(src.radius, dst.radius, atan2(x * ty - y * tx, x * tx + y * ty))
                        if need > full:
                            skipped += 1
                            continue
                        flown += 1
                        h, why = trip(src, dst, t)
                        if h is None:
                            fails.append((seed, nr / 1e6, rock.id, "out" if src is nest else "home", t0h, why))
                        else:
                            hours.append(h)
    print(f"flown {flown}, out of reach at launch {skipped}, failed {len(fails)} ({time.time() - t_start:.0f} s)")
    if hours:
        print(f"hours: mean {sum(hours) / len(hours):.0f}, max {max(hours):.0f}")
    for f in fails[:20]:
        print("  ", f)


if __name__ == "__main__":
    main()

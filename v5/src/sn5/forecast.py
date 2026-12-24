"""Flown-ahead figures for the reports: hours and deuterium for a trip nobody has flown yet.

{state:intensity|dead_reckoning[0.8]|} [context:report only|nothing here is state, drawn or hashed]

Round 22: 25 of 48 probe seats ran short of deuterium and asked for kilograms where the
report gave hours, and nine hives asked how long a crawl would take before they launched it.
Both answers come from flying a copy under the flight law the real leg will use, so a
figure here is the engine's own and can't drift from it.
"""

import copy

from . import cfg, flight
from .hive import BODY, Cohort, body_of, body_pellets, empty, reach_kms
from .world import HOME, Ship

TRIP_MAX_H = 96  # h: a leg that hasn't docked by then has no figure
CRAWL_MAX_H = 120  # h: a crawl longer than this reads as "over 120 h"
CRAWL_DT = 60.0  # s: six times the engine's step, within about a tenth of its hours; at 180 s a crawl never docks
CACHE = {}  # rails depend on the seed alone, so a trip's figures do too; a match asks twice an hour
CACHE_MAX = 4096


def _cached(key, fly):
    if key not in CACHE:
        if len(CACHE) >= CACHE_MAX:
            CACHE.clear()
        CACHE[key] = fly()
    return CACHE[key]


def _leg(world, c, dest, t, max_h):
    """Fly `c` from where it is to `dest`, starting at `t`. Returns the arrival time or None."""
    rail, end = world.body(dest), t + max_h * cfg.HOUR
    aware, guard, r2 = world.since("5.1"), world.since("5.7"), cfg.R_GIANT * cfg.R_GIANT
    while t < end:
        if c.prop <= 0 or (c.fuel is not None and c.fuel <= 0) or c.x * c.x + c.y * c.y < r2:
            return None
        if flight.step(c, rail, t, cfg.DT, heavy_aware=aware, guard=guard)[0]:
            return t
        t += cfg.DT
    return None


def round_trip(world, rid, cruise=0.0, chunk=None):
    """A full drone leaving RING now for `rid`, cutting `chunk` grams and coming home.
    Returns {"out_h", "back_h", "d_kg"}, or None if it would run dry or take too long."""
    chunk = min(chunk or cfg.DEFAULT_CHUNK, world.prock(rid).mass)
    # the rail itself is in the key: a tug can move a rock's
    key = ("trip", world.rules, world.t, world.station.pos(world.t), rid, world.prock(rid).rail.state(world.t), cruise, chunk)
    return _cached(key, lambda: _round_trip(world, rid, cruise, chunk))


def _round_trip(world, rid, cruise, chunk):
    c = Ship("ahead")
    c.prop, c.cruise = c.tank, cruise
    c.fuel = cfg.D_TANK if world.since("5.4") else None
    c.x, c.y, c.vx, c.vy = world.body(HOME).state(world.t)
    there = _leg(world, c, rid, world.t, TRIP_MAX_H)
    if there is None:
        return None
    left = there + -(-chunk // c.cut_step) * cfg.DT
    c.x, c.y, c.vx, c.vy = world.body(rid).state(left)
    c.cargo, c.route = {"slag": chunk, "fe": 0, "ni": 0}, 0.0
    home = _leg(world, c, HOME, left, TRIP_MAX_H)
    if home is None:
        return None
    return {"out_h": (there - world.t) / cfg.HOUR, "back_h": (home - left) / cfg.HOUR,
            "d_kg": c.d_burned / 1000.0}


def leg_left(world, ship):
    """A drone in flight, flown on to where it is bound: (hours left, grams of D aboard then),
    or None if it never gets there (dry, or over TRIP_MAX_H)."""
    c = copy.copy(ship)  # flight.step only rebinds the copy's own numbers
    there = _leg(world, c, ship.dest, world.t, TRIP_MAX_H)
    return None if there is None else ((there - world.t) / cfg.HOUR, c.fuel)


def crawl_h(world, frm, to, grams=None):
    """Hours a cohort of `grams` (a floor cohort's worth by default) would crawl from `frm` to
    `to` on a full pellet load if it left now: inf past CRAWL_MAX_H, None if out of reach."""
    need, full = reach_kms(world, frm, to)
    if need > full:
        return None
    grams = grams or world.k("HIVE")["cohort_g"]
    a, b = world.body(frm), world.body(to)
    key = ("crawl", world.rules, world.t, a.state(world.t), b.state(world.t), grams)
    return _cached(key, lambda: _crawl(world, a, b, frm, to, grams))


def _crawl(world, a, rail, frm, to, grams):
    none = empty(BODY)
    k = Cohort("ahead", frm, to, {"worker": body_of(grams), "soldier": none}, none,
               body_pellets(grams * world.k("HIVE")["pellet_pct"] // 100), "ahead")
    k.x, k.y, k.vx, k.vy = a.state(world.t)
    t, end = world.t, world.t + CRAWL_MAX_H * cfg.HOUR
    while t < end:
        if flight.crawl_step(k, rail, t, CRAWL_DT)[0]:
            return (t - world.t) / cfg.HOUR
        if k.x * k.x + k.y * k.y < cfg.R_GIANT * cfg.R_GIANT:
            break
        t += CRAWL_DT
    return float("inf")


def hours_words(h):
    return f"over {CRAWL_MAX_H} h" if h == float("inf") else f"≈{h:.0f} h" if h >= 1 else "under 1 h"

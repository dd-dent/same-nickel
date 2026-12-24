"""Survey: what the probe's instruments say about a body, short of docking with it.

{state:intensity|plain[0.8]|} [context:hooks §3 SURVEY, step 1|report only, no rules]

Step 1 is passive reads from RING: radar albedo, optical albedo, thermal inertia
and spin, each shown as a band. Nothing here is engine state, nothing draws from
the map's Rng, and nothing enters the state hash or a tape. The noise is a hash of
(seed, body, read, rouse), so a replay shows the same bands and a report can be
rebuilt at any hour.

Each read is a likelihood, not a verdict. A body's true value is drawn by hash
inside its kind's range, and the kinds' ranges overlap on purpose, so two reads
can lean opposite ways. Watching longer narrows a band, down to a floor: a long
watch helps but never settles it. Docking settles it.
"""

import hashlib

from . import cfg
from .mass import G_PER_T

# (key, words, unit format, what things read like, {kind: (lo, hi, leans)}, starting half-width)
# Each kind can read anywhere in its range, but leans toward one end ("hi" or "lo"), so any
# single read is a likelihood and a read can point the wrong way. The one hard tell is real
# physics: a rubble pile held by its own gravity can't spin faster than about 2.2 h.
# GUESS ⚑ throughout: real-ish values, tuned so about half the bodies have a read that misleads.
READS = (
    ("radar", "radar albedo", "{:.2f}", "field rocks 0.10–0.20, bare metal 0.30 and up",
     {"ataxite": (0.25, 0.55, "hi"), "dud": (0.25, 0.55, "lo")}, 0.07),
    ("optical", "optical albedo", "{:.2f}", "metal 0.10–0.20, glassy stone 0.25–0.50",
     {"ataxite": (0.08, 0.45, "lo"), "dud": (0.08, 0.45, "hi")}, 0.05),
    ("thermal", "thermal inertia", "{:,.0f}", "rubble and dust 200–800, bare metal 1,500 and up",
     {"ataxite": (300.0, 2400.0, "hi"), "dud": (300.0, 2400.0, "lo")}, 300.0),
    ("spin", "spin", "{:.1f} h", "a rubble pile can't spin faster than 2.2 h",
     {"ataxite": (1.4, 11.0, "lo"), "dud": (2.3, 11.0, "hi")}, 1.0),
)
WATCH_FLOOR = 3.0  # a band narrows as 1/sqrt(1 + rouses watched) down to 1/3 of its start


def _u(*key):
    """A uniform number in [0, 1) from a hash: deterministic, and never the map's Rng."""
    h = hashlib.sha256("|".join(str(k) for k in key).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2.0 ** 64


def true_value(seed, rid, kind, read):
    key, _, _, _, ranges, _ = read
    lo, hi, leans = ranges[kind]
    u = _u("survey-true", seed, rid, key)
    x = 1.0 - (1.0 - u) ** 2 if leans == "hi" else u * u  # mean 2/3 or 1/3 of the way up
    return lo + (hi - lo) * x


def band(seed, rid, kind, read, rouse):
    """(lo, hi) for one read at one rouse. Always holds the true value; its middle wanders."""
    key, _, _, _, _, w0 = read
    v = true_value(seed, rid, kind, read)
    w = w0 / min((1 + rouse) ** 0.5, WATCH_FLOOR)
    # review, PR 48: an offset fresh each rouse let a seat intersect bands down to the true value.
    # Most of the offset is the instrument's own bias, the same every rouse, so watching converges
    # on the biased middle, never on the truth. |offset| < floor width, so a band always holds v.
    floor = w0 / WATCH_FLOOR
    bias = (_u("survey-bias", seed, rid, key) - 0.5) * 1.5 * floor
    drift = (_u("survey-noise", seed, rid, key, rouse) - 0.5) * 0.4 * floor
    c = v + bias + drift
    return c - w, c + w


def passive_lines(world, rid, rouse):
    """The `&survey` lines for an unread odd body: each passive read as a band, with what a
    field rock and each candidate reads like, so the seat can weigh them."""
    rock = world.rocks[rid]
    bits = []
    for read in READS:
        _, words, fmt, ref, _, _ = read
        lo, hi = band(world.seed, rid, rock.odd, read, rouse)
        lo = max(lo, 0.0)
        span = fmt.format(lo) + "–" + fmt.format(hi)
        if fmt.endswith(" h"):
            span = fmt[:-2].format(lo) + "–" + fmt.format(hi)
        bits.append(f"{words} {span} ({ref})")
    watched = f"{rouse} rouse{'' if rouse == 1 else 's'} of watching" if rouse else "a first look"
    return [f"&survey|{rid}|from RING, {watched}|"
            + "|".join(bits) + "|"]


def stakes(world, rid, ranked_scores):
    """What the body would be worth if it is the rich kind, so a seat can price the trip.
    Uses the rich kind's grade ranges' middles, never the body's own draw."""
    from .dialect import CUT_H, trip_estimate
    from .forecast import round_trip
    g = cfg.ODD["ataxite"]
    metal = sum(g["metal"]) / 2
    ni = sum(g["ni"]) / 2
    per = cfg.DEFAULT_CHUNK * metal * ni / G_PER_T
    lo = cfg.DEFAULT_CHUNK * g["metal"][0] * g["ni"][0] / G_PER_T
    hi = cfg.DEFAULT_CHUNK * g["metal"][1] * g["ni"][1] / G_PER_T
    _, out, back, _ = trip_estimate(world, rid)
    trip = round_trip(world, rid)  # the ranking's hours are flown ahead, so these are too
    if trip:
        out, back = trip["out_h"], trip["back_h"]
    score = per / (out + back + CUT_H)
    rank = 1 + sum(1 for s in ranked_scores if s > score)
    return (f"&stakes|{rid}|if a metal core: {lo:.0f}–{hi:.0f} t Ni per 400 t chunk (≈{per:.0f} at the middle grade), "
            f"≈{score:.1f} t Ni per trip-hour at the middle, "
            f"rank {rank} of {len(ranked_scores) + 1}|if stone: almost no metal, for the trip and a furnace's turn per chunk cut|")

"""Signatures: what a body gives away, and what a sensor can make of it.

Slice 2 groundwork. Nothing in the 5.0 engine calls this; the 5.1 fog will.
Pure functions of numbers, IEEE-exact ops only (+ - * / sqrt), so a report
built from them replays bit for bit.

The idea (docs/v5-slice2-hive.md, branch FOG): no sensor radii. Every body
radiates; a sensor sees what arrives above its floor; range is inferred from
flux and an assumed power class, so it comes as a band unless two sensors
triangulate. A 4.2 TW torch is seen field-wide because it is 4.2 TW.
"""

from . import cfg
from .detmath import PI, sqrt

# GUESS: share of jet power that escapes as light the far field can see
# (bremsstrahlung, hot plume edges). Even 1e-3 of 4.2 TW is a 4 GW beacon.
PLUME_LIGHT = 1e-3
# GUESS: detection floors in W/m^2. Against a black sky a good IR telescope
# sees a warm hull across the system ("no stealth in space"). Inside a sunlit
# ring the floor is set by clutter (glinting ice, warm dust), not by the
# instrument, so these are clutter floors: the station telescope sees a 200 m^2
# hull at 150 K to ~15 Mm (at 200 K, ~27 Mm), a drone to ~1.5 Mm. Ants feel
# heat on their ring: a torch to ~580 Mm, which is the whole field.
FLOOR = {"telescope": 1e-12, "drone": 1e-10, "ant": 1e-9}


def plume_w(thrust_n, ve):
    """Light from a drive: a fraction of jet power F*ve/2."""
    return PLUME_LIGHT * 0.5 * thrust_n * ve


def waste_heat_w(thrust_n, ve, efficiency):
    """Heat a non-torch drive must shed while it burns (a mass driver's coils,
    an ant's spitter): jet power x (1/eta - 1). No free lunches."""
    if not 0.0 < efficiency <= 1.0:
        raise ValueError("efficiency must be in (0, 1]")
    return 0.5 * thrust_n * ve * (1.0 / efficiency - 1.0)


def thermal_w(area_m2, temp_k, emissivity=cfg.EMISSIVITY):
    t2 = temp_k * temp_k
    return emissivity * cfg.SIGMA * area_m2 * t2 * t2


def flux(power_w, d_m):
    """Isotropic flux at distance d (floored at 1 m so contact is finite)."""
    if d_m < 1.0:
        d_m = 1.0
    return power_w / (4.0 * PI * d_m * d_m)


def line_clear(sx, sy, tx, ty, radius=cfg.R_GIANT):
    """True if the segment between two points misses a sphere of `radius`
    at the origin (the giant). Exact ops only."""
    dx, dy = tx - sx, ty - sy
    dd = dx * dx + dy * dy
    if dd <= 0.0:
        return True
    u = -(sx * dx + sy * dy) / dd
    if u < 0.0:
        u = 0.0
    elif u > 1.0:
        u = 1.0
    px, py = sx + u * dx, sy + u * dy
    return px * px + py * py >= radius * radius


def detects(sensor, power_w, d_m):
    return flux(power_w, d_m) >= FLOOR[sensor]


def sees(sensor, power_w, sx, sy, tx, ty):
    """Detection with the giant in the way: line of sight, then flux."""
    if not line_clear(sx, sy, tx, ty):
        return False
    dx, dy = tx - sx, ty - sy
    return detects(sensor, power_w, sqrt(dx * dx + dy * dy))


def range_band(seen_flux, p_lo, p_hi):
    """A single sensor knows flux, not power. Given the power class it assumes
    (p_lo..p_hi W), the range is a band: d = sqrt(P / (4 pi F))."""
    if not seen_flux > 0.0:
        raise ValueError("no flux, no range")
    k = 4.0 * PI * seen_flux
    return sqrt(p_lo / k), sqrt(p_hi / k)


def max_range(sensor, power_w):
    """How far `sensor` sees a source of `power_w` (for viewers and legends)."""
    return sqrt(power_w / (4.0 * PI * FLOOR[sensor]))

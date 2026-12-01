"""Torch flight: real gravity, finite thrust, finite reaction mass.

A flying ship is integrated on a fixed step under the giant's gravity plus
its own thrust. Guidance is a velocity-tracking law in the target's frame:
it wants to close at sqrt(2 a d), which gives the Harrington profile on its
own: burn toward, turnover, burn against, match. A cruise cap turns that
into burn, coast, flip, burn, and saves ice.
"""

from . import cfg
from .detmath import sqrt
from .system import gravity

ACCEL, COAST, DECEL = "accel", "coast", "decel"


def ship_mass(ship):
    """kg, as a float for the dynamics; the books stay in integer grams."""
    return (ship.dry + ship.prop + ship.cargo_mass) / 1000.0


def step(ship, rail, t, dt, heavy_aware=False):
    """Advance one flying ship by dt toward `rail`. Returns (arrived, phase, d, v_rel).

    heavy_aware (rules 5.1+): the keep-out radius grows for a weak drive. A
    straight chase can only cancel differential gravity it has the thrust
    for, so a heavy hauler must stay out where the giant's extra pull is a
    fraction of its drive; else it falls in with fuel aboard (5.0, tape 08)."""
    tx, ty, tvx, tvy = rail.state(t)
    rx, ry = ship.x - tx, ship.y - ty
    rvx, rvy = ship.vx - tvx, ship.vy - tvy
    d = sqrt(rx * rx + ry * ry)
    vrel = sqrt(rvx * rvx + rvy * rvy)
    if d < cfg.DOCK_DIST and vrel < cfg.DOCK_SPEED:
        return True, ship.phase, d, vrel

    gsx, gsy = gravity(ship.x, ship.y)
    m = ship_mass(ship)
    a_max = ship.thrust / m
    if a_max > ship.a_cap:
        a_max = ship.a_cap
    if ship.prop <= 0:
        a_max = 0.0

    if a_max <= 0.0:
        # Dry tank: no guidance, no thrust, just a ballistic coast.
        ax = ay = 0.0
        ship.thrust_a = (0.0, 0.0)
        phase = COAST
        h = 0.5 * dt
        ship.vx += gsx * h
        ship.vy += gsy * h
        ship.x += ship.vx * dt
        ship.y += ship.vy * dt
        gx, gy = gravity(ship.x, ship.y)
        ship.vx += gx * h
        ship.vy += gy * h
        return False, phase, d, vrel

    keep = keep_out(a_max, tx, ty) if heavy_aware else cfg.SAFE_R
    if blocked(ship.x, ship.y, tx, ty, keep):
        # The giant is in the way: ride the ring around it. The reference is
        # local circular velocity; on top of that, hold a radius well clear of
        # the giant and run tangentially toward the target, with feed-forward
        # for the extra centripetal pull that running faster than orbit needs.
        x, y = ship.x, ship.y
        rs = sqrt(x * x + y * y)
        erx, ery = x / rs, y / rs
        vc = sqrt(cfg.GM / rs)
        rt = sqrt(tx * tx + ty * ty)
        r_hold = rs if rs > rt else rt
        if r_hold < keep * 1.3:
            r_hold = keep * 1.3
        # midpoint of the short way round; the long way's is opposite
        short = 1.0 if x * ty - y * tx >= 0.0 else -1.0
        mx, my = erx + tx / rt, ery + ty / rt
        mm = sqrt(mx * mx + my * my)
        if mm < 1e-6:
            mx, my, mm = -ery * short, erx * short, 1.0
        mx, my = mx / mm * r_hold, my / mm * r_hold
        path_short = hypot2(x - mx, y - my) + hypot2(tx - mx, ty - my)
        path_long = hypot2(x + mx, y + my) + hypot2(tx + mx, ty + my)
        # running faster than orbit needs a centripetal push, slower needs a
        # hold-up: cap the run so that push stays within half the drive
        push = 0.5 * a_max * rs
        top = sqrt(vc * vc + push)
        low2 = vc * vc - push
        low = -sqrt(-low2) if low2 < 0.0 else sqrt(low2)
        cap_pro, cap_retro = top - vc, vc - low  # extra speed either way
        if cap_pro < 1.0:
            cap_pro = 1.0
        if cap_retro < 1.0:
            cap_retro = 1.0
        if ship.route == 0.0:
            t_s = path_short / (cap_pro if short > 0.0 else cap_retro)
            t_l = path_long / (cap_retro if short > 0.0 else cap_pro)
            ship.route = short if t_s <= t_l else -short
        sense = ship.route
        path = path_short if sense == short else path_long
        cap = cap_pro if sense > 0.0 else cap_retro
        etx, ety = -ery * sense, erx * sense
        spare = 0.5 * a_max
        v_want = sqrt(2.0 * cfg.GUIDE_MARGIN * spare * path)
        if v_want > cap:
            v_want = cap
        if ship.cruise > 0.0 and v_want > ship.cruise:
            v_want = ship.cruise
        want_x = -ery * vc + etx * v_want + erx * (r_hold - rs) / cfg.GUIDE_FINAL
        want_y = erx * vc + ety * v_want + ery * (r_hold - rs) / cfg.GUIDE_FINAL
        # feed-forward: the net radial pull the current orbital speed needs
        v_orb = -ship.vx * ery + ship.vy * erx
        cen = (v_orb * v_orb) / rs - cfg.GM / (rs * rs)
        ffx, ffy = -erx * cen, -ery * cen
        rvx, rvy = ship.vx - want_x, ship.vy - want_y
        ux = uy = 0.0
        v_want = 0.0
    else:
        ship.route = 0.0
        gtx, gty = gravity(tx, ty)
        ffx, ffy = gtx - gsx, gty - gsy  # cancel differential gravity
        ff = sqrt(ffx * ffx + ffy * ffy)
        spare = a_max - ff
        if spare < 0.1 * a_max:
            spare = 0.1 * a_max
        v_want = sqrt(2.0 * cfg.GUIDE_MARGIN * spare * d)
        if v_want > d / cfg.GUIDE_FINAL:
            v_want = d / cfg.GUIDE_FINAL
        if ship.cruise > 0.0 and v_want > ship.cruise:
            v_want = ship.cruise
        ux, uy = -rx / d, -ry / d
    ax = ffx + (ux * v_want - rvx) / cfg.GUIDE_TAU
    ay = ffy + (uy * v_want - rvy) / cfg.GUIDE_TAU
    a = sqrt(ax * ax + ay * ay)
    if a > a_max:
        k = a_max / a
        ax, ay, a = ax * k, ay * k, a_max

    # reaction mass: F = mdot ve, F = m a. The burn is booked in whole
    # grams (rounded); the drive delivers what that ice buys.
    grams = int(round(m * a / ship.ve * dt * 1000.0))
    if grams > ship.prop:
        k = ship.prop / grams
        ax, ay, a, grams = ax * k, ay * k, a * k, ship.prop
    ship.prop -= grams
    ship.exhaust += grams
    ship.thrust_a = (ax, ay)  # a view for spectators; not state, not hashed
    along = (ax - ffx) * ux + (ay - ffy) * uy
    if along > 0.2 * spare:
        phase = ACCEL
    elif along < -0.2 * spare:
        phase = DECEL
    else:
        phase = COAST

    # kick-drift-kick leapfrog: second order, symplectic, all IEEE-exact.
    # (First-order Euler drifts ~g dt^2 per step against the exact rails.)
    h = 0.5 * dt
    ship.vx += (gsx + ax) * h
    ship.vy += (gsy + ay) * h
    ship.x += ship.vx * dt
    ship.y += ship.vy * dt
    gx, gy = gravity(ship.x, ship.y)
    ship.vx += (gx + ax) * h
    ship.vy += (gy + ay) * h
    return False, phase, d, vrel


def hypot2(x, y):
    return sqrt(x * x + y * y)


def keep_out(a_max, tx, ty):
    """Radius inside which the giant's pull exceeds the target's by more than
    HEAVY_SHARE of the drive: sqrt(GM / (g_target + share * a)). Never below SAFE_R."""
    g_t = cfg.GM / (tx * tx + ty * ty)
    r = sqrt(cfg.GM / (g_t + cfg.HEAVY_SHARE * a_max))
    return r if r > cfg.SAFE_R else cfg.SAFE_R


def blocked(sx, sy, tx, ty, keep=None):
    """True if the straight line from ship to target passes too near the giant."""
    dx, dy = tx - sx, ty - sy
    dd = dx * dx + dy * dy
    if dd <= 0.0:
        return False
    u = -(sx * dx + sy * dy) / dd
    if u <= 0.0 or u >= 1.0:
        return False
    px, py = sx + u * dx, sy + u * dy
    k = cfg.SAFE_R if keep is None else keep
    return px * px + py * py < k * k


def brachistochrone_h(d, a):
    """Flip-and-burn time for distance d at constant a, from rest to rest."""
    if a <= 0.0:
        return float("inf")
    return 2.0 * sqrt(d / a) / cfg.HOUR

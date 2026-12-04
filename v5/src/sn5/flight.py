"""Torch flight: real gravity, finite thrust, finite reaction mass.

A flying ship is integrated on a fixed step under the giant's gravity plus
its own thrust. Guidance is a velocity-tracking law in the target's frame:
it wants to close at sqrt(2 a d), which gives the Harrington profile on its
own: burn toward, turnover, burn against, match. A cruise cap turns that
into burn, coast, flip, burn, and saves ice.
"""

from . import cfg
from .detmath import PI, TAU, atan2, log, sqrt
from .system import gravity

ACCEL, COAST, DECEL, CRAWL = "accel", "coast", "decel", "crawl"


def ship_mass(ship):
    """kg, as a float for the dynamics; the books stay in integer grams."""
    fuel = getattr(ship, "fuel", None)  # 5.4: the torch's deuterium has mass too
    if fuel:
        return (ship.dry + ship.prop + ship.cargo_mass + fuel) / 1000.0
    return (ship.dry + ship.prop + ship.cargo_mass) / 1000.0


def step(ship, rail, t, dt, heavy_aware=False, guard=False):
    """Advance one flying ship by dt toward `rail`. Returns (arrived, phase, d, v_rel).

    heavy_aware (rules 5.1+): the keep-out radius grows for a weak drive. A
    straight chase can only cancel differential gravity it has the thrust
    for, so a heavy hauler must stay out where the giant's extra pull is a
    fraction of its drive; else it falls in with fuel aboard (5.0, tape 08).

    guard (rules 5.7): a cruise cap holds only while the coast it buys stays
    clear. If letting go now would carry the ship inside the keep-out radius,
    the cap lifts until it would not (the arbor tournament lost five drones to
    slow coasts, tapes 36-42)."""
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
    if getattr(ship, "fuel", None) is not None and ship.fuel <= 0:
        a_max = 0.0  # 5.4: no deuterium, no torch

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
        if ship.cruise > 0.0 and v_want > ship.cruise and not (
                guard and periapsis(ship.x, ship.y, ship.vx, ship.vy) < _floor(keep, tx, ty)):
            v_want = ship.cruise
        ux, uy = -rx / d, -ry / d
    ax = ffx + (ux * v_want - rvx) / cfg.GUIDE_TAU
    ay = ffy + (uy * v_want - rvy) / cfg.GUIDE_TAU
    return _burn(ship, ax, ay, a_max, ffx, ffy, ux, uy, spare, gsx, gsy, dt, m, d, vrel)


def _burn(ship, ax, ay, a_max, ffx, ffy, ux, uy, spare, gsx, gsy, dt, m, d, vrel):
    """Clamp the commanded acceleration to the drive, pay for it in whole
    grams, and integrate one step. Shared by the torch chase and the crawl."""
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
    fuel = getattr(ship, "fuel", None)
    if fuel is not None and grams > 0:
        # 5.4: the jet's energy is paid in deuterium, in whole grams; the mass
        # defect leaves the books as energy, telescoped so the total is exact
        # owed on all the ice this torch has thrown, so small burns pay too
        d = int((ship.ice_torched + grams) * cfg.D_PER_ICE_G) - ship.d_burned
        if d > fuel:
            k = fuel / d
            ax, ay, a, d = ax * k, ay * k, a * k, fuel
            grams = int(round(grams * k))
        ship.ice_torched += grams
        before = ship.d_burned * cfg.D_DEFECT_PER_10K // 10_000
        ship.d_burned += d
        defect = ship.d_burned * cfg.D_DEFECT_PER_10K // 10_000 - before
        ship.fuel -= d
        ship.exhaust += d - defect
    ship.prop -= grams
    ship.exhaust += grams
    ship.thrust_a = (ax, ay)  # a view for spectators; not state, not hashed
    along = (ax - ffx) * ux + (ay - ffy) * uy
    if spare is None:
        phase = CRAWL if grams > 0 else COAST
    elif along > 0.2 * spare:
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


def crawl_step(ship, rail, t, dt):
    """Low-thrust guidance (rules 5.2, the hive's spitters). Returns as `step`.

    A 0.01 g drive cannot hold a straight chase against the giant, and a
    phase gap of half an orbit is hundreds of megametres of arc. So a
    crawler phases like a satellite. It picks a goal radius inside its
    target's rail to gain on it (outside to fall back), gets there by
    Hohmann transfers, and lets the goal slide back to the rail as the gap
    closes. A transfer burn is ~100 m/s against an orbit of ~10 h, so a
    burn of minutes at an apsis is close to the impulsive ideal: it fires
    only at an apsis, aims for the orbit whose other apsis is the goal, and
    coasts quiet in between. Inside CRAWL_HANDOFF it hands over to the
    straight chase of `step`. `ship.crawl_burn` carries a burn across steps,
    and `ship.crawl_band` the radii this leg may use (None at launch)."""
    tx, ty, tvx, tvy = rail.state(t)
    rx, ry = ship.x - tx, ship.y - ty
    d = sqrt(rx * rx + ry * ry)
    m = ship_mass(ship)
    a_max = ship.thrust / m
    if a_max > ship.a_cap:
        a_max = ship.a_cap
    if d < cfg.CRAWL_HANDOFF or ship.prop <= 0:
        ship.crawl_burn = False
        return step(ship, rail, t, dt)
    rvx, rvy = ship.vx - tvx, ship.vy - tvy
    vrel = sqrt(rvx * rvx + rvy * rvy)

    x, y, vx, vy = ship.x, ship.y, ship.vx, ship.vy
    rs = sqrt(x * x + y * y)
    erx, ery = x / rs, y / rs
    rt = rail.radius
    gm = cfg.GM
    gap = atan2(x * ty - y * tx, x * tx + y * ty)  # + : target ahead, prograde
    # commit to a way round while the gap is wide, so it cannot dither at pi
    if -PI / 2.0 < gap < PI / 2.0:
        ship.route = 1.0 if gap >= 0.0 else -1.0
    elif ship.route == 0.0:
        ship.route = crawl_route(rs, rt, gap)
    if ship.route > 0.0 and gap < 0.0:
        gap += TAU
    elif ship.route < 0.0 and gap > 0.0:
        gap -= TAU
    arc = rt * gap
    gap_m = arc if arc > 0.0 else -arc

    # how far to stray: drift fast enough to close the gap in a few
    # transfer times, no faster than the offset cap allows
    k_drift = 1.5 * rail.n  # drift speed per metre of offset
    u = gap_m / (cfg.CRAWL_CLOSE * PI / rail.n)
    if u > k_drift * cfg.CRAWL_OFFSET:
        u = k_drift * cfg.CRAWL_OFFSET
    off = u / k_drift
    goal = rt - off if arc > 0.0 else rt + off

    # what the pellets allow, fixed once per leg (re-deciding it every step
    # would let a crawler that has strayed stray again from where it is):
    # the climb between the rails is owed anyway; straying beyond them
    # costs twice its change in circular speed
    vc = sqrt(gm / rs)
    if ship.crawl_band is None:
        vt = sqrt(gm / rt)
        dry = (ship.dry + ship.cargo_mass) / 1000.0
        dv_left = ship.ve * log(m / dry)
        owed = vc - vt if vc > vt else vt - vc
        spare_dv = cfg.CRAWL_BUDGET * (dv_left - owed - cfg.CRAWL_RESERVE)
        stray = spare_dv * rt / vt if spare_dv > 0.0 else 0.0
        if stray < cfg.CRAWL_CREEP:  # never stall on the rail: creep in on the reserve
            stray = cfg.CRAWL_CREEP
        ship.crawl_band = [(rs if rs < rt else rt) - stray, (rs if rs > rt else rt) + stray]
    lo, hi = ship.crawl_band
    if goal < lo:
        goal = lo
    if goal > hi:
        goal = hi
    # a long burn is no Hohmann: hop at most CRAWL_HOP per transfer, so each
    # burn stays minutes long and near its apsis
    if goal > rs + cfg.CRAWL_HOP:
        goal = rs + cfg.CRAWL_HOP
    elif goal < rs - cfg.CRAWL_HOP:
        goal = rs - cfg.CRAWL_HOP
    if goal < cfg.CRAWL_FLOOR:
        goal = cfg.CRAWL_FLOOR

    # the orbit through here whose apsis on the goal side is the goal.
    # Only its tangential speed is ours to set; the radial speed belongs to
    # the orbit, so it enters the sum. Equal angular momentum and energy at
    # r and at the goal give vt^2 = (2GM(1/r - 1/g) - vr^2) / (1 - r^2/g^2).
    # Near the goal, or with no tangential answer, settle for circular.
    vr = vx * erx + vy * ery
    q = rs / goal
    den = 1.0 - q * q
    num = 2.0 * gm * (1.0 / rs - 1.0 / goal) - vr * vr
    if (den if den > 0.0 else -den) < cfg.CRAWL_ROUND_BAND or num / den <= 0.0:
        v_goal = vc
    else:
        v_goal = sqrt(num / den)
    err = v_goal - (vy * erx - vx * ery)
    mag = err if err > 0.0 else -err
    at_apsis = (vr if vr > 0.0 else -vr) < cfg.CRAWL_APSIS
    if ship.crawl_burn:
        ship.crawl_burn = mag > cfg.CRAWL_TOL
    else:
        ship.crawl_burn = at_apsis and mag > cfg.CRAWL_START
    gsx, gsy = gravity(x, y)
    if not ship.crawl_burn:
        ax = ay = 0.0
    else:
        a = mag / cfg.GUIDE_TAU
        if a > a_max:
            a = a_max
        if err < 0.0:
            a = -a
        ax, ay = -ery * a, erx * a
    return _burn(ship, ax, ay, a_max, 0.0, 0.0, 0.0, 0.0, None, gsx, gsy, dt, m, d, vrel)


def crawl_route(rs, rt, gap):
    """Which way round to phase across a wide gap. Within 3/4 of pi of the
    target, the short way. Wider, the way the climb between the rails
    already drifts: from outside, a lower target runs ahead and so comes
    round from behind."""
    if -0.75 * PI < gap < 0.75 * PI:
        return 1.0 if gap >= 0.0 else -1.0
    return -1.0 if rs > rt else 1.0


def crawl_dv(rs, rt, gap, route=0.0):
    """Delta-v (m/s) a crawler needs from radius rs to a rail at rt that is
    `gap` radians ahead: the climb between the rails, a phasing offset big
    enough to close the gap in CRAWL_MAX_H, the reserve for the final chase,
    and a margin for finite burns. Launch only with this much aboard."""
    gm = cfg.GM
    if route == 0.0:
        route = crawl_route(rs, rt, gap)
    if route > 0.0 and gap < 0.0:
        gap += TAU
    elif route < 0.0 and gap > 0.0:
        gap -= TAU
    vs, vt = sqrt(gm / rs), sqrt(gm / rt)
    owed = vs - vt if vs > vt else vt - vs
    n = sqrt(gm / (rt * rt * rt))
    # the climb itself drifts: half the rails' rate difference, for half an orbit
    ns = sqrt(gm / (rs * rs * rs))
    gap -= (n - ns) * 0.5 * (PI / n)
    arc = rt * (gap if gap > 0.0 else -gap)
    off = arc / (1.5 * n * cfg.CRAWL_MAX_H * cfg.HOUR)
    phasing = vt * off / rt  # out and back, two Hohmann pairs of vt * off / (4 rt) each
    return cfg.CRAWL_MARGIN * (owed + phasing) + cfg.CRAWL_RESERVE


def hypot2(x, y):
    return sqrt(x * x + y * y)


def _floor(keep, tx, ty):
    """5.7 guard: a coast may dip to keep-out, or to the target's own orbit if that is
    deeper (review: else a deep target would lift the cap for the whole leg)."""
    rt = sqrt(tx * tx + ty * ty)
    return keep if keep < rt else rt


def periapsis(x, y, vx, vy):
    """Closest approach to the giant on a ballistic coast from here: h^2 / (GM (1 + e)).
    Exact ops only. A coast already past periapsis and climbing reports where it is."""
    r = sqrt(x * x + y * y)
    if x * vx + y * vy >= 0.0:
        return r
    hh = x * vy - y * vx
    e2 = 1.0 + (vx * vx + vy * vy - 2.0 * cfg.GM / r) * hh * hh / (cfg.GM * cfg.GM)
    e = sqrt(e2) if e2 > 0.0 else 0.0
    return hh * hh / (cfg.GM * (1.0 + e))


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

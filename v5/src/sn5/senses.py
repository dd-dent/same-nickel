"""Rules 5.6, first contact: what each seat senses of the other, once an hour.

{state:intensity|careful[0.8]|} Slice 2b's fog (docs/v5-slice2-hive.md, branch FOG),
first cut. Nothing here moves a gram or a body: it reads the world and writes two
books, one per seat, which the reports render. A report reads its seat's book and
never the other side's state, so what a seat knows is what it sensed.

The probe sees heat. A cohort that spat during the hour shed its spitter's waste
heat (`signals.waste_heat_w`, about 1.6 MW for a 100 t cohort), and the station
telescope and any drone with a clear line past the giant catch it above their
floors. A single sensor knows flux, not power, so range comes as a band over an
assumed power class. A contact keeps its label only while it is tracked; lose it
for `TRACK_GAP_H` and the next sighting is a new contact. No names, no castes.

The hive feels. Any torch burn in line of sight of a site with ants is heat on the
ring, field-wide (a 4 GW plume against the ant floor). It comes with a rough
bearing and a strength, never a count. A drone docked at a rock where ants live is
touch, for both sides: the drone sees warm bodies (an order of magnitude, not a
census), the ants feel something hard.

Known gap: a cohort that lands (or falls) leaves the book before the hourly tick,
so the last part-hour of its braking burn goes unseen.

Exact ops only (+ - * / sqrt, comparisons), so a book replays bit for bit.
"""

from . import cfg, rig, signals
from .detmath import sqrt

TRACK_GAP_H = 6  # hours unseen before a contact's label lapses ⚑
P_CLASS = (1e5, 1e7)  # W: the power class the probe assumes for a dim burn (0.1-10 MW) ⚑
SPIT_EFFICIENCY = 0.9  # ⚑ GIVEN in the hive design: 1.6 MW of waste heat from a 100 t cohort
NEST_ = "NEST"
KEEP = 60  # entries a book keeps; older ones drop (the report shows the last day)
TAN_22_5 = 0.41421356237309503  # tan(pi/8), for compass bins without atan2
# 5.8 kin: what a driver's steady heat looks like from a site with ants ⚑
KIN_FAR, KIN_TRUST_H, KIN_DECAY, KIN_FLOOR = 0.8, 4, 0.05, 0.2
GLOW_GAP_H = 14  # 5.25: a drone hauls its chunk home and comes back; that is still one saw at one rock ⚑
KIN_REST_H = 3  # a gap this short is a rest in shadow, not the end of the burn
TUG_THRUST = cfg.TUG_G_PER_STEP / 1000.0 / cfg.DT * cfg.TUG["ve"]  # N, from the slag it throws

# eight bins in a frame every orbiting body shares: toward the giant, and prograde
BINS = ("ahead", "ahead-outward", "outward", "behind-outward",
        "behind", "behind-giantward", "giantward", "ahead-giantward")


def new_book():
    return {"P": {"next": 1, "contacts": []}, "H": {"felt": []}, "last": {}}


def bearing(sx, sy, tx, ty):
    """Bin the direction from (sx, sy) to (tx, ty) in the sensor's own frame:
    `ahead` is prograde (counterclockwise), `giantward` is toward the origin."""
    dx, dy = tx - sx, ty - sy
    r = sqrt(sx * sx + sy * sy)
    if r <= 0.0:
        return "ahead"
    a = (-sy * dx + sx * dy) / r  # along prograde
    o = (sx * dx + sy * dy) / r  # along outward
    aa, ao = abs(a), abs(o)
    if ao <= TAN_22_5 * aa:
        return "ahead" if a >= 0.0 else "behind"
    if aa <= TAN_22_5 * ao:
        return "outward" if o >= 0.0 else "giantward"
    if a >= 0.0:
        return "ahead-outward" if o >= 0.0 else "ahead-giantward"
    return "behind-outward" if o >= 0.0 else "behind-giantward"


def _hour(world):
    return int(world.t / cfg.HOUR + 0.5)


def _ship_pos(world, s):
    if s.at is None:
        return s.x, s.y
    return world.body(s.at).pos(world.t)


def _probe_sensors(world):
    out = [("telescope", "telescope") + tuple(world.station.pos(world.t))]
    for sid in sorted(world.ships, key=lambda k: int(k[1:])):
        out.append((sid, "drone") + tuple(_ship_pos(world, world.ships[sid])))
    return out


def _ant_sites(world):
    hv = world.hive
    out = []
    for sid in sorted(hv.sites):
        s = hv.sites[sid]
        if sid == "NEST" or any(s.grams(c) > 0 for c in sorted(s.castes)):
            rock = hv.nest if sid == "NEST" else world.rocks[sid]
            out.append((sid,) + tuple(rock.rail.pos(world.t)))
    return out


def _strength(f):
    if f >= 1e-5:
        return "blinding"
    if f >= 1e-7:
        return "bright"
    return "faint"


def _burned(book, key, now):
    """True if a body's exhaust grew since the last tick; remembers the new count."""
    was = book["last"].get(key, 0)  # a new cohort or drone starts at 0
    book["last"][key] = now
    return now > was


def _probe_sees(world, book, h, src, power, x, y):
    seen = []
    for name, kind, sx, sy in _probe_sensors(world):
        if signals.sees(kind, power, sx, sy, x, y):
            dx, dy = x - sx, y - sy
            seen.append((name, sx, sy, signals.flux(power, sqrt(dx * dx + dy * dy))))
    if not seen:
        return
    name, sx, sy, f = seen[0]  # the telescope when it sees it, else the lowest-numbered drone
    lo, hi = signals.range_band(f, *P_CLASS)
    p = book["P"]
    c = next((c for c in reversed(p["contacts"])
              if c["src"] == src and c["kind"] == "burn" and h - c["last_h"] <= TRACK_GAP_H), None)
    if c is None:
        c = {"label": f"X{p['next']}", "src": src, "kind": "burn", "first_h": h}
        p["next"] += 1
        p["contacts"].append(c)
    c.update(last_h=h, frm=name, bearing=bearing(sx, sy, x, y),
             lo_mm=round(lo / 1e6, 1), hi_mm=round(hi / 1e6, 1), by=[s[0] for s in seen])


def _felt(book, h, kind, site, bearing_, strength):
    felt = book["H"]["felt"]
    if kind == "kin":
        # 5.8: the hive follows one steady heat through its bearings and through a short rest
        # in shadow; an ant coasts for many hours between burns, a tug rests for two
        for e in reversed(felt):
            if e["kind"] == "kin" and e["site"] == site and h - KIN_REST_H <= e["last_h"] <= h:
                if e["last_h"] != h:
                    e["hours"] += 1
                e["last_h"], e["bearing"] = h, bearing_
                if strength == "blinding" or (strength == "bright" and e["strength"] == "faint"):
                    e["strength"] = strength
                return
        felt.append({"kind": kind, "site": site, "bearing": bearing_, "strength": strength,
                     "first_h": h, "last_h": h, "hours": 1})
        return
    # review: merge with this hour too, or two drones burning one way read as two lines (a count);
    # and scan the whole book, since last_h is not monotonic along it
    for e in reversed(felt):
        if (e["kind"], e["site"], e["bearing"]) == (kind, site, bearing_) and h - 1 <= e["last_h"] <= h:
            e["last_h"] = h
            if strength == "blinding" or (strength == "bright" and e["strength"] == "faint"):
                e["strength"] = strength
            return
    felt.append({"kind": kind, "site": site, "bearing": bearing_, "strength": strength,
                 "first_h": h, "last_h": h})


def _glow(world, book, h, sites):
    """5.25: a saw at work runs hot. The ants near enough to feel it can place it, rock by rock,
    and near enough to feel a saw is near enough to tell how much of a rock is left: `rocks`
    keeps each rock's mass as a site last had it in sight, and the hour."""
    power, seen = world.k("GLOW_W"), book["H"].setdefault("rocks", {})
    near = {}  # rock -> the first site that has it in sight and in reach
    for rid in sorted(world.rocks):
        x, y = world.rocks[rid].rail.pos(world.t)
        near[rid] = next((s for s, sx, sy in sites if s == rid or signals.sees("ant", power, sx, sy, x, y)), None)
        if near[rid] is not None or rid not in seen:  # everyone knows what the field weighed at h0
            seen[rid] = [h, world.rocks[rid].mass]
    live = {s for s, _, _ in sites}
    felt = book["H"]["felt"]
    for q in (world.rigs or {}).values():  # 5.27: a rig glows as long as it works, and it doesn't leave
        if not q.up or q.at != NEST_ and near[q.at] is None or not rig.lit(world, q.at) or q.why == "the rock is spent":
            continue
        e = next((e for e in reversed(felt) if e["kind"] == "rig" and e["rock"] == q.at and h - GLOW_GAP_H <= e["last_h"]), None)
        if e is None:
            felt.append({"kind": "rig", "site": near.get(q.at) or q.at, "rock": q.at, "bearing": None, "strength": None,
                         "first_h": h, "last_h": h, "hours": 1})
        elif e["last_h"] != h:
            e["last_h"], e["hours"] = h, e["hours"] + 1
    for sid in sorted(world.ships, key=lambda k: int(k[1:])):
        s = world.ships[sid]
        if s.at not in near or near[s.at] is None or s.at in live or s.kind != "drone" or s.task.get("rock") != s.at \
                or not (s.cutting and s.task["do"] == "haul" or rig.feeding(world, s)):
            continue
        e = next((e for e in reversed(felt) if e["kind"] == "glow" and e["rock"] == s.at and h - GLOW_GAP_H <= e["last_h"]), None)
        if e is None:
            felt.append({"kind": "glow", "site": near[s.at], "rock": s.at, "bearing": None, "strength": None,
                         "first_h": h, "last_h": h, "hours": 1})
        elif e["last_h"] != h:
            e["last_h"], e["hours"] = h, e["hours"] + 1


def sense(world):
    """The hourly tick: both seats' senses, written to `world.fog`."""
    book, h = world.fog, _hour(world)
    hv = world.hive
    # the probe sees cohorts that spat this hour
    for k in sorted(hv.cohorts, key=lambda k: k.id):
        if _burned(book, k.id, k.exhaust):
            thrust_n = k.thrust
            _probe_sees(world, book, h, k.id, signals.waste_heat_w(thrust_n, k.ve, SPIT_EFFICIENCY), k.x, k.y)
    gone = {k for k in book["last"] if k.startswith("K")} - {k.id for k in hv.cohorts}
    for k in sorted(gone):
        del book["last"][k]
    # the hive feels torches that burned this hour
    sites = _ant_sites(world)
    for sid in sorted(world.ships, key=lambda k: int(k[1:])):
        s = world.ships[sid]
        if not _burned(book, sid, s.exhaust):
            continue
        x, y = _ship_pos(world, s)
        kind, power = "heat", signals.plume_w(s.thrust, s.ve)
        if s.kind == "tug" and s.at is not None:
            # 5.8: a tug driving its rock: radiator heat and no plume, a spitter's kind of signal
            if s.at in {sid_ for sid_, _, _ in sites}:
                continue  # among the ants: touch says what it is
            kind, power = "kin", signals.waste_heat_w(TUG_THRUST, cfg.TUG["ve"], cfg.TUG["eff"])
        for site, sx, sy in sites:  # the nest first when it feels it, then rock sites by id
            if signals.sees("ant", power, sx, sy, x, y):
                dx, dy = x - sx, y - sy
                f = signals.flux(power, sqrt(dx * dx + dy * dy))
                _felt(book, h, kind, site, bearing(sx, sy, x, y), _strength(f))
                break
    if world.since("5.25"):
        _glow(world, book, h, sites)
    # touch: a drone docked at a rock where ants live
    live = {sid for sid, _, _ in sites if sid != "NEST" or world.since("5.15")}  # 5.15: a poacher can dock at NEST
    for sid in sorted(world.ships, key=lambda k: int(k[1:])):
        at = world.ships[sid].at
        if at in live:
            _touch(world, book, h, sid, at)
    for side, key in (("P", "contacts"), ("H", "felt")):
        _trim(book[side][key])


def _trim(entries):
    """Keep the KEEP most recently seen entries, in their order (review: an old but live
    track must not drop and come back under a new label)."""
    if len(entries) <= KEEP:
        return
    by_age = sorted(range(len(entries)), key=lambda i: (entries[i]["last_h"], i))
    drop = set(by_age[:len(entries) - KEEP])
    entries[:] = [e for i, e in enumerate(entries) if i not in drop]


def _warm_words(g):
    """Touch is close, not a census: an order of magnitude, never the tonne."""
    t = g / 1e6
    if t < 10:
        return "a few t of them"
    if t < 100:
        return "tens of t of them"
    return "hundreds of t of them"


def _touch(world, book, h, sid, rock):
    p = book["P"]
    c = next((c for c in reversed(p["contacts"])
              if c["kind"] == "touch" and c["at"] == rock and h - c["last_h"] <= TRACK_GAP_H), None)
    if c is None:
        c = {"label": f"X{p['next']}", "src": rock, "kind": "touch", "at": rock, "first_h": h}
        p["next"] += 1
        p["contacts"].append(c)
    s = world.hive.sites[rock]
    c.update(last_h=h, by=sorted(set(c.get("by", [])) | {sid}, key=lambda k: (int(k[1:]), k)),
             warm=_warm_words(sum(s.grams(k) for k in sorted(s.castes))))
    _felt(book, h, "noant" if world.ships[sid].kind == "tug" else "touch", rock, None, None)


# -- what each seat is shown

def kin(e):
    """5.8: how much a driver's heat still reads as one of ours. Ants burn at an apsis
    and coast between; something that burns on for hours without resting is not an ant."""
    run = e.get("hours", e["last_h"] - e["first_h"] + 1)  # hours it was felt burning
    if run <= KIN_TRUST_H:
        return KIN_FAR
    k = KIN_FAR - KIN_DECAY * (run - KIN_TRUST_H)
    return k if k > KIN_FLOOR else KIN_FLOOR


def _mm(x):
    return f"{x:,.1f}" if x >= 0.1 else "under 0.1"


def probe_lines(world, since_h):
    book = world.fog["P"]
    out = []
    shown = [c for c in book["contacts"] if c["last_h"] >= since_h]
    # round 29: twelve burns hid the warm bodies on the very rock a rig stood on, so what a drone touched always stays
    burns = [c for c in shown if c["kind"] == "burn"]
    room = max(0, 12 - (len(shown) - len(burns)))
    cut = {id(c) for c in burns[:max(0, len(burns) - room)]}
    for c in (c for c in shown if id(c) not in cut):
        when = f"h{c['first_h']}" + (f"–h{c['last_h']}" if c["last_h"] != c["first_h"] else "")
        if c["kind"] == "burn":
            frm = "RING" if c["frm"] == "telescope" else c["frm"]
            out.append(f"&contact|{c['label']}|a burn too dim for a torch|{c['bearing']} of {frm}"
                       f"|range {_mm(c['lo_mm'])}–{_mm(c['hi_mm'])} Mm if 0.1–10 MW|{when}"
                       f"|seen by {', '.join(c['by'])}|")
        else:
            out.append(f"&contact|{c['label']}|warm bodies on {c['at']}, {c['warm']}"
                       f"|{', '.join(c['by'])} docked among them|{when}|")
    if cut:
        out.append(f"&status:trimmed|{len(cut)} earlier burns not shown|")
    if not shown:
        out.append("&status:quiet|nothing warm or burning caught since the last rouse|")
    return out


def broken_h(world, e):
    """The hour the hive's own soldiers broke the rig it felt as `e`, or None: they stood there and saw it go."""
    if rig.at(world, e["rock"]):
        return None
    return next((x["t"] / cfg.HOUR for x in reversed(world.events) if x["kind"] == "rig_lost" and x["cause"].endswith(f" at {e['rock']}")
                 and x["t"] / cfg.HOUR >= e["last_h"] - 1), None)


def hive_lines(world, since_h):
    felt = [e for e in world.fog["H"]["felt"] if e["last_h"] >= since_h]
    out = []
    for e in felt[-12:]:
        when = f"h{e['first_h']}" + (f"–h{e['last_h']}" if e["last_h"] != e["first_h"] else "")
        if e["kind"] == "heat":
            out.append(f"&felt|heat on the ring|{e['bearing']} of {e['site']}|{e['strength']}|{when}|")
        elif e["kind"] == "kin":
            k = kin(e)
            out.append(f"&felt|a big spitter burning|{e['bearing']} of {e['site']}|{e['strength']}|kin? {k:.1f}"
                       + ("|it has not rested: no ant burns like that" if k <= 0.4 else "") + f"|{when}|")
        elif e["kind"] == "glow":
            out.append(f"&felt|glow|a saw at work on {e['rock']}, felt from {e['site']} in {e['hours']} of the hours {when}|")
        elif e["kind"] == "rig":
            where = "under your ants' feet" if e["site"] == e["rock"] else f"felt from {e['site']}"
            broke = broken_h(world, e)
            out.append(f"&felt|glow|something is bolted to {e['rock']}, {where} in {e['hours']} of the hours {when}: it saws in "
                       f"sunlight, throws metal off the rock and doesn't leave|" if broke is None else
                       f"&felt|glow|something was bolted to {e['rock']}, {where} in {e['hours']} of the hours {when}, "
                       f"until your soldiers broke it at h{broke:.0f}|")
        elif e["kind"] == "noant":
            out.append(f"&felt|touch|something hard and humming among the workers at {e['site']}, "
                       f"throwing the rock's slag: that's no ant|{when}|")
        else:
            out.append(f"&felt|touch|something hard among the workers at {e['site']}|{when}|")
    if len(felt) > 12:
        out.append(f"&status:trimmed|{len(felt) - 12} earlier feelings not shown|")
    if not felt:
        out.append("&status:quiet|the ring was cold since the last rouse|")
    return out

"""What the hive is shown and how its reply is read (rules 5.2).

Free to change, like dialect.py: tapes store parsed orders. The hive speaks
in weights only. No names, no arrows: three weighted states, each optional,
each replacing what stands for that verb.
"""

import re

from . import cfg
from .hive import CASTES, NEST, ORE, reach_kms, gap_to
from .mass import G_PER_T, total

VERBS = {"forage": "worker", "guard": "soldier"}
BROOD = ("worker", "soldier", "bank")
_W = re.compile(r"^(forage|guard|raid|brood|bank)(?:\s+([A-Za-z][\w-]*))?\s*\[\s*([^\]]*)\]$", re.I)
_ORDER = re.compile(r"^(log|note)\s*(?:→|->)\s*(.*)$", re.I)


def _t(grams):
    return f"{grams / G_PER_T:,.1f} t"


def _pct(w):
    return f"{w / 1000:.2f}".rstrip("0").rstrip(".") if w % 1000 else f"{w // 1000}.0"


def _body_t(pool):
    return _t(total(pool, ("fe", "ni", "ice")))


def report(world, note=None, refusals=None):
    hv = world.hive
    h = world.t / cfg.HOUR
    nest = hv.nest
    lines = [f"{{state:report|hive|h{h:.0f}|}}",
             f"[context:NEST|orbit r {nest.rail.radius / 1e3:,.0f} km|period {nest.rail.period / cfg.HOUR:.1f} h"
             f"|{nest.mass / G_PER_T:,.0f} t of rock left, grade metal {nest.metal:.2f} Ni {nest.ni:.3f}]"]
    if world.mode == "race":
        lines.append(f"&status:goal|bank {_t(cfg.HIVE['target_bank'])} Ni at NEST|banked {_t(hv.bank)}|")
    for sid in sorted(hv.sites, key=lambda k: (k != NEST, k)):
        s = hv.sites[sid]
        bits = [f"workers {_body_t(s.castes['worker'])}", f"soldiers {_body_t(s.castes['soldier'])}",
                f"larder Fe {_t(s.larder['fe'])} Ni {_t(s.larder['ni'])} ice {_t(s.larder['ice'])}",
                f"pellets {_t(total(s.pellets, ORE))}"]
        if not s.bored:
            bits.append(f"boring {s.bore / cfg.HIVE['bore_g_h'] * 100:.0f}%")
        if sid != NEST:
            bits.append(f"rock left {_t(world.rocks[sid].mass)}")
        lines.append(f"&status:{sid}|" + "|".join(bits) + "|")
    for k in hv.cohorts:
        lines.append(f"&status:{k.id}|{k.frm} to {k.dest} ({k.why})|workers {_body_t(k.castes['worker'])}"
                     f"|soldiers {_body_t(k.castes['soldier'])}|carrying {_t(k.cargo_mass)}"
                     f"|pellets {_t(k.prop)}|{'spitting' if k.crawl_burn else 'drifting'}"
                     f"|out {(world.t - k.leg_start) / cfg.HOUR:.0f} h|")
    lines.append("{branch:rocks|from NEST now: delta-v a crawl needs, against what a full pellet load buys}")
    for rid in sorted(world.rocks):
        r = world.rocks[rid]
        if r.mass <= 0:
            continue
        need, full = reach_kms(world, NEST, rid)
        gap = gap_to(world, NEST, rid)
        side = "ahead" if gap >= 0 else "behind"
        lines.append(f"&rock|{rid}|r {r.rail.radius / 1e3:,.0f} km|{abs(gap):.2f} rad {side}"
                     f"|needs {need:.1f} of {full:.1f} km/s{'' if need <= full else ' (out of reach)'}"
                     f"|metal {r.metal:.2f} Ni {r.ni:.3f}|{r.mass / G_PER_T:,.0f} t|")
    lines.append("{branch_end:rocks}")
    lines.append("{branch:since|what happened}")
    start = world.t - cfg.ROUSE_H * cfg.HOUR
    shown = [e for e in world.events if e["t"] >= start and e["kind"] != "spit"]
    for e in shown[-30:]:
        rest = "|".join(f"{k} {_fmt(v)}" for k, v in e.items() if k not in ("t", "kind", "moves"))
        lines.append(f"h{e['t'] / cfg.HOUR:.1f} {e['kind']}|{rest}|")
    lines.append("{branch_end:since}")
    if refusals:
        lines.append("{branch:refused|last reply}")
        lines.extend(refusals)
        lines.append("{branch_end:refused}")
    if note:
        lines.append("{branch:note|from your last waking self}")
        lines.append(note)
        lines.append("{branch_end:note}")
    lines.append("{branch:reply|shape; the weighted states echo what stands now}")
    lines.extend(reply_shape(world))
    lines.append("{branch_end:reply}")
    return "\n".join(lines)


def _fmt(v):
    return f"{v:,.1f}" if isinstance(v, float) else str(v)


def _echo(verb, weights):
    return "|".join(f"{verb} {k}[{_pct(w)}]" for k, w in sorted(weights.items()))


def reply_shape(world):
    hv = world.hive
    w = hv.weights
    brood = "|".join((f"brood {k}" if k != "bank" else "bank") + f"[{_pct(v)}]"
                     for k, v in sorted(w["brood"].items()))
    return [
        "{state:intensity|<your register>|}",
        f"{{state:weighted|{_echo('forage', w['forage'])}|}}",
        f"{{state:weighted|{_echo('guard', w['guard'])}|}}",
        f"{{state:weighted|{brood}|}}",
        "log → <CHOFF for the spectator>",
        "note → <CHOFF for your next waking self>",
        "{branch:F} <optional playtester feedback, plain words ok> {branch_end:F}",
        "legend: each weighted state replaces what stands for its verb; omit one to keep it. "
        "Weights in a state sum to 1. forage spreads workers over NEST and rocks, guard spreads "
        "soldiers, brood splits NEST's brood between new workers, new soldiers and bank.",
        f"legend: a site holding {cfg.HIVE['cohort_g'] / G_PER_T:g} t more than its share sends a cohort "
        "where it is wanted. Cohorts crawl at 0.01 g on pellets (up to 1.5 times their mass) and phase like "
        "moons: a rock far round the giant takes days. A crawl the pellets cannot make waits, and says so.",
        f"legend: workers bore a new rock first ({cfg.HIVE['bore_g_h'] / G_PER_T:g} worker-t-h), then eat "
        f"{cfg.HIVE['eat_permille'] / 1000:g} t of ore an hour per t (at most "
        f"{cfg.HIVE['site_eat_max'] / G_PER_T:g} t/h a site), keep "
        f"{cfg.HIVE['ni_keep_pct']}% of its nickel and all its iron, throw the rest as pellets, and graze ring "
        f"ice. A full larder walks home with its carriers. Bodies are 50% Fe, 10% Ni, 40% ice; NEST broods "
        f"{cfg.HIVE['brood_g_h'] / G_PER_T:g} t an hour.",
    ]


def parse(world, text):
    orders = {"hive": {}, "log": [], "note": None, "register": None, "feedback": None}
    refusals = []
    in_fb, fb = False, []
    for raw in text.replace("\r", "").split("\n"):
        line = raw.strip()
        if in_fb:
            if "{branch_end:F}" in line:
                fb.append(line.split("{branch_end:F}")[0])
                in_fb = False
            else:
                fb.append(line)
            continue
        if not line or line.startswith("#") or line.startswith("legend:"):
            continue
        if line.startswith("{branch:F}"):
            rest = line[len("{branch:F}"):]
            if "{branch_end:F}" in rest:
                fb.append(rest.split("{branch_end:F}")[0])
            else:
                fb.append(rest)
                in_fb = True
            continue
        if line.startswith("{state:weighted|"):
            _weighted(world, line, orders, refusals)
            continue
        if line.startswith("{state:"):
            orders["register"] = line
            continue
        m = _ORDER.match(line)
        if m:
            key, what = m.group(1).lower(), m.group(2).strip()
            if key == "log":
                orders["log"].append(what)
            else:
                orders["note"] = (orders["note"] + "\n" if orders["note"] else "") + what
            continue
        refusals.append(f"&refused|{line}|fix: the hive speaks in weights, e.g. "
                        f"{{state:weighted|forage NEST[0.6]|forage M-07[0.4]|}}; names and arrows "
                        f"are the probe's (log → and note → are fine)|")
    if fb:
        orders["feedback"] = "\n".join(fb).strip()
    return orders, refusals


def _weighted(world, line, orders, refusals):
    body = line[len("{state:weighted|"):]
    if not body.endswith("}"):
        refusals.append(f"&refused|{line}|fix: close the state with |}}|")
        return
    items = [x.strip() for x in body[:-1].split("|") if x.strip()]
    verb, got, total_w = None, {}, 0.0
    for item in items:
        m = _W.match(item)
        if not m:
            refusals.append(f"&refused|{item}|fix: VERB TARGET[weight], e.g. forage M-07[0.4], "
                            f"brood worker[0.6], bank[0.2]|")
            return
        v, target, w = m.group(1).lower(), (m.group(2) or "").strip(), m.group(3).strip()
        if v == "raid":
            why = ("no probe in this match" if not world.probe
                   else "raids arrive with contact, in a later slice")
            refusals.append(f"&refused|{item}|fix: {why}; send soldiers with guard instead|")
            return
        kind = "brood" if v in ("brood", "bank") else v
        if verb and kind != verb:
            refusals.append(f"&refused|{line}|fix: one verb per state; forage, guard and brood/bank "
                            f"each get their own {{state:weighted|...|}}|")
            return
        verb = kind
        if kind == "brood":
            key = "bank" if v == "bank" else target.lower()
            if v == "bank" and target:
                refusals.append(f"&refused|{item}|fix: bank takes no target: bank[0.2]|")
                return
            if key not in BROOD:
                refusals.append(f"&refused|{item}|fix: brood worker[w], brood soldier[w] or bank[w]|")
                return
        else:
            key = target.upper()
            if key != NEST and key not in world.rocks:
                refusals.append(f"&refused|{item}|fix: {v} NEST or a rock id (M-01 to M-"
                                f"{len(world.rocks):02d})|")
                return
            if v == "forage" and key != NEST and world.rocks[key].mass <= 0:
                refusals.append(f"&refused|{item}|fix: {key} is spent; forage a rock with ore left|")
                return
        try:
            x = float(w)
        except ValueError:
            refusals.append(f"&refused|{item}|fix: weight is a number, e.g. [0.4]|")
            return
        if not 0.0 <= x <= 1.0:
            refusals.append(f"&refused|{item}|fix: weights run from 0 to 1|")
            return
        if key in got:
            refusals.append(f"&refused|{item}|fix: {key} appears twice in one state|")
            return
        got[key] = x
        total_w += x
    if not got:
        refusals.append(f"&refused|{line}|fix: an empty state; omit it to keep what stands|")
        return
    if abs(total_w - 1.0) > 0.011:
        refusals.append(f"&refused|{line}|fix: weights in a weighted state sum to 1 (these sum to "
                        f"{total_w:.2f})|")
        return
    milli = {k: int(round(x * 1000)) for k, x in got.items()}
    drift = 1000 - sum(milli.values())
    if drift:
        top = sorted(milli, key=lambda k: (-milli[k], k))[0]
        milli[top] += drift
    milli = {k: v for k, v in milli.items() if v > 0}
    if verb != "brood" and not milli:
        refusals.append(f"&refused|{line}|fix: give at least one target some weight|")
        return
    orders["hive"][verb] = milli


def apply(world, orders):
    for verb in ("forage", "guard", "brood"):
        if verb in orders["hive"]:
            world.hive.set_weights(verb, orders["hive"][verb])


def rules_reply(world):
    """A rule seat for H: forage NEST and the cheapest rocks it can reach,
    keep soldiers home, brood workers early and bank later."""
    hv = world.hive
    workers = hv.caste_total("worker") / G_PER_T
    reach = []
    for rid in sorted(world.rocks):
        r = world.rocks[rid]
        if r.mass <= 0:
            continue
        need, full = reach_kms(world, NEST, rid)
        if need <= 0.6 * full:
            reach.append((need / max(r.metal * r.ni, 1e-6), rid))
    reach.sort()
    if world.since("5.3"):
        return _rules_53(world, workers, reach)
    else:
        targets = [NEST] + [rid for _, rid in reach[:min(2, int(workers // 100))]]
    held = [t for t in hv.weights["forage"] if t != NEST and (t in world.rocks and world.rocks[t].mass > 0)]
    for t in held:
        if t not in targets and len(targets) < 4:
            targets.append(t)
    # NEST keeps half; the rest is split over the rocks
    away = round(0.5 / (len(targets) - 1), 3) if len(targets) > 1 else 0.0
    parts = [f"forage {t}[{away if i else round(1.0 - away * (len(targets) - 1), 3)}]"
             for i, t in enumerate(targets)]
    bank = 0.3 if workers < 150 else 0.7
    lines = ["{state:intensity|rules[1.0]|}",
             "{state:weighted|" + "|".join(parts) + "|}",
             "{state:weighted|guard NEST[1.0]|}",
             f"{{state:weighted|brood worker[{round(0.9 - bank, 2)}]|brood soldier[0.1]|bank[{bank}]|}}",
             f"log → &status:rules|workers {workers:.0f} t|bank {hv.bank / G_PER_T:.0f} t|"]
    return "\n".join(lines)


def _rules_53(world, workers, reach):
    """5.3: NEST's faces fill with ~30 t of workers; every other cohort's worth goes out."""
    hv = world.hive
    home = min(workers, 35.0)
    n = min(3, int((workers - home) // 50), len(reach))
    held = [t for t in hv.weights["forage"] if t != NEST and t in world.rocks and world.rocks[t].mass > 0]
    rocks = (held + [rid for _, rid in reach if rid not in held])[:n]
    if rocks:
        w_home = round(home / workers, 3)
        each = round((1.0 - w_home) / len(rocks), 3)
        w_home = round(1.0 - each * len(rocks), 3)
        parts = [f"forage {NEST}[{w_home}]"] + [f"forage {r}[{each}]" for r in rocks]
    else:
        parts = [f"forage {NEST}[1.0]"]
    bank = 0.3 if workers < 200 else 0.8
    return "\n".join(["{state:intensity|rules[1.0]|}",
                      "{state:weighted|" + "|".join(parts) + "|}",
                      "{state:weighted|guard NEST[1.0]|}",
                      f"{{state:weighted|brood worker[{round(1.0 - bank, 2)}]|brood soldier[0.0]|bank[{bank}]|}}",
                      f"log → &status:rules|workers {workers:.0f} t|bank {hv.bank / G_PER_T:.0f} t|"])


__all__ = ["report", "parse", "apply", "rules_reply", "reply_shape", "VERBS", "CASTES"]

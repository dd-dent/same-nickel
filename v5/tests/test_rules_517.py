"""Rules 5.17: the hive fouls its own piles (Ambi, 2026-12-07).

{state:intensity|checking[0.8]|} "ants poison/spoil/defile piles by spitting on them". From 5.17 a
hive seat can have a site's spitters throw a share of the slag they make onto that site's loose
pile instead of the pellet pile. Anything that lifts metal off the pile lifts the slag on it in the
same bites, so a poacher hauls home rubbish with its loot. What the hive keeps is unchanged; the
spitting comes out of eating. Nobody fouls unless told to, so rule seats play 5.16's match.
"""

import re

from sn5.dialect import report
from sn5.hive_dialect import parse as hive_parse, report as hive_report
from sn5.mass import G_PER_T
from sn5.match import Match
from sn5.seats import rules_reply
from sn5.world import World
from test_properties import books_balance

T = G_PER_T
HIVE_WORDS = re.compile(r"\bNEST\b|\bants?\b|hive|larder|lifted|foul")
HOUR_STEPS = 360  # 10 s steps


def _hours(w, n):
    for _ in range(n * HOUR_STEPS):
        w.step()


def test_fouling_moves_slag_onto_the_pile_and_slows_eating():
    out = {}
    for foul in (0, 1000):
        w = World(7, "race", "5.17", ("H",))
        if foul:
            w.hive.weights["foul"] = {"NEST": foul}
        m0 = w.hive.nest.mass
        _hours(w, 6)
        books_balance(w)
        s = w.hive.sites["NEST"]
        out[foul] = (m0 - w.hive.nest.mass, s.foul, s.pellets["slag"])
    (ate0, foul0, _), (ate1, foul1, _) = out[0], out[1000]
    assert foul0 == 0 and foul1 > 0
    assert ate1 < ate0  # spitters on the pile are not chewing
    assert ate1 >= ate0 * 70 // 100  # at most foul_eat_pct (25%) less, plus rounding


def test_a_poacher_lifts_the_slag_with_the_metal():
    w = World(404, "race", "5.17", ("P", "H"))
    site = w.hive.sites["NEST"]
    w.hive.nest.pool["ni"] -= 20 * T
    w.hive.bank += 20 * T
    w.hive.nest.pool["slag"] -= 20 * T  # 20 t of slag spat on the pile, real grams so the books hold
    site.foul += 20 * T
    s = w.ships["D1"]
    s.at, s.dest, s.task = "NEST", "NEST", {"do": "haul", "rock": "NEST", "chunk": 40 * T}
    while not any(e["kind"] == "chunk_cut" for e in w.events):
        w.step()
    books_balance(w)
    cut = next(e for e in w.events if e["kind"] == "chunk_cut")
    lifted = next(e for e in w.events if e["kind"] == "lifted")
    assert lifted["t_"] == 40.0 and lifted["slag_t"] > 15.0  # about half of what it lifted was rubbish
    assert cut["loose_metal_t"] == round(40.0 - lifted["slag_t"], 6)  # only the metal is "loose metal"
    assert s.cargo["slag"] >= lifted["slag_t"] * T - 1
    rep = report(w, "P")
    assert not HIVE_WORDS.search(rep)  # the probe sees slag in a chunk and nothing else
    assert f"{lifted['slag_t']:,.1f} t of slag with it" in hive_report(w)


def test_516_never_fouls_and_refuses_the_verb():
    w = World(404, "race", "5.16", ("P", "H"))
    assert "foul" not in w.hive.weights
    orders, refusals = hive_parse(w, "{state:weighted|foul NEST[0.5]|}")
    assert refusals and "foul arrives in rules 5.17" in refusals[0]
    assert "foul" not in orders["hive"]


def test_the_verb_parses_echoes_and_stops():
    w = World(404, "race", "5.17", ("P", "H"))
    orders, refusals = hive_parse(w, "{state:weighted|foul NEST[0.5]|foul M-05[1.0]|}")
    assert not refusals and orders["hive"]["foul"] == {"NEST": 500, "M-05": 1000}
    from sn5.hive_dialect import apply
    apply(w, orders)
    rep = hive_report(w)
    assert "foul M-05[1.0]|foul NEST[0.5]" in rep and "legend: foul sets" in rep
    assert "spitting 0.5 of new slag on it" in rep
    orders, refusals = hive_parse(w, "{state:weighted|foul NEST[0]|}")
    assert not refusals and orders["hive"]["foul"] == {}
    orders, refusals = hive_parse(w, "{state:foul|NEST|}")
    assert refusals and "foul NEST[0.5]" in refusals[0]


def test_rule_seats_play_516s_match():
    out = {}
    for rules in ("5.16", "5.17"):
        m = Match(404, "race", {"P": "rules", "H": "rules"}, rouses=14, rules=rules)
        out[rules] = [{k: v for k, v in s.items() if k not in ("h", "hash")} for s in m.summaries]
        books_balance(m.world)
    assert out["5.16"] == out["5.17"]


def test_a_fouling_hive_against_the_rule_probe_keeps_its_books():
    m = Match(404, "race", {"P": "rules", "H": "mind"}, rouses=14, rules="5.17")
    first = True
    while not m.done:
        reply = rules_reply(m.world, "H")
        if first:
            reply += "\n{state:weighted|foul NEST[1.0]|}"
            first = False
        m.submit("H", reply)
        books_balance(m.world)
    lifts = [e for e in m.world.events if e["kind"] == "lifted" and e["rock"] == "NEST"]
    assert lifts and any(e.get("slag_t") for e in lifts)


def test_the_probe_cannot_tell_a_fouled_pile_until_it_assays_the_lift():
    """Ambi 2026-12-13 ("Gofor lean"): nothing on approach says a pile is fouled; the probe learns
    only from what comes up in its own chunk. Slag spat on the pile and slag thrown as pellets are
    both off the rock, so the survey can't see the difference; the probe's legend never names it."""
    reps = []
    for fouled in (False, True):
        w = World(404, "race", "5.17", ("P", "H"))
        site = w.hive.sites["NEST"]
        w.hive.nest.pool["slag"] -= 20 * T
        if fouled:
            site.foul += 20 * T
        else:
            site.pellets["slag"] += 20 * T
        reps.append(report(w, "P"))
    assert reps[0] == reps[1]
    assert not HIVE_WORDS.search(reps[1]) and "spit" not in reps[1].lower()

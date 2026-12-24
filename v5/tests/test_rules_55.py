"""Rules 5.5: playtest round 4's asks. The hive carries nickel home without
stripping its miners and sees its crawls' arrival times; the probe gets a
start policy per furnace (and start[fit]) and cancels one build by number.

{state:intensity|checking[0.8]|}
"""

import copy
import json

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg
from sn5.dialect import apply, parse, report
from sn5.hive import NEST
from sn5.hive_dialect import _eta
from sn5.mass import G_PER_T, total
from sn5.match import Match
from sn5.world import World
from test_properties import books_balance

T = G_PER_T


@pytest.mark.parametrize("rules", ["5.3", "5.4"])
def test_older_rules_refuse_the_55_words(rules):
    w = World(7, "race", rules)
    for line in ("F1 → start[dawn]", "furnace → start[fit]", "cancel → #1"):
        _, refusals = parse(w, line)
        assert refusals, (rules, line)


def _miners_at(w, rid, workers_t, ni_t):
    """Move workers and larder nickel from NEST to a bored rock site, books whole."""
    from sn5.hive import Site, take, BODY
    hv = w.hive
    s = hv.sites[rid] = Site(rid, bored=True)
    s.castes["worker"] = take(hv.sites[NEST].castes["worker"], workers_t * T, BODY)
    from sn5.hive import ORE
    s.pellets = take(hv.sites[NEST].pellets, 60 * T, ORE)  # a mined rock's pile, for the trip home
    need = ni_t * T
    rock = w.rocks[rid]
    g = min(need, rock.pool["ni"])
    rock.pool["ni"] -= g
    s.larder["ni"] += g
    return s


def test_a_55_carry_leaves_half_the_miners_and_takes_only_nickel():
    w = World(7, "sandbox", "5.5", seats=("H",))
    w.hive.set_weights("forage", {"M-01": 1000})
    s = _miners_at(w, "M-01", 40, 6)
    w.hive._hour(w)
    carries = [e for e in w.events if e["kind"] == "cohort_launch" and e["why"] == "carry"]
    assert carries, "6 t of Ni is past the 5 t trigger"
    assert carries[0]["workers_t"] <= 20.0 + 1e-6
    assert total(s.castes["worker"], ("fe", "ni", "ice")) >= 20 * T - T
    assert s.larder["ice"] == 0
    books_balance(w)


def test_a_55_rock_site_grazes_no_ice():
    w = World(7, "sandbox", "5.5", seats=("H",))
    w.hive.set_weights("forage", {NEST: 400, "M-01": 600})
    seen = []
    w.observer = lambda w: seen.extend(s.larder["ice"] for sid, s in w.hive.sites.items() if sid != NEST)
    w.run_hours(96)
    assert not seen or max(seen) == 0
    books_balance(w)


def test_a_crawl_eta_is_the_arrival_to_the_step():
    from sn5.seats import rules_reply
    mm = Match(7, "race", {"H": "mind"}, rules="5.5")
    while not mm.world.hive.cohorts and not mm.done:
        mm.submit("H", rules_reply(mm.world, "H"))
    w = mm.world
    k = w.hive.cohorts[0]
    said = _eta(w, k)
    assert said.startswith("arrives in "), said
    want = float(said.split()[2])
    assert said in mm.report("H")
    t0 = w.t
    while k in w.hive.cohorts:
        w.step()
    assert abs((w.t - t0) / cfg.HOUR - want) <= 0.06


def _loaded(start):
    w = World(7, "sandbox", "5.5")
    w.furnaces[0].start = start
    rock = w.rocks["M-24"]
    chunk = {"id": "X1", "rock": "M-24"}
    for k, g in (("slag", 160 * T), ("fe", 210 * T), ("ni", 30 * T)):
        g = min(g, rock.pool[k])
        rock.pool[k] -= g
        chunk[k] = g
    return w, chunk


def test_start_fit_never_heats_a_melt_into_the_shadow():
    froze = {}
    for start in ("now", "fit"):
        w, chunk = _loaded(start)
        for h in range(0, 20):  # load a fresh chunk at each hour of the orbit
            w.yard.append(dict(chunk, id=f"X{h}"))
        w.run_hours(200)
        froze[start] = sum(1 for e in w.events if e["kind"] == "froze")  # copied chunks: no books here
    assert froze["fit"] == 0 and froze["now"] >= froze["fit"]


def test_one_furnace_keeps_its_own_policy():
    w = World(7, "sandbox", "5.5")
    w.furnaces.append(copy.copy(w.furnaces[0]))
    w.furnaces[1].id = "F2"
    orders, refusals = parse(w, "furnace → start[dawn]\nF2 → start[fit]")
    assert refusals == []
    apply(w, orders)
    assert [f.start for f in w.furnaces] == ["dawn", "fit"]
    from sn5.dialect import reply_shape
    shape = reply_shape(w)
    assert "F1 → start[dawn]" in shape and "F2 → start[fit]" in shape


def test_cancel_by_number_drops_that_one_build():
    w = World(7, "sandbox", "5.5")
    for kind in ("drone", "refinery", "drone", "furnace"):
        w.queue_build(kind)
    assert "#3 drone" in report(w, "P")
    orders, refusals = parse(w, "cancel → #3, #1")
    assert refusals == []
    apply(w, orders)
    assert [b["kind"] for b in w.builds] == ["refinery", "furnace"]


def test_one_slot_and_a_queue_points_at_the_slot():
    w = World(7, "sandbox", "5.5")
    w.queue_build("drone")
    w.queue_build("refinery")
    line = next(x for x in report(w, "P").split("\n") if "builds wait in one line" in x)
    # round 22: 14 seats took "runs two at once" for today; a slot is a 36 h build at the end of the same line
    assert "h of work end to end|build → slot" in line and "waits its turn in this one: ordered now it stands in about 78 h" in line


def test_the_hive_rule_seat_wins_under_5_5():
    m = Match(404, "race", {"H": "rules"}, rules="5.5")
    assert m.world.over and m.world.over["winner"] == "H", m.summaries[-1]
    books_balance(m.world)


@settings(max_examples=8, deadline=None)
@given(seed=st.integers(0, 2**32 - 1))
def test_a_55_hive_tape_replays_bit_for_bit(seed):
    m = Match(seed, "sandbox", {"H": "rules"}, rouses=4, rules="5.5")
    again, problems = Match.replay(json.loads(json.dumps(m.to_tape())))
    assert problems == []


def test_a_repeated_number_cancels_one_build():
    w = World(7, "sandbox", "5.5")
    for kind in ("drone", "refinery", "drone", "furnace"):
        w.queue_build(kind)
    orders, _ = parse(w, "cancel → #2, #2\ncancel → #2")
    apply(w, orders)
    assert [b["kind"] for b in w.builds] == ["drone", "drone", "furnace"]


def test_the_dusk_answer_does_not_depend_on_who_asked_first():
    a, b = World(7, "sandbox", "5.5"), World(7, "sandbox", "5.5")
    a._to_dusk(0.0)
    b._to_dusk(30.0)
    assert a._to_dusk(100.0) == b._to_dusk(100.0) == World(7, "sandbox", "5.5")._to_dusk(100.0)


# -- fog, first cut: each seat reads only its own side's events

def test_fog_the_probe_never_reads_the_hives_events_nor_the_hive_the_probes():
    from sn5.dialect import report
    from sn5.hive import hive_event
    from sn5.hive_dialect import report as hive_report
    m = Match(7, "sandbox", {"P": "rules", "H": "rules"}, rouses=6)
    w = m.world
    assert any(hive_event(e) for e in w.events), "the hive should have done something by rouse 6"
    assert any(e["kind"] == "chunk_cut" for e in w.events)
    p = report(w, "P")
    for word in ("cohort", "bored", "spit", "out_of_reach", "hive_target"):
        assert word not in p, word
    since = hive_report(w).split("{branch:since")[1].split("{branch_end:since}")[0]
    for word in ("chunk_cut", "chunk_delivered", "depart", "casting"):
        assert word not in since, word

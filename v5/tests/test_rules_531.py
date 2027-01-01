"""Rules 5.31: a `gather` always gathers. Soldiers already there or on the way used to count as the gang, however few.

{state:intensity|counting_heads_at_the_door[0.7]|}
"""

import json
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg, hive_dialect
from sn5.hive import NEST, body_of, body_pellets
from sn5.mass import G_PER_T as T
from sn5.match import Match
from sn5.world import World
from test_properties import SEEDS

TAPES = Path(__file__).parents[1] / "tapes"


def camp(nest, there, rules="5.31", seed=7, workers=0, share=1000, gather=20, behind=6):
    """`there` t of soldiers walked to a home rock on a guard share; then a march for it is ordered, `nest` t at NEST."""
    w = World(seed, "race", rules, seats=("P", "H"))
    w.mode, hv = "sandbox", w.hive
    rid = next(r for r in hv.home if r not in hv.sites)
    for s in hv.sites.values():
        s.castes["worker"], s.castes["soldier"] = body_of(0), body_of(0)
    home = hv.sites[NEST]
    home.pellets = body_pellets(900 * T)
    hv.weights["forage"], hv.weights["guard"], hv.weights["brood"] = {NEST: 1000}, {rid: 1000}, {"bank": 1000}
    for d in w.ships.values():
        d.task = {"do": "hold"}
    if there:
        home.castes["soldier"] = body_of(int(there * T))
        while not hv.standing(rid):
            w.run_hours(1)
    home.castes["soldier"], home.castes["worker"] = body_of(int(nest * T)), body_of(workers * T)
    hv.weights["forage"] = {rid: 1000}
    hv.weights["guard"] = {k: g for k, g in ((rid, share), (NEST, 1000 - share)) if g}
    order(hv, rid, gather, behind)
    return w, rid, w.t


def order(hv, rid, gather, behind=6):
    hv.weights["march"] = {rid: {"gather": int(gather * T), "behind": behind, "back": 0}}


def hatch(w, t):
    for k, v in body_of(int(t * T)).items():
        w.hive.sites[NEST].castes["soldier"][k] += v


def gangs(w, rid, since, what="soldiers_t"):
    return [(e["t"], e[what]) for e in w.events if e["kind"] == "cohort_launch" and e["to"] == rid and e[what] > 0 and e["t"] >= since]


@pytest.mark.parametrize("rules, handful", [("5.30", True), ("5.31", False)])
def test_a_few_soldiers_there_are_no_gang(rules, handful):
    w, rid, t = camp(12, 6, rules)
    w.run_hours(6)
    assert bool(gangs(w, rid, t)) is handful
    hatch(w, 10)
    w.run_hours(2)
    assert handful or [round(g) for _, g in gangs(w, rid, t)] == [22]


def test_more_follow_once_the_gang_has_gone_and_a_bigger_number_calls_a_new_one():
    w, rid, t = camp(20, 6)
    w.run_hours(2)
    hatch(w, 6)
    w.run_hours(2)
    assert [round(g) for _, g in gangs(w, rid, t)] == [20, 6]
    order(w.hive, rid, 15)  # asking for less changes nothing
    hatch(w, 6)
    w.run_hours(2)
    assert len(gangs(w, rid, t)) == 3
    order(w.hive, rid, 60)  # 38 t are there or on the way
    hatch(w, 6)
    w.run_hours(4)
    assert len(gangs(w, rid, t)) == 3 and w.hive.gathering(rid) == 60 * T


def test_a_rock_already_held_by_enough_does_not_keep_its_workers_home():
    """PR 105's review, still true: nobody is missing, so there is nothing to wait for."""
    w, rid, t = camp(0, 20, workers=60)
    w.run_hours(10)
    assert 5 <= (gangs(w, rid, t, "workers_t")[0][0] - t) / cfg.HOUR <= 8


def test_workers_wait_for_the_gang_and_not_for_the_few():
    w, rid, t = camp(12, 6, workers=60)
    w.run_hours(12)
    assert not gangs(w, rid, t, "workers_t")
    hatch(w, 10)
    w.run_hours(12)
    assert gangs(w, rid, t, "workers_t")[0][0] - gangs(w, rid, t)[0][0] >= 6 * cfg.HOUR


def line(w, rid):
    return next(x for x in hive_dialect.report(w).splitlines() if x.startswith(f"&status:march|{rid}|"))


def test_a_gang_that_cannot_fill_says_why_and_how_out():
    w, rid, _ = camp(12, 6)
    said = line(w, rid)
    for bit in ("gathering 20.0 t of soldiers to leave together, and no soldier leaves for", "6.0 t there already, not counted",
                "the most is 12.0 t at NEST", "with none being bred, so it never leaves", "gather 12 t, which could leave at once",
                f"leave {rid} out of the march state"):
        assert bit in said, (bit, said)
    assert "bigger share" not in said  # it has the whole guard already
    w, rid, _ = camp(30, 0, share=300)
    w.hive.weights["brood"] = {"soldier": 1000}
    assert "guard wants 9.0 t more there" in line(w, rid) and "a bigger share of guard" in line(w, rid) and "never" not in line(w, rid)
    w.hive.weights["guard"] = {NEST: 1000}
    assert "guard sends nobody there, so it never leaves" in line(w, rid)


@pytest.mark.parametrize("nest", [30, 12])
@pytest.mark.parametrize("hold", [True, False])
def test_a_hold_or_an_empty_pile_is_named_and_nothing_is_said_to_leave_at_once(nest, hold):
    """Review of PR 123: a smaller gang was offered as one that could leave, from a NEST that was shut."""
    w, rid, t = camp(nest, 6)
    if hold:
        w.hive.weights["hold"] = {NEST: 99}
    else:
        w.hive.sites[NEST].pellets = body_pellets(0)
    w.run_hours(1)
    said = line(w, rid)
    assert ("a hold keeps those at NEST there" if hold else "NEST has too few pellets for the way") in said
    assert "at once" not in said and "within the hour" not in said and not gangs(w, rid, t)


def dead(w, rid):
    if rid in w.hive.sites:
        w.hive.sites[rid].castes["soldier"] = body_of(0)
    w.hive.cohorts = [k for k in w.hive.cohorts if k.dest != rid]


def test_asking_for_more_after_the_gang_is_dead_keeps_the_workers_home_too():
    w, rid, t = camp(20, 0, workers=60, behind=40)
    w.run_hours(2)
    dead(w, rid)
    w.run_hours(1)
    assert rid in w.hive.sent and rid not in w.hive.gone
    order(w.hive, rid, 60, 40)
    w.run_hours(48)
    assert not gangs(w, rid, t, "workers_t") and "its workers wait for the gang" in line(w, rid)


def test_a_straggler_does_not_keep_a_dead_gang():
    w, rid, t = camp(20, 0)
    while not w.hive.standing(rid):
        w.run_hours(1)
    hatch(w, 6)
    w.run_hours(2)
    assert len(gangs(w, rid, t)) == 2
    w.hive.sites[rid].castes["soldier"] = body_of(0)
    hatch(w, 6)
    w.run_hours(2)
    assert len(gangs(w, rid, t)) == 2 and w.hive.gathering(rid) == 20 * T


def test_a_straggler_does_not_open_the_way_for_workers():
    """Review of PR 123, second round."""
    w, rid, t = camp(20, 0, workers=60, behind=1)
    while not w.hive.standing(rid) or not gangs(w, rid, t, "workers_t"):
        w.run_hours(1)
    hatch(w, 6)
    w.run_hours(1)
    assert len(gangs(w, rid, t)) == 2
    w.hive.sites[rid].castes["soldier"] = body_of(0)
    w.hive.sites[NEST].castes["worker"] = body_of(60 * T)
    w.run_hours(1)
    seen = len(gangs(w, rid, t, "workers_t"))
    w.run_hours(40)
    assert w.hive.standing(rid) and w.hive.gathering(rid) and len(gangs(w, rid, t, "workers_t")) == seen


def test_the_number_to_beat_is_the_last_gangs():
    w, rid, t = camp(20, 0, workers=60, behind=40)
    while not w.hive.standing(rid):
        w.run_hours(1)
    w.hive.sites[rid].castes["soldier"] = body_of(0)
    w.run_hours(1)
    order(w.hive, rid, 10, 40)
    hatch(w, 10)
    w.run_hours(1)
    assert w.hive.gone == {rid: 10 * T}
    order(w.hive, rid, 15, 40)
    w.run_hours(1)
    assert w.hive.gathering(rid) == 15 * T


def test_soldiers_walking_to_a_rock_nobody_guards_any_more_still_count():
    w, rid, t = camp(0, 0)
    other = next(r for r in w.hive.home if r != rid)
    w.hive.weights["guard"], w.hive.weights["march"] = {other: 1000}, {}
    hatch(w, 25)
    w.run_hours(2)
    assert w.hive.inbound("soldier", other)
    w.hive.weights["guard"] = {rid: 1000}
    order(w.hive, rid, 20)
    w.hive.sites.get(other) and setattr(w.hive.sites[other], "pellets", body_pellets(500 * T))
    w.run_hours(1)
    assert "never" not in line(w, rid) and "you have enough in all" in line(w, rid)


def test_the_number_offered_for_a_rock_with_a_rig_is_more_than_who_is_there():
    w, rid, _ = camp(5, 6)
    w.hive.weights["march"] = {}
    w.fog["H"]["felt"].append({"kind": "rig", "rock": rid, "first_h": 0, "last_h": w.t / cfg.HOUR, "hours": 1})
    said = hive_dialect._piecemeal(w)[0]
    assert f"{rid} gather N t" in said and "more than 6.0 t" in said


@settings(max_examples=40)
@given(seed=SEEDS, nest=st.integers(0, 40), there=st.sampled_from([0, 6, 12]), share=st.integers(200, 1000), gather=st.integers(5, 50))
def test_the_ways_out_are_true(seed, nest, there, share, gather):
    """What the report says would let the gang go, lets it go; and until then nobody goes."""
    w, rid, t = camp(nest, there, seed=seed, share=share, gather=gather)
    w.run_hours(1)
    if not w.hive.gathering(rid):
        return
    assert not gangs(w, rid, t)
    said = line(w, rid)
    army = w.hive.caste_total("soldier")
    if "could leave at once" in said:
        order(w.hive, rid, int(said.split("or change it: gather ")[1].split(" t")[0]))
        w.run_hours(2)
        assert gangs(w, rid, t)
    elif (need := hive_dialect._gang_army(w.hive, rid, gather * T)) is not None:
        hatch(w, (need - army) / T - 1)
        w.run_hours(1)
        assert not gangs(w, rid, t)
        hatch(w, 2)
        w.run_hours(30)  # some may still be walking home
        assert gangs(w, rid, t)[0][1] >= gather - 1e-3


@settings(max_examples=40)
@given(seed=SEEDS, nest=st.integers(0, 40), away=st.integers(0, 30), share=st.integers(100, 1000), still=st.integers(0, 400), gather=st.integers(5, 40))
def test_never_means_never(seed, nest, away, share, still, gather):
    """Some of the army stands on another rock, or walks there, which guard may want less of by now."""
    w, rid, _ = camp(0, 0, seed=seed)
    other = next(r for r in w.hive.home if r != rid)
    w.hive.weights["guard"], w.hive.weights["march"] = {other: 1000}, {}
    hatch(w, away)
    w.run_hours(2)
    hatch(w, nest)
    w.hive.weights["guard"] = {k: g for k, g in ((rid, share), (other, still), (NEST, 1000 - share)) if g}
    order(w.hive, rid, gather)
    t = w.t
    w.run_hours(1)
    never = w.hive.gathering(rid) and "never leaves" in line(w, rid)
    w.run_hours(40)
    assert not (never and gangs(w, rid, t))


@settings(max_examples=40)
@given(seed=SEEDS, nest=st.integers(0, 30), there=st.sampled_from([0, 6, 12]), gather=st.integers(5, 50),
       hours=st.lists(st.tuples(st.integers(1, 9), st.integers(0, 12)), max_size=8))
def test_nobody_leaves_before_the_gang(seed, nest, there, gather, hours):
    w, rid, t = camp(nest, there, seed=seed, gather=gather)
    for h, more in hours:
        enough = w.hive.standing(rid) + w.hive.inbound("soldier", rid) >= gather * T
        seen = len(gangs(w, rid, t))
        w.run_hours(h)
        if not seen and not enough and gangs(w, rid, t):
            assert gangs(w, rid, t)[0][1] >= gather - 1e-3
        hatch(w, more)


def test_taped_gangs_that_went_in_handfuls():
    """Tape 522: 34 t wanted with 5.7 t standing there went as six handfuls."""
    for n, rid in ((521, "M-01"), (522, "M-20")):
        tape = json.loads(next(TAPES.glob(f"{n}-*.json")).read_text())
        m, problems = Match.replay(tape)
        assert not problems and m.world.hive.gone is None and "gone" not in m.world.hive.to_json()

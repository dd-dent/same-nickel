"""Rules 5.22: the hive's opening (the holiday league, 2026-12: 202 matches, hive 13).

{state:intensity|checking[0.8]|} NEST rides with a cluster of rocks instead of a rail of its own,
and the two richest rocks there start with a camp of workers on them. Nothing else moves: the
field, the oddity, NEST's own rock and every rule after h0 are 5.21's.
"""

import math

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg
from sn5.hive import NEST, gap_to
from sn5.hive_dialect import parse, report, rules_reply
from sn5.mass import G_PER_T
from sn5.match import Match
from sn5.world import World
from test_hive import hive_reply
from test_properties import SEEDS, books_balance

T = G_PER_T
H = cfg.BY_RULES["5.22"]["HIVE"]


def _world(seed, rules="5.22", seats=("P", "H")):
    return World(seed, "race", rules, seats=seats)


def _off(w, c):
    d = (w.rocks[c[0]].rail.phase0 - math.pi) % math.tau
    return min(d, math.tau - d)


@given(seed=SEEDS)
def test_only_nests_place_and_the_camps_are_new(seed):
    a, b = _world(seed, "5.21"), _world(seed)
    assert [r.to_json() for r in a.rocks.values()] == [r.to_json() for r in b.rocks.values()]
    assert a.hive.nest.pool == b.hive.nest.pool
    assert a.hive.sites[NEST].to_json() == b.hive.sites[NEST].to_json()
    assert a.mass_total() + 2 * (H["camp_worker"] + H["camp_pellets"]) == b.mass_total()


@given(seed=SEEDS)
def test_nest_rides_with_the_cluster_nearest_to_opposite_ring(seed):
    w = _world(seed)
    ids = sorted(r for r in w.rocks if r != cfg.ODD_ID)
    clusters = [ids[i:i + 4] for i in range(0, 24, 4)]
    home = w.hive.home
    assert home in clusters and _off(w, home) == min(_off(w, c) for c in clusters)
    mid = sum(w.rocks[r].rail.radius for r in home) / 4
    assert abs(w.hive.nest.rail.radius - mid) <= H["home_dr"] + 1.0
    # a short crawl off, never on top of a rock: the cluster itself spans 0.01 rad each way
    for r in home:
        assert H["home_gap"][0] - 0.021 <= abs(gap_to(w, NEST, r)) <= H["home_gap"][1] + 0.021


@given(seed=SEEDS)
def test_the_camps_are_open_on_the_two_richest_rocks_of_home(seed):
    w = _world(seed)
    grade = {r: w.rocks[r].metal * w.rocks[r].ni for r in w.hive.home}
    camps = set(w.hive.sites) - {NEST}
    assert len(camps) == 2 and min(grade[r] for r in camps) >= max(g for r, g in grade.items() if r not in camps)
    for r in camps:
        s = w.hive.sites[r]
        assert s.bored and s.grams("worker") == H["camp_worker"] and s.grams("soldier") == 0
    # the split that stands is the split on the ground, so nobody walks until a seat says so
    assert w.hive.weights["forage"] == {NEST: 600} | {r: 200 for r in camps}
    w.run_hours(2)
    assert not w.hive.cohorts
    for r in camps:
        assert w.hive.sites[r].larder["ni"] > 0  # the camps ate from the first hour
    books_balance(w)


@given(seed=SEEDS)
def test_a_probe_alone_plays_5_21_exactly(seed):
    a, b = _world(seed, "5.21", ("P",)), _world(seed, seats=("P",))
    a.run_hours(3)
    b.run_hours(3)
    assert a.to_json() | {"rules": ""} == b.to_json() | {"rules": ""}


@settings(max_examples=10)
@given(data=st.data(), seed=SEEDS)
def test_any_hive_orders_keep_the_books_and_replay_bit_for_bit(data, seed):
    m = Match(seed, "race", {"P": "rules", "H": "mind"}, rouses=2)
    while not m.done:
        text = data.draw(hive_reply(m.world))
        m.submit("H", text if not parse(m.world, text)[1] else rules_reply(m.world))
        books_balance(m.world)
    again, problems = Match.replay(m.to_tape())
    assert problems == [] and again.world.to_json() == m.world.to_json()


def test_the_first_carry_comes_home_days_sooner():
    """What the change is for: a full load off a rock reaches NEST inside four days, unprompted; under 5.21 none does."""
    for seed in (7, 404, 2049):
        for rules, came in (("5.22", True), ("5.21", False)):
            w = _world(seed, rules, seats=("H",))
            w.run_hours(96)
            home = [e for e in w.events if e["kind"] == "cohort_arrive" and e["at"] == NEST and e["cargo_t"] >= 5.0]
            assert bool(home) is came, (seed, rules)


def test_the_report_marks_a_home_rock_that_is_gone():
    w = _world(7)
    w.rocks[w.hive.home[0]].pool = dict.fromkeys(w.rocks[w.hive.home[0]].pool, 0)
    assert f"NEST rides with {w.hive.home[0]} (spent), " in report(w)


def test_the_rule_seat_keeps_both_camps():
    for seed in (7, 23, 404):
        w = _world(seed)
        camps = [sid for sid, s in w.hive.sites.items() if sid != NEST and s.grams("worker") > 0]
        assert len(camps) == 2
        assert all(f"forage {c}[" in rules_reply(w) for c in camps)


def test_the_report_names_home_and_older_rules_do_not():
    w = _world(7)
    line = next(ln for ln in report(w).split("\n") if ln.startswith("legend: NEST rides with"))
    assert all(r in line for r in w.hive.home)
    assert "NEST rides with" not in report(_world(7, "5.21"))
    assert "NEST" not in Match(7, "race", {"P": "mind", "H": "mind"}).report("P")

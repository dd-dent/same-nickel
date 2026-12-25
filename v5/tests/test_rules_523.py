"""Rules 5.23: the hive's home rocks are the rich family (the fight plan's first step).

{state:intensity|prospecting[0.7]|} Same draws, same places, same masses: only the grades of the
four rocks NEST rides with land in a richer band. A probe alone flies 5.22's field.
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg
from sn5.hive import NEST
from sn5.hive_dialect import parse, report, rules_reply
from sn5.mass import G_PER_T
from sn5.match import Match
from sn5.world import World
from test_hive import hive_reply
from test_properties import SEEDS, books_balance

H = cfg.BY_RULES["5.23"]["HIVE"]


def _world(seed, rules="5.23", seats=("P", "H")):
    return World(seed, "race", rules, seats=seats)


@given(seed=SEEDS)
def test_only_the_home_rocks_grades_are_new(seed):
    a, b = _world(seed, "5.22"), _world(seed)
    assert a.hive.home == b.hive.home and a.hive.nest.to_json() == b.hive.nest.to_json()
    for rid, was in a.rocks.items():
        now = b.rocks[rid]
        if rid not in b.hive.home:
            assert now.to_json() == was.to_json()
            continue
        assert now.mass == was.mass and now.rail.to_json() == was.rail.to_json()
        assert H["home_metal"][0] <= now.metal <= H["home_metal"][1]
        assert H["home_ni"][0] <= now.ni <= H["home_ni"][1]
        assert now.metal > was.metal and now.ni > was.ni and now.pool["ni"] > was.pool["ni"]
    books_balance(b)


@given(seed=SEEDS)
def test_the_lift_keeps_the_order_of_each_grade(seed):
    a, b = _world(seed, "5.22"), _world(seed)
    for g in ("metal", "ni"):
        assert (sorted(a.hive.home, key=lambda r: getattr(a.rocks[r], g))
                == sorted(b.hive.home, key=lambda r: getattr(b.rocks[r], g)))


@given(seed=SEEDS)
def test_the_camps_still_open_on_the_two_richest(seed):
    w = _world(seed)
    grade = {r: w.rocks[r].metal * w.rocks[r].ni for r in w.hive.home}
    camps = set(w.hive.sites) - {NEST}
    assert len(camps) == 2 and min(grade[r] for r in camps) >= max(g for r, g in grade.items() if r not in camps)


@given(seed=SEEDS)
def test_a_probe_alone_plays_5_22_exactly(seed):
    a, b = _world(seed, "5.22", ("P",)), _world(seed, seats=("P",))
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


def test_both_seats_can_read_the_new_grades():
    w = _world(7)
    assert "one family and richer than most" in report(w)
    assert "one family and richer than most" not in report(_world(7, "5.22"))
    m = Match(7, "race", {"P": "mind", "H": "mind"})
    assert "family" not in m.report("P")  # the probe reads grades, not reasons
    assert all(w.rocks[r].mass >= 3000 * G_PER_T for r in w.hive.home)

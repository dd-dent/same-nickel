"""Rules 5.4: the probe mines its fuel. The torch's deuterium is booked per
burn in whole grams, its mass defect leaves the books exactly, and columns
in the ring send D up to RING.

{state:intensity|checking[0.8]|} The D books join the gram books in
`books_balance`, so every Hypothesis property checks them too.
"""

import json

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg, flight
from sn5.match import Match
from sn5.system import Rail
from sn5.world import Ship, World
from test_properties import books_balance

@pytest.mark.parametrize("rules", ["5.0", "5.1", "5.2", "5.3"])
def test_older_rules_grow_no_fuel(rules):
    w = World(7, "race", rules)
    j = w.to_json()
    assert "columns" not in j and "d" not in j["stock"] and "d_sieved" not in j["ledger"]
    assert all("fuel" not in s for s in j["ships"])
    m = Match(7, "race", {"P": "rules"}, rouses=2, rules=rules)
    assert all(s.fuel is None for s in m.world.ships.values())


def test_a_full_thrust_hour_costs_what_the_physics_says():
    grams_ice = cfg.DRONE["thrust"] / cfg.DRONE["ve"] * 3600 * 1000
    assert abs(grams_ice * cfg.D_PER_ICE_G / 1000 - 43.8) < 0.1  # kg of D, catalysed D-D


def _flyer(fuel):
    s = Ship("D9")
    s.prop, s.fuel = s.tank, fuel
    s.at = None
    src, dst = Rail(cfg.STATION_R, 0.0), Rail(110e6, 1.0)
    s.x, s.y, s.vx, s.vy = src.state(0.0)
    s.dest = "M-01"
    return s, dst


def test_each_burn_pays_d_and_the_defect_telescopes():
    s, dst = _flyer(cfg.D_TANK)
    t, ice0 = 0.0, s.prop
    for _ in range(360):
        flight.step(s, dst, t, cfg.DT, heavy_aware=True)
        t += cfg.DT
    burned_ice = ice0 - s.prop
    assert s.d_burned == cfg.D_TANK - s.fuel > 0
    assert abs(s.d_burned - burned_ice * cfg.D_PER_ICE_G) <= 360  # at most half a gram a step off
    # ice thrown + D burned - defect = exhaust, to the gram
    assert s.exhaust == burned_ice + s.d_burned - s.defect
    assert s.defect == s.d_burned * cfg.D_DEFECT_PER_10K // 10_000


def test_a_drone_out_of_d_goes_ballistic_and_says_so():
    w = World(7, "sandbox", "5.4")
    d1 = w.ships["D1"]
    w.stock["d"] += d1.fuel - 300  # leave it 300 g aboard; the rest waits at RING
    d1.fuel = 300
    w.set_task("D1", {"do": "haul", "rock": "M-05"})
    w._depart(d1, "M-05", w.t)  # by hand: the RING gate would hold it for its reserve
    w.run_hours(2)
    assert d1.fuel == 0 and d1.dry_fuel and d1.at is None
    assert any(e["kind"] == "fuel_dry" for e in w.events)
    assert d1.thrust_a == (0.0, 0.0)
    books_balance(w)


def test_a_drone_waits_at_ring_for_its_reserve_of_d():
    w = World(7, "sandbox", "5.4")
    d1 = w.ships["D1"]
    w.stock["d"] += d1.fuel - (cfg.D_RESERVE - 1)
    d1.fuel = cfg.D_RESERVE - 1
    w.stock["d"], spare = 0, w.stock["d"]
    w.set_task("D1", {"do": "haul", "rock": "M-05"})
    w.run_hours(2)
    assert d1.at == "RING"
    w.stock["d"] = spare
    w.run_hours(1)
    assert d1.at is None or d1.at == "M-05"


def test_a_column_sends_up_its_rate_to_the_gram():
    w = World(7, "sandbox", "5.4")
    w.columns.append({"id": "DC1", "steps": 0, "made": 0})
    d0 = w.stock["d"]
    w.run_hours(4)
    assert w.stock["d"] - d0 == 4 * cfg.COLUMN_G_PER_H
    assert w.ledger["d_sieved"] == 4 * cfg.COLUMN_G_PER_H
    books_balance(w)


def test_a_new_drone_rolls_out_dry():
    w = World(7, "sandbox", "5.4")
    for rid in sorted(w.rocks)[12:]:
        for k, need in (("ni", 20 * cfg.G_PER_T), ("fe", 40 * cfg.G_PER_T)):
            g = min(need, w.rocks[rid].pool[k])
            w.rocks[rid].pool[k] -= g
            w.stock[k] += g
    w.queue_build("drone")
    w.run_hours(19)
    assert w.ships["D2"].fuel is not None
    books_balance(w)


def test_the_rule_seat_still_finishes_a_race():
    m = Match(2026, "race", {"P": "rules"}, rules="5.4")
    assert m.done and m.world.over and m.world.over["winner"] == "P", m.summaries[-1]
    assert m.world.columns
    books_balance(m.world)


def test_the_report_names_the_fuel():
    m = Match(7, "race", {"P": "mind"}, rouses=2)
    text = m.report("P")
    assert "&status:deuterium|" in text and "D 400/400 kg" in text and "|column>" in text


@settings(max_examples=10, deadline=None)
@given(seed=st.integers(0, 2**32 - 1))
def test_a_54_rules_tape_replays_bit_for_bit(seed):
    m = Match(seed, "sandbox", {"P": "rules"}, rouses=3, rules="5.4")
    again, problems = Match.replay(json.loads(json.dumps(m.to_tape())))
    assert problems == []


def test_small_burns_pay_their_d_in_the_end():
    s, dst = _flyer(cfg.D_TANK)
    s.ice_torched, total = 0, 0
    from sn5.flight import _burn
    for _ in range(50):  # 50 burns of ~60 g of ice: each owes ~0.35 g of D
        m = (s.dry + s.prop) / 1000.0
        a = 60 / 1000.0 / cfg.DT * s.ve / m
        _burn(s, a, 0.0, 1e9, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0, cfg.DT, m, 1e9, 0.0)
    assert s.d_burned == int(s.ice_torched * cfg.D_PER_ICE_G) > 0


def test_a_fleet_short_of_d_with_no_column_is_warned():
    w = World(7, "sandbox", "5.4")
    w.ships["D1"].fuel, w.stock["d"] = 0, 100_000  # the books don't matter here
    from sn5.dialect import report
    assert "no column|" in report(w, "P")

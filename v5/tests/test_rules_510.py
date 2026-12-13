"""Rules 5.10: crew pressure. Shifts wear, stand-downs mend, and a crew worn far
enough won't fly.

{state:intensity|checking[0.8]|} Round 5 found no crew below 750 in six matches;
morale needed a pressure a sensible seat meets.
"""

import collections

import pytest

from sn5 import cfg
from sn5.dialect import CREW, parse, apply, report
from sn5.match import Match
from sn5.world import HOME, World
from test_properties import books_balance


def w10():
    return World(7, "race", "5.10")


def mo(w):
    return w.k("MORALE")


# -- the gate

def test_59_has_no_shifts_and_no_rest_verb():
    w = World(7, "race", "5.9")
    assert "shift" not in w.to_json()["ships"][0]
    _, refusals = parse(w, "D1 → rest")
    assert refusals and "or rest" not in refusals[-1]
    assert "stand_h" not in w.k("MORALE")


def test_510_crews_start_a_shift():
    w = w10()
    d1 = w.ships["D1"]
    assert d1.shift == 0.0 and d1.stood == 0 and d1.out is False
    assert w.to_json()["ships"][0]["shift"] == 0.0


# -- shifts

def test_a_long_shift_wears_by_the_hour_with_one_grievance():
    w = w10()
    d1 = w.ships["D1"]
    apply(w, parse(w, "D1 → haul M-14")[0])  # a far rock: a long time away from RING
    hours = mo(w)["shift_h"] + 5
    w.run_hours(hours)
    long = [e for e in w.events if e["kind"] == "grievance" and e["why"] == "long shift"]
    assert len(long) == 1
    assert d1.morale < 1000


def test_a_quick_refuel_is_no_stand_down_but_six_hours_docked_is():
    w = w10()
    d1 = w.ships["D1"]
    w.t = 30 * cfg.HOUR
    for _ in range(int(2 * cfg.HOUR / cfg.DT)):
        w._ship(d1, w.t, cfg.DT)
        w.t += cfg.DT
    assert d1.shift == 0.0
    for _ in range(int(4 * cfg.HOUR / cfg.DT)):
        w._ship(d1, w.t, cfg.DT)
        w.t += cfg.DT
    assert d1.shift == pytest.approx(36 * cfg.HOUR)
    assert any(e["kind"] == "stood_down" for e in w.events)


def test_rest_flies_home_stands_down_and_takes_up_the_order():
    w = w10()
    d1 = w.ships["D1"]
    apply(w, parse(w, "D1 → haul M-03")[0])
    w.run_hours(3)
    assert d1.at != HOME  # out working when the rest order comes
    orders, refusals = parse(w, "D1 → rest")
    assert refusals == []
    apply(w, orders)
    assert d1.task == {"do": "rest", "then": {"do": "haul", "rock": "M-03"}}
    w.run_hours(40)
    assert any(e["kind"] == "stood_down" for e in w.events)
    assert d1.task["do"] == "haul"
    books_balance(w)


def test_the_report_counts_the_shift_and_the_stand_down():
    w = w10()
    d1 = w.ships["D1"]
    d1.stood = int(2.5 * cfg.HOUR / cfg.DT)
    line = next(l for l in report(w, "P").splitlines() if l.startswith("&status:D1"))
    assert "standing down 2.5 of 6 h" in line
    d1.at, d1.dest = None, "M-03"
    w.t = 40 * cfg.HOUR
    line = next(l for l in report(w, "P").splitlines() if l.startswith("&status:D1"))
    assert "on shift 40 h (since h0), past 48 h it wears them" in line  # round 20: when the shift began


# -- refusals

def test_a_crew_worn_enough_wont_fly_until_rested():
    w = w10()
    d1 = w.ships["D1"]
    w._gripe(d1, "dry drift", 1000 - 100)
    apply(w, parse(w, "D1 → haul M-03")[0])
    w.step()
    assert d1.at == HOME and d1.out
    assert "crew won't fly" in next(l for l in report(w, "P").splitlines() if l.startswith("&status:D1"))
    w.run_hours(10)
    kinds = [e["kind"] for e in w.events if e["kind"] in ("refusal", "refusal_over", "depart")]
    assert kinds[:3] == ["refusal", "refusal_over", "depart"]
    assert not d1.out


def test_the_probe_reads_none_of_the_crews_events():
    w = w10()
    d1 = w.ships["D1"]
    w._gripe(d1, "dry drift", 900)
    apply(w, parse(w, "D1 → haul M-03")[0])
    w.run_hours(8)
    since = report(w, "P").split("{branch:since")[1]
    for k in CREW:
        assert k not in since, k


# -- play

def test_a_rule_seat_that_stands_crews_down_never_slows():
    m = Match(7, "race", {"P": "rules"}, rouses=40, rules="5.10")
    kinds = collections.Counter(e["kind"] for e in m.world.events)
    assert m.world.over and kinds["stood_down"] >= 5
    assert kinds["slowdown"] == 0 and kinds["refusal"] == 0
    books_balance(m.world)


def test_a_seat_that_never_rests_meets_slowdowns_and_refusals():
    from sn5.seats import rules_reply
    m = Match(7, "race", {"P": "mind"}, rouses=40, rules="5.10")
    while not m.done:
        m.submit("P", "\n".join(l for l in rules_reply(m.world, "P").splitlines() if "→ rest" not in l))
    kinds = collections.Counter(e["kind"] for e in m.world.events)
    assert kinds["slowdown"] > 0 and kinds["refusal"] > 0


# -- review (cross-tier, 5.10)

def test_a_tug_cannot_be_rested_and_a_crewless_rest_ends_at_once():
    from test_rules_58 import with_tug
    w = with_tug()
    w.rules = "5.10"
    _, refusals = parse(w, "T1 → rest")
    assert refusals and "no crew" in refusals[-1]
    t1 = w.ships["T1"]
    t1.task = {"do": "rest", "then": {"do": "hold"}}
    t1.at = HOME
    w._ship(t1, w.t, cfg.DT)
    assert t1.task == {"do": "hold"}


def test_a_refusal_lifts_while_resting_on_any_order():
    w = w10()
    d1 = w.ships["D1"]
    w._gripe(d1, "dry drift", 900)
    apply(w, parse(w, "D1 → haul M-03")[0])
    w.step()
    assert d1.out
    apply(w, parse(w, "D1 → hold")[0])
    w.run_hours(9)
    assert not d1.out and "crew won't fly" not in report(w, "P")


def test_long_shift_is_said_once_even_across_a_short_dock():
    w = w10()
    d1 = w.ships["D1"]
    h = mo(w)["shift_h"]
    d1.at = HOME
    w.t = (h + 1) * cfg.HOUR  # docked as the shift runs long: no wear, nothing said
    w._ship(d1, w.t, cfg.DT)
    d1.at, d1.dest = None, "M-03"
    w.t = (h + 2) * cfg.HOUR
    d1.x, d1.y = 1e9, 0.0  # far out, not arriving this step
    w._ship(d1, w.t, cfg.DT)
    w.t = (h + 3) * cfg.HOUR
    w._ship(d1, w.t, cfg.DT)
    said = [e for e in w.events if e["kind"] == "grievance" and e["why"] == "long shift"]
    assert len(said) == 1

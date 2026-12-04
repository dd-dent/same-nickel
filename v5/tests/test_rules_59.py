"""Rules 5.9, first slice: drone crews keep score, and the foreman rounds up.

{state:intensity|checking[0.8]|} Morale moves only on things that happened to a
crew: a dry drift, a crawl past a day, a rock stripped under the saw. Rest at
RING and a chunk home lift it. A sore crew cuts slower. The probe hears only
the foreman, who sees a crew when it docks and says it's fine.
"""

import json

import pytest

from sn5 import cfg
from sn5.dialect import CREW, foreman_words, report
from sn5.match import Match
from sn5.world import HOME, World
from test_properties import books_balance

MO = cfg.MORALE


def crews(seed=7, rules="5.9"):
    return World(seed, "race", rules)


# -- the gate

@pytest.mark.parametrize("rules", ["5.7", "5.8"])
def test_older_rules_have_no_crews(rules):
    w = crews(rules=rules)
    assert all("morale" not in s for s in w.to_json()["ships"])
    assert all(s.pace == 4 for s in w.ships.values())
    assert "foreman" not in report(w, "P")


def test_every_new_drone_has_a_crew_in_good_heart():
    w = crews()
    (d1,) = w.ships.values()
    assert d1.morale == MO["max"] and d1.heard == [MO["max"], 0]
    assert w.to_json()["ships"][0]["morale"] == MO["max"]


# -- grievances

def test_a_dry_drift_is_a_grievance():
    w = crews()
    d1 = w.ships["D1"]
    w.set_task("D1", {"do": "haul", "rock": "M-03"})
    while d1.at is not None:
        w.step()
    d1.exhaust += d1.prop  # as if burned already; the books still close
    d1.prop = 0
    w.step()
    (e,) = [e for e in w.events if e["kind"] == "grievance"]
    assert e["why"] == "dry drift" and d1.morale == MO["max"] - MO["dry"]
    books_balance(w)


def test_a_long_crawl_costs_by_the_hour_and_is_capped():
    w = crews()
    d1 = w.ships["D1"]
    for hours, cost in ((20, 0), (30, 6 * MO["crawl_per_h"]), (90, MO["crawl_cap"])):
        d1.morale, d1.at, d1.dest = MO["max"], None, HOME
        d1.leg_start = w.t - hours * cfg.HOUR
        x, y, vx, vy = w.body(HOME).state(w.t)
        d1.x, d1.y, d1.vx, d1.vy = x, y, vx, vy  # on top of RING: arrives this step
        w._ship(d1, w.t, cfg.DT)
        assert d1.at == HOME
        assert d1.morale == MO["max"] - cost, hours


def test_stripping_a_rock_is_a_grievance():
    w = crews()
    d1 = w.ships["D1"]
    rock = w.rocks["M-03"]
    for k in rock.pool:  # leave a crumb: the next cut strips it
        rock.pool[k] = 0
    rock.pool["slag"] = 1000
    d1.at = "M-03"
    w.set_task("D1", {"do": "haul", "rock": "M-03"})
    w._ship(d1, w.t, cfg.DT)
    assert any(e["kind"] == "grievance" and e["why"] == "stripped rock" for e in w.events)
    assert d1.morale == MO["max"] - MO["strip"]


def test_rest_at_ring_lifts_a_crew_and_the_foreman_hears_it_rounded_up():
    w = crews()
    d1 = w.ships["D1"]
    d1.morale = 300
    w.run_hours(2)
    assert d1.morale == 300 + 2 * MO["rest_per_h"]
    assert d1.heard == [d1.morale + MO["shade"], 1]  # the last step began in hour 1


def test_a_short_dock_still_meets_the_foreman_and_rest_counts_dwell():
    w = crews()
    d1 = w.ships["D1"]
    w.t = 10 * cfg.HOUR + 300.0  # docked mid-hour, for forty minutes
    d1.morale, d1.heard = 550, [1000, 0]
    for _ in range(240):
        w._ship(d1, w.t, cfg.DT)
        w.t += cfg.DT
    assert d1.heard == [550 + MO["shade"], 10] and d1.morale == 550
    for _ in range(120):
        w._ship(d1, w.t, cfg.DT)
        w.t += cfg.DT
    assert d1.morale == 550 + MO["rest_per_h"]  # a full hour docked, across the boundary


def test_running_out_of_ice_and_d_on_one_leg_is_one_drift():
    w = crews()
    d1 = w.ships["D1"]
    w.set_task("D1", {"do": "haul", "rock": "M-03"})
    while d1.at is not None:
        w.step()
    d1.prop, d1.fuel = 0, 0  # a crew-only check; the books are not asked
    w.step()
    assert [e["why"] for e in w.events if e["kind"] == "grievance"] == ["dry drift"]
    assert d1.morale == MO["max"] - MO["dry"]


def test_a_tug_has_no_crew():
    from sn5.world import Ship
    w = crews()
    t1 = Ship("T1", "tug")
    w._crew(t1)
    assert t1.morale is None and t1.pace == 4 and "morale" not in t1.to_json()


# -- slowdowns

@pytest.mark.parametrize("morale, pace", [(1000, 4), (MO["slow_at"], 4), (MO["slow_at"] - 1, 2),
                                           (MO["slow_at"] // 2, 2), (MO["slow_at"] // 2 - 1, 1), (0, 1)])
def test_a_sore_crew_cuts_slower(morale, pace):
    w = crews()
    d1 = w.ships["D1"]
    d1.morale, d1.at = morale, "M-03"
    w.set_task("D1", {"do": "haul", "rock": "M-03"})
    w._ship(d1, w.t, cfg.DT)  # opens the cut
    got = sum(d1.cutting.values())
    assert d1.pace == pace and got == d1.cut_step * pace // 4


def test_a_change_of_pace_is_an_event_the_probe_never_reads():
    w = crews()
    d1 = w.ships["D1"]
    w._gripe(d1, "dry drift", MO["dry"])
    w._gripe(d1, "dry drift", MO["dry"])  # 500: half pace
    w._gripe(d1, "home with a chunk", -200)  # 700: back to work
    kinds = [e["kind"] for e in w.events]
    assert kinds == ["grievance", "grievance", "slowdown", "back_to_work"]
    text = report(w, "P")
    for word in CREW | {"dry drift", "morale", "pace"}:
        assert word not in text.split("{branch:since")[1], word


# -- the foreman

def test_the_foreman_shades_and_goes_stale():
    w = crews()
    d1 = w.ships["D1"]
    d1.morale = 450  # half pace, in truth
    d1.heard = [450 + MO["shade"], 0]
    assert foreman_words(w, d1) == "crew sore, still working"
    w.t = 30 * cfg.HOUR
    assert foreman_words(w, d1).endswith("as of 30 h ago")
    d1.heard = [100 + MO["shade"], 30]
    assert foreman_words(w, d1) == "crew slow on the saw"


def test_the_foreman_only_hears_at_ring():
    w = crews()
    d1 = w.ships["D1"]
    far = max(w.rocks, key=lambda r: w.dist(w.rocks[r].rail.pos(0.0), w.station.pos(0.0)))
    w.set_task("D1", {"do": "haul", "rock": far})
    while d1.at is not None:
        w.step()
    heard = list(d1.heard)
    d1.morale = 100
    w.run_hours(2)
    assert d1.at is None and d1.heard == heard


# -- whole matches

def test_a_rule_seat_match_terminates_and_balances():
    m = Match(7, "race", {"P": "rules"}, rouses=40, rules="5.9")
    assert m.world.over
    books_balance(m.world)


def test_a_crew_world_is_deterministic():
    a, b = Match(7, "race", {"P": "rules"}, rouses=6, rules="5.9"), Match(7, "race", {"P": "rules"}, rouses=6, rules="5.9")
    assert json.dumps(a.world.to_json()) == json.dumps(b.world.to_json())

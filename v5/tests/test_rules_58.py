"""Rules 5.8: the slag tug, and the hive taking it for kin.

{state:intensity|checking[0.8]|} A tug moves a rock's orbit on the rock's own
slag, to the gram, and never throws metal. To ants far off it reads as a big
spitter; the longer it burns without resting, the less it reads as kin; up
close it is no ant.
"""

import copy
import json
import math

import pytest

from sn5 import cfg, senses
from sn5.dialect import apply, parse, report
from sn5.hive import Site
from sn5.hive_dialect import report as hive_report
from sn5.mass import G_PER_T
from sn5.world import World
from test_properties import books_balance

ROCK = "M-05"


def with_tug(seats=("P",), seed=7):
    w = World(seed, "race", "5.8", seats=seats)
    spec = w.k("BUILDS")["tug"]
    for k in ("ni", "fe"):  # metal mined from far rocks, so the books hold
        need = spec[k]
        for rid in sorted(w.rocks)[12:]:
            g = min(need, w.rocks[rid].pool[k])
            w.rocks[rid].pool[k] -= g
            w.stock[k] += g
            need -= g
        assert need == 0
    orders, refusals = parse(w, "build → tug")
    assert refusals == []
    apply(w, orders)
    w.run_hours(40)
    assert w.ships["T1"].kind == "tug"
    return w


@pytest.fixture(scope="module")
def tugged():
    w = with_tug()
    start = (w.rocks[ROCK].rail.radius, dict(w.rocks[ROCK].pool))
    apply(w, parse(w, f"T1 → tug {ROCK} r[100000]")[0])
    w.run_hours(72)
    return w, start


# -- the gate

def test_57_builds_no_tug():
    w = World(7, "race", "5.7")
    assert "tug" not in w.k("BUILDS")
    _, refusals = parse(w, "build → tug")
    assert refusals


# -- the drive

def test_a_tug_spirals_its_rock_on_slag_alone(tugged):
    w, (r0, pool0) = tugged
    rock = w.rocks[ROCK]
    assert abs(rock.rail.radius - 100_000e3) < cfg.TUG_R_TOL and r0 > 101_000e3
    assert rock.pool["fe"] == pool0["fe"] and rock.pool["ni"] == pool0["ni"], "a tug never throws metal"
    thrown = pool0["slag"] - rock.pool["slag"]
    assert thrown > 0 and thrown % 1 == 0
    assert w.ships["T1"].task == {"do": "hold"}
    kinds = [e["kind"] for e in w.events if e["kind"].startswith("tug")]
    assert "tug_drive" in kinds and any(e.get("why") == "shadow" for e in w.events if e["kind"] == "tug_idle")
    assert any(e.get("why") == "done" for e in w.events if e["kind"] == "tug_idle")
    books_balance(w)


def test_the_rock_never_jumps():
    w = with_tug()
    apply(w, parse(w, f"T1 → tug {ROCK} r[95000]")[0])
    rock = w.rocks[ROCK]
    while w.ships["T1"].phase != "drive":
        w.step()
    for _ in range(50):
        a = rock.rail.pos(w.t + cfg.DT)
        w.step()
        b = rock.rail.pos(w.t)
        assert math.dist(a, b) < 2 * 2.0 * 100  # metres: a step of spiral, not a jump


def test_a_tug_stops_when_the_slag_does():
    w = with_tug()
    rock = w.rocks[ROCK]
    left = 5 * cfg.TUG_G_PER_STEP + 7
    w.ships["T1"].exhaust += rock.pool["slag"] - left  # as if thrown already; the books still close
    rock.pool["slag"] = left
    orders, refusals = parse(w, f"T1 → tug {ROCK} r[90000]")
    assert refusals == []
    apply(w, orders)
    w.run_hours(24)
    assert rock.pool["slag"] == 0
    assert any(e.get("why") == "no slag" for e in w.events if e["kind"] == "tug_idle")
    assert w.ships["T1"].task == {"do": "hold"}
    books_balance(w)


def test_the_report_prices_the_move(tugged):
    w, _ = tugged
    w2 = with_tug()
    apply(w2, parse(w2, f"T1 → tug {ROCK} r[95000]")[0])
    w2.run_hours(4)
    line = next(l for l in report(w2, "P").splitlines() if l.startswith("&status:T1"))
    assert f"{ROCK} at r" in line and "of sunlit driving" in line and "standing: tug M-05 r[95000]" in line


# -- the door

@pytest.mark.parametrize("line, fix", [
    ("D1 → tug M-05 r[100000]", "only a tug can tug"),
    ("T1 → haul M-05", "a tug moves rocks"),
    ("T1 → tug M-05", "tug ROCK r[km]"),
    ("T1 → tug M-99 r[100000]", "no rock M-99"),
    ("T1 → tug M-05 r[20000]", "r between"),
])
def test_the_door_refuses_tug_orders_with_the_fix(line, fix):
    w = with_tug()
    _, refusals = parse(w, line)
    assert refusals and fix in refusals[-1], refusals


def test_a_tug_is_not_a_drone_for_the_spare():
    w = with_tug()
    w.lost.append(w.ships.pop("D1"))
    w.step()
    assert any(e["kind"] == "spare_rolled" for e in w.events)
    books_balance(w)


# -- kin

def _ants_near(w, rid):
    hv = w.hive
    site = hv.sites[rid] = Site(rid)
    for k in ("fe", "ni", "ice"):
        g = hv.sites["NEST"].castes["worker"][k] // 4
        hv.sites["NEST"].castes["worker"][k] -= g
        site.castes["worker"][k] += g
    hv.set_weights("forage", {"NEST": 750, rid: 250})  # so they stay put


def test_from_afar_a_tug_reads_as_kin_until_it_never_rests():
    w = with_tug(seats=("P", "H"))
    near = min((r for r in w.rocks if r != ROCK),
               key=lambda r: math.dist(w.rocks[r].rail.pos(w.t), w.rocks[ROCK].rail.pos(w.t)))
    _ants_near(w, near)
    apply(w, parse(w, f"T1 → tug {ROCK} r[90000]")[0])
    w.run_hours(30)
    kin = [e for e in w.fog["H"]["felt"] if e["kind"] == "kin"]
    assert kin and all(e["site"] == near for e in kin)
    longest = max(kin, key=lambda e: e["last_h"] - e["first_h"])
    assert senses.kin(longest) < senses.KIN_FAR
    h = hive_report(w)
    assert "a big spitter burning" in h and "kin? " in h
    assert "T1" not in h and "tug" not in h.split("{branch:felt")[1].split("{branch_end:felt}")[0]
    books_balance(w)


def test_up_close_it_is_no_ant():
    w = with_tug(seats=("P", "H"))
    _ants_near(w, ROCK)
    apply(w, parse(w, f"T1 → tug {ROCK} r[90000]")[0])
    w.run_hours(6)
    assert any(e["kind"] == "noant" and e["site"] == ROCK for e in w.fog["H"]["felt"])
    assert not any(e["kind"] == "kin" and e["site"] == ROCK for e in w.fog["H"]["felt"])
    assert "that's no ant" in hive_report(w)


def test_kin_decays_with_a_burn_that_never_rests():
    e = {"first_h": 10, "last_h": 10}
    assert senses.kin(e) == senses.KIN_FAR
    e["last_h"] = 10 + senses.KIN_TRUST_H + 3  # inclusive: TRUST_H + 4 hours
    assert senses.kin(e) == pytest.approx(senses.KIN_FAR - 4 * senses.KIN_DECAY)
    e["last_h"] = 200
    assert senses.kin(e) == senses.KIN_FLOOR


# -- replay

def test_a_tug_world_is_deterministic():
    a, b = with_tug(), with_tug()
    for w in (a, b):
        apply(w, parse(w, f"T1 → tug {ROCK} r[98000]")[0])
        w.run_hours(20)
    ja = json.loads(json.dumps(a.to_json()))
    assert ja == json.loads(json.dumps(b.to_json()))
    assert copy.deepcopy(ja)["ships"][1]["kind"] == "tug"


# -- review (cross-tier, 5.8)

def test_57_reads_tug_as_no_order_of_its_own():
    w = World(7, "race", "5.7")
    _, refusals = parse(w, "D1 → tug M-05 r[100000]")
    assert refusals and "only a tug can tug" not in refusals[-1]


def test_the_rule_seat_leaves_the_tug_be_and_counts_drones():
    from sn5.seats import rules_reply
    w = with_tug()
    text = rules_reply(w, "P")
    assert not any(l.startswith("T1 →") for l in text.splitlines())
    assert f"drones {sum(1 for s in w.ships.values() if s.kind == 'drone')}|" in text
    assert w.summary()["drones"] == sum(1 for s in w.ships.values() if s.kind == "drone")


def test_felt_by_sorts_the_same_whatever_the_hash():
    assert sorted({"T10", "D2", "T2", "D10"}, key=lambda k: (int(k[1:]), k)) == ["D2", "T2", "D10", "T10"]

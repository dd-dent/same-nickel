"""Rules 5.3: two builds at once, backup rocks, drones born with orders,
scoops and coupled loops on a furnace, and a furnace that books its heat.

{state:intensity|checking[0.8]|} The enthalpy property is the new one: every
joule that enters or leaves a furnace's `h` lands in one of its books.
"""

import json

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg
from sn5.dialect import parse
from sn5.furnace import HEAT_BOOKS, IDLE, Furnace
from sn5.mass import G_PER_T
from sn5.match import Match
from sn5.world import World
from test_properties import books_balance

T = G_PER_T


def rich(rules="5.3", seed=7):
    """A world with metal in the bank, booked as mined from a rock so the books hold."""
    w = World(seed, "sandbox", rules)
    for k, need in (("ni", 600 * T), ("fe", 1_500 * T)):
        for rid in sorted(w.rocks)[12:]:  # leave the near rocks whole
            g = min(need, w.rocks[rid].pool[k])
            w.rocks[rid].pool[k] -= g
            w.stock[k] += g
            need -= g
        assert need == 0
    return w


def heat_closes(f):
    """mirror − radiated − skimmed − rim − reset − drawn + clamp = h (h starts at 0)."""
    b = f.heat
    books = b["mirror"] - b["radiated"] - b["skimmed"] - b["rim"] - b["reset"] - b["drawn"] + b["clamp"]
    scale = max(1.0, b["mirror"] + b["radiated"])
    assert abs(books - f.h) <= 1e-9 * scale, (f.id, books, f.h, b)


# -- the gate

@pytest.mark.parametrize("rules", ["5.0", "5.1", "5.2"])
def test_older_rules_grow_no_new_keys(rules):
    w = World(7, "race", rules)
    j = w.to_json()
    assert "slots" not in j and "coupled" not in j
    assert "scoops" not in j["furnaces"][0] and "heat" not in j["furnaces"][0]


def test_53_words_are_refused_under_52():
    w = World(7, "race", "5.2")
    for line in ("D1 → haul M-03 then M-05", "build → scoop F1", "build → drone haul M-03"):
        orders, refusals = parse(w, line)
        assert refusals, line


def test_one_scoop_is_the_old_furnace_byte_for_byte():
    chunk = {"id": "C1", "slag": 160 * T, "fe": 210 * T, "ni": 30 * T}
    a, b = Furnace("F1"), Furnace("F1", scoops=1, ledger=True)
    for f in (a, b):
        f.load(dict(chunk))
    out_a = {"alloy_fe": 0, "alloy_ni": 0, "slag": 0}
    out_b = dict(out_a)
    for i in range(30_000):
        lit = (i // 2000) % 3 != 2
        a.step(cfg.DT, lit, lambda *a, **k: None, out_a)
        b.step(cfg.DT, lit, lambda *a, **k: None, out_b)
        if a.stage == IDLE:
            break
    jb = b.to_json()
    del jb["scoops"], jb["heat"]
    assert a.to_json() == jb and out_a == out_b
    heat_closes(b)


def test_a_second_scoop_shortens_a_slaggy_cycle():
    chunk = {"id": "C1", "slag": 300 * T, "fe": 90 * T, "ni": 10 * T}
    cycles = []
    for n in (1, 2, 3):
        f = Furnace("F1", scoops=n, ledger=True)
        f.load(dict(chunk))
        out = {"alloy_fe": 0, "alloy_ni": 0, "slag": 0}
        while f.stage != IDLE:
            f.step(cfg.DT, True, lambda *a, **k: None, out)
        cycles.append(f.last_cycle)
        heat_closes(f)
        assert out["slag"] == 300 * T
    assert cycles[0] > cycles[1] > cycles[2]
    assert cycles[0] - cycles[1] > 0.5 * cfg.HOUR


# -- the books of heat, in play

def test_every_joule_of_every_furnace_is_booked_through_a_match():
    # pinned: from 5.10 loops refine fast enough that the rule seat never needs a coupled one
    m = Match(7, "race", {"P": "rules"}, rouses=12, rules="5.9")
    w = m.world
    assert w.coupled, "the rule seat should have coupled a loop by rouse 12"
    assert any(f.heat["drawn"] > 0 for f in w.furnaces)
    for f in w.furnaces:
        assert set(f.heat) == set(HEAT_BOOKS)
        heat_closes(f)
    books_balance(w)


# -- slots

def test_two_slots_cast_two_builds_at_once():
    w = rich()
    w.slots = 2
    w.queue_build("drone")
    w.queue_build("refinery")
    w.queue_build("drone")
    w.run_hours(1)
    stages = [b["stage"] for b in w.builds]
    assert stages == ["cast", "cast", "wait"]
    books_balance(w)


def test_a_build_waiting_for_metal_holds_back_the_slot_behind_it():
    w = World(7, "sandbox", "5.3")
    w.slots = 2
    w.queue_build("furnace")  # can't pay
    w.queue_build("scoop", target="F1")  # could, but waits its turn
    w.run_hours(1)
    assert [b["stage"] for b in w.builds] == ["wait", "wait"]


def test_a_slot_build_adds_a_slot_and_stands_as_metal():
    w = rich()
    w.queue_build("slot")
    w.run_hours(37)
    assert w.slots == 2 and any(e["kind"] == "assembled" and e["item"] == "slot" for e in w.events)
    books_balance(w)


# -- backup rocks and orders at birth

def test_a_spent_rock_hands_the_haul_to_its_backup():
    w = World(7, "sandbox", "5.3")
    rock = w.rocks["M-03"]
    w.set_task("D1", {"do": "haul", "rock": "M-03", "then": ["M-04", "M-05"]})
    w.rocks["M-04"].pool, spent = {"slag": 0, "fe": 0, "ni": 0}, dict(w.rocks["M-04"].pool)
    rock.pool, gone = {"slag": 0, "fe": 0, "ni": 0}, dict(rock.pool)
    # the grams go to the yard, so the books still close
    w.yard.append({"id": "X1", "rock": "M-03", "slag": gone["slag"] + spent["slag"],
                   "fe": gone["fe"] + spent["fe"], "ni": gone["ni"] + spent["ni"]})
    w.run_hours(1)
    assert w.ships["D1"].task == {"do": "haul", "rock": "M-05"}
    ev = [e for e in w.events if e["kind"] == "haul_next"]
    assert ev and ev[0]["spent"] == "M-03" and ev[0]["to"] == "M-05"


def test_a_drone_is_born_on_the_order_it_was_built_with():
    w = rich()
    orders, refusals = parse(w, "build → drone haul M-03 then M-05 chunk[300]")
    assert refusals == []
    from sn5.dialect import apply
    apply(w, orders)
    w.run_hours(19)
    born = w.ships["D2"]
    assert born.task == {"do": "haul", "rock": "M-03", "then": ["M-05"], "chunk": 300 * T}
    books_balance(w)


# -- coupled loops

def test_a_coupled_loop_runs_only_on_a_hot_loaded_furnace():
    w = rich()
    w.queue_build("coupled", target="F1")
    w.run_hours(25)
    (c,) = w.coupled
    assert c["id"] == "F1a" and c["cold"]
    # alloy in the bank, but F1 holds no chunk: the loop stays cold
    w.stock["fe"] -= 18 * T
    w.stock["ni"] -= 2 * T
    w.stock["alloy_fe"] += 18 * T
    w.stock["alloy_ni"] += 2 * T
    w.refineries = []  # no stand-alone loop to take it first
    w.run_hours(2)
    assert c["batch"] is None
    # a chunk loads; once the melt passes COUPLED_T the loop starts, and draws heat
    rock = max(w.rocks.values(), key=lambda r: r.pool["ni"])
    w.yard.append({"id": "X1", "rock": "M-24", "slag": 0, "fe": 0, "ni": 0})
    for k in ("slag", "fe", "ni"):
        g = min(rock.pool[k], {"slag": 160, "fe": 210, "ni": 30}[k] * T)
        rock.pool[k] -= g
        w.yard[-1][k] = g
    w.run_hours(12)
    assert any(e["kind"] == "refining" and e["loop"] == "F1a" for e in w.events)
    assert w.furnaces[0].heat["drawn"] > 0
    heat_closes(w.furnaces[0])
    books_balance(w)


@pytest.mark.parametrize("line, fix", [
    ("build → scoop", "name the furnace"),
    ("build → coupled F9", "furnace that stands"),
    ("build → scoop F1, scoop F1, scoop F1", "room for 3 scoops"),
    ("build → coupled F1, coupled F1, coupled F1, coupled F1", "room for 3 coupled"),
    ("build → slot, slot, slot", "at most 3 slots"),
    ("build → refinery R2", "takes nothing"),
    ("build → drone haul M-99", "no rock M-99"),
    ("D1 → haul M-03 then M-03", "each once"),
    ("D1 → haul M-03 then M-04 then M-05 then M-06 then M-07", "up to 3"),
    ("D1 → haul M-03 then M-77", "no rock M-77"),
])
def test_the_door_refuses_53_orders_with_the_fix(line, fix):
    _, refusals = parse(World(7, "race", "5.3"), line)
    assert refusals and fix in refusals[-1], refusals


def test_the_report_shows_the_new_kit():
    from sn5.dialect import report
    m = Match(7, "race", {"P": "rules"}, rouses=12, rules="5.9")
    text = report(m.world, "P")
    assert "&status:slots|" in text
    assert "coupled to F1" in text


@settings(max_examples=10, deadline=None)
@given(seed=st.integers(0, 2**32 - 1))
def test_a_53_rules_tape_replays_bit_for_bit(seed):
    m = Match(seed, "sandbox", {"P": "rules"}, rouses=3)
    again, problems = Match.replay(json.loads(json.dumps(m.to_tape())))
    assert problems == []


def test_a_half_cut_chunk_goes_home_before_the_haul_moves_on():
    w = World(7, "sandbox", "5.3")
    d1 = w.ships["D1"]
    w.set_task("D1", {"do": "haul", "rock": "M-03", "then": ["M-05"], "chunk": 300 * T})
    for _ in range(int(80 * cfg.HOUR / cfg.DT)):
        w.step()
        if d1.cutting and sum(d1.cutting[k] for k in ("slag", "fe", "ni")) > 50 * T:
            break
    assert d1.cutting, "D1 should be mid-cut on M-03"
    rock = w.rocks["M-03"]
    w.yard.append(dict(rock.pool, id="X1", rock="M-03"))  # another hand took the rest
    rock.pool = {"slag": 0, "fe": 0, "ni": 0}
    w.step()
    assert d1.cargo and d1.cargo["rock"] == "M-03" and d1.dest == "RING"
    assert d1.task["rock"] == "M-03"  # the switch waits for the chunk to go home
    w.run_hours(24)
    assert d1.task == {"do": "haul", "rock": "M-05", "chunk": 300 * T}
    books_balance(w)

"""Rules 5.28, the guard: a drone told to stand by a rig.

{state:intensity|loitering[0.7]|armed[0.6]|} What one order does from RING to the rock and back, what
it is worth in rock and in ants, and what the hive can and can't feel of it.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg, dialect, fight, hive_dialect, rig, senses
from sn5.dialect import parse
from sn5.mass import G_PER_T
from test_properties import SEEDS
from test_rules_527 import balance, half_an_hour, kinds, stand, yard

T = G_PER_T


def beside(w, rid, n=1, nerve=None):
    """n guards already docked at the rig's rock."""
    out = []
    for i in range(n):
        if f"D{i + 1}" not in w.ships:
            w._roll_spare()
    for sid in sorted(w.ships)[:n]:
        d = w.ships[sid]
        d.at, d.fuel, d.prop = rid, cfg.D_TANK, d.tank
        d.task = {"do": "guard", "rock": rid} | ({} if nerve is None else {"nerve": int(nerve * fight.HULL)})
        out.append(d)
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    return out


def order(w, text, seat="P"):
    orders, refused = parse(w, text, seat)
    assert not refused, refused
    dialect.apply(w, orders)


# -- the order, from RING to the rock and home again
def test_one_order_takes_the_rig_out_and_stays_with_it():
    w, q, rid = yard(rules="5.28")
    order(w, f"D1 → guard {rid}")
    w.run_hours(40)
    d = w.ships["D1"]
    assert q.up and q.at == rid == d.at and d.task["do"] == "guard"
    assert not kinds(w, "chunk_cut") and "stands by S1" in dialect.ship_line(w, d)
    fuel = d.fuel, d.prop
    w.run_hours(24)
    assert (d.fuel, d.prop) == fuel
    balance(w)


def test_it_waits_at_ring_for_a_rig_that_is_being_built():
    w, q, rid = yard(rules="5.28")
    w.rigs.clear()
    w.next_rig = 1
    w.stock["fe"], w.stock["ni"] = 500 * T, 100 * T
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    order(w, f"D1 → guard {rid}\nbuild → rig {rid}")
    w.run_hours(6)
    assert w.ships["D1"].at == "RING" and w.ships["D1"].task["do"] == "guard"
    assert "waits for the rig that is being built" in dialect.ship_line(w, w.ships["D1"])
    w.run_hours(50)
    assert w.rigs["S1"].up and w.ships["D1"].at == rid
    balance(w)


def test_a_guard_at_the_rock_goes_home_for_a_rig_still_on_its_stand():
    w, q, rid = yard(rules="5.28")
    beside(w, rid)
    w.run_hours(60)
    assert q.up and w.ships["D1"].at == rid


@pytest.mark.parametrize("why", ["never", "lost", "spent"])
def test_with_no_rig_to_guard_it_holds_at_ring(why):
    w, q, rid = yard(rules="5.28")
    if why == "never":
        del w.rigs["S1"]
        order(w, f"D1 → guard {rid}")
    else:
        q.at, q.up = rid, True
        beside(w, rid)
        w.run_hours(1)
        if why == "lost":
            rig.break_up(w, q)
        else:
            for k in w.rocks[rid].pool:
                w.rocks[rid].pool[k] = 0
    w.run_hours(40)
    d = w.ships["D1"]
    assert d.at == "RING" and d.task == {"do": "hold"} and kinds(w, "guard_over")
    assert "has no rig to guard" in "\n".join(dialect._guard_attention(w, w.events))


def test_orders_for_a_guard():
    w, q, rid = yard(rules="5.28")
    for text in (f"guard {rid}", f"guard {rid} nerve[0.3]"):
        orders, refused = parse(w, f"D1 → {text}")
        assert not refused and dialect.order_words(orders["tasks"]["D1"]) == text
    order(w, f"build → drone guard {rid}\nD1 → rest then guard {rid}")
    assert w.builds[-1]["task"] == {"do": "guard", "rock": rid}
    for bad in ("guard", "guard M-99", f"guard {rid} nerve[2]", f"guard {rid} nerve[x]", f"guard {rid} chunk[400]"):
        assert parse(w, f"D1 → {bad}")[1], bad
    old, _, rid = yard()
    assert parse(old, f"D1 → guard {rid}")[1] and "guard" not in dialect.report(old, "P")


# -- what its saw is worth
def test_its_saw_doubles_what_the_rig_casts_in_sunlight():
    got = {}
    for n in (0, 1):
        w, q, rid, s = stand(rules="5.28")
        beside(w, rid, n)
        w.run_hours(2)
        got[n] = q.slung["ni"] + q.slugs["ni"]
        balance(w)
    assert got[1] == pytest.approx(2 * got[0], rel=0.02)


@pytest.mark.parametrize("guards, nerve", [(0, None), (1, None), (1, 0.0), (2, None), (2, 0.0)])
def test_the_sum_for_a_gang_is_what_the_fight_does(guards, nerve):
    for off, breaks in ((-1.5, False), (1.5, True)):
        w, q, rid, s = stand(rules="5.28")
        s.castes["soldier"] = {k: 0 for k in s.castes["soldier"]}
        need = rig.gang_t(w, guards, None if nerve is None else nerve * fight.HULL)
        from sn5.hive import body_of
        s.castes["soldier"] = body_of(int((need + off) * T))
        beside(w, rid, guards, nerve)
        w.run_hours(4)
        assert ("S1" not in w.rigs) == breaks, (need, off)
        balance(w)


def test_a_guard_beaten_off_is_mended_and_comes_back():
    w, q, rid, s = stand(soldiers=24, rules="5.28")
    beside(w, rid)
    w.ships["D1"].hull = fight.HULL * 6 // 10
    w.run_hours(1)
    assert kinds(w, "driven_off") and "S1" in w.rigs
    w.hive.weights["guard"] = {rid: 1000}
    s.castes["soldier"] = {k: 0 for k in s.castes["soldier"]}
    w.run_hours(40)
    assert w.ships["D1"].at == rid and w.ships["D1"].hull == fight.HULL


# -- what the hive can tell
def test_a_feeding_saw_is_felt_and_an_idle_one_is_not():
    for lit in (True, False):
        w, q, rid, s = stand(rules="5.28", lit=lit)
        del w.hive.sites[rid]
        beside(w, rid)
        half_an_hour(w)
        assert rig.feeding(w, w.ships["D1"]) == lit
        senses.sense(w)
        assert any(e["kind"] == "glow" and e["rock"] == rid for e in w.fog["H"]["felt"]) == lit


def test_the_hive_is_told_what_it_feels_and_picks_its_own_number():
    w, q, rid = yard(rules="5.28")
    q.at, q.up = rid, True
    w.run_hours(24)
    offer = lambda: next(x for x in hive_dialect.report(w).splitlines() if x.startswith(f"&status:offer|something bolted to {rid}"))
    assert "no other saw since the last rouse" in offer() and "27 to 32 t, two 35 to 45 t" in offer()
    assert "gather N t" in offer()
    assert parse(w, f"{{state:march|{rid} gather N t, workers once it holds|}}", "H")[1]
    beside(w, rid)
    w.run_hours(3)
    assert "another saw at work" in offer() and "D1" not in offer()


def test_a_lone_rig_is_said_to_be_alone_and_ants_are_named_only_once_met():
    w, q, rid = yard(rules="5.28")
    q.at, q.up = rid, True
    line = next(x for x in dialect.report(w, "P").splitlines() if "nobody stands by the rig" in x)
    assert f"guard {rid}" in line and "spits slag" not in line
    w.emit("under_fire", ship="D1", rock=rid)
    line = next(x for x in dialect.report(w, "P").splitlines() if "nobody stands by the rig" in x)
    assert "about 22 t" in line and "27 t with one guard" in line
    w.ships["D1"].task = {"do": "guard", "rock": rid}
    assert "nobody stands by the rig" not in dialect.report(w, "P")


# -- whatever happens
@settings(max_examples=25, deadline=None)
@given(seed=SEEDS, soldiers=st.floats(0, 60), workers=st.floats(0, 40), guards=st.integers(0, 2),
       nerve=st.sampled_from([None, 0.0, 0.3, 0.9]), lit=st.booleans(), hours=st.integers(1, 30))
def test_any_fight_with_guards_keeps_the_books(seed, soldiers, workers, guards, nerve, lit, hours):
    w, q, rid, s = stand(soldiers, workers, bored=False, lit=lit, rules="5.28", seed=seed)
    beside(w, rid, guards, nerve)
    w.run_hours(hours)
    balance(w)
    dialect.report(w, "P")
    hive_dialect.report(w)

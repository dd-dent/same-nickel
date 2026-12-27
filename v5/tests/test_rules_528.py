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
        w.ships["D1"].task = {"do": "guard", "rock": rid}  # the parser refuses this one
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


def test_a_part_cut_chunk_is_unloaded_and_the_rig_goes_out():
    w, q, rid = yard(rules="5.28")
    other = next(r for r in sorted(w.rocks) if r != rid)
    q.want = None  # or the haul takes it out
    order(w, f"D1 → haul {other}")
    while not w.ships["D1"].cutting:
        w.run_hours(1)
    q.want = rid
    order(w, f"D1 → guard {rid}")
    w.run_hours(70)
    assert q.up and w.ships["D1"].at == rid and w.ships["D1"].cutting is None
    assert any(e["kind"] == "chunk_delivered" for e in w.events)
    balance(w)


@pytest.mark.parametrize("where", ["out", "cutting"])
def test_told_to_guard_a_rig_it_has_yet_to_build_it_comes_home_and_waits(where):
    """The reply the refusal suggests, sent while the drone is away."""
    w, q, rid = yard(rules="5.28")
    w.rigs.clear()
    w.next_rig = 1
    w.stock["fe"], w.stock["ni"] = 500 * T, 100 * T
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    other = next(r for r in sorted(w.rocks) if r != rid)
    order(w, f"D1 → haul {other}")
    while w.ships["D1"].at == "RING" or where == "cutting" and not w.ships["D1"].cutting:
        w.step()
    order(w, f"D1 → guard {rid}\nbuild → rig {rid}")
    w.run_hours(60)
    assert w.rigs["S1"].up and w.ships["D1"].at == rid and not kinds(w, "guard_over")
    assert len(kinds(w, "chunk_cut")) == (where == "cutting")
    balance(w)


@pytest.mark.parametrize("end", ["rig lost", "rock spent"])
def test_told_to_guard_the_rig_beside_it_a_drone_stays_and_brings_its_part_cut_home_later(end):
    w, q, rid = yard(rules="5.28")
    q.at, q.up = rid, True
    d = w.ships["D1"]
    d.at, d.task, d.fuel, d.prop = rid, {"do": "haul", "rock": rid}, cfg.D_TANK, d.tank
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    w.step()
    part = sum(d.cutting[k] for k in ("slag", "fe", "ni"))
    order(w, f"D1 → guard {rid}")
    w.run_hours(5)
    assert d.at == rid and rig.feeding(w, d) and sum(d.cutting[k] for k in ("slag", "fe", "ni")) == part > 0
    assert "it comes home when the drone does" in dialect.ship_line(w, d)
    if end == "rig lost":
        del w.rigs["S1"]
    else:
        w.rocks[rid].cut(w.rocks[rid].mass)
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    w.run_hours(30)
    assert d.at == "RING" and d.task["do"] == "hold" and d.cutting is None and len(kinds(w, "chunk_delivered")) == 1
    balance(w)


def test_a_theft_cut_short_is_still_felt():
    w, q, rid = yard(rules="5.28")
    q.want = None
    camp = next(s for s in w.hive.sites if s != "NEST")
    s = w.hive.sites[camp]
    s.castes["soldier"] = {k: 0 for k in s.castes["soldier"]}
    s.larder["ni"] += 5 * T
    d = w.ships["D1"]
    d.at, d.task, d.fuel, d.prop = camp, {"do": "haul", "rock": camp}, cfg.D_TANK, d.tank
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    for _ in range(3):
        w.step()
    q.want = rid
    took = d.cutting["lifted_ni"]
    order(w, f"D1 → guard {rid}")
    w.step()
    assert took > 0 and [e["rock"] for e in kinds(w, "lifted")] == [camp] and d.dest == "RING" and d.cargo["rock"] == camp
    balance(w)


def test_the_check_reads_the_whole_reply_and_echoes_it():
    w, q, rid = yard(rules="5.28")
    other = next(r for r in sorted(w.rocks) if r != rid)
    assert "nothing to guard" in parse(w, f"D1 → guard {rid}\nS1 → plant {other}")[1][0]
    assert not parse(w, f"D1 → guard {other}\nS1 → plant {other}")[1]
    said = parse(w, f"D1 → guard {w.nest_alias}")[1][0]
    assert "NEST" not in said and w.nest_alias in said
    w.rigs.clear()
    w.queue_build("rig", target=rid)
    assert not parse(w, f"D1 → guard {rid}")[1] and parse(w, f"D1 → guard {rid}\ncancel → rig")[1]
    assert parse(w, f"D1 → guard {rid}\ncancel → #1")[1]
    w.queue_build("rig", target=other)  # a kind drops the newest only
    assert not parse(w, f"D1 → guard {rid}\ncancel → rig")[1] and parse(w, f"D1 → guard {rid}\ncancel → rig, rig")[1]
    assert parse(w, f"D1 → guard {rid}\ncancel → #1")[1] and not parse(w, f"D1 → guard {rid}\ncancel → #2")[1]


def test_ordered_in_flight_it_comes_home_for_the_rig_first():
    w, q, rid = yard(rules="5.28")
    other = next(r for r in sorted(w.rocks) if r != rid)
    q.want = None  # or the haul takes it out
    order(w, f"D1 → haul {other}")
    while w.ships["D1"].at is not None:
        w.step()
    q.want = rid
    order(w, f"D1 → guard {rid}")
    w.run_hours(60)
    assert q.up and [e["at"] for e in kinds(w, "arrive")] == ["RING", rid]


def test_only_a_drone_guards_and_only_where_a_rig_is_or_will_be():
    w, q, rid = yard(rules="5.28")
    other = next(r for r in sorted(w.rocks) if r != rid)
    w.ships["T1"] = tug = type(w.ships["D1"])("T1")
    tug.kind = "tug"
    assert "no saw" in parse(w, f"T1 → guard {rid}")[1][0] and "no saw" in parse(w, f"T1 → rest then guard {rid}")[1][0]
    q.at, q.up, tug.at = rid, True, rid
    tug.task = {"do": "guard", "rock": rid}
    assert not rig.beside(w, rid) and not rig.feeding(w, tug)
    del w.ships["T1"]
    for text in (f"D1 → guard {other}", f"D1 → rest then guard {other}", f"build → drone guard {other}"):
        assert "nothing to guard" in parse(w, text)[1][0]
        assert not parse(w, f"{text}\nbuild → rig {other}")[1]


def test_a_worn_crew_feeds_it_at_a_quarter():
    w, q, rid, s = stand(rules="5.28")
    beside(w, rid)
    w.ships["D1"].morale = 0
    w.run_hours(2)
    worn = q.slung["ni"] + q.slugs["ni"]
    w, q, rid, s = stand(rules="5.28")
    w.run_hours(2)
    assert worn == pytest.approx(1.25 * (q.slung["ni"] + q.slugs["ni"]), rel=0.02)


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


def test_ants_on_the_rock_know_by_touch():
    w, q, rid, s = stand(workers=30, rules="5.28")
    beside(w, rid)
    w.run_hours(3)
    line = next(x for x in hive_dialect.report(w).splitlines() if x.startswith(f"&status:offer|something bolted to {rid}")) \
        if "offer|something bolted" in hive_dialect.report(w) else hive_dialect._rig_seen(w, rid, 0)
    assert "something else hard" in line and "no other saw" not in line


def test_a_lone_rig_is_said_to_be_alone_and_ants_are_named_only_once_met():
    w, q, rid = yard(rules="5.28")
    q.at, q.up = rid, True
    line = next(x for x in dialect.report(w, "P").splitlines() if "nobody stands by the rig" in x)
    assert f"guard {rid}" in line and "spits slag" not in line
    w.emit("under_fire", ship="D1", rock=rid)
    line = next(x for x in dialect.report(w, "P").splitlines() if "nobody stands by the rig" in x)
    assert "about 22 t" in line and "27 t with one fresh guard" in line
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


# -- round 27, report only
def test_soldiers_who_go_in_pieces_are_told_what_they_walk_into():
    for tonnes_, told in ((8, True), (40, False)):
        w, q, rid, s = stand(soldiers=tonnes_, rules="5.28")
        half_an_hour(w)
        senses.sense(w)
        lines = [x for x in hive_dialect.report(w).splitlines() if f"of your soldiers stand on {rid}" in x and "attention" in x]
        assert bool(lines) == told
        assert not told or "about 22 t arriving together" in lines[0] and "each such gang fights alone" in lines[0] and f"take {rid} off guard" in lines[0]


@pytest.mark.parametrize("guards, wreck", [(0, 0), (1, 0), (0, 22)])
def test_what_a_rig_saws_is_not_booked_as_eaten(guards, wreck):
    w, q, rid, s = stand(rules="5.28", bored=True)
    beside(w, rid, guards) if guards else None
    w.rocks[rid].debris["fe"] += wreck * T
    w.run_hours(3)
    snap, before = hive_dialect.snapshot(w), w.rocks[rid].mass
    w.run_hours(24)
    took, lost = hive_dialect._probe_took(w, snap).get(rid, 0), before - w.rocks[rid].mass
    assert lost > 100 * T and took == lost


def test_refining_hours_say_when_coupled_loops_are_cold():
    w, q, rid = yard(rules="5.28")
    w.stock["alloy_fe"], w.stock["alloy_ni"] = 200 * T, 40 * T
    w.coupled = [{"id": "K1", "furnace": "F1", "batch": None, "cold": True}]
    line = next(x for x in dialect.report(w, "P").splitlines() if "of refining with coupled loops hot" in x)
    assert "h with those hot now" in line


def test_the_owner_is_told_the_sum_for_the_rig_it_has_left():
    w, q, rid = yard(rules="5.28")
    q.at, q.up = rid, True
    w.emit("under_fire", ship="D1", rock=rid)
    sums = []
    for hull in (q.whole, q.whole // 3):
        q.hull = hull
        sums.append(next(x for x in dialect.report(w, "P").splitlines() if "nobody stands by the rig" in x))
    assert "about 22 t" in sums[0] and "hurt" not in sums[0]
    assert f"about {rig.gang_t(w, left=q.hull):.0f} t" in sums[1] and "as hurt as this one" in sums[1]


@settings(max_examples=20, deadline=None)
@given(seed=SEEDS, soldiers=st.floats(0, 40), guards=st.integers(0, 2), hours=st.integers(1, 40))
def test_the_tally_is_what_left_the_rock(seed, soldiers, guards, hours):
    """No workers, so whatever a rock lost, a saw took; what a drive-off puts back is back."""
    w, q, rid, s = stand(soldiers, 0, bored=True, rules="5.28", seed=seed)
    beside(w, rid, guards)
    if guards:  # one of them hauls there instead, and may be driven off
        w.ships["D1"].task = {"do": "haul", "rock": rid}
    before, snap = w.rocks[rid].mass, hive_dialect.snapshot(w)
    w.run_hours(hours)
    assert hive_dialect._probe_took(w, snap).get(rid, 0) == before - w.rocks[rid].mass


def test_told_to_take_the_rock_off_guard_a_hive_gets_the_order_for_one_gang():
    """Tape 496 at h120: 5 t walk to a rig on M-22. Do what the line says, and the offer comes."""
    import json
    from pathlib import Path
    from sn5.match import Match
    tape = json.loads(next((Path(__file__).parent.parent / "tapes").glob("496-*.json")).read_text())
    tape["replies"], tape["summaries"] = [r for r in tape["replies"] if r["rouse"] < 5], tape["summaries"][:5]
    w = Match.replay(tape)[0].world
    said = hive_dialect.report(w)
    assert "take M-22 off guard and clear its march ({state:march|none|}" in said and "offer|something bolted to M-22" not in said
    order(w, "{state:weighted|guard M-21[1]|}\n{state:march|none|}", "H")
    w.run_hours(48)
    said = hive_dialect.report(w)
    assert "take M-22 off guard" not in said and "offer|something bolted to M-22" in said and "gather N t" in said

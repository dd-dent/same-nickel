"""Rules 5.24, teeth and saws: soldiers spit at what docks, a drone may turn its saw on them.

{state:intensity|refereeing[0.8]|} Most of these set a table by hand (so many soldiers, so many
drones, one rock) and let the engine play it out; the rest let Hypothesis order both sides about.
"""

import json

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg, fight
from sn5 import dialect, hive_dialect
from sn5.hive import NEST, body_of, body_pellets
from sn5.mass import G_PER_T, total
from sn5.match import Match, Refused
from sn5.world import World
from strategies import reply
from test_hive import EMPTY, hive_reply
from test_properties import SEEDS, books_balance

T = G_PER_T


def table(soldiers, drones=1, nerve=None, workers=0, pellets=200, seed=7, bored=True, rid=None):
    """One home rock with so many tonnes of ants on it and so many drones docked there."""
    w = World(seed, "race", "5.24", seats=("P", "H"))
    w.mode = "sandbox"
    rid = rid or w.hive.home[0]
    from sn5.hive import Site
    s = w.hive.sites[rid] = Site(rid, bored=bored)
    s.castes["soldier"], s.castes["worker"] = body_of(int(soldiers * T)), body_of(int(workers * T))
    s.pellets = body_pellets(int(pellets * T))
    w.hive.weights["guard"], w.hive.weights["forage"] = {rid: 1000}, {rid: 1000}
    w.hive.weights["hold"] = {r: 9999 for r in [NEST, *w.rocks]}  # nobody walks: the fight is all there is
    while len(w.ships) < drones:
        w._roll_spare()
    task = {"do": "haul", "rock": rid} | ({} if nerve is None else {"nerve": int(nerve * fight.HULL)})
    for d in w.ships.values():
        d.at, d.task, d.prop, d.fuel = rid, dict(task), d.tank, cfg.D_TANK
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    return w, rid, s


def balance(w):
    assert w.mass_total() == w.mass0 and w.nickel_total() == w.ni0


def kinds(w, *names):
    return [e for e in w.events if e["kind"] in names]


@pytest.mark.parametrize("soldiers,drones,hive_wins", [(10, 1, False), (14, 1, False), (18, 1, True), (30, 1, True),
                                                       (24, 2, False), (40, 2, True)])
def test_sixteen_tonnes_beat_a_drone_that_stands_to_the_end(soldiers, drones, hive_wins):
    w, rid, s = table(soldiers, drones, nerve=0.0)
    w.run_hours(4)
    balance(w)
    assert (s.grams("soldier") > 0) is hive_wins
    assert bool(kinds(w, "lost")) is hive_wins or drones == 2
    assert kinds(w, "fought")


@given(soldiers=st.floats(0.5, 60), drones=st.integers(1, 3), nerve=st.none() | st.floats(0, 0.9),
       workers=st.floats(0, 60), pellets=st.floats(0, 60), bored=st.booleans())
def test_every_fight_ends_and_keeps_the_books(soldiers, drones, nerve, workers, pellets, bored):
    w, rid, s = table(soldiers, drones, nerve, workers, pellets, bored=bored)
    for _ in range(12):
        w.run_hours(1)
        balance(w)
        assert all(0 < d.hull <= fight.HULL for d in w.ships.values())
    d = w.prock(rid).debris
    assert min(d.values()) >= 0
    slain = sum(w.hive.slain.values())
    wrecks = [x for x in w.lost if x.hull == 0]
    fought = kinds(w, "fought")
    open_ = w.fights.get(rid)
    spat = sum(round(e["slag_spat_t"] * T) for e in fought) + (open_["shot"] if open_ else 0)
    assert abs(total(d, fight.DEBRIS) - slain - spat - 20 * T * len(wrecks)) <= len(fought)


@given(soldiers=st.floats(1, 80))
def test_a_drone_with_no_nerve_order_limps_home_and_is_mended(soldiers):
    w, rid, s = table(soldiers)
    d = w.ships["D1"]
    left = w.prock(rid).mass
    while not kinds(w, "driven_off", "chunk_cut"):
        w.step()
    if kinds(w, "chunk_cut"):
        return  # too few of them to stop one cut
    assert d.at is None and d.dest == "RING" and d.cutting is None and d.cargo is None
    assert w.prock(rid).mass == left and s.grams("soldier") == total(body_of(int(soldiers * T)), ("fe", "ni", "ice"))
    assert d.hull <= fight.HULL // 2 and not w.lost
    w.run_hours(30)
    out = kinds(w, "depart")
    if len(out) > 1:  # it went out again, and only whole
        assert out[1]["frm"] == "RING"
    balance(w)


def test_it_goes_out_again_only_when_whole():
    w, rid, s = table(30)
    d = w.ships["D1"]
    seen = []
    for _ in range(48 * 360):
        was = d.at
        w.step()
        if was == "RING" and d.at is None:
            seen.append(d.hull)
    assert seen and set(seen) == {fight.HULL}


def test_a_beaten_drone_tries_its_next_rock_and_keeps_the_first_for_last():
    w, rid, s = table(30)
    other = next(r for r in w.rocks if r not in w.hive.home)
    w.ships["D1"].task["then"] = [other]
    while not kinds(w, "driven_off"):
        w.step()
    assert w.ships["D1"].task == {"do": "haul", "rock": other, "then": [rid]}


def test_a_wreck_lies_on_the_rock_and_nobody_eats_it():
    w, rid, s = table(40, nerve=0.0, workers=20)
    before = w.prock(rid).mass
    w.run_hours(3)
    (e,) = kinds(w, "lost")
    assert "hull gave out" in e["cause"] and "D1" not in w.ships
    assert w.prock(rid).debris["ni"] >= cfg.DRONE_NI
    ate = before - w.prock(rid).mass
    assert ate > 0  # the workers went on with the rock, and the wreck is still whole
    w.run_hours(5)
    assert w.prock(rid).debris["ni"] >= cfg.DRONE_NI
    balance(w)


def test_workers_in_the_rock_are_safe_and_a_column_that_lands_under_a_saw_is_not():
    w, rid, s = table(5, nerve=0.0, workers=40)
    w.run_hours(1.5)
    assert w.hive.slain["worker"] == 0 and s.grams("soldier") == 0
    w, rid, s = table(5, nerve=0.0, workers=40, bored=False)
    w.run_hours(2)
    assert w.hive.slain["worker"] > 5 * T and not s.bored


def test_dry_soldiers_do_not_hurt_and_are_told_so():
    w, rid, s = table(30, pellets=0)
    w.run_hours(1)
    assert w.ships["D1"].hull == fight.HULL and not w.fights


def test_a_ship_under_orders_to_leave_leaves():
    w, rid, s = table(5, nerve=0.0)
    w.run_hours(0.1)
    w.set_task("D1", {"do": "home"})
    w.step()
    w.step()
    assert w.ships["D1"].at is None
    assert kinds(w, "fought")[-1]["end"] == "it left on its own"


def test_what_each_side_is_told():
    m = Match(7, "race", {"P": "mind", "H": "mind"}, rules="5.24")
    p, h = m.report("P"), m.report("H")
    assert "nerve" not in p and "spit" not in p  # the brief says nothing else is under power
    assert "soldiers fight for the rock they stand on" in h
    w, rid, s = table(30)
    w.run_hours(1)
    p, h = dialect.report(w, "P"), hive_dialect.report(w)
    assert "nerve[x]" in p and "driven off" in p and "hull 4" in p and "soldier" not in p
    assert "fought" in h and "it broke off and ran" in h and "D1" not in h
    assert "|drove D1 off at h" in p and "goes back there each time it is mended" in p
    w.run_hours(7)
    assert "|hull whole" in dialect.report(w, "P")
    w, rid, s = table(30, rid=NEST)
    w.run_hours(1)
    assert kinds(w, "driven_off") and "NEST" not in dialect.report(w, "P")


@pytest.mark.parametrize("soldiers,drones", [(5, 1), (12, 1), (30, 1), (24, 2)])
def test_the_probe_can_count_them_by_the_wear(soldiers, drones):
    """And the sum it is given is the one the engine would do."""
    w, rid, s = table(soldiers, drones)
    w.run_hours(3)
    e = kinds(w, "driven_off")[0]
    words = dialect._fire_words(w, e)
    n = int(words.split("about ")[1].split(" t")[0])
    assert abs(n - soldiers) <= 1
    w2, rid, s2 = table(soldiers, 1, nerve=0.0)
    w2.run_hours(3)
    assert ("would be wrecked first" in words) is bool(kinds(w2, "lost"))


def test_the_nerve_order_reads_back_and_refuses_nonsense():
    w = World(7, "race", "5.24", seats=("P", "H"))
    o, r = dialect.parse(w, "D1 → haul M-03 then M-05 nerve[0.3]\n")
    assert not r and o["tasks"]["D1"]["nerve"] == 300_000
    assert dialect.order_words(o["tasks"]["D1"]) == "haul M-03 then M-05 nerve[0.3]"
    for bad in ("1", "-0.1", "nan", "x", "inf"):
        assert dialect.parse(w, f"D1 → haul M-03 nerve[{bad}]\n")[1]
    assert dialect.parse(World(7, "race", "5.23"), "D1 → haul M-03 nerve[0.3]\n")[1]


@given(seed=SEEDS)
def test_a_probe_alone_plays_5_23_exactly(seed):
    a, b = World(seed, "race", "5.23"), World(seed, "race", "5.24")
    a.run_hours(3)
    b.run_hours(3)
    assert a.to_json() | {"rules": ""} == b.to_json() | {"rules": ""}


@settings(max_examples=15)
@given(data=st.data(), seed=SEEDS)
def test_two_unruly_seats_keep_the_books_and_replay_bit_for_bit(data, seed):
    """Drones sent to the hive's own doorstep, soldiers sent anywhere."""
    m = Match(seed, "race", {"P": "mind", "H": "mind"}, rouses=3, rules="5.24")
    home = m.world.hive.home
    while not m.done:
        for seat in ("P", "H"):
            if seat == "H":
                text = data.draw(hive_reply(m.world))
            elif data.draw(st.booleans()):
                text = reply(m.world, data)
            else:
                text = "\n".join(f"{d} → haul {data.draw(st.sampled_from(home))} nerve[{data.draw(st.sampled_from([0, 0.3, 0.9]))}]"
                                 for d in m.world.ships)
            try:
                m.submit(seat, text)
            except Refused:
                m.submit(seat, EMPTY)
        books_balance(m.world)
    again, problems = Match.replay(json.loads(json.dumps(m.to_tape())))
    assert problems == [] and again.world.to_json() == m.world.to_json()

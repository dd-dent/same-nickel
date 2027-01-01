"""Rules 5.27, the rig and the wreck: something of the probe's stays at a rock, and dead metal is dinner.

{state:intensity|bolting[0.7]|chewing[0.6]|} Tables set by hand for what each part does; Hypothesis
for what must hold whatever happens: the books close with slugs in the air, and tapes replay.
"""

import json
import re

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg, dialect, fight, hive_dialect, rig, senses
from sn5.dialect import parse
from sn5.hive import NEST, Site, body_of, body_pellets
from sn5.mass import G_PER_T, total
from sn5.match import Match, Refused
from sn5.system import sunlit
from sn5.world import World
from strategies import reply
from test_hive import EMPTY, hive_reply
from test_properties import SEEDS, books_balance

T = G_PER_T


def yard(seats=("P", "H"), seed=7, want=0, rules="5.27"):
    """A world with one rig on its stand at RING, meant for a home rock (or the n-th rock)."""
    w = World(seed, "race", rules, seats=seats)
    w.mode = "sandbox"
    rocks = [r for r in w.hive.home if r not in w.hive.sites] if w.hive else sorted(w.rocks)
    q = w.rigs["S1"] = rig.Rig("S1", w.k("RIG"), rocks[want])
    w.next_rig = 2
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    return w, q, rocks[want]


def stand(soldiers=0.0, workers=0.0, bored=True, pellets=200, seed=7, lit=True, **kw):
    """The same rig already bolted on, with ants around it, and nobody walking."""
    w, q, rid = yard(seed=seed, **kw)
    for was in (lit, not lit):  # to the first quarter hour of the next day there, or the next night (1.8 of 9.6 h)
        while sunlit(*w.rocks[rid].rail.pos(w.t)) == was:
            w.t += cfg.HOUR / 4
    if lit:
        w.t = -(-w.t // cfg.HOUR) * cfg.HOUR
    q.at, q.up = rid, True
    for d in w.ships.values():
        d.task = {"do": "hold"}
    s = w.hive.sites[rid] = Site(rid, bored=bored, depth=w.k("HIVE")["bore_g_h"])
    s.castes["soldier"], s.castes["worker"] = body_of(int(soldiers * T)), body_of(int(workers * T))
    s.pellets = body_pellets(int(pellets * T))
    w.hive.weights["guard"], w.hive.weights["forage"] = {rid: 1000}, {rid: 1000}
    w.hive.weights["hold"] = {r: 9999 for r in [NEST, *w.rocks]}
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    return w, q, rid, s


def half_an_hour(w):
    for _ in range(cfg.STEPS_PER_H // 2):
        w.step()


def balance(w):
    assert w.mass_total() == w.mass0 and w.nickel_total() == w.ni0


def kinds(w, *names):
    return [e for e in w.events if e["kind"] in names]


# -- the rig itself
def test_a_built_rig_goes_out_with_the_next_drone_and_is_bolted_on():
    w, q, rid = yard()
    far = next(r for r in sorted(w.rocks) if r not in w.hive.home)
    w.ships["D1"].task = {"do": "haul", "rock": far}
    w.run_hours(12)
    (out,), (up,) = kinds(w, "rig_out"), kinds(w, "rig_up")
    assert out["to"] == up["rock"] == rid and q.up and q.at == rid
    d = w.ships["D1"]
    assert (d.dry_fe, d.dry_ni) == (cfg.DRONE_FE, cfg.DRONE_NI)
    legs = [(e["frm"], e["to"]) for e in kinds(w, "depart")]
    assert legs[:2] == [("RING", rid), (rid, "RING")]  # home to fill up before its own rock
    balance(w)


def test_a_drone_that_hauls_from_that_rock_stays_and_cuts():
    w, q, rid = yard()
    w.ships["D1"].task = {"do": "haul", "rock": rid}
    while not kinds(w, "chunk_cut"):
        w.step()
    assert q.up and len(kinds(w, "depart")) == 2  # out, and home with its chunk
    balance(w)


@pytest.mark.parametrize("order", ["home", "rest", "hold"])
def test_a_drone_called_back_on_the_way_brings_the_rig_home(order):
    w, q, rid = yard()
    d = w.ships["D1"]
    d.task = {"do": "haul", "rock": rid}
    while not kinds(w, "rig_out"):
        w.step()
    w.run_hours(1)
    w.set_task("D1", {"do": order})
    while d.at is None:
        w.step()
    w.step()
    assert (q.at, q.up) == ((rid, True) if order == "hold" else ("RING", False))  # hold keeps a flight's course
    assert d.dry == cfg.DRONE_FE + cfg.DRONE_NI
    balance(w)


def test_a_rig_works_in_sunlight_alone_and_leaves_the_slag():
    w, q, rid, s = stand(lit=True)
    rock = w.rocks[rid]
    m0 = rock.mass
    w.run_hours(1)
    sawn = m0 - rock.mass
    assert sawn == w.k("RIG")["saw_step"] * cfg.STEPS_PER_H
    assert rock.debris["slag"] + sum(q.slung.values()) == sawn
    assert q.slung["ni"] and w.sling[0]["ni"] == q.slung["ni"]
    balance(w)
    w, q, rid, s = stand(lit=False)
    m0 = w.rocks[rid].mass
    half_an_hour(w)
    assert w.rocks[rid].mass == m0 and not w.sling and q.why == "in the giant's shadow"


def test_slugs_land_after_their_flight_and_come_out_of_a_furnace_as_nickel():
    w, q, rid, s = stand()
    h = rig.flight_h(w, rid, w.t + cfg.HOUR)
    w.run_hours(1)
    assert abs(w.sling[0]["due"] - (w.t + h * cfg.HOUR)) <= 0.02 * cfg.HOUR
    assert w.k("RIG")["flight_h"][0] <= h <= w.k("RIG")["flight_h"][1]
    w.run_hours(60)
    first = kinds(w, "bundle_caught")[0]
    assert first["t_"] >= 200 and first["ni_t"] > 0
    assert any(e["chunk"] == first["chunk"] for e in kinds(w, "nickel_harvested"))
    assert w.stock["ni"] > 0
    books_balance(w)


def test_what_a_lost_rig_threw_still_arrives():
    w, q, rid, s = stand()
    w.run_hours(6)
    thrown = sum(q.slung.values())
    q.hull = 1
    s.castes["soldier"] = body_of(20 * T)
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    w.run_hours(1)
    assert not w.rigs and kinds(w, "rig_lost")
    d = w.rocks[rid].debris
    assert d["ni"] >= 20 * T and d["fe"] >= 90 * T
    w.run_hours(20)
    assert not w.sling and not w.track
    assert round(sum(e["t_"] for e in kinds(w, "bundle_caught")) * T) >= thrown
    balance(w)


def test_a_spent_rock_ends_the_rigs_work():
    w, q, rid, s = stand()
    from sn5.mass import take
    take(w.rocks[rid].pool, w.rocks[rid].mass - 40 * T)
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    w.run_hours(30)
    assert w.rocks[rid].mass == 0 and kinds(w, "rig_done") and not w.sling and not w.track
    balance(w)


# -- the fight for it
@pytest.mark.parametrize("soldiers, breaks", [(10, False), (18, False), (26, True), (40, True)])
def test_in_sunlight_about_22_tonnes_break_a_rig(soldiers, breaks):
    w, q, rid, s = stand(soldiers=soldiers)
    w.run_hours(5)
    assert (not w.rigs) is breaks and (s.grams("soldier") > 0) is breaks
    assert kinds(w, "rig_under_fire") and kinds(w, "fought")
    balance(w)


def test_in_the_dark_it_cannot_saw():
    w, q, rid, s = stand(soldiers=10, lit=False)
    half_an_hour(w)
    assert s.grams("soldier") == total(body_of(10 * T), ("fe", "ni", "ice")) and q.hull < q.whole
    balance(w)


def test_a_drone_beside_it_draws_the_fire():
    w, q, rid, s = stand(soldiers=5)
    d = w.ships["D1"]
    d.at, d.task, d.prop, d.fuel = rid, {"do": "haul", "rock": rid, "nerve": 0}, d.tank, cfg.D_TANK
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    w.step()
    assert d.hull < fight.HULL and q.hull == q.whole


def test_nobody_digs_in_beside_a_rig_that_sees_them():
    w, q, rid, s = stand(workers=30, bored=False)
    w.run_hours(1)
    assert s.bore == 0 and w.hive.slain["worker"] > 0
    w, q, rid, s = stand(workers=30, bored=False, lit=False)
    while not s.bore:  # the hive moves once an hour
        w.step()
        assert not sunlit(*w.rocks[rid].rail.pos(w.t))


# -- dinner
def wreck(workers, drone_at=False):
    w, q, rid, s = stand(workers=workers, seed=7)
    rig.break_up(w, q)
    if drone_at:
        w.ships["D1"].at = rid
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    return w, rid, s


def test_workers_eat_a_wreck_before_ore_and_keep_the_same_share():
    w, rid, s = wreck(50)
    d, m0 = w.rocks[rid].debris, w.rocks[rid].mass
    w.run_hours(4)
    assert w.rocks[rid].mass == m0 and total(d, ("fe", "ni")) == 110 * T - 4 * 5 * T
    w.run_hours(30)
    assert total(d, fight.DEBRIS) == 0 and w.rocks[rid].mass < m0
    balance(w)


def test_nobody_comes_out_to_eat_under_a_docked_drone():
    w, rid, s = wreck(50, drone_at=True)
    before = dict(w.rocks[rid].debris)
    w.run_hours(2)
    assert w.rocks[rid].debris == before


def test_a_drone_takes_the_wreck_home_first():
    w, rid, s = wreck(0)
    d = w.ships["D1"]
    d.at, d.task, d.prop, d.fuel = rid, {"do": "haul", "rock": rid}, d.tank, cfg.D_TANK
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    w.run_hours(4)
    (cut,) = kinds(w, "chunk_cut")
    assert cut["salvage_t"] == 110 and total(w.rocks[rid].debris, ("fe", "ni")) == 0
    assert "salvage" not in w.yard and "salvage" not in (d.cargo or {})
    balance(w)


def test_a_rig_slings_a_wreck_before_it_saws():
    w, q, rid, s = stand()
    rock = w.rocks[rid]
    rock.debris["fe"], rock.debris["ni"] = 5 * T, 5 * T
    w.mass0, w.ni0, m0 = w.mass_total(), w.nickel_total(), rock.mass
    half_an_hour(w)
    sawn = w.k("RIG")["saw_step"] * (cfg.STEPS_PER_H // 2)
    assert total(rock.debris, ("fe", "ni")) == 0 and m0 - rock.mass == sawn - 10 * T
    balance(w)


def test_a_drone_driven_off_drops_the_wreck_where_it_lay():
    w, rid, s = wreck(0)
    before = {k: w.rocks[rid].debris[k] for k in ("fe", "ni")}
    d = w.ships["D1"]
    d.at, d.task, d.prop, d.fuel, d.hull = rid, {"do": "haul", "rock": rid}, d.tank, cfg.D_TANK, fight.HULL // 2 + 10_000
    s.castes["soldier"] = body_of(20 * T)
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    while not kinds(w, "driven_off"):
        w.step()
    after = w.rocks[rid].debris
    assert after["ni"] == before["ni"] and after["fe"] - before["fe"] <= 10 * T  # pellets are half iron
    balance(w)


def test_older_wrecks_stay_inedible():
    w = World(7, "race", "5.26", seats=("P", "H"))
    rid = next(r for r in sorted(w.hive.sites) if r != NEST)
    w.rocks[rid].debris["ni"] = 5 * T
    w.run_hours(3)
    assert w.rocks[rid].debris["ni"] == 5 * T and w.rigs is None and "rigs" not in w.to_json()


# -- whatever happens
@given(soldiers=st.floats(0, 60), workers=st.floats(0, 80), bored=st.booleans(), pellets=st.floats(0, 80),
       lit=st.booleans(), drone=st.none() | st.floats(0, 0.9), hours=st.integers(1, 30))
def test_any_fight_over_a_rig_keeps_the_books(soldiers, workers, bored, pellets, lit, drone, hours):
    w, q, rid, s = stand(soldiers, workers, bored, pellets, lit=lit)
    if drone is not None:
        d = w.ships["D1"]
        d.at, d.task, d.prop, d.fuel = rid, {"do": "haul", "rock": rid, "nerve": int(drone * fight.HULL)}, d.tank, cfg.D_TANK
        w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    for _ in range(hours):
        w.run_hours(1)
        balance(w)
        assert min(w.rocks[rid].debris.values()) >= 0
        assert all(0 < x.hull <= x.whole for x in w.rigs.values())
    dialect.report(w, "P")
    hive_dialect.report(w)


@settings(max_examples=8)
@given(seed=SEEDS, data=st.data())
def test_a_race_with_rigs_in_it_replays(seed, data):
    """Both seats order at random, but rigs cost nothing here and the probe asks for one every day."""
    free = {**cfg.BY_RULES["5.27"]["BUILDS"], "rig": {"ni": 0, "fe": 0, "cast_h": 1.0, "assemble_h": 1.0}}
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(cfg.BY_RULES["5.27"], "BUILDS", free)
        m = Match(seed, "race", {"P": "mind", "H": "mind"}, 3)
        while not m.done:
            rock = data.draw(st.sampled_from([r for r in m.world.hive.home if m.world.rocks[r].mass > 0]))
            probe = reply(m.world, data) if data.draw(st.booleans()) else f"D1 → haul {rock}"
            for seat, text in (("P", probe + f"\nbuild → rig {rock}"), ("H", data.draw(hive_reply(m.world)))):
                try:
                    m.submit(seat, text)
                except Refused as e:
                    assert e.refusals
                    m.submit(seat, EMPTY if seat == "H" else f"D1 → haul {rock}\nbuild → rig {rock}")
            books_balance(m.world)
        assert m.world.next_rig > 1
        again, problems = Match.replay(json.loads(json.dumps(m.to_tape())))
    assert problems == [] and again.world.to_json() == m.world.to_json()


# -- what each seat is told
def test_orders_for_a_rig():
    w, q, rid = yard()
    other = next(r for r in sorted(w.rocks) if r != rid)
    orders, refused = parse(w, f"S1 → plant {other}\nbuild → rig {rid}")
    assert not refused and orders["rigs"] == {"S1": other} and orders["builds"] == [{"kind": "rig", "target": rid}]
    dialect.apply(w, json.loads(json.dumps(orders)))
    assert q.want == other
    for bad in ("S1 → plant M-99", "S9 → plant M-01", "S1 → home", "build → rig M-99"):
        _, refused = parse(w, bad)
        assert refused and "fix:" in refused[0], bad
    assert parse(w, "build → rig") [0]["builds"] == ["rig"]  # allowed: it waits at RING, and the report says so
    q.want = None
    assert "S1 → plant ROCK" in dialect.report(w, "P")
    q.at, q.up = other, True
    assert "can't be moved" in parse(w, f"S1 → plant {rid}")[1][0]
    assert parse(World(7, rules="5.26"), "build → rig M-01")[1]


def test_the_probe_is_told_what_a_rig_would_bring_and_what_it_brings():
    w, q, rid = yard()
    text = dialect.report(w, "P")
    assert f"S1 → plant {rid}" in text and "S1 stands at RING" in text
    del w.rigs["S1"]
    text = dialect.report(w, "P")
    assert "no rig yet: build → rig ROCK" in text and "of Ni a day" in text
    w, q, rid, s = stand(soldiers=3)
    w.run_hours(6)
    text = dialect.report(w, "P")
    assert f"S1|bolted to {rid}" in text and "&status:slugs|" in text and "spat slag at S1 from h" in text
    assert NEST not in text


@pytest.mark.parametrize("seed", [1, 2, 3, 7, 11, 31])
def test_the_offer_says_when_the_first_chunk_lands(seed):
    """Round 26: two probes passed on the rig because the offer didn't say when it would pay."""
    w = World(seed, "race", seats=("P",))
    w.stock["ni"], w.stock["fe"] = 30 * T, 120 * T
    line = next(x for x in dialect.report(w, "P").splitlines() if "no rig yet" in x)
    rid, h = re.search(r"chunk from (\S+) is at RING about h(\d+)", line).groups()
    dialect.apply(w, parse(w, f"D1 → haul {rid}\nbuild → rig {rid}")[0])
    while not kinds(w, "bundle_caught"):
        w.run_hours(1)
    late = w.t / cfg.HOUR - int(h)
    assert -6 <= late <= 6, late


def test_a_probe_with_no_drone_to_carry_it_gets_no_hour():
    w = World(7, "race", seats=("P",))
    w.stock["d"], w.ships["D1"].fuel = 0, 100_000
    line = next(x for x in dialect.report(w, "P").splitlines() if "no rig yet" in x)
    assert "on 250 kg of D or more, and none here has it" in line and "about h" not in line
    w.ships["D1"].at, w.ships["D1"].fuel = min(w.rocks), 255_000  # out, with enough aboard now but not once it's home
    line = next(x for x in dialect.report(w, "P").splitlines() if "no rig yet" in x)
    assert "what the ones away bring home" in line and "about h" not in line


def test_a_lost_rig_is_said_to_have_been_shot():
    w, q, rid, s = stand(soldiers=26)
    w.run_hours(5)
    w.ships["D1"].task = {"do": "haul", "rock": rid}  # so the rocks table shows it, wherever it ranks
    text = dialect.report(w, "P")
    assert f"S1 is gone: something on {rid} spat slag at it from h" in text
    assert "something there broke S1 after h" in text


def test_a_days_worth_is_what_a_day_brings():
    w, q, rid, s = stand()
    ni, on = rig.day(w, rid)
    period = w.rocks[rid].rail.period / cfg.HOUR
    w.run_hours(round(period))
    assert q.slung["ni"] == pytest.approx(ni * round(period) / 24, rel=0.06)


def test_the_hive_feels_a_rig_and_is_offered_the_sum():
    w, q, rid = yard()
    q.at, q.up = rid, True
    w.run_hours(24)
    felt = "\n".join(senses.hive_lines(w, 0))
    assert f"something is bolted to {rid}" in felt
    text = hive_dialect.report(w)
    assert f"something bolted to {rid} saws there since h" in text
    assert "alone it takes about 22 t arriving together to break it" in text and "13 t of that" in text


def test_the_offered_march_breaks_the_rig_and_its_workers_eat_it():
    """Taken word for word by a hive that does nothing else, with the metal to breed; the number is its own (5.28)."""
    w, q, rid = yard()
    q.at, q.up = rid, True
    w.hive.sites[NEST].larder["ni"] = 30 * T
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    w.run_hours(24)
    offer = next(x for x in hive_dialect.report(w).splitlines() if x.startswith(f"&status:offer|something bolted to {rid}"))
    lines = re.findall(r"\{state:(?:weighted|march)\|.*?\|\}", offer)
    assert len(lines) == 4
    orders, refused = parse(w, "\n".join(lines).replace("gather N t", "gather 25 t"), "H")
    assert not refused
    dialect.apply(w, orders)
    for _ in range(6):
        w.hive.stuck = []
        w.run_hours(24)
    assert kinds(w, "rig_lost") and w.hive.sites[rid].bored
    assert w.rocks[rid].debris["ni"] == 0
    balance(w)


def test_one_camp_and_a_lower_goal():
    w = World(7, "race", seats=("P", "H"))
    assert len(w.hive.sites) == 2 and w.k("HIVE")["target_bank"] == 115 * T
    assert "opened the richest of them" in hive_dialect.report(w)

"""Rules 5.29: a cruise cap starts with the next leg.

{state:intensity|patting_a_dead_drone[0.6]|relieved[0.7]|} Under 5.28 a cap ordered for a drone in
flight braked it in mid-coast. In round 28 that ran two loaded drones dry at RING's door.
"""

import json
from pathlib import Path

import pytest
from hypothesis import assume, example, given, settings
from hypothesis import strategies as st

from sn5 import cfg, dialect, flight
from sn5.dialect import parse
from sn5.match import Match
from sn5.server import MatchServer
from sn5.world import World

STEPS_PER_H = cfg.STEPS_PER_H
TAPES = Path(__file__).parents[1] / "tapes"


def order(w, text):
    orders, refused = parse(w, text, "P")
    assert not refused, refused
    dialect.apply(w, orders)
    return orders


def flying(seed, rock, cap, minutes=20, home=False, rules="5.29"):
    """A world with D1 some minutes into a leg, out to its rock or home with a chunk, or None if it isn't that long."""
    w = World(seed, "sandbox", rules=rules, seats=("P",))
    rid = sorted(w.rocks)[rock % len(w.rocks)]
    order(w, f"D1 → haul {rid} chunk[100] cruise[{cap}]")
    d = w.ships["D1"]
    for _ in range(100 * STEPS_PER_H):
        if d.at is None and d.dest == ("RING" if home else rid):
            break
        w.step()
    for _ in range(minutes * STEPS_PER_H // 60):
        w.step()
    ok = "D1" in w.ships and d.at is None and d.dest == ("RING" if home else rid) and d.prop > 0 and d.fuel > 0
    return (w if ok else None), rid


def leg(w, hours=40):
    """Fly the leg out: (when it docked, ice and D aboard then), or where it is if it never does."""
    n = len(w.events)
    for _ in range(hours * STEPS_PER_H):
        w.step()
        e = next((e for e in w.events[n:] if e["kind"] == "arrive" and e["ship"] == "D1"), None)
        d = w.ships.get("D1")
        if e or d is None:
            return (e and e["t"], e and e["prop_t"], d and d.prop, d and d.fuel)
        n = len(w.events)
    return (None, d.x, d.y, d.prop, d.fuel)


@settings(max_examples=60, deadline=None)
@given(st.integers(0, 10_000), st.integers(0, 30), st.sampled_from([0, 4, 10, 25]), st.integers(1, 240), st.booleans(),
       st.sampled_from([0, 2, 5, 10, 40]))
def test_a_cap_ordered_in_flight_never_changes_the_leg_being_flown(seed, rock, cap, minutes, home, new):
    a, rid = flying(seed, rock, cap, minutes, home)
    assume(a is not None)
    b, _ = flying(seed, rock, cap, minutes, home)
    order(a, f"D1 → haul {rid} chunk[100] cruise[{cap}]")
    order(b, f"D1 → haul {rid} chunk[100] cruise[{new}]")
    assert leg(a) == leg(b)
    d = b.ships.get("D1")
    if d is not None and d.at is not None:  # and the leg after it flies under the new one
        for _ in range(60 * STEPS_PER_H):
            if d.at is None or "D1" not in b.ships:
                break
            b.step()
        assert d.at is not None or d.cruise == new * 1000


def test_under_528_the_same_order_changed_the_leg():
    legs = []
    for new in (0, 5):
        w, rid = flying(7, 9, 0, rules="5.28")
        order(w, f"D1 → haul {rid} chunk[100] cruise[{new}]")
        legs.append(leg(w))
    assert legs[0] != legs[1]


@pytest.mark.parametrize("n, rouse", [(501, 6), (502, 3)])
def test_the_two_drones_of_round_28_come_home(n, rouse):
    """The tapes' own orders up to the cap that killed D1, under the new rules."""
    tape = json.loads(next(TAPES.glob(f"{n}-*.json")).read_text())
    for rules, home in (("5.28", False), ("5.29", True)):
        w = World(tape["seed"], "race", rules=rules, seats=("P", "H"))
        for d in range(rouse + 1):
            if d == rouse:
                assert w.ships["D1"].at is None and w.ships["D1"].dest == "RING"
            for r in sorted((r for r in tape["replies"] if r["rouse"] == d), key=lambda r: r["seat"]):
                dialect.apply(w, json.loads(json.dumps(r["orders"])))
            t0 = w.t
            w.run_hours(24)
        came = [e for e in w.events if e["kind"] == "arrive" and e["ship"] == "D1" and e["at"] == "RING" and e["t"] >= t0]
        assert bool(came) is home
        assert any(e["kind"] == "tanks_dry" for e in w.events) is not home


def test_a_rest_doesnt_lose_the_cap_of_the_order_after_it():
    """It did until now: the rest set the cap to none, and nothing set it again."""
    for rules, cap in (("5.28", 0.0), ("5.29", 5000.0)):
        w = World(7, "sandbox", rules=rules, seats=("P",))
        order(w, f"D1 → rest then haul {sorted(w.rocks)[3]} cruise[5]")
        for _ in range(30 * STEPS_PER_H):
            w.step()
            if w.ships["D1"].at is None:
                break
        assert w.ships["D1"].at is None and w.ships["D1"].cruise == cap


def test_the_reply_and_the_report_say_when_the_cap_starts(tmp_path):
    srv = MatchServer(tmp_path)
    m = Match(7, "race", {"P": "mind", "H": "mind"})
    srv._live["m"] = m
    srv._save("m", m)
    rid = sorted(m.world.rocks)[3]
    assert "said" not in srv.orders("m", "P", f"D1 → haul {rid} cruise[5]")
    m.pending.clear()
    order(m.world, f"D1 → haul {rid}")
    for _ in range(STEPS_PER_H // 3):
        m.world.step()
    assert m.world.ships["D1"].at is None
    said = srv.orders("m", "P", f"D1 → haul {rid} cruise[5]")["said"]
    want = "cruise[5] starts when it next leaves a dock; until it docks it flies without a cap, as it left"
    assert said == [f"&status:D1|in flight at h0|{want}|"]
    order(m.world, f"D1 → haul {rid} cruise[5]")
    assert want in dialect.ship_line(m.world, m.world.ships["D1"])


def test_a_slow_drone_called_home_is_said_to_stay_slow():
    """The order that most looks like `hurry` and isn't: home and rest carry no cap, so they take off the one it has."""
    w, rid = flying(7, 3, 5)
    for text in ("D1 → home", "D1 → rest"):
        orders, refused = parse(w, text, "P")
        assert not refused
        assert "full drive starts when it next leaves a dock; until it docks it flies under the cruise[5]" in dialect.order_notes(w, orders)[0]
    order(w, "D1 → home")
    assert "under the cruise[5] it left with" in dialect.ship_line(w, w.ships["D1"])


def sized_and_flown(w, watch):
    """Run until D1 is home, dry or gone: how that went, and whether the crew's last sum for its load came out to the gram."""
    d, sums, inner, step = w.ships["D1"], [], World._home_leg_ok, flight.step
    copies = {}

    def spy_step(c, *args, **kw):
        out = step(c, *args, **kw)
        if c is not d:
            copies["last"] = (c.prop, c.fuel)
        return out

    def spy(self, ship, rock, grams, t):
        ok = inner(self, ship, rock, grams, t)
        if ok and grams:
            sums.append((grams, copies.get("last")))
        return ok

    watch.setattr(World, "_home_leg_ok", spy)
    watch.setattr(flight, "step", spy_step)
    n = len(w.events)
    for _ in range(150 * STEPS_PER_H):
        w.step()
        for e in w.events[n:]:
            if e.get("ship") == "D1" and e["kind"] in ("tanks_dry", "lost"):
                return e["kind"], False
            if e.get("ship") == "D1" and e["kind"] == "arrive" and e["at"] == "RING":
                load = d.cargo_mass
                return "home", (load, (d.prop, d.fuel)) in sums
        n = len(w.events)
    return "out", False


@settings(max_examples=40, deadline=None)
@given(st.integers(0, 10_000), st.integers(0, 30), st.sampled_from([0, 5, 10]), st.sampled_from([3, 5, 10, 15]))
@example(7, 6, 0, 10)
def test_a_load_is_sized_for_the_cap_it_flies_home_under(seed, rock, cap, new):
    """The leg out was flown under the old cap; the crew at the rock must size for the new one. They fly the very leg
    in their heads: same ice and D at RING, to the gram."""
    w = World(seed, "sandbox", rules="5.29", seats=("P",))
    rid = sorted(w.rocks)[rock % len(w.rocks)]
    order(w, f"D1 → haul {rid} chunk[400] cruise[{cap}]")
    for _ in range(STEPS_PER_H // 6):
        w.step()
    d = w.ships["D1"]
    assume(d.at is None and w.rocks[rid].mass > 400 * 10**6)
    order(w, f"D1 → haul {rid} chunk[400] cruise[{new}]")
    with pytest.MonkeyPatch.context() as watch:
        how, exact = sized_and_flown(w, watch)
    assert how == "home" and exact


@settings(max_examples=60, deadline=None)
@given(st.integers(0, 10_000), st.integers(0, 30), st.sampled_from([3, 5, 10, 15]), st.integers(1, 700), st.sampled_from([50, 400]),
       st.sampled_from(["cap", "retask", "hold"]), st.integers(1, 15))
def test_an_order_given_under_the_saw_sizes_the_load_again(seed, rock, new, steps, chunk, kind, n):
    """A new cap, another rock, or a hold and on again: a drone runs dry only if what it had cut was already too much,
    and then the table has said so."""
    w = World(seed, "sandbox", rules="5.29", seats=("P",))
    rids = sorted(w.rocks)
    rid, other = rids[rock % len(rids)], rids[(rock + n) % len(rids)]
    order(w, f"D1 → haul {rid} chunk[{chunk}]")
    d = w.ships["D1"]
    for _ in range(60 * STEPS_PER_H):
        if d.cutting:
            break
        w.step()
    for _ in range(steps):
        w.step()
    assume(d.cutting and w.rocks[rid].mass > 400 * 10**6 and w.rocks[other].mass > 400 * 10**6)
    mass = w.mass_total()  # with the saw running
    if kind == "hold":
        order(w, "D1 → hold")
        for _ in range(n * 5 * STEPS_PER_H):
            w.step()
    order(w, f"D1 → haul {other if kind == 'retask' else rid} chunk[400] cruise[{new}]")
    k = len(w.events)
    with pytest.MonkeyPatch.context() as watch:
        how, exact = sized_and_flown(w, watch)
    assert w.mass_total() == mass
    at_rock = kind != "retask" or any(e["kind"] == "arrive" and e["at"] == other for e in w.events[k:])
    if how != "home" and at_rock:
        assert any("too_much_cut_t" in e for e in w.events[k:] if e["kind"] == "short_load")
    elif how == "home":
        assert exact or any("too_much_cut_t" in e for e in w.events[k:])


def test_an_adrift_drone_isnt_said_to_be_on_its_way():
    w, rid = flying(7, 3, 0)
    w.ships["D1"].prop = 0
    line = dialect.ship_line(w, w.ships["D1"])
    assert line.startswith(f"&status:D1|adrift, was bound for {rid}|") and "→ " + rid not in line.split("|standing")[0]


def test_a_docked_drone_low_on_d_isnt_simply_told_to_haul():
    w = World(7, "sandbox", rules="5.29", seats=("P",))
    d = w.ships["D1"]
    d.fuel, w.stock["d"] = 299_000, 0
    order(w, "D1 → hold")
    line = next(x for x in dialect.report(w, "P").split("\n") if "D1 holds at RING" in x)
    d.fuel = cfg.D_RESERVE + 10_000
    line = next(x for x in dialect.report(w, "P").split("\n") if "D1 holds at RING" in x)
    assert "give it a haul|but with" in line and f"{cfg.D_RESERVE // 1000} kg to leave RING again" in line
    d.fuel = cfg.D_RESERVE - 1000
    line = next(x for x in dialect.report(w, "P").split("\n") if "D1 holds at RING" in x)
    assert "it can't leave" in line and "give it a haul" not in line and "again" not in line


def tape_at(n, rouse):
    tape = json.loads(next(TAPES.glob(f"{n}-*.json")).read_text())
    tape["replies"] = [r for r in tape["replies"] if r["rouse"] < rouse]
    tape["summaries"] = tape["summaries"][:rouse]
    return Match.replay(tape)[0].world


def test_what_the_hives_of_round_28_read_about_broken_rigs_and_spent_rocks():
    from sn5 import hive_dialect
    text = hive_dialect.report(tape_at(504, 5))
    offer = next(x for x in text.split("\n") if x.startswith("&status:offer|"))
    assert "M-01" not in offer and "guard M-02" in offer
    assert "but the rock is spent, and there is nothing left for workers to dig in to" in text
    text = hive_dialect.report(tape_at(505, 5))
    assert "something was bolted to M-09" in text and "until your soldiers broke it at h97|" in text
    assert "something is bolted to M-09" not in text and "something bolted to M-09" not in text


def test_a_rigs_day_counts_the_guard_that_feeds_it():
    w = tape_at(504, 3)
    with_guard = dialect._rig_day(w, "M-01", [w.ships["D1"]])
    alone = dialect._rig_day(w, "M-01")
    ni = [float(x.split("≈")[1].split(" t")[0]) for x in (alone, with_guard)]
    assert ni[1] == pytest.approx(ni[0] * (1 + w.ships["D1"].pace / 4), abs=0.2) and "D1 sawing for it too" in with_guard


def test_nobody_waits_for_nothing():
    from sn5 import hive_dialect
    assert "0.0 t short" not in hive_dialect.report(World(45447, "race", rules="5.29", seats=("P", "H")))

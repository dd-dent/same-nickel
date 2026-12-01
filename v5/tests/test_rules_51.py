"""Rules 5.1: the playtest fixes (tape 08's falls, the cancel verb) and the rebalance."""

import pytest

from sn5 import cfg, flight
from sn5.dialect import parse
from sn5.match import Match, Refused
from sn5.world import Ship, World


def _home_trip(w, rock, chunk_t, t0h, heavy_aware):
    s = Ship("X")
    s.prop = s.tank
    s.cargo = {"slag": chunk_t * 1_000_000, "fe": 0, "ni": 0}
    t = t0h * cfg.HOUR
    s.x, s.y, s.vx, s.vy = rock.rail.state(t)
    for _ in range(int(16 * cfg.HOUR / cfg.DT)):
        arrived, *_ = flight.step(s, w.station, t, cfg.DT, heavy_aware=heavy_aware)
        t += cfg.DT
        if s.x * s.x + s.y * s.y < cfg.R_GIANT ** 2:
            return "fell"
        if arrived:
            return "ok"
    return "late"


def test_the_5_0_fall_reproduces_and_5_1_routing_and_cap_avoid_it():
    w = World(1)
    rock = w.rocks["M-09"]  # found by fuzzing: falls homebound at 450 t, t0 = h3, under 5.0
    assert _home_trip(w, rock, 450, 3, heavy_aware=False) == "fell"
    assert _home_trip(w, rock, 400, 3, heavy_aware=True) == "ok"


@pytest.mark.parametrize("seed", [2, 3])
def test_every_rock_comes_home_with_a_full_chunk_under_5_1(seed):
    w = World(seed, rules="5.1")
    cap = w.k("CHUNK_MAX") // 1_000_000
    for rock in w.rocks.values():
        assert _home_trip(w, rock, cap, 7, heavy_aware=True) == "ok", rock.id


def test_the_cap_is_explained_in_5_1_and_absent_in_5_0():
    _, refused = parse(World(3, rules="5.1"), "D1 → haul M-01 chunk[401]")
    assert refused and "giant" in refused[0] and "400" in refused[0]
    orders, refused = parse(World(3, rules="5.0"), "D1 → haul M-01 chunk[2000]")
    assert not refused and orders["tasks"]["D1"]["chunk"] == 2_000_000_000


def test_cancel_drops_only_builds_still_waiting_and_is_refused_under_5_0():
    w = World(3, rules="5.1")
    w.stock["ni"] = w.stock["fe"] = 10_000 * 1_000_000
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    for kind in ("drone", "furnace", "drone", "drone"):
        w.queue_build(kind)
    w.run_hours(1)  # the head starts casting; the rest wait
    assert [(b["kind"], b["stage"]) for b in w.builds] == [
        ("drone", "cast"), ("furnace", "wait"), ("drone", "wait"), ("drone", "wait")]
    assert w.cancel_build("drone") == 1  # the newest waiting drone
    assert [b["kind"] for b in w.builds] == ["drone", "furnace", "drone"]
    assert w.cancel_build("refinery") == 0 and w.events[-1]["kind"] == "cancel_missed"
    assert w.cancel_build("all") == 2
    assert [(b["kind"], b["stage"]) for b in w.builds] == [("drone", "cast")]  # casting stands
    assert w.mass_total() == w.mass0 and w.nickel_total() == w.ni0
    # in one reply, cancel runs before build: the queue ends with the new order at the back
    m = Match(3, "sandbox", {"P": "mind"}, 3, rules="5.1")
    m.world.queue_build("furnace")
    m.submit("P", "cancel → furnace\nbuild → refinery")
    assert [b["kind"] for b in m.world.builds] == ["refinery"]
    with pytest.raises(Refused):
        Match(3, "sandbox", {"P": "mind"}, 2, rules="5.0").submit("P", "cancel → all")


def test_rules_constants_inherit_and_5_0_is_untouched():
    w0, w1 = World(1, rules="5.0"), World(1, rules="5.1")
    assert w0.k("CHUNK_MAX") == cfg.CHUNK_MAX and w0.k("TARGET_NI") == cfg.TARGET_NI
    assert w0.k("BUILDS") is cfg.BUILDS and len(w0.ships) == cfg.START["drones"]
    assert w1.k("CHUNK_MAX") == 400 * 1_000_000 and len(w1.ships) == 1
    w1.set_task("D1", {"do": "haul", "rock": "M-01", "chunk": 900 * 1_000_000})  # past the parser
    assert w1.ships["D1"].task["chunk"] == 400 * 1_000_000


def test_a_5_1_drone_build_books_its_berth():
    w = World(3, rules="5.1")
    w.stock["ni"], w.stock["fe"] = 100 * 1_000_000, 100 * 1_000_000
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    w.queue_build("drone")
    w.run_hours(20)
    assert "D2" in w.ships
    spec = cfg.BY_RULES["5.1"]["BUILDS"]["drone"]
    assert w.stock_built["ni"] == spec["ni"] - cfg.DRONE["dry_ni"]
    assert w.mass_total() == w.mass0 and w.nickel_total() == w.ni0

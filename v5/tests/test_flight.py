import pytest

from sn5 import cfg, flight
from sn5.world import Ship, World


@pytest.mark.parametrize("loaded", [False, True])
@pytest.mark.parametrize("t0h", [0, 7])
@pytest.mark.parametrize("rules", ["5.10", "5.11"])
def test_every_rock_is_reachable_and_back(loaded, t0h, rules):
    """5.0 flight on seed 5's field; from 5.11 the flight the engine flies (heavy-aware, guarded),
    because the oddity lands where the seed puts it (round 9 CI: Q-1 sat behind the giant)."""
    w = World(5, rules=rules)
    modern = w.since("5.11")
    for rock in w.rocks.values():
        for src, dst in ((w.station, rock.rail), (rock.rail, w.station)):
            s = Ship("X")
            s.prop = s.tank
            if loaded:
                s.cargo = {"slag": 300_000_000, "fe": 90_000_000, "ni": 10_000_000}
            t = t0h * cfg.HOUR
            s.x, s.y, s.vx, s.vy = src.state(t)
            for _ in range(int(12 * cfg.HOUR / cfg.DT)):
                arrived, *_ = flight.step(s, dst, t, cfg.DT, heavy_aware=modern, guard=modern)
                t += cfg.DT
                assert s.x * s.x + s.y * s.y > cfg.R_GIANT ** 2
                if arrived:
                    break
            assert arrived, (rock.id, loaded)
            assert s.prop > 0


def test_burn_profile_has_a_turnover():
    w = World(7)
    w.set_task("D1", {"do": "haul", "rock": "M-02"})
    w.run_hours(3)
    kinds = [e["kind"] for e in w.events if e.get("ship") == "D1"]
    assert kinds[:2] == ["depart", "burn"]
    assert "turnover" in kinds and "arrive" in kinds
    assert kinds.index("burn") < kinds.index("turnover") < kinds.index("arrive")


def test_cruise_cap_saves_ice():
    used = {}
    for cruise in (0.0, 5_000.0):
        w = World(7)
        task = {"do": "haul", "rock": "M-02"}
        if cruise:
            task["cruise"] = cruise
        w.set_task("D1", task)
        w.run_hours(1.5)
        used[cruise] = w.ships["D1"].exhaust
    assert used[5_000.0] < used[0.0]

"""Regression tests from the PR #1 review (I1, M2, M3, N2)."""

import pytest

from sn5 import cfg, flight
from sn5.match import Match
from sn5.server import MatchServer
from sn5.world import Ship, World


def test_dry_ship_on_a_blocked_route_coasts_instead_of_crashing():
    w = World(5)
    s = Ship("X")
    s.prop = 0
    t = 0.0
    s.x, s.y, s.vx, s.vy = w.station.state(t)
    far = max(w.rocks.values(), key=lambda r: w.dist(w.station.pos(t), r.rail.pos(t)))
    assert flight.blocked(s.x, s.y, *far.rail.pos(t))
    for _ in range(360):
        arrived, phase, *_ = flight.step(s, far.rail, t, cfg.DT)
        t += cfg.DT
        assert phase == flight.COAST and not arrived
    assert s.prop == 0 and s.exhaust == 0


def _check(w):
    assert w.mass_total() == w.mass0
    assert w.nickel_total() == w.ni0


@pytest.mark.parametrize("seed", [2, 3, 7])  # the seeds that crashed before the fix
def test_sandbox_soak_conserves_every_rouse(seed):
    m = Match(seed, mode="sandbox", seats={"P": "rules"}, rouses=1)
    w = m.world
    for _ in range(60):  # drive rouses by hand so we can check between them
        m.done = False
        m.rouses = m.rouse + 1
        m._auto()
        _check(w)


def test_conservation_every_step_through_dry_tanks_and_a_loss():
    w = World(4, rules="5.0")
    w.set_task("D1", {"do": "haul", "rock": "M-01"})
    w.set_task("D2", {"do": "haul", "rock": "M-02"})
    w.ships["D2"].prop = cfg.RESERVE_PROP  # leaves with a thin tank
    w.mass0 = w.mass_total()  # the edit above is ours, not the world's
    for i in range(int(36 * cfg.HOUR / cfg.DT)):
        w.step()
        if i % 97 == 0:
            _check(w)
    # throw D1 at the giant: it must be booked as lost, mass and all
    s = w.ships["D1"]
    s.at, s.dest, s.x, s.y, s.vx, s.vy = None, "RING", cfg.R_GIANT * 1.01, 0.0, -50e3, 0.0
    for _ in range(50):
        w.step()
    assert "D1" not in w.ships and any(e["kind"] == "lost" for e in w.events)
    _check(w)


def test_unclassified_mass_key_fails_loudly():
    w = World(4)
    w.yard.append({"slag": 1, "fe": 1, "ni": 1, "mystery": 5})
    with pytest.raises(KeyError):
        w.mass_total()


def test_long_rules_match_has_no_recursion_limit():
    m = Match(1, mode="sandbox", seats={"P": "rules"}, rouses=1)
    import sys
    lim = sys.getrecursionlimit()
    sys.setrecursionlimit(120)
    try:
        for _ in range(5):
            m.done, m.rouses = False, m.rouse + 1
            m._auto()
    finally:
        sys.setrecursionlimit(lim)
    assert m.rouse == 6  # the constructor already ran rouse 1


def test_server_bounds_rouses(tmp_path):
    srv = MatchServer(tmp_path)
    with pytest.raises(ValueError):
        srv.match_new(seed=1, rouses=10_000)
    with pytest.raises(ValueError):
        srv.match_new(seed=1, mode="chaos")


def test_drone_hull_matches_its_build_cost():
    b = cfg.BUILDS["drone"]
    assert (cfg.DRONE["dry_fe"], cfg.DRONE["dry_ni"]) == (b["fe"], b["ni"])

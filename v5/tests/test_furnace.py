from sn5 import cfg
from sn5.furnace import HEAT, IDLE, Furnace, enthalpy, temperature


def _chunk():
    return {"id": "C1", "slag": 240_000_000, "fe": 140_000_000, "ni": 20_000_000}


def test_enthalpy_round_trip():
    for T in (100.0, 900.0, 1499.0, 1600.0, 1799.0, 1900.0):
        h = enthalpy(T, 240e3, 160e3)
        assert abs(temperature(h, 240e3, 160e3)[0] - T) < 1e-6


def test_full_chain_in_sunlight():
    f = Furnace()
    f.load(_chunk())
    ev, out = [], {"slag": 0, "alloy_fe": 0, "alloy_ni": 0}
    for _ in range(int(30 * cfg.HOUR / cfg.DT)):
        f.step(cfg.DT, True, lambda k, **kw: ev.append(k), out)
        if f.stage == IDLE:
            break
    assert ev == ["spun_up", "melted", "disc_formed", "slag_scooped", "nickel_harvested"]
    assert out == {"slag": 240_000_000, "alloy_fe": 140_000_000, "alloy_ni": 20_000_000}


def test_shadow_freezes_an_unfinished_disc():
    f = Furnace()
    f.load(_chunk())
    ev, out = [], {"slag": 0, "alloy_fe": 0, "alloy_ni": 0}
    emit = lambda k, **kw: ev.append(k)  # noqa: E731
    while "melted" not in ev:
        f.step(cfg.DT, True, emit, out)
    for _ in range(int(3 * cfg.HOUR / cfg.DT)):  # dusk before it can stratify
        f.step(cfg.DT, False, emit, out)
    assert "froze" in ev and f.stage == HEAT


def test_harvest_never_heats_the_disc():
    f = Furnace()
    f.load(_chunk())
    out = {"slag": 0, "alloy_fe": 0, "alloy_ni": 0}
    hottest_after_scoop = 0.0
    for _ in range(int(30 * cfg.HOUR / cfg.DT)):
        f.step(cfg.DT, False if f.stage in ("cool", "harvest") else True,
               lambda k, **kw: None, out)
        if f.stage == IDLE:
            break
        if f.stage == "harvest":
            hottest_after_scoop = max(hottest_after_scoop, f.state()[0])
    assert hottest_after_scoop <= cfg.HARVEST_T

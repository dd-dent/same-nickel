"""Round 19's free report fixes (docs/v5-playtest-2026-12-13-r19-union-2.md). Report and parser only.

{state:intensity|checking[0.8]|} Crews were mute, `rest` couldn't carry a new order, a part-cut read as a
stale line, and a new drone's D fill hid outside the price list.
"""

from sn5.dialect import parse, report
from sn5.world import World


def _w(rules="5.19"):
    return World(2024, "race", rules, ("P",))


def test_rest_then_haul_parses_to_a_rest_with_the_new_order():
    w = _w()
    orders, refusals = parse(w, "D1 → rest then haul M-05 cruise[10]\n")
    assert not refusals
    assert orders["tasks"]["D1"] == {"do": "rest", "then": {"do": "haul", "rock": "M-05", "cruise": 10000.0}}
    w.set_task("D1", orders["tasks"]["D1"])
    assert w.ships["D1"].task["then"]["rock"] == "M-05"  # the engine keeps the given order, not the old one


def test_rest_then_anything_but_a_haul_is_refused():
    _, refusals = parse(_w(), "D1 → rest then home\n")
    assert any("rest then haul ROCK" in r for r in refusals)


def test_a_crew_working_to_rule_is_named():
    w = _w()
    s = w.ships["D1"]
    s.morale, s.at, s.task = 400, "M-03", {"do": "haul", "rock": "M-03"}
    rep = report(w, "P")
    assert "D1's crew works to rule|the saw at 2/4 pace and chunks of 200.0 t at most" in rep
    assert "crew working to rule" in rep
    s.morale = 1000
    assert "to rule" not in "\n".join(l for l in report(w, "P").splitlines() if not l.startswith("legend"))


def test_a_part_cut_carried_home_says_it_rides_along():
    w = _w()
    s = w.ships["D1"]
    s.cutting = {"slag": 15_000_000, "fe": 30_000_000, "ni": 5_000_000}
    s.task = {"do": "home"}
    rep = report(w, "P")
    assert "part-cut 50.0 t aboard: it rides along" in rep
    assert "cutting 50.0 t so far" not in rep


def test_the_price_list_says_a_drone_takes_its_d_fill_from_stock():
    assert "drone Ni 12 t Fe 30 t, 18 h, then 400 kg of D from stock as it fills" in report(_w(), "P")

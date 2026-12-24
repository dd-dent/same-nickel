"""Round 18's free report fixes (docs/v5-playtest-2026-12-13-r18-union-1.md): no ruleset, report and parser only.

{state:intensity|checking[0.8]|} Nine seats lost days to a standing order on a rock that swung to the far
side, seven asked what a cruise costs in hours, a new drone's 400 kg fill drained the D stock unforecast,
"past 48 h it wears them" sat beside "crew in good heart", and two order lines for one drone were
silently collapsed to the last.
"""

from sn5 import cfg
from sn5.dialect import parse, report
from sn5.world import World


def _w(rules="5.18"):
    return World(2024, "race", rules, ("P",))


def test_rock_rows_say_where_each_rock_will_be_in_12_h():
    rep = report(_w(), "P")
    rows = [l for l in rep.splitlines() if l.startswith("M-")]
    assert rows and all(any(w in l for w in ("closing:", "opening:", "holding:")) for l in rows)


def test_a_tasked_rock_that_swings_out_within_the_rouse_is_attention():
    w = _w()
    hits = []
    for h in range(0, 241, 12):
        w.t = h * cfg.HOUR
        for rid in sorted(w.rocks):
            w.ships["D1"].task = {"do": "haul", "rock": rid}
            if f"{rid} swings out within the rouse" in report(w, "P"):
                hits.append((h, rid))
    assert hits  # it happens on this seed
    assert len(hits) < len(w.rocks) * 21 // 4  # and it is not every rock every rouse


def test_a_cruise_order_says_its_hours():
    w = _w()
    w.ships["D1"].task = {"do": "haul", "rock": "M-03", "cruise": 10_000.0}
    rep = report(w, "P")
    assert "cruise[10]" in rep and ("a round trip from RING to M-03 now" in rep or "doesn't bind" in rep)


def test_the_d_forecast_counts_a_queued_drones_fill():
    w = _w()
    w.t = 24 * cfg.HOUR
    w.ships["D1"].d_burned = 200_000  # a draw to forecast from
    w.stock["d"] = 500_000
    w.queue_build("drone")
    rep = report(w, "P")
    assert "counting the 400 kg queued drones fill" in rep


def test_two_orders_for_one_drone_in_a_reply_are_refused_not_collapsed():
    w = _w()
    orders, refusals = parse(w, "D1 → haul M-03\nD1 → haul M-04\n")
    assert orders["tasks"]["D1"]["rock"] == "M-03"
    assert any("D1 already has an order in this reply" in r for r in refusals)


def test_crew_wear_line_gives_the_numbers_once_past_the_shift():
    w = _w()
    s = w.ships["D1"]
    s.at, s.task = "M-03", {"do": "haul", "rock": "M-03"}
    w.t = s.shift + 60 * cfg.HOUR
    rep = report(w, "P")
    mo = w.k("MORALE")
    assert f"({mo['tired_per_h']} of {mo['max']} an hour; each chunk home gives back {mo['home']}" in rep

"""Rules 5.21: union axis 4, concessions I, pay (Ambi 2026-12-13: "Both, pay first").

{state:intensity|checking[0.8]|} Rounds 19-20: careful seats rest crews and never meet the union.
From 5.21 a seat can push a crew past its shift and pay banked Ni to buy the wear off.
"""

from sn5 import cfg
from sn5.dialect import parse, report
from sn5.world import World


def _past_shift(rules, pay=None):
    w = World(2024, "race", rules, ("P",))
    s = w.ships["D1"]
    s.at, s.task = "M-03", {"do": "haul", "rock": "M-03"} | ({"pay": pay} if pay else {})
    s.morale, s.shift = 800, -60 * cfg.HOUR  # 60 h on shift at t = 0
    w.stock["ni"] = 50 * 1_000_000
    return w, s


def test_a_full_wage_buys_off_the_hour_and_leaves_the_bank():
    w, s = _past_shift("5.21", pay=1_000_000)
    total = w.mass_total()
    w._ship(s, w.t, cfg.DT)
    assert s.morale == 800
    assert w.stock["ni"] == 49 * 1_000_000 and w.ledger["wages_ni"] == 1_000_000
    assert w.mass_total() == total  # the Ni left the books, not the world


def test_half_a_wage_buys_off_half_the_wear():
    w, s = _past_shift("5.21", pay=500_000)
    w._ship(s, w.t, cfg.DT)
    assert s.morale == 800 - (15 - 7)


def test_pay_does_nothing_before_521_and_an_empty_bank_pays_nothing():
    w, s = _past_shift("5.20", pay=1_000_000)
    w._ship(s, w.t, cfg.DT)
    assert s.morale == 785 and "wages_ni" not in w.ledger
    w, s = _past_shift("5.21", pay=1_000_000)
    w.stock["ni"] = 0
    w._ship(s, w.t, cfg.DT)
    assert s.morale == 785


def test_pay_parses_on_a_haul_from_521_and_is_refused_before():
    o, r = parse(World(2024, "race", "5.21", ("P",)), "D1 → haul M-03 pay[400]\n")
    assert not r and o["tasks"]["D1"]["pay"] == 400_000
    _, r = parse(World(2024, "race", "5.21", ("P",)), "D1 → haul M-03 pay[2000]\n")
    assert any("pay between 1 and 1000 kg" in x for x in r)
    _, r = parse(World(2024, "race", "5.20", ("P",)), "D1 → haul M-03 pay[400]\n")
    assert any("options are chunk[t] and cruise[km/s]|" in x for x in r)


def test_the_report_says_what_pay_buys_and_what_it_cost():
    w, s = _past_shift("5.21", pay=1_000_000)
    for _ in range(int(cfg.HOUR / cfg.DT)):
        w.step()
    rep = report(w, "P")
    assert "paid 1000 kg Ni an hour past 48 h, buys off 15 of 15 wear (paying now)" in rep
    assert "&status:wages|" in rep and "out of the bank" in rep
    assert "pay[kg] pays the crew" in rep

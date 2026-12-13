"""Rules 5.20: union axis 3, contagion (docs/v5-playtest-2026-12-13-r19-union-2.md).

{state:intensity|checking[0.8]|} Round 19: crews got sore only where a seat neglected one, and then
only that crew paid. From 5.20 a sore crew docking at RING spreads its grievance to the crews
docked there; cheer doesn't spread.
"""

from sn5.chatter import _order_text
from sn5.dialect import report
from sn5.world import HOME, World


def _pair(rules, sore, other):
    import copy
    w = World(2024, "race", rules, ("P",))
    a = w.ships["D1"]
    b = copy.deepcopy(a)
    b.id = "D2"
    w.ships["D2"] = b
    a.morale, b.morale = sore, other
    a.at = b.at = HOME
    return w, a, b


def test_a_sore_crew_wears_down_the_crew_it_docks_with_from_520():
    for rules, lost in (("5.19", 0), ("5.20", 200)):
        w, a, b = _pair(rules, 200, 1000)
        a.at = None
        if w.since("5.20"):
            w._talk(a)
        assert b.morale == 1000 - lost, rules
        assert a.morale == 200, rules  # cheer doesn't spread


def test_crews_in_good_heart_dont_talk_each_other_down():
    w, a, b = _pair("5.20", 750, 1000)
    w._talk(a)
    assert (a.morale, b.morale) == (750, 1000)


def test_contagion_is_a_grievance_the_crew_feels():
    w, a, b = _pair("5.20", 100, 900)
    w._talk(a)
    ev = [e for e in w.events if e["kind"] == "grievance"]
    assert ev[-1]["ship"] == "D2" and ev[-1]["why"] == "caught it from D1" and ev[-1]["morale"] == 700


def test_the_legend_says_crews_talk_at_the_dock():
    assert "A sore crew's grievance spreads" in report(World(2024, "race", "5.20", ("P",)), "P")
    assert "grievance spreads" not in report(World(2024, "race", "5.19", ("P",)), "P")


def test_chatter_reads_rest_then_a_whole_order():
    assert _order_text({"do": "rest", "then": {"do": "haul", "rock": "M-05"}}) == "rest then haul M-05"

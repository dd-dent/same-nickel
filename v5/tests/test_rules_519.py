"""Rules 5.19: union, making the wear bite (round 18, docs/v5-playtest-2026-12-13-r18-union-1.md).

{state:intensity|checking[0.8]|} No round-18 seat ever saw a sore crew: a chunk home gave back 30 and a
refuel stop's minutes added up across docks to hours of rest. From 5.19 a chunk home is the job, and
rest is whole hours docked in a row.
"""

from sn5 import cfg
from sn5.dialect import report
from sn5.world import World


def _docked(rules):
    w = World(2024, "race", rules, ("P",))
    s = w.ships["D1"]
    s.morale = 500
    return w, s


def test_a_chunk_home_gives_nothing_back_from_519():
    for rules, back in (("5.18", 30), ("5.19", 0)):
        w, s = _docked(rules)
        s.cargo = {"slag": 1, "fe": 0, "ni": 0, "id": "C0", "rock": "M-01"}
        w.stock["ice"] = 0  # no refuel to wait on
        s.task = {"do": "hold"}
        w.step()
        assert s.morale == 500 + back, rules


def test_refuel_minutes_no_longer_add_up_to_rest():
    steps = int(cfg.HOUR / cfg.DT)
    for rules, rested in (("5.18", True), ("5.19", False)):
        w, s = _docked(rules)
        s.rest = steps - 1  # 59 min 50 s docked on earlier stops
        w._depart(s, "M-01", w.t)
        s.at, s.dest = "RING", None  # back at once: one more docked step
        s.task = {"do": "hold"}
        w.step()
        assert (s.morale > 500) == rested, rules


def test_the_legend_says_how_crews_mend():
    w, _ = _docked("5.19")
    assert "a chunk brought home is the job, not a rest" in report(w, "P")
    w, _ = _docked("5.18")
    assert "Rest at RING and a chunk brought home make up for some of it." in report(w, "P")


def test_crew_wear_numbers_leave_out_the_chunk_when_it_gives_nothing():
    for rules, said in (("5.18", True), ("5.19", False)):
        w = World(2024, "race", rules, ("P",))
        s = w.ships["D1"]
        s.at, s.task = "M-03", {"do": "haul", "rock": "M-03"}
        w.t = s.shift + 60 * cfg.HOUR
        rep = report(w, "P")
        assert "each whole hour docked at RING gives back" in rep, rules
        assert ("each chunk home gives back" in rep) == said, rules

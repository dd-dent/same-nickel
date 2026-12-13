"""Rules 5.18: union axis 1, the hopeless load (Ambi, 2026-12-13: "I like all of them / But
playtesting holds veto").

{state:intensity|checking[0.8]|} Round 17 lost or stranded drones in five of 16 seats, every one dry
on the loaded leg home with a 400 t chunk aboard. From 5.18 a crew flies that leg in its head before
it cuts, and cuts only what its tanks will bring home; being sent for more is a grievance.
"""

import re

from sn5.dialect import report
from sn5.mass import G_PER_T
from sn5.world import World
from test_properties import books_balance

T = G_PER_T
HIVE_WORDS = re.compile(r"\bNEST\b|\bants?\b|hive|larder|lifted|foul")


def _at_rock(rules, prop_t, rid="M-03", seed=31):
    w = World(seed, "race", rules, ("P",))
    s = w.ships["D1"]
    w.stock["ice"] += s.prop - prop_t * T  # the ice not aboard stays in the books at RING
    s.prop, s.at, s.task = prop_t * T, rid, {"do": "haul", "rock": rid}
    s.x, s.y, s.vx, s.vy = w.body(rid).state(w.t)
    return w, s


def _until_home_or_dry(w, hours=60):
    for _ in range(hours * 360):
        w.step()
        ks = [e["kind"] for e in w.events if e["kind"] in ("chunk_delivered", "tanks_dry", "fuel_dry", "lost")]
        if ks:
            return ks
    return []


def test_a_crew_cuts_only_what_the_tank_brings_home():
    w, _ = _at_rock("5.17", 12)
    assert _until_home_or_dry(w) == ["tanks_dry"]  # 5.17: the ordered 400 t, and a drift
    w, s = _at_rock("5.18", 12)
    assert _until_home_or_dry(w) == ["chunk_delivered"]
    short = [e for e in w.events if e["kind"] == "short_load"]
    assert [(e["ordered_t"], e["carry_t"]) for e in short] == [(400.0, 100.0)]
    cut = [e for e in w.events if e["kind"] == "chunk_cut"]
    assert [e["t_"] for e in cut] == [100.0]
    assert any(e["kind"] == "grievance" and e["why"] == "hopeless load" for e in w.events)
    assert s.prop >= w.k("LOAD")["spare_ice_t"] * T
    books_balance(w)


def test_a_full_tank_cuts_the_whole_chunk():
    w, s = _at_rock("5.18", 40)
    _until_home_or_dry(w)
    assert not any(e["kind"] == "short_load" for e in w.events)
    assert [e["t_"] for e in w.events if e["kind"] == "chunk_cut"] == [400.0]


def test_a_crew_with_no_load_it_can_bring_home_flies_home_empty():
    w, s = _at_rock("5.18", 2)
    for _ in range(360):
        w.step()
        if s.at is None:
            break
    assert [(e["carry_t"]) for e in w.events if e["kind"] == "short_load"] == [0.0]
    assert not any(e["kind"] in ("cutting", "chunk_cut") for e in w.events)
    dep = [e for e in w.events if e["kind"] == "depart"]
    assert dep and dep[0]["to"] == "RING" and dep[0]["cargo_t"] == 0.0
    books_balance(w)


def test_the_probe_reads_the_short_load_and_the_legend_says_why():
    w, s = _at_rock("5.18", 12)
    for _ in range(360):
        w.step()
        if s.cutting:
            break
    rep = report(w, "P")
    assert "short_load" in rep and "carry_t 100.0" in rep
    assert "of the 100.0 t the crew will carry home" in rep
    assert "flies the leg home in its head" in rep
    assert not HIVE_WORDS.search(rep)
    old, _ = _at_rock("5.17", 12)
    assert "flies the leg home in its head" not in report(old, "P")

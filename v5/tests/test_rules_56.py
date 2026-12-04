"""Rules 5.6: first contact. Both animals on one map, each sensing the other.

{state:intensity|checking[0.8]|} The load-bearing property is the info-flow rule:
a seat's report is built from its own book of what it sensed, never from the
other side's state, and sensing moves nothing.
"""

import json
import re

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import senses, signals
from sn5.dialect import report
from sn5.hive import Site
from sn5.hive_dialect import report as hive_report
from sn5.match import Match
from sn5.world import World
from test_properties import books_balance


# -- the gate

@pytest.mark.parametrize("rules", ["5.2", "5.5"])
def test_older_rules_grow_no_fog(rules):
    w = World(7, "race", rules, seats=("P", "H"))
    assert w.fog is None and "fog" not in w.to_json()


@pytest.mark.parametrize("seats", [("P",), ("H",)])
def test_one_animal_alone_has_nothing_to_sense(seats):
    w = World(7, "race", "5.6", seats=seats)
    assert w.fog is None and "fog" not in w.to_json()


# -- geometry

def test_bearings_live_in_the_sensors_own_frame():
    r = 1e8
    assert senses.bearing(r, 0.0, r, 1e6) == "ahead"  # prograde is counterclockwise
    assert senses.bearing(r, 0.0, r, -1e6) == "behind"
    assert senses.bearing(r, 0.0, 0.5 * r, 0.0) == "giantward"
    assert senses.bearing(r, 0.0, 2 * r, 0.0) == "outward"
    assert senses.bearing(r, 0.0, r + 1e6, 1e6) == "ahead-outward"
    assert senses.bearing(0.0, r, -1e6, r) == "ahead"  # same frame a quarter turn on


def test_the_giant_hides_a_burn():
    p = signals.waste_heat_w(3_000.0, 3_000.0, senses.SPIT_EFFICIENCY)
    assert signals.sees("telescope", p, 1e8, 0.0, 9e7, 1e6)
    assert not signals.sees("telescope", p, 1e8, 0.0, -1e8, 0.0)


# -- in play

@pytest.fixture(scope="module")
def contact():
    return Match(7, "race", {"P": "rules", "H": "rules"}, rouses=8)


def test_both_seats_sense_the_other(contact):
    w = contact.world
    kinds = {c["kind"] for c in w.fog["P"]["contacts"]}
    felt = {e["kind"] for e in w.fog["H"]["felt"]}
    assert "burn" in kinds and "heat" in felt
    for c in w.fog["P"]["contacts"]:
        assert re.fullmatch(r"X\d+", c["label"])
        if c["kind"] == "burn":
            assert c["bearing"] in senses.BINS and 0 <= c["lo_mm"] <= c["hi_mm"]
    books_balance(w)


def test_the_probe_report_names_nothing_it_did_not_sense(contact):
    w = contact.world
    p = report(w, "P")
    assert "{branch:contacts" in p and "&contact|X" in p
    assert not re.search(r"\bK\d+\b", p), "a cohort id is the hive's own name"
    assert "NEST" not in p and "worker" not in p and "soldier" not in p
    touched = {c["at"] for c in w.fog["P"]["contacts"] if c["kind"] == "touch"}
    for rid in set(w.hive.sites) - touched - {"NEST"}:
        assert f"warm bodies on {rid}" not in p


def test_the_hive_report_names_no_drone_and_no_station(contact):
    h = hive_report(contact.world)
    assert "{branch:felt" in h and "&felt|" in h
    assert not re.search(r"\bD\d+\b", h) and "RING" not in h and "telescope" not in h


def test_sensing_moves_nothing(monkeypatch):
    a = Match(11, "race", {"P": "rules", "H": "rules"}, rouses=4).world.to_json()
    monkeypatch.setattr(senses, "sense", lambda world: None)
    b = Match(11, "race", {"P": "rules", "H": "rules"}, rouses=4).world.to_json()
    assert a.pop("fog")["P"]["contacts"] and b.pop("fog") == senses.new_book()
    assert a == b


def test_a_drone_docked_among_ants_is_touch_both_ways():
    w = World(7, "sandbox", "5.6", seats=("P", "H"))
    hv = w.hive
    rid = "M-03"
    site = hv.sites[rid] = Site(rid)
    for k in ("fe", "ni", "ice"):  # ants moved from NEST, so the books hold
        g = hv.sites["NEST"].castes["worker"][k] // 4
        hv.sites["NEST"].castes["worker"][k] -= g
        site.castes["worker"][k] += g
    w.ships["D1"].at = rid
    w.run_hours(1)
    (c,) = [c for c in w.fog["P"]["contacts"] if c["kind"] == "touch"]
    assert c["at"] == rid and c["by"] == ["D1"] and c["warm"].endswith("of them")
    assert any(e["kind"] == "touch" and e["site"] == rid for e in w.fog["H"]["felt"])
    assert f"warm bodies on {rid}" in report(w, "P")
    assert f"something hard among the workers at {rid}" in hive_report(w)
    books_balance(w)


def test_a_lost_track_is_a_new_contact():
    book = senses.new_book()
    w = World(7, "race", "5.6", seats=("P", "H"))
    w.fog = book
    x, y = w.station.pos(w.t)
    senses._probe_sees(w, book, 10, "K1", 1e6, x * 0.9, y * 0.9)
    senses._probe_sees(w, book, 10 + senses.TRACK_GAP_H, "K1", 1e6, x * 0.9, y * 0.9)
    senses._probe_sees(w, book, 11 + 2 * senses.TRACK_GAP_H, "K1", 1e6, x * 0.9, y * 0.9)
    assert [c["label"] for c in book["P"]["contacts"]] == ["X1", "X2"]


@settings(max_examples=6, deadline=None)
@given(seed=st.integers(0, 2**32 - 1))
def test_a_56_contact_tape_replays_bit_for_bit(seed):
    m = Match(seed, "sandbox", {"P": "rules", "H": "rules"}, rouses=3)
    again, problems = Match.replay(json.loads(json.dumps(m.to_tape())))
    assert problems == []


# -- review: the hive feels a direction, never a count

def test_two_burns_one_way_in_one_hour_are_one_feeling():
    b = senses.new_book()
    senses._felt(b, 5, "heat", "NEST", "ahead", "faint")
    senses._felt(b, 5, "heat", "NEST", "ahead", "bright")
    assert [(e["first_h"], e["last_h"], e["strength"]) for e in b["H"]["felt"]] == [(5, 5, "bright")]


def test_a_long_feeling_continues_past_shorter_ones():
    b = senses.new_book()
    for h in range(1, 10):
        senses._felt(b, h, "heat", "NEST", "ahead", "faint")
        if h == 3:
            senses._felt(b, h, "heat", "NEST", "outward", "faint")
    senses._felt(b, 10, "heat", "NEST", "ahead", "faint")
    assert [(e["bearing"], e["first_h"], e["last_h"]) for e in b["H"]["felt"]] == [
        ("ahead", 1, 10), ("outward", 3, 3)]


def test_a_live_old_track_outlasts_the_trim():
    entries = [{"last_h": 100}] + [{"last_h": i} for i in range(senses.KEEP)]
    senses._trim(entries)
    assert len(entries) == senses.KEEP and entries[0]["last_h"] == 100 and entries[1]["last_h"] == 1

"""Round 29 (rules 5.29, tapes 506 to 509): what the seats' reports left out or said wrong, on the tapes themselves.

{state:intensity|taking_notes[0.7]|mildly_embarrassed[0.5]|} Reports only: no rules, no tape changed.
"""

import json
from pathlib import Path

import pytest

from sn5.match import Match

TAPES = Path(__file__).parents[1] / "tapes"


@pytest.fixture(scope="module")
def reports():
    """(tape, seat, rouse) → the report that seat would get now; each tape is played once."""
    out = {}
    want = {506: {("P", 6), ("H", 4)}, 507: {("H", 6), ("P", 4), ("P", 9)}, 508: {("H", 3)}, 509: {("P", 4), ("P", 5), ("P", 6)}}
    for n, asks in want.items():
        tape = json.loads(next(TAPES.glob(f"{n}-*.json")).read_text())
        assert tape["rules"] == "5.29"
        m = Match(tape["seed"], tape["mode"], tape["seats"], tape["rouses"], hooks=tape["hooks"])
        for k in range(max(r for _, r in asks) + 1):
            for seat, r in asks:
                if r == k:
                    out[n, seat, k] = m.report(seat)
            for r in (r for r in tape["replies"] if r["rouse"] == k):
                m.submit(r["seat"], r["raw"])  # raises if the table refuses it
    return out


def line(text, *has):
    found = [x for x in text.split("\n") if all(h in x for h in has) and not x.startswith("legend")]
    assert found, has
    return found[0]


def test_warm_bodies_under_a_drone_are_never_trimmed(reports):
    r = reports[509, "P", 4]
    assert "warm bodies on M-22" in r
    assert sum(x.startswith("&contact") for x in r.split("\n")) == 12
    line(r, "earlier burns not shown")


def test_a_guard_told_to_rest_is_told_what_it_leaves(reports):
    assert "while it is away nobody stands by the rig on M-22" in line(reports[509, "P", 4], "&status:attention", "D1 on shift")


def test_the_draw_counts_what_a_docked_drone_has_yet_to_drink(reports):
    """At h120 the stock read "about 58 h" from the launch floor. It was empty at h144."""
    r = reports[509, "P", 5]
    assert "220 kg to fill what is docked now) the stock reaches the 250 kg launch floor in about 25 h" in line(r, "&status:deuterium")
    line(r, "&status:attention", "deuterium under 250 kg at RING in about 25 h")


def test_a_drone_short_of_the_floor_doesnt_read_as_at_it(reports):
    assert "D 249/400 kg, waits for 250 kg" in line(reports[509, "P", 6], "&status:D2")


def test_a_guard_is_shown_the_order_for_a_guard(reports):
    assert "guard M-09 nerve[0]" in line(reports[507, "P", 4], "D1 was driven off")
    r = reports[507, "P", 9]  # with the rig gone there is nothing to guard, and hauling is the way to stand there
    assert "haul M-10 nerve[0]" in line(r, "D2 was driven off")
    assert "but S2 was broken there" in line(r, "&status:offer", "no rig standing")


def test_a_lost_rig_says_what_metal_it_left(reports):
    r = reports[506, "P", 6]
    assert "110.0 t when it fell" in line(r, "S1 is gone")
    assert "M-19" in line(r, "no rig standing", "but S1 was broken there")


def test_the_hive_is_told_where_its_soldiers_are_and_what_more_would_cost(reports):
    offer = line(reports[507, "H", 6], "&status:offer", "of soldiers")
    assert "a gang leaves from one site" in offer
    assert "of Ni and 4.0 t of ice" in offer
    small = line(reports[508, "H", 3], "&status:offer", "no site can spare")
    assert "10 t of your 10.0 t" not in small and "one site with about 10.5 t to spare, and 13 t or more in all. You have 10.0 t" in small


def test_a_theft_begun_since_the_last_report_is_not_said_to_be_old():
    """Tape 504: the drone was docked at h96, but had lifted nothing by then (found in the review)."""
    tape = json.loads(next(TAPES.glob("504-*.json")).read_text())
    m = Match(tape["seed"], tape["mode"], tape["seats"], tape["rouses"], hooks=tape["hooks"])
    for r in tape["replies"]:
        if r["rouse"] < 5:
            m.submit(r["seat"], r["raw"])
    assert "counted there" not in line(m.report("H"), "h98.0 lifted")


def test_a_theft_that_spans_two_reports_reads_as_one(reports):
    assert "2.4 t of that Ni was under its saw at the last report, and counted there" in line(reports[506, "H", 4], "lifted", "M-19")

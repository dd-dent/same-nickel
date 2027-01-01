"""Round 31 (rules 5.30, tapes 516 to 523): what sixteen seats tripped on.

{state:intensity|counting_five_fingers[0.7]|} Reports only: no rules, no tape changed.
"""

import json
from pathlib import Path

from sn5.match import Match

TAPES = Path(__file__).parents[1] / "tapes"


def table(n, rouse):
    """Tape n as it stood when the report of that rouse went out, rebuilt from its parsed orders."""
    tape = json.loads(next(TAPES.glob(f"{n}-*.json")).read_text())
    tape["replies"] = [r for r in tape["replies"] if r["rouse"] < rouse]
    m, _ = Match.replay(tape)
    m.done = False
    return m


def line(text, *bits):
    return next(x for x in text.split("\n") if all(b in x for b in bits))


def test_a_rig_that_is_no_longer_spat_at_is_told_in_the_past():
    text = table(516, 2).report("P")  # quiet since h40
    assert "something on M-16 spat slag at S1 from h39, and has stopped: 82% of its hull left" in text


def test_a_lost_rig_is_not_never_built():
    assert "&status:offer|no rig standing: build → rig ROCK" in table(516, 6).report("P")
    assert "&status:offer|no rig yet: build → rig ROCK" in table(516, 0).report("P")


def test_a_rock_won_back_says_so():
    assert "drove D1 off at h41, quieted at h183" in table(517, 9).report("P")


def test_found_nickel_is_never_trimmed():
    text = table(521, 7).report("P")
    assert "&status:trimmed|" in text and "|chunk C27|" in text and "loose_metal_t" in line(text, "chunk_cut", "C27")


def test_stow_cut_out_by_a_saw_is_not_called_eaten():
    text = table(517, 9).report("H")
    assert "&status:stow_lost|stowed metal gone from a rock none of your workers were on: M-02 4.8 t|" in text
    assert "&status:eaten_back|" not in text


def test_a_drone_just_under_the_floor_hears_by_how_much():
    m = table(517, 7)
    assert "and D1 is 7 kg short" in line(m.report("P"), "deuterium low")


def test_the_pace_line_knows_a_hoard_can_be_walled_in():
    assert "Ni stowed in a rock none of your workers eat counts as kept without the walk" in line(table(518, 5).report("H"), "&status:pace|")


def test_a_gather_that_may_hold_nobody_is_said_before_it_is_ordered():
    text = table(521, 2).report("H")  # 5 t walking: `gather 33 t` then went as five small gangs, and all died
    assert "A `gather` ordered while some are there or on the way may hold nobody back" in line(text, "&status:attention|5.0 t of your soldiers")
    assert "only while none are there or on the way" in line(text, "legend: weights say how many go to a rock")

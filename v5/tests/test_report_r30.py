"""The balance test (rules 5.29, tapes 510 to 515): report lines that many of its sixty seats tripped on.

{state:intensity|sweeping_the_doorstep[0.7]|} Reports only: no rules, no tape changed.
"""

import json
from pathlib import Path

import pytest

from sn5 import dialect
from sn5.hive_dialect import _room_per_100
from sn5.match import Match, Refused
from sn5.world import World

TAPES = Path(__file__).parents[1] / "tapes"


def table(n, rouse):
    """The match of tape n as it stood when the report of that rouse went out."""
    tape = json.loads(next(TAPES.glob(f"{n}-*.json")).read_text())
    m = Match(tape["seed"], tape["mode"], tape["seats"], tape["rouses"], rules=tape["rules"], hooks=tape["hooks"])
    for r in tape["replies"]:
        if r["rouse"] < rouse:
            m.submit(r["seat"], r["raw"])
    return m


def refusal(m, seat, *lines):
    with pytest.raises(Refused) as e:
        m.submit(seat, "\n".join(["{branch:reply}", *lines, "{branch_end:reply}"]))
    return str(e.value)


@pytest.fixture(scope="module")
def first():
    return table(510, 0)


def test_a_rig_nobody_can_pay_for_is_not_offered_as_paid(first):
    offer = next(x for x in first.report("P").split("\n") if x.startswith("&status:offer|no rig yet"))
    assert "|the bank is short of the price; were it paid for now and taken straight out" in offer


def test_the_legends_say_what_the_refusals_used_to_teach(first):
    hive, probe = first.report("H"), first.report("P")
    assert "the workers part has to be there, even with none to send" in hive
    assert "only a rock can be held, not NEST" in hive
    assert "so only one rock at a time can stow all it has into itself" in hive
    assert "neither can be queued behind the one still being built" in probe
    assert "the workers part may not, even with none to send" in refusal(first, "H", "{state:march|M-05 gather 20 t|}")


def test_the_room_a_hollow_makes_is_what_the_legend_says():
    """Tape 515, h120 to h144: three rocks, three shares, nothing stowed and no saw on them."""
    m = table(515, 5)
    before = {r: (x.mass, x.hollow) for r, x in m.world.rocks.items()}
    tape = json.loads(next(TAPES.glob("515-*.json")).read_text())
    for r in tape["replies"]:
        if r["rouse"] == 5:
            m.submit(r["seat"], r["raw"])
    shares = {r: s for r, s in m.world.hive.weights["hollow"].items() if s}
    assert set(shares) == {"M-09", "M-10", "M-12"}
    for rid, share in shares.items():
        rock, (mass, hollow) = m.world.rocks[rid], before[rid]
        assert 100 * (rock.hollow - hollow) / (mass - rock.mass) == pytest.approx(_room_per_100(m.world, share / 1000), abs=0.1)
    assert "at hollow[0.1] about 5 t for every 100 t of ore eaten there" in m.report("H")


def test_a_stow_that_all_went_in_does_not_read_as_an_empty_larder():
    text = table(515, 9).report("H")
    stows = [x for x in text.split("\n") if " stowed|" in x]
    assert stows and all("t of metal went in" in x and "left_t" not in x for x in stows)


def test_a_rig_still_in_the_yard_is_not_a_rig_to_build_again():
    m = table(511, 2)  # h48: the probe of 511 tried to give the rig it was building another rock
    assert "S1 is being built" in refusal(m, "P", "S1 → plant M-09")


def test_an_order_to_a_rig_still_in_the_line_says_what_can_be_done():
    w = World(7, "race", "5.29", seats=("P",))
    w.stock["ni"] = w.stock["fe"] = 0
    dialect.apply(w, dialect.parse(w, "build → drone, rig M-03")[0])
    say = lambda qid: dialect.parse(w, f"{qid} → plant M-05")[1][0]
    assert "still waiting in the line; cancel → #2 and build → rig ROCK" in say("S1")
    assert "no rig S7" in say("S7")
    w.stock["ni"] = w.stock["fe"] = 10**9
    w.slots = 2
    w.step()
    assert "being built" in say("S1") and "only if a report finds it still at RING" in say("S1")

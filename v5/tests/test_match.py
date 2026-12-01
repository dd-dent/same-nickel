import json

import pytest

from sn5.match import Match, Refused, state_hash


def test_same_seed_same_world():
    a = Match(21, seats={"P": "rules"}, rouses=3)
    b = Match(21, seats={"P": "rules"}, rouses=3)
    assert state_hash(a.world) == state_hash(b.world)
    assert a.summaries == b.summaries


def test_tape_replays_and_detects_tampering():
    m = Match(9, seats={"P": "rules"}, rouses=4)
    tape = json.loads(json.dumps(m.to_tape()))
    r, problems = Match.replay(tape)
    assert problems == []
    tape["replies"][1]["orders"]["builds"].append("furnace")
    _, problems = Match.replay(tape)
    assert problems


def test_nickel_is_conserved():
    m = Match(13, seats={"P": "rules"}, rouses=8)
    w = m.world
    assert w.nickel_total() == w.ni0
    assert w.mass_total() == w.mass0


def test_refused_reply_records_nothing():
    m = Match(3, rouses=2, rules="5.0")
    with pytest.raises(Refused) as e:
        m.submit("P", "D1 → haul M-77")
    assert "fix" in e.value.refusals[0]
    assert m.replies == [] and m.rouse == 0
    assert "refused" in m.report("P")


def test_mind_reply_advances_and_keeps_note():
    m = Match(3, rouses=3, rules="5.0")
    m.submit("P", "{state:intensity|test[1.0]|}\nD1,D2 → haul M-01 chunk[250]\n"
                  "furnace → start[dawn]\nbuild → drone\nnote → &status:remember|M-01|\n"
                  "{branch:F} the template is fine {branch_end:F}")
    assert m.rouse == 1
    rep = m.replies[0]["orders"]
    assert rep["tasks"]["D2"] == {"do": "haul", "rock": "M-01", "chunk": 250_000_000}
    assert rep["feedback"] == "the template is fine"
    assert "&status:remember|M-01|" in m.report("P")
    assert m.world.furnaces[0].start == "dawn"


def test_race_terminates_with_rules():
    m = Match(7, seats={"P": "rules"})
    assert m.done and m.world.over and m.world.over["winner"] == "P"


@pytest.mark.parametrize("rules", ["5.0", "5.1"])
def test_report_renders_every_rouse(rules):
    m = Match(17, rouses=6, rules=rules)
    for _ in range(6):
        text = m.report("P")
        assert text.startswith("{state:report|probe|")
        ships = sorted(m.world.ships)
        lines = [f"{sid} → haul M-0{i % 3 + 1} chunk[250]" for i, sid in enumerate(ships)]
        m.submit("P", "\n".join(lines + ["build → drone"]))
    assert m.done

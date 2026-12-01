"""The version gate slice 2 will stand on: 5.0 stays frozen and replayable."""

import json
from pathlib import Path

import pytest

from sn5 import KNOWN_RULES, RULES, rules_key
from sn5.match import Match
from sn5.world import World

TAPES = Path(__file__).parent.parent / "tapes"


def test_every_tape_names_rules_this_engine_knows():
    for p in sorted(TAPES.glob("*.json")):
        assert json.loads(p.read_text())["rules"] in KNOWN_RULES, p.name


def test_the_current_rules_are_the_newest_known():
    assert RULES == KNOWN_RULES[-1]
    assert [rules_key(r) for r in KNOWN_RULES] == sorted(rules_key(r) for r in KNOWN_RULES)


def test_unknown_rules_are_refused_not_guessed():
    with pytest.raises(ValueError):
        World(1, rules="4.9")
    tape = json.loads((TAPES / "01-seed7-race-rules.json").read_text())
    tape["rules"] = "9.9"
    m, problems = Match.replay(tape)
    assert m is None and "not known" in problems[0]


def test_a_world_plays_and_records_the_rules_it_was_made_with():
    m = Match(3, "sandbox", {"P": "rules"}, 2, rules="5.0")
    assert m.world.rules == "5.0" and m.to_tape()["rules"] == "5.0"
    assert m.world.since("5.0") and not m.world.since("5.1")
    assert rules_key("5.10") > rules_key("5.9")


def test_a_tape_without_a_final_hash_does_not_pass_unchecked():
    tape = json.loads((TAPES / "01-seed7-race-rules.json").read_text())
    del tape["hash"]
    _, problems = Match.replay(tape)
    assert any("no final hash" in p for p in problems)

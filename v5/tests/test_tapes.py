import json
from pathlib import Path

import pytest

from sn5.match import Match

TAPES = sorted((Path(__file__).parents[1] / "tapes").glob("*.json"))


@pytest.mark.parametrize("path", TAPES, ids=[p.name for p in TAPES])
def test_tape_verifies(path):
    _, problems = Match.replay(json.loads(path.read_text()))
    assert problems == []

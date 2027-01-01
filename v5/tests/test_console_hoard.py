"""The paler part of the hive's goal bar (v5/console/hoard.js): what it reads from the ledger is what the engine holds."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from sn5.match import Match
from sn5.stream import frame

V5 = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs node")


def loose(given):
    r = subprocess.run(["node", "-e", "const H = require(process.argv[1]), X = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
                        "console.log(JSON.stringify(X.map(x => H.loose(...x))))", str(V5 / "console" / "hoard.js")],
                       input=json.dumps(given), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.parametrize("tape", ["523-r31-seed76533-race-opus-v-opus", "522-r31-seed62575-race-sonnet-v-sonnet"])
def test_loose_nickel_is_what_the_engine_holds_and_does_not_count(tape):
    given, want, at = [], [], [0.0]

    def look(w):
        if w.t < at[0]:
            return
        at[0] = w.t + 3600.0
        h = w.hive
        f = frame(w)
        given.append([{"holders": w.holders()}, f, f])
        held = (h.bank + sum(s.larder["ni"] for s in h.sites.values()) + sum(k.cargo["ni"] for k in h.cohorts)
                + sum(r.cache["ni"] for r in w.rocks.values() if r.cache))
        want.append(held - h.kept(w))

    m, problems = Match.replay(json.loads((V5 / "tapes" / f"{tape}.json").read_text()), observer=look)
    assert m and not problems
    assert any(f["hive"]["cohorts"] for _, f, _ in given) and max(want) > 50e6  # carries on the way, and a real hoard
    for got, true in zip(loose(given), want, strict=True):
        assert abs(got - true) <= 50, (got, true)  # grams


def test_between_ledger_hours_nickel_moves_between_the_parts_and_none_is_made():
    led = {"holders": {"bank": {"ni": 10}, "M-01:cache": {"ni": 40}, "M-02:larder": {"ni": 90, "ice": 5}}}

    def at(bank, cache, kept):
        return {"hive": {"bank_g": bank, "kept_g": kept, "cohorts": []}, "rocks": [{"id": "M-01", "cache_g": cache}]}

    hour = at(10, 40, 50)
    assert loose([[led, hour, now] for now in (
        hour,
        at(10, 100, 110),  # 60 more walled in
        at(10, 40, 10),  # workers are back at M-01: its 40 is loose again, and nothing vanished
        at(0, 40, 40),  # the bank is robbed: gone, not loose
    )]) == [90, 30, 130, 90]
    old = {"hive": {"bank_g": 10, "cohorts": []}, "rocks": []}
    assert loose([[None, None, hour], [led, old, old]]) == [None, None]  # before 5.15: no score to add to

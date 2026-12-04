"""Playtest round 5 (rules 5.8 and 5.9, tapes 48-53): what the seats found.

{state:intensity|checking[0.8]|} Report and tooling fixes only; no rules bump.
"""

import json
from pathlib import Path

from sn5.match import Match

TAPES = Path(__file__).parent.parent / "tapes"


def test_neither_seat_reads_the_others_score_in_status():
    m = Match(7, "race", {"P": "mind", "H": "rules"}, rouses=2)
    assert "hive_bank_t" in m.status() and "ni_banked_t" in m.status()
    assert "hive_bank_t" not in m.status("P") and "ni_banked_t" in m.status("P")
    assert "ni_banked_t" not in m.status("H") and "hive_bank_t" in m.status("H")


def test_a_lone_side_keeps_its_whole_status():
    m = Match(7, "race", {"P": "mind"}, rouses=2)
    assert m.status("P") == m.status()


def test_the_hive_does_not_count_the_probes_cuts_as_eaten():
    # SEDGE, tape 53, rouse 9: "ate 1,307.6 t" while M-02 ate 4.4 t/h; the probe cut 1,200 t
    tape = json.loads((TAPES / "53-r59-seed7-race-hive-haiku.json").read_text())
    tape["replies"] = [r for r in tape["replies"] if r["rouse"] < 9]
    tape.pop("summaries", None)
    m, _ = Match.replay(tape)
    lines = m.report("H").splitlines()
    flow = next(l for l in lines if l.startswith("&status:flow"))
    ate = float(flow.split("|ate ")[1].split(" t")[0].replace(",", ""))
    assert ate < 24 * 10, flow  # one rock's cap is 10 t/h
    lost = next(l for l in lines if l.startswith("&status:rock_lost"))
    assert "M-02 1,200.0 t" in lost and "drone" not in lost and "probe" not in lost

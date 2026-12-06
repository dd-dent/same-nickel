"""CHOFF SPACE's 5.13 playtest (2026-12-06, probe seed 1206, hive seed 1207).

Each test pins one report line the seat flagged. All of these are seats.py-side
(what a seat is shown), so none needs a rules version; the tapes replay as before.
"""

import json
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import marks
from sn5.dialect import report
from sn5.match import Match
from sn5.world import World

TAPES = Path(__file__).resolve().parent.parent / "tapes"


def _line(text, head):
    return next(l for l in text.splitlines() if l.startswith(head))


def test_a_started_build_is_not_counted_as_waiting():
    w = World(7, "sandbox", "5.13")
    for kind in ("column", "slot", "refinery"):
        w.queue_build(kind)
    w.stock["ni"] += 200_000_000
    w.stock["fe"] += 300_000_000
    w.run_hours(12)
    assert w.builds[0]["stage"] == "cast"
    line = next(l for l in report(w, "P").splitlines() if "builds in one line" in l)
    assert "1 under way and 2 waiting" in line
    # 36 h column with 12 h gone, then a 36 h slot and a 24 h refinery: 84 h, not the 96 of a fresh queue
    assert "about 84 h of work left end to end" in line
    assert "builds wait in one line" not in report(w, "P")


@settings(max_examples=8)
@given(seed=st.integers(0, 2**16), rouses=st.integers(1, 5))
def test_a_loop_the_report_calls_busy_is_refining_a_step_later(seed, rouses):
    """'idle R1' beside 980 t of alloy was a loop between batches. Whatever the report
    calls busy holds a batch now or takes one on the very next step."""
    m = Match(seed, "race", {"P": "rules"}, rouses=rouses, rules="5.13")
    w = m.world
    line = _line(report(w, "P"), "&status:loops|")
    said_busy = set()
    for bit in line.split("|"):
        if bit.startswith("busy "):
            said_busy = set(bit[5:].split(","))
    before = list(w.refineries)
    w.step()
    for i, r in enumerate(w.refineries):
        if f"R{i + 1}" in said_busy:
            assert before[i] is not None or r is not None, f"R{i + 1} said busy, took nothing: {line}"


def test_the_deuterium_line_speaks_under_the_floor():
    w = World(7, "race", "5.13")
    w.run_hours(12)
    d = next(iter(w.ships.values()))
    d.d_burned += 1  # the forecast branch needs a burn on the books
    d.fuel += w.stock["d"] - 100_000
    w.stock["d"] = 100_000
    line = _line(report(w, "P"), "&status:deuterium|")
    assert "under the 250 kg launch floor now" in line


def test_the_choffspace_probe_tape_shows_the_floor_and_names_what_d1_carries():
    tape = json.loads((TAPES / "147-choffspace-probe-race-seed1206-r513.json").read_text())
    seen = {}

    def on(m, rs):
        seen[m.rouse] = m.report("P")

    Match.replay(tape, on_rouse=on)
    line = _line(seen[8], "&status:deuterium|")
    assert "under the 250 kg launch floor now" in line and "(D1 has 334 kg aboard)" in line
    assert "builds wait in one line" not in seen[3] and "1 under way and 2 waiting" in seen[3]
    assert "idle R1" not in _line(seen[4], "&status:loops|")


def test_the_hive_pace_line_says_where_the_nickel_piled_up():
    tape = json.loads((TAPES / "148-choffspace-hive-race-seed1207-r513.json").read_text())
    seen = {}

    def on(m, rs):
        seen[m.rouse] = m.report("H")

    Match.replay(tape, on_rouse=on)
    line = _line(seen[3], "&status:pace|")
    assert "piled up in larders and carriers" in line and "carrying it to NEST sets the pace" in line


def test_marks_reports_the_table_version_under_its_own_name():
    tape = json.loads((TAPES / "147-choffspace-probe-race-seed1206-r513.json").read_text())
    got, problems = marks.marks(tape)
    assert problems == []
    assert "marks" not in got["P"] and got["P"]["marks_v"] == marks.MARKS_V
    assert got["P"]["earned"] == ["Nobody fell", "Good heart"]


def test_a_loop_waiting_for_a_batch_says_so_and_a_free_one_takes_it():
    """Sonnet's PR 64 ask: the branch that matters, alloy under one batch."""
    from sn5.furnace import IDLE
    w = World(7, "sandbox", "5.13")
    w.yard.clear()
    for f in w.furnaces:
        assert f.stage == IDLE
    w.refineries = [None]
    w.stock["alloy_fe"] += 5_000_000  # 5 t, under one 20 t batch (books not checked here)
    line = _line(report(w, "P"), "&status:loops|")
    assert "busy R1" in line, line  # no furnace melting: a short batch goes now
    w.step()
    assert w.refineries[0] is not None

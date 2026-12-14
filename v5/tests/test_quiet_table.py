"""PR 59, rebased: &stakes as a range, and a quiet table (no {branch:F} line).
Report-only: no rules bump. Round 18's rock-row forecast already covers the &look ask."""

import re

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg
from sn5.dialect import report
from sn5.match import Match, state_hash
from sn5.seats import rules_reply
from sn5.world import World


def test_the_stakes_range_holds_the_middle_and_every_ataxite():
    w = World(404, "race", "5.12")
    line = next(x for x in report(w, "P").split("\n") if x.startswith("&stakes"))
    lo, hi, mid = map(float, re.search(r"(\d+)–(\d+) t Ni per 400 t chunk \(≈(\d+)", line).groups())
    g = cfg.ODD["ataxite"]
    t = cfg.DEFAULT_CHUNK / 1e6
    assert lo == round(t * g["metal"][0] * g["ni"][0]) and hi == round(t * g["metal"][1] * g["ni"][1])
    assert mid == round(t * sum(g["metal"]) / 2 * sum(g["ni"]) / 2)


@settings(max_examples=6, deadline=None)
@given(st.sampled_from([7, 404]), st.booleans())
def test_a_quiet_table_hides_only_the_feedback_line_and_never_moves_a_replay(seed, hive):
    """Round 13: feedback=False drops the {branch:F} template line from a mind's report,
    keeps it in the tape header, survives replay, and changes nothing that happens."""
    seats = {"P": "rules", "H": "mind"} if hive else {"P": "mind"}
    seat = "H" if hive else "P"
    quiet = Match(seed, "race", seats, rouses=2, hooks=True, feedback=False)
    loud = Match(seed, "race", seats, rouses=2, hooks=True)
    a, b = quiet.report(seat).split("\n"), loud.report(seat).split("\n")
    assert not any(x.startswith("{branch:F}") for x in a)
    assert [x for x in b if not x.startswith("{branch:F}")] == a
    for m in (quiet, loud):  # a seat may still write feedback on a quiet table
        m.submit(seat, rules_reply(m.world, seat) + "\n{branch:F} still read {branch_end:F}")
    assert state_hash(quiet.world) == state_hash(loud.world)
    tape = quiet.to_tape()
    assert tape["feedback"] is False and "feedback" not in loud.to_tape()
    again, problems = Match.replay(tape)
    assert not problems and again.feedback is False
    assert not any(x.startswith("{branch:F}") for x in again.report(seat).split("\n"))


def test_an_old_header_replays_loud_and_a_rematch_keeps_a_quiet_table(tmp_path):
    import json
    import subprocess
    import sys
    m = Match(404, "race", {"P": "mind"}, rouses=2, hooks=True, feedback=False)
    m.submit("P", rules_reply(m.world, "P"))
    tape = m.to_tape()
    old = {k: v for k, v in tape.items() if k != "feedback"}  # a tape from before round 13
    again, problems = Match.replay(old)
    assert not problems and again.feedback is True
    assert any(x.startswith("{branch:F}") for x in again.report("P").split("\n"))
    src = tmp_path / "m1.json"
    src.write_text(json.dumps(tape))
    for i, extra in enumerate(([], ["--new-course"])):
        dst = tmp_path / f"m{i + 2}.json"
        r = subprocess.run([sys.executable, "-m", "sn5.cli", "rematch", str(src), str(dst), "--seat", "P", *extra],
                           capture_output=True, text=True, check=False)
        assert r.returncode == 0, r.stderr
        t2 = json.loads(dst.read_text())
        assert t2.get("feedback") is False



def test_a_quiet_table_keeps_a_note_that_starts_like_feedback_and_streams_as_shown():
    from sn5.match import strip_feedback_line
    from sn5.stream import stream
    text = "{branch:F} my own note\n{branch:F} <optional playtester feedback, plain words ok> {branch_end:F}"
    assert strip_feedback_line(text) == "{branch:F} my own note"
    m = Match(404, "race", {"P": "mind"}, rouses=2, feedback=False)
    for _ in range(2):
        m.submit("P", rules_reply(m.world, "P"))
    shown = [e["text"] for e in stream(m.to_tape()) if e.get("type") == "report"]
    assert shown and not any("<optional playtester feedback" in x for x in shown)

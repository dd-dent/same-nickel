"""The report's own books: what a seat reads about a rouse must add up.

Playtest 2026-12-01: two seats read the refined line against the banked
figure and could not reconcile them, because builds were paid from banked
Ni with nothing on the report saying so, and the closing report of a won
race re-counted the hours before the last rouse began.
"""

import re

from hypothesis import given
from hypothesis import strategies as st

from conftest import MAX_ROUSES
from sn5 import cfg
from sn5.dialect import rouse_start
from sn5.match import Match
from sn5.seats import rules_reply

SEEDS = st.integers(min_value=0, max_value=2**32 - 1)


def _line_ni(report, key):
    m = re.search(rf"&status:{key}\|[^|]*\|Ni ([\d,.]+) t\|", report)
    return float(m.group(1).replace(",", "")) if m else 0.0


def _banked(report):
    m = re.search(r"&status:stock\|Ni ([\d,.]+) t\|", report)
    return float(m.group(1).replace(",", ""))


@given(seed=SEEDS)
def test_refined_less_paid_is_the_change_in_banked(seed):
    m = Match(seed, "race", {"P": "mind"}, MAX_ROUSES + 3)
    before = _banked(m.report("P"))
    while not m.done:
        m.submit("P", rules_reply(m.world))
        r = m.report("P")
        after = _banked(r)
        moved = _line_ni(r, "refined") - _line_ni(r, "paid_for_builds")
        # four figures each rounded to 0.1 t: before, after, refined, paid
        assert abs((after - before) - moved) <= 0.21, r
        before = after


def test_closing_report_covers_only_the_last_rouse():
    day = cfg.ROUSE_H * cfg.HOUR

    class W:
        t = 0.0

    for t, start in ((0.0, -day), (day, 0.0), (4 * day, 3 * day), (4 * day + 3.5 * 3600, 4 * day)):
        W.t = t
        assert rouse_start(W) == start


def test_queued_builds_do_not_claim_a_shortage():
    m = Match(7, "race", {"P": "mind"}, 3)
    m.submit("P", "build → drone, furnace, refinery")
    r = m.report("P")
    builds = [ln for ln in r.splitlines() if ln.startswith("&status:build|")]
    assert any("queued, 1 ahead" in ln for ln in builds), builds
    assert not any("waiting for metal" in ln for ln in builds[1:]), builds


def test_a_busy_day_never_trims_a_loss():
    from sn5.dialect import report
    m = Match(31, "sandbox", {"P": "mind"}, 2)
    w = m.world
    w.t = 2 * cfg.ROUSE_H * cfg.HOUR
    for i in range(80):
        w.emit("chunk_delivered", ship="D1", chunk=f"C{i}")
    w.events[3:3] = [{"t": w.t - 3600.0, "kind": "lost", "ship": "D9", "cause": "fell into the giant"}]
    r = report(w, "P")
    assert "lost|ship D9|cause fell into the giant|" in r, r
    from sn5.dialect import SINCE_MAX
    assert f"&status:trimmed|{81 - SINCE_MAX} routine events not shown|" in r, r


def test_a_race_won_mid_rouse_reports_only_that_rouse():
    """Tape 03 ends at h116.9; its closing report once re-counted h92.9-96."""
    import json
    import pathlib

    tape = json.loads((pathlib.Path(__file__).resolve().parents[1] / "tapes" / "03-seed7-race-opus.json").read_text())
    m, problems = Match.replay(tape)
    assert not problems and m.world.over
    w = m.world
    start = rouse_start(w)
    assert start == 4 * cfg.ROUSE_H * cfg.HOUR < w.t
    ni = sum(e["ni_t"] for e in w.events if e["kind"] == "refined" and e["t"] >= start)
    assert abs(_line_ni(m.report("P"), "refined") - ni) <= 0.051


def test_cancel_legend_follows_the_rules():
    old = Match(7, "race", {"P": "mind"}, 3, rules="5.0").report("P")
    new = Match(7, "race", {"P": "mind"}, 3, rules="5.1").report("P")
    assert "a queued build cannot be cancelled" in old and "cancel → all drops every waiting build" not in old
    assert "cancel → all drops every waiting build" in new


def test_rock_lines_count_chunks_in_grams():
    import re
    r = Match(7, "race", {"P": "mind"}, 3).report("P")
    for ln in r.splitlines():
        m = re.match(r"M-\d+\|.*left ([\d,.]+) t, ≈(\d+) chunk(s?)\|", ln)
        if m:
            left, n, plural = float(m.group(1).replace(",", "")), int(m.group(2)), m.group(3)
            assert n == -(-int(round(left * 1e6)) // cfg.DEFAULT_CHUNK)
            assert (plural == "") == (n == 1)


def test_stream_system_line_carries_the_target():
    from sn5.stream import stream
    for rules, mode, want in (("5.0", "race", 300e6), ("5.1", "race", 2000e6), ("5.1", "sandbox", None)):
        m = Match(7, mode, {"P": "mind"}, 1, rules=rules)
        m.submit("P", "D1 → hold")
        sysline = next(x for x in stream(m.to_tape(), 3600.0) if x["type"] == "system")
        assert sysline["target_ni_g"] == want


def test_a_cutting_drone_names_the_rock_under_the_saw():
    m = Match(7, "race", {"P": "mind"}, 20)
    m.submit("P", "D1 → haul M-02")
    for _ in range(40):
        if any(s.cutting for s in m.world.ships.values()):
            break
        m.world.run_hours(0.25)
    s = next(s for s in m.world.ships.values() if s.cutting)
    rock = s.at
    s.task = {"do": "haul", "rock": "M-03"}  # re-tasked mid-cut
    line = next(ln for ln in m.report("P").splitlines() if ln.startswith(f"&status:{s.id}|"))
    assert f"|{rock} has " in line and "part-cut" in line and "rides along" in line  # round 19 wording


def _attention(r):
    return r.split("{branch:attention|")[1].split("{branch_end:attention}")[0]


def test_attention_comes_before_the_works_and_names_what_wastes_a_day():
    m = Match(7, "race", {"P": "mind"}, 20, rules="5.1")
    r = m.report("P")
    assert r.index("{branch:attention") < r.index("{branch:works") < r.index("{branch:rocks")
    assert "D1 holds at RING" in _attention(r)
    m.submit("P", "D1 → haul M-03")
    rock = m.world.rocks["M-03"]
    rock.pool = {"slag": 0, "fe": 0, "ni": 0}  # a view test: the world never runs after this
    assert "D1 idles: M-03 is spent" in _attention(m.report("P"))
    rock.pool = {"slag": 300 * 10**6, "fe": 180 * 10**6, "ni": 20 * 10**6}
    assert "M-03 has ≈2 chunks left" in _attention(m.report("P"))


def test_a_build_that_cannot_finish_is_flagged():
    m = Match(7, "race", {"P": "mind"}, 1, rules="5.1")
    m.world.queue_build("furnace")
    assert "furnace in the queue finishes after the match ends" in _attention(m.report("P"))
    m2 = Match(7, "race", {"P": "mind"}, 20, rules="5.1")
    m2.world.queue_build("furnace")
    assert "finishes after" not in _attention(m2.report("P"))


def test_the_rock_list_is_short_but_keeps_tasked_rocks():
    from sn5.dialect import ROCKS_SHOWN
    m = Match(7, "race", {"P": "mind"}, 20, rules="5.1")
    m.submit("P", "D1 → haul M-08")
    r = m.report("P")
    rocks = r.split("{branch:rocks|")[1].split("{branch_end:rocks}")[0]
    rows = [ln for ln in rocks.splitlines() if ln.startswith("M-")]
    assert len(rows) <= ROCKS_SHOWN + 1
    assert any(ln.startswith("M-08|") for ln in rows)
    assert "&status:rocks_not_shown|" in rocks


def test_dusk_warnings_are_for_spin_up_or_a_melt_about_to_meet_the_shadow():
    from sn5.furnace import HEAT, SPIN
    from sn5.dialect import next_shadow
    m = Match(7, "race", {"P": "mind"}, 20, rules="5.1")
    w = m.world
    while not (w.lit and next_shadow(w)[0] < 0.5 * cfg.HOUR):
        w.t += 60.0  # view test: only the clock moves, so the shadow comes round
    f = w.furnaces[0]
    f.stage, f.start = SPIN, "now"
    assert "start[dawn] would wait for sunrise" in _attention(m.report("P"))
    f.start = "dawn"
    assert "spinning up" not in _attention(m.report("P"))
    f.stage = HEAT
    assert "F1 heat with dusk in" in _attention(m.report("P"))

"""Hooks §3 survey, step 1: passive reads of the oddity, report only.

{state:intensity|checking[0.8]|} Bands are a hash of (seed, body, read, rouse): never the map's
Rng, never engine state, so a report changes and a replay doesn't.
"""

import collections

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg, survey
from sn5.dialect import report
from sn5.match import Match, state_hash
from sn5.seats import rules_reply
from sn5.world import World

Q = cfg.ODD_ID


@settings(max_examples=60, deadline=None)
@given(st.integers(0, 2**31 - 1), st.integers(0, 30))
def test_every_band_holds_the_truth_and_narrows_to_a_floor(seed, rouse):
    for kind in cfg.ODD:
        for read in survey.READS:
            v = survey.true_value(seed, Q, kind, read)
            lo, hi = survey.band(seed, Q, kind, read, rouse)
            assert lo <= v <= hi
            assert (hi - lo) >= 2 * read[5] / survey.WATCH_FLOOR - 1e-9
            assert survey.band(seed, Q, kind, read, rouse) == (lo, hi)


def test_a_rubble_pile_never_spins_faster_than_the_barrier():
    spin = next(r for r in survey.READS if r[0] == "spin")
    assert all(survey.true_value(s, Q, "dud", spin) >= 2.3 for s in range(500))


def test_reads_are_likelihoods_not_verdicts():
    """Over many seeds most bodies have at least one read leaning the wrong way, and most
    reads still lean the right way. Neither kind can be called from any one line."""
    def right(read, kind, v):
        lo, hi, leans = read[4]["ataxite"]
        ataxite_side = (v > (lo + hi) / 2) == (leans == "hi")
        return ataxite_side == (kind == "ataxite")
    misled = agree = n = 0
    for s in range(300):
        kind = World(s, "race", "5.11").rocks[Q].odd
        votes = [right(r, kind, survey.true_value(s, Q, kind, r)) for r in survey.READS]
        misled += not all(votes)
        agree += sum(votes)
        n += len(votes)
    assert 0.4 < misled / 300 < 0.9
    assert 0.6 < agree / n < 0.85


def test_the_report_shows_reads_and_stakes_until_docking():
    w = World(404, "race", "5.11")
    rep = report(w, "P").split("\n")
    surv = [x for x in rep if x.startswith(f"&survey|{Q}|")]
    stake = [x for x in rep if x.startswith(f"&stakes|{Q}|")]
    assert len(surv) == 1 and len(stake) == 1
    assert all(r[1] in surv[0] for r in survey.READS)
    assert "if a metal core" in stake[0] and "if stone" in stake[0]
    assert "ataxite" not in "\n".join(rep) and "dud" not in "\n".join(rep)


def test_the_stakes_never_read_the_body():
    """The stakes line uses the rich kind's middle grades, so it is the same for both kinds."""
    lines = collections.defaultdict(set)
    for s in range(30):
        w = World(s, "race", "5.11")
        st_ = next(x for x in report(w, "P").split("\n") if x.startswith("&stakes"))
        lines[w.rocks[Q].odd].add(st_.split("|")[2].split(",")[0])
    assert lines["ataxite"] == lines["dud"]


def test_survey_never_moves_a_replay():
    a = Match(7, "race", {"P": "mind"}, rouses=3)
    b = Match(7, "race", {"P": "mind"}, rouses=3)
    for _ in range(3):
        a.report("P")  # reading the survey is free
        for m in (a, b):
            m.submit("P", rules_reply(m.world, "P"))
    assert state_hash(a.world) == state_hash(b.world)
    assert "survey" not in str(a.world.rocks[Q].to_json())


def test_the_hive_sees_no_survey():
    from sn5.hive_dialect import report as hive_report
    w = World(404, "race", "5.11", ("P", "H"))
    assert "&survey" not in hive_report(w) and "&stakes" not in hive_report(w)


def test_watching_never_pins_the_truth():
    """Review, PR 48: intersecting every band a seat has seen converges on the instrument's
    biased middle, so it stays wider than the floor's bias allows, around the truth or not."""
    pinned = 0
    for s in range(200):
        for read in survey.READS:
            v = survey.true_value(s, Q, "ataxite", read)
            lo, hi = -1e9, 1e9
            for r in range(40):
                a, b = survey.band(s, Q, "ataxite", read, r)
                lo, hi = max(lo, a), min(hi, b)
            assert lo <= v <= hi
            pinned += (hi - lo) < 0.5 * read[5] / survey.WATCH_FLOOR
    assert pinned < 0.1 * 200 * len(survey.READS)

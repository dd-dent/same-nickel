"""Report-side lookahead (round 12 asks): &look per rock, and &stakes as a range.
Report-only: no rules bump, so the properties are that the forecast is true to the
orbits and that reading it never moves the world."""

import re

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg
from sn5.dialect import LOOK_H, look_ahead, report
from sn5.match import Match, state_hash
from sn5.seats import rules_reply
from sn5.world import World


def _km(s):
    return float(s.replace(",", "").removesuffix(" km")) * 1000.0


@settings(max_examples=30, deadline=None)
@given(st.integers(0, 2**31 - 1), st.integers(0, 200))
def test_look_is_the_orbits_own_answer(seed, hours):
    """The 24 h distance is the rails' distance then, and the nearest pass is no farther
    than now, than 24 h on, or than any whole hour in the window."""
    w = World(seed, "race", "5.12")
    w.t = hours * cfg.HOUR  # a view of t: rails are closed-form, nothing else is read
    for rock in list(w.rocks.values())[:5]:
        f = look_ahead(w, rock).split("|")
        r = _km(f[0].removeprefix("orbit r "))
        d24 = _km(re.search(r"in 24 h: ([\d,]+ km)", f[1]).group(1))
        assert abs(r - rock.rail.radius) <= 500.0
        t24 = w.t + 24 * cfg.HOUR
        assert abs(d24 - w.dist(w.station.pos(t24), rock.rail.pos(t24))) <= 500.0
        dists = [w.dist(w.station.pos(w.t + k * cfg.HOUR), rock.rail.pos(w.t + k * cfg.HOUR))
                 for k in range(LOOK_H + 1)]
        m = re.search(r"nearest in \d+ h: ([\d,]+ km) at h(\d+)", f[2])
        best = _km(m.group(1)) if m else dists[0]
        assert abs(best - min(dists)) <= 500.0
        assert ("closing" in f[1]) == (dists[24] < dists[0])


def test_every_shown_rock_has_a_look_line_and_a_tow_says_so():
    w = World(404, "race", "5.12")
    rep = report(w, "P").split("\n")
    rows = [x.split("|")[0] for x in rep if re.match(r"M-\d+\|", x) or x.startswith(f"{cfg.ODD_ID}|")]
    looks = [x.split("|")[1] for x in rep if x.startswith("&look|")]
    assert rows and rows == looks
    rock = next(iter(w.rocks.values()))
    assert "if the tow stops" in look_ahead(w, rock, towed=True)


def test_the_stakes_range_holds_the_middle_and_every_ataxite():
    w = World(404, "race", "5.12")
    line = next(x for x in report(w, "P").split("\n") if x.startswith("&stakes"))
    lo, hi, mid = map(float, re.search(r"(\d+)–(\d+) t Ni per 400 t chunk \(≈(\d+)", line).groups())
    g = cfg.ODD["ataxite"]
    t = cfg.DEFAULT_CHUNK / 1e6
    assert lo <= mid <= hi
    assert lo <= round(t * g["metal"][0] * g["ni"][0]) and round(t * g["metal"][1] * g["ni"][1]) <= hi


def test_reading_the_look_never_moves_a_replay():
    a = Match(404, "race", {"P": "mind"}, rouses=3)
    b = Match(404, "race", {"P": "mind"}, rouses=3)
    for _ in range(3):
        a.report("P")
        for m in (a, b):
            m.submit("P", rules_reply(m.world, "P"))
    assert state_hash(a.world) == state_hash(b.world)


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

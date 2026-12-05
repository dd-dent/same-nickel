"""Rules 5.12: hooks §3 survey step 2 and HOLLOW. Every rock has an outline; the hive's
`hollow` state eats from inside, so a rock keeps its shape and reads light.

{state:intensity|checking[0.8]|} No new draw, no new grams: an outline is derived, and
hollowing only moves where the eating happens.
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5.dialect import report
from sn5.hive import NEST
from sn5.hive_dialect import parse as hive_parse
from sn5.match import Match
from sn5.seats import rules_reply
from sn5.world import World
from test_properties import books_balance


def test_the_map_is_511s_map():
    for seed in (7, 404, 11):
        for seats in (("P",), ("P", "H")):
            a, b = World(seed, "race", "5.11", seats), World(seed, "race", "5.12", seats)
            assert set(a.rocks) == set(b.rocks)
            for rid, r in a.rocks.items():
                j = b.rocks[rid].to_json()
                assert j.pop("hollow") == 0 and j == r.to_json()
                assert "hollow" not in r.to_json()


def test_a_fresh_rock_reads_solid():
    w = World(404, "race", "5.12", ("P", "H"))
    for r in list(w.rocks.values()) + [w.hive.nest]:
        assert abs(r.density - r.solid / 1000) < 0.01


def test_511_refuses_hollow():
    w = World(7, "race", "5.11", ("P", "H"))
    _, refusals = hive_parse(w, "{state:weighted|hollow NEST[0.5]|}")
    assert refusals and "5.12" in refusals[0]
    assert "hollow" not in w.hive.weights


def test_hollow_shares_need_not_sum_to_one():
    w = World(7, "race", "5.12", ("H",))
    orders, refusals = hive_parse(w, "{state:weighted|hollow NEST[0.3]|hollow M-05[0.5]|}")
    assert not refusals and orders["hive"]["hollow"] == {"NEST": 300, "M-05": 500}


def test_rule_seats_play_511s_match():
    """No dynamics change unless a seat hollows, and rule seats never do."""
    out = {}
    for rules in ("5.11", "5.12"):
        m = Match(7, "race", {"P": "rules", "H": "rules"}, rouses=4, rules=rules)
        while not m.done:
            for seat in ("P", "H"):
                if seat in m.pending:
                    m.submit(seat, rules_reply(m.world, seat))
        out[rules] = [{k: v for k, v in s.items() if k not in ("h", "hash")} for s in m.summaries]  # the hash carries the rules and outlines
    assert out["5.11"] == out["5.12"]


def _hive(hollow):
    m = Match(7, "race", {"H": "mind"}, rouses=6, rules="5.12")
    for _ in range(5):
        txt = rules_reply(m.world, "H")
        if hollow is not None:
            txt += f"\n{{state:weighted|hollow NEST[{hollow}]|}}"
        m.submit("H", txt)
    return m.world


def test_inside_out_keeps_the_outline_and_reads_light():
    out, half, inside = _hive(None), _hive(0.5), _hive(1.0)
    n0 = World(7, "race", "5.12", ("H",)).hive.nest
    for w in (out, half, inside):
        books_balance(w)
    eaten = {k: n0.mass - w.hive.nest.mass for k, w in (("out", out), ("half", half), ("in", inside))}
    assert eaten["out"] > eaten["half"] > eaten["in"] > 0  # tunnelling is slower
    assert out.hive.nest.hollow == 0 and abs(out.hive.nest.density - 4.5) < 0.01
    assert inside.hive.nest.outline_l == n0.outline_l  # a husk keeps its shape
    assert inside.hive.nest.density < half.hive.nest.density < 4.5


@settings(max_examples=25, deadline=None)
@given(st.lists(st.tuples(st.sampled_from(["NEST", "M-03", "M-05", "M-09"]), st.integers(0, 10)),
                max_size=4), st.integers(1, 4))
def test_hollowing_never_makes_grams_or_density(shares, rouses):
    m = Match(11, "race", {"P": "rules", "H": "mind"}, rouses=rouses + 1, rules="5.12")
    state = "|".join(f"hollow {k}[{v / 10:g}]" for k, v in dict(shares).items())
    for r in range(rouses):
        txt = rules_reply(m.world, "H") + (f"\n{{state:weighted|{state}|}}" if state and r == 0 else "")
        m.submit("H", txt)  # the rule probe plays itself
        if m.done:
            break
    w = m.world
    books_balance(w)
    for r in list(w.rocks.values()) + [w.hive.nest]:
        assert r.hollow >= 0
        assert r.density <= r.solid / 1000 + 1e-9
        if r.mass <= 0:
            assert r.hollow == 0


def test_the_probe_reads_density_and_never_who():
    w = World(7, "race", "5.12", ("P", "H"))
    w.rocks["M-03"].hollow = 2_000_000_000  # 2,000 t eaten from inside
    rep = report(w, "P")
    row = next(x for x in rep.split("\n") if x.startswith("M-03|"))
    assert "density " in row and "density 4.5" not in row
    assert "ant" not in row and "hive" not in row and "hollow" not in row
    assert NEST not in rep.split("{branch:rocks")[1].split("{branch_end:rocks}")[0]

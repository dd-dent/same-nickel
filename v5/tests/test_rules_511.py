"""Rules 5.11: hooks step 3, the oddity (docs/v5-hooks.md §3). One body per map the survey
couldn't explain, drawn after every earlier draw, read when a probe drone docks with it.

{state:intensity|checking[0.8]|} The map changes on one axis; every earlier map stands.
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg
from sn5.dialect import apply, parse, report
from sn5.mass import G_PER_T
from sn5.seats import rules_reply
from sn5.world import World
from test_properties import books_balance

Q = cfg.ODD_ID


@settings(max_examples=40, deadline=None)
@given(st.integers(0, 2**31 - 1), st.booleans())
def test_every_earlier_draw_stands(seed, hive):
    seats = ("P", "H") if hive else ("P",)
    old, new = World(seed, "race", "5.10", seats), World(seed, "race", "5.11", seats)
    assert Q not in old.rocks and set(new.rocks) == set(old.rocks) | {Q}
    for rid, r in old.rocks.items():
        assert r.to_json() == new.rocks[rid].to_json()
    if hive:
        assert old.hive.nest.to_json() == new.hive.nest.to_json()
    q = new.rocks[Q]
    assert q.odd in cfg.ODD
    lo, hi = cfg.ODD[q.odd]["metal"]
    assert lo <= q.metal <= hi
    assert cfg.ODD_MASS_T[0] * G_PER_T <= q.mass <= cfg.ODD_MASS_T[1] * G_PER_T
    assert q.to_json()["odd"] == q.odd and "odd" not in new.rocks["M-01"].to_json()


def test_both_kinds_turn_up():
    kinds = {World(s, "race", "5.11").rocks[Q].odd for s in range(40)}
    assert kinds == {"ataxite", "dud"}


def _rows(w):
    return [x for x in report(w, "P").split("\n") if x.startswith(Q)]


def test_the_survey_line_tells_no_kind_apart():
    """Before docking: a '?', a rounded mass, the same words for both kinds, and no grades."""
    seen = {}
    for s in range(40):
        w = World(s, "race", "5.11")
        (row,) = _rows(w)
        bits = row.split("|")
        assert bits[1] == "?" and "metal" not in row and "Ni" not in row
        words = "|".join(b for b in bits if not any(ch.isdigit() for ch in b))
        seen.setdefault(w.rocks[Q].odd, set()).add(words)
    assert len(seen) == 2 and seen["ataxite"] == seen["dud"]


def test_docking_reads_it():
    for seed, kind in ((7, "dud"), (404, "ataxite")):
        w = World(seed, "race", "5.11")
        assert w.rocks[Q].odd == kind
        orders, refusals = parse(w, f"D1 → haul {Q}")
        assert not refusals, refusals
        apply(w, orders)
        while w.odd_read(Q) is None and w.t < 60 * cfg.HOUR:
            w.step()
        got = w.odd_read(Q)
        assert got and got["ship"] == "D1"
        (row,) = _rows(w)
        assert row.split("|")[-2].startswith("read by D1 at h") and ("iron-meteorite" in row) == (kind == "ataxite")
        assert "metal " in row and "?" not in row.split("|")[1]
        books_balance(w)


def test_older_rules_refuse_the_id():
    w = World(7, "race", "5.10")
    _, refusals = parse(w, f"D1 → haul {Q}")
    assert refusals and f"no rock {Q}" in refusals[0]


def test_the_rule_seat_leaves_it_alone():
    for seed in (7, 404, 11):
        w = World(seed, "race", "5.11")
        assert Q not in rules_reply(w, "P")


def test_the_hive_sees_an_ordinary_rock():
    w = World(404, "race", "5.11", ("P", "H"))
    from sn5.hive_dialect import report as hive_report
    rep = hive_report(w)
    row = next(x for x in rep.split("\n") if x.startswith(f"&rock|{Q}|"))
    assert "metal" in row and "?" not in row
    assert "ataxite" not in rep and "iron-meteorite" not in rep


def test_the_rule_hive_leaves_it_alone_too():
    """Round 9: a rule hive that foraged seed 7's ataxite won at h271, not h353. Rule seats set the pace."""
    from sn5.hive_dialect import rules_reply as hive_rules
    for seed in (7, 404):
        w = World(seed, "race", "5.11", ("P", "H"))
        assert w.rocks[Q].odd == "ataxite" and Q not in hive_rules(w)

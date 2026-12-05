"""Rules 5.14: the hive can wait for a window (playtest round 12).

{state:intensity|checking[0.8]|} `hold` keeps cohorts and carries for a site where they are
until an hour; `carry` sets the larder Ni that starts a carry home. Neither makes or moves a
gram by itself: they only choose when the engine's own launches happen.
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5.hive_dialect import parse as hive_parse
from sn5.hive_dialect import report as hive_report
from sn5.match import Match, Refused
from sn5.seats import rules_reply
from sn5.world import World
from test_properties import books_balance

T = 1_000_000


def test_the_map_is_513s_map():
    for seats in (("P",), ("P", "H")):
        a, b = World(404, "race", "5.13", seats), World(404, "race", "5.14", seats)
        assert {k: r.to_json() for k, r in a.rocks.items()} == {k: r.to_json() for k, r in b.rocks.items()}
        if "H" in seats:
            assert "hold" not in a.hive.weights and b.hive.weights["hold"] == {} == b.hive.weights["carry"]


def test_513_refuses_hold():
    w = World(7, "race", "5.13", ("H",))
    orders, refusals = hive_parse(w, "{state:hold|M-05 until h40|}")
    assert refusals and "5.14" in refusals[0] and "hold" not in orders["hive"]


def test_rule_seats_play_513s_match():
    out = {}
    for rules in ("5.13", "5.14"):
        m = Match(404, "race", {"P": "rules", "H": "rules"}, rouses=4, rules=rules)
        while not m.done:
            for seat in ("P", "H"):
                if seat in m.pending:
                    m.submit(seat, rules_reply(m.world, seat))
        out[rules] = [{k: v for k, v in s.items() if k not in ("h", "hash")} for s in m.summaries]
    assert out["5.13"] == out["5.14"]


def _hive(extra, rouses=4, seed=404):
    m = Match(seed, "race", {"P": "rules", "H": "mind"}, rouses=rouses + 2, rules="5.14")
    for r in range(rouses):
        m.submit("H", rules_reply(m.world, "H") + (("\n" + extra) if r == 0 and extra else ""))
        books_balance(m.world)
    return m.world


def _launches(w, rid):
    return [e for e in w.events if e["kind"] == "cohort_launch" and rid in (e["frm"], e["to"])]


def test_a_hold_keeps_everything_for_that_rock_until_the_hour():
    base = _hive(None)
    rid = next(e["to"] for e in base.events if e["kind"] == "cohort_launch" and e["to"] != "NEST")
    first = _launches(base, rid)[0]["t"] / 3600
    until = int(first) + 30
    held = _hive(f"{{state:hold|{rid} until h{until}|}}")
    got = _launches(held, rid)
    assert got and all(e["t"] >= until * 3600 - 10 for e in got)
    assert not any(e["kind"] == "out_of_reach" and rid in (e["frm"], e["to"]) and e["t"] < until * 3600 - 10
                   for e in held.events)


def test_a_carry_line_waits_for_a_bigger_load():
    def carries(w):
        return [e for e in w.events if e["kind"] == "cohort_launch" and e["why"] == "carry"]
    base = _hive(None, rouses=6)
    site = next((e["frm"] for e in carries(base)), None)
    assert site, "the rule hive carries within six rouses on this seed"
    big = _hive(f"{{state:hold|{site} carry 30 t|}}", rouses=6)
    assert len([e for e in carries(big) if e["frm"] == site]) < len([e for e in carries(base) if e["frm"] == site])


def test_hold_refusals_say_how():
    w = World(404, "race", "5.14", ("H",))
    w.t = 50 * 3600.0
    for text, word in (("{state:hold|M-05 until h40|}", "already"), ("{state:hold|M-05 until h400|}", "at most"),
                       ("{state:hold|NEST carry 9 t|}", "NEST banks"), ("{state:hold|M-05 carry 0.5 t|}", "1 to 100"),
                       ("{state:hold|M-05 soon|}", "until hHOUR"), ("{state:hold|Z-9 until h60|}", "rock id"),
                       ("{state:hold|NEST until h60|}", "not NEST"),
                       ("{state:hold|M-05 until h60|M-05 until h70|}", "twice")):
        _, refusals = hive_parse(w, text)
        assert refusals and word in refusals[0], (text, refusals)
    orders, refusals = hive_parse(w, "{state:hold|none|}")
    assert not refusals and orders["hive"]["hold"] == {} == orders["hive"]["carry"]


def test_the_report_echoes_what_stands_and_shows_the_window():
    m = Match(404, "race", {"P": "rules", "H": "mind"}, rouses=6, rules="5.14")
    m.submit("H", rules_reply(m.world, "H") + "\n{state:hold|M-05 until h40|M-05 carry 8 t|}")
    rep = hive_report(m.world)
    assert "{state:hold|M-05 until h40|M-05 carry 8 t|}" in rep
    assert "&window|NEST to M-05|" in rep and "held until h40|" in rep
    m.submit("H", rules_reply(m.world, "H"))  # h48: the hold has ended, the carry line stands
    rep = hive_report(m.world)
    assert "{state:hold|M-05 carry 8 t|}" in rep and "held until" not in rep


def test_the_probe_never_sees_a_hold():
    from sn5.dialect import report
    m = Match(404, "race", {"P": "rules", "H": "mind"}, rouses=6, rules="5.14")
    m.submit("H", rules_reply(m.world, "H") + "\n{state:hold|M-05 until h40|}")
    rep = report(m.world, "P")
    assert "{state:hold" not in rep and "held" not in rep and "&window" not in rep


@settings(max_examples=20, deadline=None)
@given(st.dictionaries(st.sampled_from(["M-03", "M-05", "M-09", "M-12"]), st.integers(1, 120), max_size=3),
       st.dictionaries(st.sampled_from(["M-03", "M-05", "M-09", "M-12"]), st.integers(1, 40), max_size=2),
       st.integers(2, 5))
def test_holding_never_makes_grams(hold, carry, rouses):
    items = [f"{k} until h{v}" for k, v in hold.items()] + [f"{k} carry {v} t" for k, v in carry.items()]
    m = Match(11, "race", {"P": "rules", "H": "mind"}, rouses=rouses + 1, rules="5.14")
    for r in range(rouses):
        txt = rules_reply(m.world, "H")
        if r == 0 and items:
            try:
                m.submit("H", txt + "\n{state:hold|" + "|".join(items) + "|}")
            except Refused:  # a drawn rock may not exist on this seed; the plain reply still plays
                m.submit("H", txt)
        else:
            m.submit("H", txt)
        books_balance(m.world)
        if m.done:
            break

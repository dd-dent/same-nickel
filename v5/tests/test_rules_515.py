"""Rules 5.15: poachers (Ambi 2026-12-06, docs/v5-hooks.md §5).

{state:intensity|checking[0.8]|} A probe saw at an ant site takes the loose pile first; at
NEST the pile holds the bank. The probe's survey lists NEST as a rock under a name of its
own and never says the word. The hive keeps score with what it banks and what it stows.
No gram is made or lost by any of it.
"""

import re

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import cfg
from sn5.dialect import parse, report
from sn5.hive_dialect import report as hive_report
from sn5.mass import G_PER_T
from sn5.match import Match
from sn5.seats import rules_reply
from sn5.world import World
from test_properties import books_balance

T = G_PER_T
HIVE_WORDS = re.compile(r"\bNEST\b|\bants?\b|hive|larder|lifted")


def test_the_map_is_514s_map():
    for seats in (("P",), ("P", "H")):
        a, b = World(404, "race", "5.14", seats), World(404, "race", "5.15", seats)
        assert {k: r.to_json() for k, r in a.rocks.items()} == {k: r.to_json() for k, r in b.rocks.items()}
        assert a.to_json().keys() == b.to_json().keys()


def test_a_probe_alone_plays_514s_match():
    out = {}
    for rules in ("5.14", "5.15"):
        m = Match(404, "race", {"P": "rules"}, rouses=4, rules=rules)
        out[rules] = [{k: v for k, v in s.items() if k not in ("h", "hash")} for s in m.summaries]
    assert out["5.14"] == out["5.15"]


def test_the_survey_lists_nest_under_its_own_name():
    w = World(404, "race", "5.15", ("P", "H"))
    assert w.nest_alias == "M-25" and "M-25" not in w.rocks
    from sn5.dialect import _rank
    assert "NEST" in [r[2] for r in _rank(w)]  # ranked like any rock; the report shows the best of them
    assert not HIVE_WORDS.search(report(w, "P"))
    assert "NEST" not in [r[2] for r in _rank(World(404, "race", "5.14", ("P", "H")))]


def test_the_probe_can_haul_it_but_not_say_its_word():
    w = World(404, "race", "5.15", ("P", "H"))
    orders, refusals = parse(w, "D1 → haul m-25")
    assert not refusals and orders["tasks"]["D1"]["rock"] == "NEST"
    orders, refusals = parse(w, "D1 → haul NEST")
    assert refusals and "D1" not in orders["tasks"]
    _, refusals = parse(w, "D1 → haul M-25 then NEST")
    assert refusals and refusals[0].startswith("&refused|D1 → haul M-25 then NEST|")
    for word in ("nest", "Nest"):  # review: the word refuses in any case, so it is no oracle
        orders, refusals = parse(w, f"D1 → haul {word}")
        assert refusals and "D1" not in orders["tasks"] and f"no rock NEST" in refusals[0]
    orders, _ = parse(w, "D1 → haul M-03\nlog → NEST is odd, M-25 too\nnote → try NEST")
    assert orders["log"] == ["NEST is odd, M-25 too"] and orders["note"] == "try NEST"  # prose stays theirs


def _docked_at(w, rid, fe_t=0):
    s = w.ships["D1"]
    s.at, s.dest, s.task = rid, rid, {"do": "haul", "rock": rid, "chunk": 40 * T}
    w.hive.nest.pool["fe"] -= fe_t * T  # move real grams onto the pile, so the books hold
    w.hive.sites[rid].larder["fe"] += fe_t * T
    return s


def test_at_nest_the_saw_takes_the_bank_first():
    w = World(404, "race", "5.15", ("P", "H"))
    w.hive.nest.pool["ni"] -= 30 * T
    w.hive.bank += 30 * T
    _docked_at(w, "NEST", fe_t=10)
    bank0 = w.hive.bank
    while not any(e["kind"] == "chunk_cut" for e in w.events):
        w.step()
    books_balance(w)
    cut = next(e for e in w.events if e["kind"] == "chunk_cut")
    lifted = next(e for e in w.events if e["kind"] == "lifted")
    assert lifted["rock"] == "NEST" and "ship" not in lifted
    assert cut["loose_metal_t"] == 40.0 == lifted["t_"]
    assert w.hive.bank < bank0 - 20 * T  # the hive banks on meanwhile; the poacher took most of it
    assert abs(w.ships["D1"].cargo["ni"] / T - lifted["ni_t"]) < 1e-3  # every gram of Ni came off the pile
    rep = report(w, "P")
    assert "loose_metal_t 40.0|" in rep and not HIVE_WORDS.search(rep)
    assert "lifted|NEST|40.0 t of metal" in hive_report(w)


def test_a_site_pile_goes_before_the_rock():
    w = World(404, "race", "5.15", ("P", "H"))
    rock = w.rocks["M-05"]
    from sn5.hive import Site
    site = w.hive.sites.setdefault("M-05", Site("M-05"))
    rock.pool["ni"] -= 5 * T
    site.larder["ni"] += 5 * T
    s = w.ships["D1"]
    s.at, s.dest, s.task = "M-05", "M-05", {"do": "haul", "rock": "M-05", "chunk": 40 * T}
    m0 = rock.mass
    while not any(e["kind"] == "chunk_cut" for e in w.events):
        w.step()
    books_balance(w)
    assert site.larder["ni"] == 0
    assert m0 - rock.mass == 35 * T  # the pile's 5 t first, then 35 t of rock
    assert next(e for e in w.events if e["kind"] == "lifted")["ni_t"] == 5.0


def test_514_never_poaches():
    w = World(404, "race", "5.14", ("P", "H"))
    w.hive.nest.pool["ni"] -= 30 * T
    w.hive.bank += 30 * T
    orders, refusals = parse(w, "D1 → haul M-25")
    assert refusals  # no such rock before 5.15


def test_the_hive_keeps_what_it_stows():
    w = World(404, "race", "5.15", ("P", "H"))
    w.hive.bank = 10 * T
    w.rocks["M-05"].cache["ni"] = 7 * T
    assert w.hive.kept(w) == 17 * T
    assert "kept 17.0 t (banked 10.0 t, stowed 7.0 t)" in hive_report(w)
    w4 = World(404, "race", "5.14", ("P", "H"))
    w4.hive.bank = 10 * T
    w4.rocks["M-05"].cache["ni"] = 7 * T
    assert w4.hive.kept(w4) == 10 * T


def test_no_tug_moves_nest():
    w = World(404, "race", "5.15", ("P", "H"))
    from sn5.world import Ship
    w.ships["T1"] = Ship("T1", "tug")
    _, refusals = parse(w, "T1 → tug M-25 r[100000]")
    assert refusals and "kt" in refusals[0] and "NEST" not in refusals[0]


def test_the_rule_probe_goes_poaching():
    m = Match(404, "race", {"P": "rules", "H": "mind"}, rouses=14, rules="5.15")
    while not m.done:
        m.submit("H", rules_reply(m.world, "H"))
        assert not HIVE_WORDS.search(rules_reply(m.world, "P"))
    assert any(e["kind"] == "lifted" and e["rock"] == "NEST" for e in m.world.events)


@settings(max_examples=4, deadline=None)
@given(st.sampled_from([7, 11, 21, 303, 404]), st.integers(12, 14))  # review: long enough to poach (first lift ~h243)
def test_poaching_never_makes_grams(seed, rouses):
    m = Match(seed, "race", {"P": "rules", "H": "mind"}, rouses=rouses, rules="5.15")
    while not m.done:
        m.submit("H", rules_reply(m.world, "H"))
        books_balance(m.world)
        assert m.world.hive.bank >= 0
    assert any(e["kind"] == "lifted" for e in m.world.events)


def test_a_bare_hive_state_is_refused_not_kept_as_register():
    """Round 15: five seats wrote {state:hollow|Q-1|} and it was kept as their register."""
    from sn5.hive_dialect import parse as hive_parse
    w = World(7, "race", "5.15", ("H",))
    for line, word in (("{state:hollow|Q-1|}", "hollow"), ("{state:stow|Q-1[0.5]|NEST[0.5]|}", "stow"),
                       ("{state:Forage|M-05|}", "forage"), ("{state:carry|M-05 12 t|}", "hold")):
        orders, refusals = hive_parse(w, line)
        assert refusals and word in refusals[0] and "nothing in this line was set" in refusals[0]
        assert orders.get("register") != line
    orders, refusals = hive_parse(w, "{state:intensity|curious[0.8]|}\n{state:hollow M-05|}")
    assert len(refusals) == 1 and orders["register"].startswith("{state:intensity")
    orders, refusals = hive_parse(w, "{state:hollow-eyed|wary[0.7]|}")  # review: a hyphen is a word, not a verb
    assert not refusals
    orders, refusals = hive_parse(w, "{state:hollowed_out|wary[0.7]|}")  # a register that merely starts alike
    assert not refusals and orders["register"] == "{state:hollowed_out|wary[0.7]|}"

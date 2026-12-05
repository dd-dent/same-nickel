"""Rules 5.13: the hive's `stow` state and a cache inside a rock (hooks §3 HOLLOW).

{state:intensity|checking[0.8]|} A cache is grams in a rock's hollow: in the books, in a
mass read, taken by a saw, eaten first by foragers, and never more than the hollow holds.
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5.hive import NEST, empty
from sn5.hive_dialect import parse as hive_parse
from sn5.match import Match, Refused
from sn5.seats import rules_reply
from sn5.world import World
from test_properties import books_balance

T = 1_000_000


def test_the_map_is_512s_map():
    for seats in (("P",), ("P", "H")):
        a, b = World(404, "race", "5.12", seats), World(404, "race", "5.13", seats)
        for rid, r in a.rocks.items():
            j = b.rocks[rid].to_json()
            assert j.pop("cache") == {"slag": 0, "fe": 0, "ni": 0} and j == r.to_json()
        if "H" in seats:
            assert "cache" not in b.hive.nest.to_json()


def test_512_refuses_stow():
    w = World(7, "race", "5.12", ("H",))
    _, refusals = hive_parse(w, "{state:weighted|stow NEST[0.5]|stow M-05[0.5]|}")
    assert refusals and "5.13" in refusals[0]


def test_rule_seats_play_512s_match():
    """No dynamics change unless a seat stows, and rule seats never do."""
    out = {}
    for rules in ("5.12", "5.13"):
        m = Match(7, "race", {"P": "rules", "H": "rules"}, rouses=4, rules=rules)
        while not m.done:
            for seat in ("P", "H"):
                if seat in m.pending:
                    m.submit(seat, rules_reply(m.world, seat))
        out[rules] = [{k: v for k, v in s.items() if k not in ("h", "hash")} for s in m.summaries]
    assert out["5.12"] == out["5.13"]


def _stocked(rid="M-05", cache_t=60):
    """A rock whose own fe/ni were moved into a hollow of the same size: grams and outline kept."""
    w = World(7, "race", "5.13", ("P", "H"))
    r = w.rocks[rid]
    want = cache_t * T
    ni = min(r.pool["ni"], want // 10)
    for k, g in (("ni", ni), ("fe", want - ni)):
        r.pool[k] -= g
        r.cache[k] += g
    r.hollow = want
    return w, r


def test_stow_fills_only_the_room_the_hollow_leaves():
    w = World(7, "race", "5.13", ("P", "H"))
    r, site = w.rocks["M-05"], w.hive.sites[NEST]
    r.hollow = 10 * T
    cargo = {"fe": 8 * T, "ni": 4 * T, "ice": 3 * T}
    w.hive._stow(w, r, cargo)
    assert r.cache["fe"] + r.cache["ni"] == 10 * T and r.room == 0
    assert cargo == {"fe": cargo["fe"], "ni": cargo["ni"], "ice": 3 * T}
    assert cargo["fe"] + cargo["ni"] == 2 * T  # what didn't fit stays with the carry
    e = w.events[-1]
    assert e["kind"] == "stowed" and e["why"] == "no room"
    assert abs(r.density - r.solid / 1000) < 0.01 and r.density <= r.solid / 1000  # full again: solid


def test_a_saw_takes_the_cache_in_proportion():
    w, r = _stocked()
    books_balance(w)
    m0, c0 = r.mass, sum(r.cache.values())
    got, packed = r.cut(40 * T)
    assert sum(got.values()) == 40 * T
    assert abs(packed - 40 * T * c0 // m0) <= 1
    assert sum(r.cache.values()) == c0 - packed
    assert r.density <= r.solid / 1000 + 1e-9


def test_a_drone_cutting_a_larder_hauls_loose_metal():
    w = World(7, "race", "5.13", ("P",))
    r = w.rocks["M-03"]
    # carve a hollow and stock it from the rock's own metal, grams kept whole
    r.hollow = 300 * T
    moved = {"fe": 0, "ni": 0}
    for k in moved:
        moved[k] = r.pool[k] // 20
        r.pool[k] -= moved[k]
        r.cache[k] += moved[k]
    books_balance(w)
    w.set_task("D1", {"do": "haul", "rock": "M-03"})
    while not any(e["kind"] == "chunk_cut" for e in w.events) and w.t < 40 * 3600:
        w.step()
    e = next(e for e in w.events if e["kind"] == "chunk_cut")
    assert e.get("loose_metal_t", 0) > 0
    books_balance(w)


def test_foragers_eat_the_cache_first():
    w = World(7, "race", "5.13", ("H",))
    hv = w.hive
    r = w.rocks["M-03"]
    r.hollow = 50 * T
    r.cache["ni"] = 5 * T
    r.pool["ni"] -= 5 * T
    from sn5.hive import Site, take, BODY
    s = hv.sites["M-03"] = Site("M-03", bored=True)
    s.castes["worker"] = take(hv.sites[NEST].castes["worker"], 20 * T, BODY)
    pool0 = dict(r.pool)
    hv._hour(w)
    assert r.cache["ni"] < 5 * T and r.pool == pool0
    books_balance(w)


@settings(max_examples=20, deadline=None)
@given(st.dictionaries(st.sampled_from(["M-03", "M-05", "M-09", "M-12"]), st.integers(1, 10), max_size=3),
       st.dictionaries(st.sampled_from(["NEST", "M-03", "M-05", "M-09"]), st.integers(1, 10), min_size=1, max_size=3),
       st.integers(2, 5))
def test_stowing_never_makes_grams_or_overfills(hollow, stow, rouses):
    m = Match(11, "race", {"P": "rules", "H": "mind"}, rouses=rouses + 1, rules="5.13")
    tot = sum(stow.values())
    st_w = {k: v / tot for k, v in stow.items()}
    st_w[sorted(st_w)[0]] += 1.0 - sum(st_w.values())
    hol = "|".join(f"hollow {k}[{v / 10:g}]" for k, v in hollow.items())
    sto = "|".join(f"stow {k}[{v:.3f}]" for k, v in st_w.items())
    for r in range(rouses):
        txt = rules_reply(m.world, "H")
        if r == 0:
            extra = (f"\n{{state:weighted|{hol}|}}" if hol else "") + f"\n{{state:weighted|{sto}|}}"
            try:
                m.submit("H", txt + extra)
            except Refused:  # a drawn rock may be spent already; the plain reply still plays
                m.submit("H", txt)
        else:
            m.submit("H", txt)
        books_balance(m.world)
        if m.done:
            break
    for rock in m.world.rocks.values():
        assert sum(rock.cache.values()) <= rock.hollow or rock.mass <= 0
        assert rock.density <= rock.solid / 1000 + 1e-9


def test_stowing_in_a_spent_rock_is_refused():
    w = World(7, "race", "5.13", ("H",))
    w.rocks["M-05"].cut(w.rocks["M-05"].mass)  # only the parser is under test
    _, refusals = hive_parse(w, "{state:weighted|stow M-05[0.5]|stow NEST[0.5]|}")
    assert refusals and "spent" in refusals[0]


def test_empty_helper():
    assert empty(("fe",)) == {"fe": 0}

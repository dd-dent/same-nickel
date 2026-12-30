"""Rules 5.30: each hive site can have its own stow split, and a scoop or loop can be queued behind its furnace.

{state:intensity|letting_seats_finish_their_sentence[0.7]|} In the balance test 27 of 30 probes ordered
`coupled F2` with F2 still in the line, and several hives wanted two rocks to stow into themselves.
Costs, times and physics are untouched; old rules keep the old answers.
"""

import copy
import json

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st
from test_properties import books_balance

from sn5 import cfg, dialect
from sn5.dialect import parse, report
from sn5.hive import Site, shares
from sn5.mass import G_PER_T
from sn5.world import World

T = G_PER_T


def works(rules="5.30", ni=10_000, slots=1, mode="sandbox"):
    w = World(7, mode, rules, seats=("P",))
    w.stock["ni"] += ni * T
    w.stock["fe"] += 10 * ni * T
    w.slots = slots
    return gifted(w)


def gifted(w):
    """What a test put in the bank or a larder counts from the start."""
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    return w


def order(w, text, seat="P"):
    orders, refused = parse(w, text, seat)
    assert not refused, refused
    dialect.apply(w, json.loads(json.dumps(orders)))  # as a tape carries them
    return orders


def refused(w, text, seat="P"):
    return parse(w, text, seat)[1]


def stands(w, hours):
    """{what: hour} for all that is assembled in so many hours."""
    n = len(w.events)
    w.run_hours(hours)
    return {e.get("loop") or (e["item"], e.get("furnace")): e["t"] / cfg.HOUR for e in w.events[n:] if e["kind"] == "assembled"}


# -- a loop behind its furnace

@given(kind=st.sampled_from(["coupled", "scoop"]), one_line=st.booleans())
def test_a_scoop_or_loop_waits_in_line_for_its_furnace(kind, one_line):
    w = works()
    if one_line:
        order(w, f"build → furnace, {kind} F2")
    else:
        order(w, "build → furnace")
        order(w, f"build → {kind} F2")
    spec = w.k("BUILDS")
    took = {k: spec[k]["cast_h"] + spec[k]["assemble_h"] for k in ("furnace", kind)}
    at = list(stands(w, 200).values())
    assert at[0] == pytest.approx(took["furnace"], abs=0.1)
    assert at[1] - at[0] == pytest.approx(took[kind], abs=0.1)  # its own full time, begun once F2 stands
    assert sum(c["furnace"] == "F2" for c in w.coupled) == (kind == "coupled")
    assert w.furnace("F2").scoops == 1 + (kind == "scoop")
    books_balance(w)


def test_529_still_refuses_it():
    w = works("5.29")
    order(w, "build → furnace")
    assert "F2 is not standing yet" in refused(w, "build → coupled F2")[0]
    assert "neither can be queued behind the one still being built" in report(w, "P")
    assert "neither can be queued" not in report(works(), "P")


def test_the_furnace_goes_first_and_the_refusal_says_so():
    w = works()
    r = refused(w, "build → coupled F2, furnace")
    assert r and "build → furnace, coupled F2" in r[0]
    assert refused(w, "build → furnace, coupled F3")
    assert refused(w, "build → furnace, coupled F0") and refused(w, "build → furnace, coupled Fx")


def test_the_room_on_a_furnace_to_come_is_counted():
    w = works()
    n = cfg.COUPLED_MAX
    order(w, "build → furnace, " + ", ".join(["coupled F2"] * n))
    assert "has room" in refused(w, "build → coupled F2")[0]
    order(w, "build → " + ", ".join(["scoop F2"] * (cfg.SCOOPS_MAX - 1)))
    assert "has room" in refused(w, "build → scoop F2")[0]


def test_a_waiting_loop_takes_no_slot_and_holds_back_nothing():
    """What a seat gets by ordering the loop a day later: the second slot stays free for the drone."""
    w, late = works(slots=2), works(slots=2)
    order(w, "build → furnace, coupled F2, drone")
    order(late, "build → furnace, drone")
    a, b = stands(w, 100), stands(late, 100)
    assert "F2a" in a and {k: v for k, v in a.items() if k != "F2a"} == b


def test_a_loop_goes_when_its_furnace_does():
    w = works(ni=0)
    w.stock.update(ni=0, fe=0)
    gifted(w)
    order(w, "build → furnace, coupled F2, drone")
    order(w, "cancel → furnace")
    assert [b["kind"] for b in w.builds] == ["drone"]
    e = [e for e in w.events if e["kind"] == "build_cancelled"][-1]
    assert e["item"] == "coupled F2" and "no F2" in e["why"]
    order(w, "build → furnace, coupled F2")
    order(w, "cancel → #2\nbuild → furnace")  # taken back and ordered again: the loop is still good
    assert [b["kind"] for b in w.builds] == ["drone", "coupled", "furnace"]
    text = report(w, "P")
    assert "coupled F2|waits for F2 to stand, and the line goes past it till then|" in text
    assert "furnace|queued, 1 ahead|" in text


@settings(max_examples=60, deadline=None)
@given(slots=st.integers(1, 3), kinds=st.lists(st.sampled_from(["furnace", "coupled", "scoop", "drone", "slot", "refinery"]),
                                               min_size=1, max_size=9), data=st.data())
def test_the_report_foretells_when_each_build_stands(slots, kinds, data):
    """With the metal there, the hour said for each build is the hour it stands, loops behind furnaces and all."""
    w = works(slots=slots)
    for k in kinds:
        n = len(w.furnaces) + sum(b["kind"] == "furnace" for b in w.builds)
        item = f"{k} F{data.draw(st.integers(1, n))}" if k in ("coupled", "scoop") else k
        if not refused(w, f"build → {item}"):
            order(w, f"build → {item}")
    builds = list(w.builds)
    said = [x / cfg.HOUR for x in dialect._build_done(w)]
    done, t0 = {}, w.t
    for _ in range(3000):
        if not w.builds:
            break
        w.step()
        for b in builds:
            if id(b) not in done and not any(b is x for x in w.builds):
                done[id(b)] = (w.t - t0) / cfg.HOUR
    for _ in range(300):
        if not w.builds:
            break
        w.run_hours(1)
        for b in builds:
            if id(b) not in done and not any(b is x for x in w.builds):
                done[id(b)] = (w.t - t0) / cfg.HOUR
    assert not w.builds
    for b, s in zip(builds, said):
        assert done[id(b)] == pytest.approx(s, abs=1.5), (b, s)
    books_balance(w)


def test_a_build_under_way_keeps_its_slot_when_a_loop_may_start():
    """Review of PR 120: the loop, waiting ahead of it, came back into the line and stopped a refinery already paid for."""
    w = works(slots=2)
    k = w.k("BUILDS")
    paid = ("furnace", "drone", "refinery")
    w.stock.update({m: sum(k[b][m] for b in paid) for m in ("ni", "fe")})
    gifted(w)
    order(w, "build → furnace, coupled F2, drone, refinery")
    got = stands(w, 90)
    assert ("refinery", None) in got or "R2" in got, got
    assert [b["kind"] for b in w.builds] == ["coupled"]  # nothing left to pay for it
    books_balance(w)


def test_the_hour_foretold_holds_with_loops_let_in_past_a_started_build():
    w = works(slots=2)
    order(w, "build → furnace, coupled F2, coupled F2, refinery, refinery")
    said = [x / cfg.HOUR for x in dialect._build_done(w)]
    n = len(w.events)
    w.run_hours(40)  # F2 stands, the second refinery is under way
    late = [x / cfg.HOUR + 40 for x in dialect._build_done(w)]
    assert "refinery|" in report(w, "P")
    w.run_hours(120)
    at = sorted(e["t"] / cfg.HOUR for e in w.events[n:] if e["kind"] == "assembled")
    assert at == pytest.approx(sorted(said), abs=1) and at[-len(late):] == pytest.approx(sorted(late), abs=1)


# -- each site's own split

def hive(rules="5.30", sites=("M-05", "M-07"), hollow=200, larder=30):
    w = World(7, "hive", rules, seats=("H",))
    hv = w.hive
    for sid in sites:
        s = hv.sites[sid] = Site(sid)
        q = {"ni": 200 * T, "fe": 200 * T, "ice": 0}
        s.castes["worker"].update({k: v for k, v in q.items() if k in s.castes["worker"]})
        s.larder.update({"ni": larder * T, "fe": 2 * larder * T})
        w.rocks[sid].hollow = hollow * T
    return gifted(w)


def carry(w):
    """One hour's carries, and what each site did with its load: {site: {where: grams}}."""
    hv, out = w.hive, {}
    hv._launch = lambda world, s, dest, castes, cargo, why: out.setdefault(s.id, {}).update({dest: sum(cargo.values())}) or True
    real = hv._stow
    def stow(world, rock, cargo):
        out.setdefault(rock.id, {})[rock.id] = sum(cargo.values())
        real(world, rock, cargo)
    hv._stow = stow
    hv._carry_ni(w, w.k("HIVE"))
    return out


def test_two_rocks_can_each_stow_into_themselves():
    w = hive()
    order(w, "{state:weighted|stow from M-05 to M-05[1]|stow from M-07 to M-07[1]|}", "H")
    got = carry(w)
    assert set(got["M-05"]) == {"M-05"} and set(got["M-07"]) == {"M-07"}
    assert w.rocks["M-05"].cache["ni"] and w.rocks["M-07"].cache["ni"]


def test_a_site_without_its_own_follows_the_hive():
    w = hive()
    order(w, "{state:weighted|stow M-07[0.5]|stow NEST[0.5]|stow from M-05 to M-05[0.6]|stow from M-05 to NEST[0.4]|}", "H")
    got = carry(w)
    assert set(got["M-05"]) == {"M-05", "NEST"} and got["M-05"]["M-05"] == pytest.approx(1.5 * got["M-05"]["NEST"], rel=1e-6)
    assert set(got["M-07"]) == {"M-07", "NEST"}


def test_a_new_stow_state_replaces_all_and_one_reply_adds_up():
    w = hive()
    order(w, "{state:weighted|stow M-07[1]|}\n{state:weighted|stow from M-05 to M-05[1]|}\n{state:weighted|stow from M-07 to NEST[1]|}", "H")
    W = w.hive.weights
    assert W["stow"] == {"M-07": 1000} and W["stow_at"] == {"M-05": {"M-05": 1000}, "M-07": {"NEST": 1000}}
    order(w, "{state:weighted|stow from M-05 to M-05[1]|}", "H")
    assert W["stow"] == {} and W["stow_at"] == {"M-05": {"M-05": 1000}}
    order(w, "{state:weighted|forage NEST[1]|}", "H")
    assert W["stow_at"] == {"M-05": {"M-05": 1000}}
    order(w, "{state:weighted|stow NEST[1]|}", "H")
    assert W["stow"] == {"NEST": 1000} and W["stow_at"] == {}


@pytest.mark.parametrize("item, says", [
    ("stow from NEST to M-05[1]", "NEST sends no carries"),
    ("stow from M-99 to NEST[1]", "from takes a rock id"),
    ("stow from M-05 to M-05[0.5]", "sum to 1"),
    ("stow from M-05 to M-99[1]", "a rock id"),
    ("stow from M-05[1]", "stow from M-05 to M-05[0.6]"),
    ("stow self[1]", "stow from M-05 to M-05[0.6]"),
    ("stow from M-05 to M-05[0.5]|stow from M-05 to M-05[0.5]", "twice for M-05"),
])
def test_a_split_that_cannot_be_is_refused_with_the_shape(item, says):
    r = refused(hive(), f"{{state:weighted|{item}|}}", "H")
    assert len(r) == 1 and says in r[0], r


@pytest.mark.parametrize("text", [
    "{state:weighted|stow from M-07 to M-07[1]|}\n{state:weighted|stow from M-05 to M-05[0.9]|}",
    "{state:weighted|stow from M-05 to M-05[0.9]|}\n{state:weighted|stow from M-07 to M-07[1]|}",
    "{state:weighted|stow from M-07 to M-07[1]|stow NEST[0.5]|}",
    "{state:weighted|stow from M-07 to M-07[1]|brood worker[0.5]|}",
    "{state:weighted|forage NEST[1]|stow from M-07 to M-07[1]|}",
])
def test_a_refused_stow_leaves_what_stands(text):
    w = hive()
    order(w, "{state:weighted|stow M-07[1]|stow from M-05 to M-05[1]|}", "H")
    orders, bad = parse(w, text, "H")
    assert bad
    was = copy.deepcopy(w.hive.weights)
    dialect.apply(w, orders)
    assert w.hive.weights == was


def test_529_knows_no_from():
    w = hive("5.29")
    assert refused(w, "{state:weighted|stow from M-05 to M-05[1]|}", "H")
    assert "stow_at" not in w.hive.weights
    assert "so only one rock at a time" in report(w, "H") and "stow from" not in report(w, "H")
    now = report(hive(), "H")
    assert "so only one rock at a time" not in now and "stow from M-05 to M-05[1]" in now


ROCKS = st.sampled_from(["M-05", "M-07", "NEST"])
SPLIT = st.dictionaries(ROCKS, st.integers(1, 9), min_size=1, max_size=3)


def words(split, head):
    milli = shares(1000, split)
    return "|".join(f"{head} {k}[{v / 1000}]" for k, v in milli.items())


@settings(max_examples=40, deadline=None)
@example(whole={"M-05": 1, "M-07": 1}, own={}, hollow=10, hours=2)
@given(whole=st.none() | SPLIT, own=st.dictionaries(st.sampled_from(["M-05", "M-07"]), SPLIT, max_size=2),
       hollow=st.integers(0, 40), hours=st.integers(1, 30))
def test_any_split_conserves_echoes_and_replays(whole, own, hollow, hours):
    parts = ([words(whole, "stow")] if whole else []) + [words(v, f"stow from {k} to") for k, v in own.items()]
    w = hive(hollow=hollow)
    if parts:
        order(w, "{state:weighted|" + "|".join(parts) + "|}", "H")
    twin = copy.deepcopy(w)
    if parts:  # what the report shows as standing says the same when it is sent back (to the two decimals it shows)
        line = next(x for x in report(w, "H").split("\n") if x.startswith("{state:weighted|stow "))
        order(twin, line, "H")
        for a, b in ((w.hive.weights["stow"], twin.hive.weights["stow"]), *((v, twin.hive.weights["stow_at"][k])
                     for k, v in w.hive.weights["stow_at"].items())):
            assert a.keys() == b.keys() and all(abs(a[k] - b[k]) <= 15 for k in a)
        twin.hive.weights = copy.deepcopy(w.hive.weights)
    w.run_hours(hours)
    twin.run_hours(hours)
    assert w.to_json() == twin.to_json()
    for r in w.rocks.values():
        assert r.cache["ni"] + r.cache["fe"] <= r.hollow
    books_balance(w)


@settings(max_examples=25, deadline=None)
@given(whole=SPLIT, hours=st.integers(1, 40))
def test_the_same_split_given_to_the_hive_or_to_each_site_is_the_same_match(whole, hours):
    a, b = hive(), hive()
    order(a, "{state:weighted|" + words(whole, "stow") + "|}", "H")
    order(b, "{state:weighted|" + "|".join(words(whole, f"stow from {s} to") for s in ("M-05", "M-07")) + "|}", "H")
    a.run_hours(hours)
    b.run_hours(hours)
    x, y = a.to_json(), b.to_json()
    for j in (x, y):
        j["hive"].pop("weights")
    assert x == y

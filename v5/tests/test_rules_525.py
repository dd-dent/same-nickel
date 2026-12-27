"""Rules 5.25, glow and the march: a gang gathers and goes, the workers follow blind or wait for word.

{state:intensity|marching[0.7]|minding_the_gap[0.8]|} The bet is in the numbers (docs/v5-fight-plan.md);
here only that each order does what it says, that the books close, and that older hives march as before.
"""

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from sn5 import cfg, hive_dialect, senses
from sn5.hive import NEST, body_of, body_pellets
from sn5.mass import G_PER_T
from sn5.match import Match, Refused
from sn5.world import World
from strategies import reply
from test_hive import EMPTY, hive_reply
from test_properties import SEEDS, books_balance

T = G_PER_T


def camp(soldiers, workers=0, seed=7, **march):
    """NEST with an army, everyone wanted at one new home rock, and a march to take them there."""
    w = World(seed, "race", "5.25", seats=("P", "H"))
    w.mode = "sandbox"
    hv = w.hive
    rid = next(r for r in hv.home if r not in hv.sites)
    nest = hv.sites[NEST]
    nest.castes["soldier"], nest.castes["worker"] = body_of(int(soldiers * T)), body_of(int(workers * T))
    nest.pellets = body_pellets(500 * T)
    hv.weights["forage"], hv.weights["guard"] = {rid: 1000}, {rid: 1000}
    hv.weights["brood"] = {"bank": 1000}
    for d in w.ships.values():
        d.task = {"do": "hold"}
    if march:
        hv.weights["march"] = {rid: {"gather": int(march["gather"] * T), "behind": march.get("behind"),
                                     "back": int(march.get("back", 0) * T)}}
    w.mass0, w.ni0 = w.mass_total(), w.nickel_total()
    return w, rid


def left(w, rid, what):
    return [e for e in w.events if e["kind"] == "cohort_launch" and e["to"] == rid and e[what] > 0]


def dock(w, rid, nerve=None):
    d = w.ships["D1"]
    d.at, d.prop, d.fuel = rid, d.tank, cfg.D_TANK
    d.task = {"do": "haul", "rock": rid} | ({} if nerve is None else {"nerve": nerve})
    return d


def test_a_gang_leaves_together_or_not_at_all():
    w, rid = camp(12, gather=20, behind=0, workers=40)
    w.run_hours(12)
    assert not left(w, rid, "soldiers_t") and not left(w, rid, "workers_t")
    for k, v in body_of(9 * T).items():
        w.hive.sites[NEST].castes["soldier"][k] += v
    w.run_hours(2)
    assert left(w, rid, "soldiers_t")[0]["soldiers_t"] >= 20


@pytest.mark.parametrize("behind", [0, 6, 30])
def test_a_column_follows_so_many_hours_behind(behind):
    w, rid = camp(20, workers=60, gather=20, behind=behind)
    w.run_hours(40)
    gap = (left(w, rid, "workers_t")[0]["t"] - left(w, rid, "soldiers_t")[0]["t"]) / cfg.HOUR
    assert abs(gap - behind) <= 1


def test_a_column_that_waits_for_word_leaves_once_the_rock_is_held():
    w, rid = camp(20, workers=60, gather=20, behind=None)
    for _ in range(120):
        w.run_hours(1)
        if left(w, rid, "workers_t"):
            break
        d = dock(w, rid) if w.hive.standing(rid) and w.t < 60 * cfg.HOUR else w.ships["D1"]
    landed = next(e for e in w.events if e["kind"] == "cohort_arrive" and e["at"] == rid)
    assert landed["soldiers_t"] > 0
    assert left(w, rid, "workers_t")[0]["t"] >= landed["t"]
    assert d.at != rid
    assert w.mass_total() == w.mass0


def test_a_gang_wiped_out_has_to_be_gathered_again():
    w, rid = camp(10, workers=0, gather=10, behind=0)
    while not w.hive.standing(rid):
        w.run_hours(1)
    assert rid in w.hive.sent
    w.hive.sites[rid].castes["soldier"] = {k: 0 for k in w.hive.sites[rid].castes["soldier"]}
    w.run_hours(1)
    assert rid not in w.hive.sent and w.hive.gathering(rid) == 10 * T and w.hive.column_waits(w, rid)


def test_a_column_that_lands_under_a_saw_dies_in_the_open_and_one_that_waits_does_not():
    lost = {}
    for behind in (0, None):
        w, rid = camp(8, workers=40, gather=8, behind=behind)
        while not w.hive.standing(rid):
            w.run_hours(1)
        dock(w, rid, nerve=0)
        w.run_hours(12)
        lost[behind] = w.hive.slain["worker"]
        assert w.mass_total() == w.mass0
    assert lost[0] > 5 * T and lost[None] == 0


def test_the_last_of_a_guard_turns_back():
    w, rid = camp(12, gather=12, behind=0, back=4)
    while not w.hive.standing(rid):
        w.run_hours(1)
    dock(w, rid, nerve=0)
    w.run_hours(6)
    back = [e for e in w.events if e["kind"] == "cohort_launch" and e["why"] == "back"]
    assert len(back) == 1 and 3 < back[0]["soldiers_t"] <= 4 and back[0]["to"] == NEST
    assert w.mass_total() == w.mass0
    assert [e for e in w.events if e["kind"] == "fought"][0]["end"] == "the last of your soldiers there turned back"


@given(seed=SEEDS, soldiers=st.floats(0, 60), workers=st.floats(0, 120), gather=st.floats(5, 60),
       behind=st.none() | st.integers(0, 96), back=st.floats(0, 4), nerve=st.none() | st.integers(0, 900_000))
def test_no_march_loses_a_gram_or_sends_a_short_gang(seed, soldiers, workers, gather, behind, back, nerve):
    w, rid = camp(soldiers, workers, seed, gather=gather, behind=behind, back=back)
    dock(w, rid, nerve)
    for _ in range(6):
        w.run_hours(8)
        assert w.mass_total() == w.mass0 and w.nickel_total() == w.ni0
    gangs = left(w, rid, "soldiers_t")
    assert not gangs or gangs[0]["soldiers_t"] >= gather - 1e-3
    assert gangs or not left(w, rid, "workers_t")


@given(seed=SEEDS, data=st.data())
def test_both_minds_ordering_about_keep_the_books_and_replay(seed, data):
    m = Match(seed, "race", {"P": "mind", "H": "mind"}, rouses=3, rules="5.25")
    while not m.done:
        rocks = sorted(m.world.rocks)
        item = data.draw(st.sampled_from(["none", "%s gather 5 t, workers 0 h behind", "%s gather 10 t, workers once it holds",
                                          "%s gather 6 t, workers 12 h behind, back at 2 t", "%s gather 1 t", "NEST gather 9 t, workers 1 h behind"]))
        rid = data.draw(st.sampled_from(rocks + m.world.hive.home))
        line = "{state:march|%s|}" % (item % rid if "%s" in item else item)
        for seat, text in (("P", reply(m.world, data)), ("H", data.draw(hive_reply(m.world)) + "\n" + line)):
            try:
                m.submit(seat, text)
            except Refused:
                m.submit(seat, EMPTY)
        books_balance(m.world)
        m.report("P"), m.report("H")
    again, problems = Match.replay(json.loads(json.dumps(m.to_tape())))
    assert problems == [] and again.to_tape()["hash"] == m.to_tape()["hash"]


def test_a_march_is_read_echoed_and_refused():
    w, rid = camp(20, gather=20, behind=6)
    say = lambda s: hive_dialect.parse(w, f"{EMPTY}\n{{state:march|{s}|}}")
    for s in (f"{rid} gather 20 t, workers 6 h behind, back at 5 t", f"{rid} gather 7.5 t, workers once it holds"):
        orders, refusals = say(s)
        assert not refusals
        hive_dialect.apply(w, orders)
        assert hive_dialect._march_echo(w) == f"{{state:march|{s}|}}"
        assert f"{{state:march|{s}|}}" in hive_dialect.report(w)
    for s, why in ((f"{rid} gather 2 t, workers 0 h behind", "at least 5 t"), ("NEST gather 9 t, workers 0 h behind", "not NEST"),
                   ("M-99 gather 9 t, workers 0 h behind", "a rock id"), (f"{rid} gather 9 t, workers 200 h behind", "at most"),
                   (f"{rid} gather 9 t, workers 0 h behind, back at 9 t", "below"), (f"{rid} gather 9 t", "once it holds"),
                   (f"{rid} gather 9 t, workers 0 h behind|{rid} gather 9 t, workers 0 h behind", "two marches")):
        orders, refusals = say(s)
        assert "march" not in orders["hive"] and why in refusals[0]
    hive_dialect.apply(w, say("none")[0])
    assert w.hive.weights["march"] == {}
    old = World(7, "race", "5.24", seats=("P", "H"))
    assert "5.25" in hive_dialect.parse(old, f"{{state:march|{rid} gather 9 t, workers 0 h behind|}}")[1][0]


def test_a_march_that_can_never_leave_says_so():
    w, rid = camp(12, gather=20, behind=0, workers=40)
    assert "too few for this gang, which leaves once" in hive_dialect.report(w)


def test_ants_feel_a_saw_near_them_and_not_behind_the_giant():
    m = Match(7, "race", {"P": "mind", "H": "mind"}, rules="5.25")
    w = m.world
    near = next(r for r in w.hive.home if r not in w.hive.sites)
    x, y = w.rocks[near].rail.pos(0.0)
    far = max((r for r in w.rocks if r != "Q-1"), key=lambda r: sum((a - b) ** 2 for a, b in zip(w.rocks[r].rail.pos(0.0), (x, y))))
    for rid in (near, far):
        w.fog = senses.new_book()
        dock(w, rid)
        w.run_hours(1.5)
        felt = [e for e in w.fog["H"]["felt"] if e["kind"] == "glow"]
        assert [e["rock"] for e in felt] == ([near] if rid == near else [])
        r = hive_dialect.report(w)
        assert (f"a saw at work on {near}" in r) is (rid == near)
        w.ships["D1"].cutting = w.ships["D1"].sawn = None
    line = next(x for x in hive_dialect.report(w).splitlines() if x.startswith(f"&rock|{far}|"))
    assert "when last in sight" in line


def test_soldiers_already_there_or_on_the_way_are_the_gang():
    """PR 105's review: a march given over a rock already held kept its workers home for ever."""
    for on_the_way in (False, True):
        w, rid = camp(20, workers=0)
        while not (w.hive.inbound("soldier", rid) if on_the_way else w.hive.standing(rid)):
            w.run_hours(1)
        for k, v in body_of(40 * T).items():
            w.hive.sites[NEST].castes["worker"][k] += v
        w.hive.weights["march"] = {rid: {"gather": 20 * T, "behind": 6, "back": 0}}
        since = w.t
        w.run_hours(12)
        gone = [e["t"] for e in left(w, rid, "workers_t") if e["t"] >= since]
        assert 5 <= (gone[0] - since) / cfg.HOUR <= 8


@pytest.mark.parametrize("back", [0, 9])
def test_a_column_goes_when_it_was_promised_whatever_the_gang_met(back):
    """PR 105's review: a gang lost before the column left took the bet back."""
    w, rid = camp(10, workers=40, gather=10, behind=60, back=back)
    while not w.hive.standing(rid):
        w.run_hours(1)
    dock(w, rid, nerve=0)
    w.run_hours(4)
    assert not w.hive.standing(rid) and not left(w, rid, "workers_t")
    w.run_hours(60)
    gap = (left(w, rid, "workers_t")[0]["t"] - left(w, rid, "soldiers_t")[0]["t"]) / cfg.HOUR
    assert abs(gap - 60) <= 1


def test_a_column_owed_to_a_dead_gang_waits_out_a_hold_but_not_for_ever():
    """PR 105's second review: one closed hour and the workers never went."""
    for until, goes in ((40, True), (70, False)):
        w, rid = camp(10, workers=40, gather=10, behind=30)
        while not w.hive.standing(rid):
            w.run_hours(1)
        w.hive.sites[rid].castes["soldier"] = {k: 0 for k in w.hive.sites[rid].castes["soldier"]}
        w.hive.weights["hold"] = {rid: until}
        w.run_hours(90 - w.t / cfg.HOUR)
        assert bool(left(w, rid, "workers_t")) is goes
        assert rid not in w.hive.sent


def test_ore_cut_out_of_sight_is_not_ore_eaten():
    w = World(7, "race", "5.25", seats=("P", "H"))
    w.mode = "sandbox"
    w.run_hours(30)
    hv = w.hive
    rid = next(r for r in sorted(hv.sites) if r != NEST)
    ants, hv.sites[rid].castes["worker"] = hv.sites[rid].castes["worker"], {k: 0 for k in hv.sites[rid].castes["worker"]}
    w.fog["H"]["rocks"][rid] = [1, w.rocks[rid].mass + 2000 * T]
    snap = hive_dialect.snapshot(w)
    hv.sites[rid].castes["worker"] = ants
    w.emit("cohort_arrive", at=rid)
    w.run_hours(1)
    assert f"(not counting {rid}, out of sight when the rouse began)" in hive_dialect.report(w, snap=snap)
    flow = next(x for x in hive_dialect.report(w, snap=snap).splitlines() if x.startswith("&status:flow|"))
    assert float(flow.split("|ate ")[1].split(" t")[0].replace(",", "")) < 100


def test_a_gang_no_one_site_can_spare_says_so():
    w, rid = camp(20, gather=25, behind=0, workers=40)
    other = next(s for s in w.hive.sites if s != NEST)
    w.hive.sites[other].castes["soldier"] = body_of(20 * T)
    w.hive.weights["guard"] = {rid: 750, NEST: 250}
    assert "no site can spare that many, the most is 20.0 t" in hive_dialect.report(w)


@given(seed=SEEDS, army=st.floats(0, 90), away=st.floats(0, 1), guard=st.lists(st.integers(0, 1000), min_size=5, max_size=5))
def test_the_march_on_offer_is_one_that_leaves(seed, army, away, guard):
    """Round 24: four hives read of the march in the legend, and none gave one. PR 105's review: the
    first offer named gangs that could never go."""
    w = Match(seed, "race", {"P": "mind", "H": "mind"}, rules="5.25").world
    w.fog, hv = senses.new_book(), w.hive
    camp_ = next(s for s in hv.sites if s != NEST)
    hv.sites[NEST].castes["soldier"], hv.sites[camp_].castes["soldier"] = body_of(int(army * (1 - away) * T)), body_of(int(army * away * T))
    near = next(r for r in hv.home if r not in hv.sites)
    others = [r for r in sorted(w.rocks) if r != near][:2] + [r for r in hv.home if r not in hv.sites and r != near][:1]
    hv.weights["guard"] = {k: g for k, g in zip((NEST, camp_, *others), guard) if g} or {NEST: 1000}
    assert not hive_dialect._march_offer(w)
    w.fog["H"]["felt"].append({"kind": "glow", "site": NEST, "rock": near, "hours": 1, "first_h": 0, "last_h": 0})
    line, = hive_dialect._march_offer(w)
    if "{state:march|" not in line:
        assert army < 40  # split evenly between two sites, that is still a gang of 10 t
        return
    states = ["{state:" + x.split("|}")[0] + "|}" for x in line.split("{state:")[1:]]
    orders, refusals = hive_dialect.parse(w, "\n".join([*states, "{state:weighted|forage " + near + "[1.0]|}"]))
    assert not refusals and orders["hive"]["march"][near]["gather"] >= 10 * T
    hive_dialect.apply(w, orders)
    for s in hv.sites.values():
        s.pellets = body_pellets(500 * T)
    w.run_hours(2)
    assert left(w, near, "soldiers_t") or any(e["kind"] == "out_of_reach" and e["to"] == near for e in w.events)


def test_no_line_weighs_a_rock_out_of_sight():
    """PR 105's review: a site with no ants left still told its rock's weight to the tonne."""
    w = World(7, "race", "5.25", seats=("P", "H"))
    w.mode = "sandbox"
    w.run_hours(2)
    rid = next(r for r in sorted(w.hive.sites) if r != NEST)
    snap = hive_dialect.snapshot(w)
    w.hive.sites[rid].castes = {c: {k: 0 for k in v} for c, v in w.hive.sites[rid].castes.items()}
    w.fog["H"]["rocks"][rid] = [1, 1234 * T]
    for mass in (3_000_000, 999 * T):
        w.rocks[rid].pool = {k: v * mass // w.rocks[rid].mass for k, v in w.rocks[rid].pool.items()}
        r = hive_dialect.report(w, snap=snap)
        assert "rock left 1,234.0 t when last in sight, h1" in r and f"{rid} (spent)" not in r
        assert f"{w.rocks[rid].mass / T:,.1f} t" not in r


def test_the_older_rules_have_none_of_it():
    w = World(7, "race", "5.24", seats=("P", "H"))
    w.run_hours(3)
    assert "march" not in w.hive.weights and w.hive.sent is None and "rocks" not in w.fog["H"]
    assert w.hive.sites[w.hive.home[0]].depth == 24 * T if w.hive.home[0] in w.hive.sites else True
    assert "march" not in hive_dialect.report(w) and "last in sight" not in hive_dialect.report(w)

"""The figures round 22's seats asked for (docs/devlog.md, "Clearer reports"): each must be what
the engine then does, and none may touch the world it is read off."""

import json
import re
from pathlib import Path

from hypothesis import assume, given, settings
from hypothesis import strategies as st

from sn5 import cfg, forecast
from sn5.dialect import _build_done, order_words, parse, report
from sn5.hive import NEST
from sn5.match import Match
from sn5.seats import rules_reply
from sn5.world import World

TAPES = Path(__file__).resolve().parent.parent / "tapes"
T = cfg.G_PER_T


def _tape(n):
    return json.loads(next(TAPES.glob(f"{n}-*.json")).read_text())


@settings(max_examples=12, deadline=None)
@given(seed=st.integers(0, 2**16), hours=st.integers(0, 60), pick=st.integers(0, 23),
       cruise=st.sampled_from([0.0, 6e3, 10e3, 20e3, 40e3]))
def test_a_round_trip_burns_and_lasts_what_the_table_said(seed, hours, pick, cruise):
    w = World(seed, "race", "5.22")
    w.run_hours(hours)
    d = w.ships["D1"]
    d.prop, d.fuel = d.tank, cfg.D_TANK  # full tanks, as the table says (the books aren't asked)
    rid = sorted(w.rocks)[pick]
    said = forecast.round_trip(w, rid, cruise)
    assume(said is not None)
    t0, burnt = w.t, d.d_burned
    w.set_task("D1", {"do": "haul", "rock": rid, **({"cruise": cruise} if cruise else {})})
    while d.at is not None:
        w.step()
    while not any(e["kind"] == "chunk_cut" for e in w.events if e["t"] >= t0) and w.t < t0 + 96 * cfg.HOUR:
        w.step()
    if any(e["kind"] == "short_load" for e in w.events):
        return  # the crew keeps a margin the table doesn't; it says so itself
    while d.at != "RING":
        w.step()
    legs = [e["hours"] for e in w.events if e["kind"] == "arrive" and e["t"] >= t0]
    # the real cut ends a step or two off the flown one, so the rock hands the drone over elsewhere
    assert abs(legs[0] - said["out_h"]) <= 0.15 and abs(legs[1] - said["back_h"]) <= 0.15, (legs, said)
    assert abs((d.d_burned - burnt) / 1000 - said["d_kg"]) <= 1 + 0.03 * said["d_kg"]


@settings(max_examples=10, deadline=None)
@given(seed=st.integers(0, 2**16), pick=st.integers(0, 24))
def test_a_crawl_takes_about_what_the_rock_line_said(seed, pick):
    w = World(seed, "race", "5.22", seats=("H",))
    rid = sorted(w.rocks)[pick]
    said = forecast.crawl_h(w, NEST, rid)
    assume(said is not None)
    site = w.hive.sites[NEST]
    from sn5.hive import BODY, empty
    from sn5.mass import take
    castes = {"worker": take(site.castes["worker"], w.k("HIVE")["cohort_g"], BODY), "soldier": empty(BODY)}
    assert w.hive._launch(w, site, rid, castes, empty(BODY), "forage")
    k = w.hive.cohorts[-1].id
    w.run_hours(forecast.CRAWL_MAX_H)
    came = next((e["hours"] for e in w.events if e["kind"] == "cohort_arrive" and e["cohort"] == k), None)
    if said == float("inf"):
        assert came is None or came > forecast.CRAWL_MAX_H * 0.85
    else:
        assert came is not None and abs(came - said) <= max(6.0, 0.15 * said), (came, said)


@settings(max_examples=4, deadline=None)
@given(seed=st.integers(0, 2**16), rouses=st.integers(1, 6))
def test_reading_a_report_changes_nothing(seed, rouses):
    m = Match(seed, "race", {"P": "rules", "H": "rules"}, rouses, rules="5.22")
    before = json.dumps([m.world.to_json(), m.world.events], sort_keys=True)
    one = [m.report(s) for s in "PH"]
    assert [m.report(s) for s in "PH"] == one
    assert json.dumps([m.world.to_json(), m.world.events], sort_keys=True) == before


@settings(max_examples=25, deadline=None)
@given(kinds=st.lists(st.sampled_from(["drone", "furnace", "refinery", "slot", "column"]), min_size=1, max_size=6),
       hours=st.integers(0, 30))
def test_the_build_line_stands_when_the_report_says(kinds, hours):
    w = World(7, "sandbox", "5.22")
    w.stock["ni"] += 9_000 * T
    w.stock["fe"] += 9_000 * T
    for i, k in enumerate(kinds):
        if k != "slot" or kinds[:i].count("slot") < cfg.SLOTS_MAX - 1:
            w.queue_build(k)
    w.run_hours(hours)
    said = [(b["kind"], w.t + s) for b, s in zip(w.builds, _build_done(w))]
    n = len(w.events)
    w.run_hours(260)
    got = [(e["item"], e["t"]) for e in w.events[n:] if e["kind"] == "assembled"]
    # an hour's grace: the engine takes a step or two to hand a slot on
    assert sorted(k for k, _ in said) == sorted(k for k, _ in got)
    for (k, a), (_, b) in zip(sorted(said), sorted(got)):
        assert abs(a - b) <= cfg.HOUR, (k, said, got)


def _tonnes(text):
    return float(text.replace(",", ""))


def test_a_theft_is_told_of_the_ants_own_rock():
    """Nine hives read `lifted|rock M-20` for a rock no ant had seen: the drone had been sent on
    mid-cut and finished the chunk there. Every theft line names a rock the hive holds."""
    seen = 0

    def on(m, *_):
        nonlocal seen
        for line in m.report("H").splitlines():
            if re.match(r"h[\d.]+ lifted\|", line):
                assert line.split("|")[1] in m.world.hive.sites, line
                seen += 1
            if line.startswith("&status:taken|"):  # an Opus found two totals for one theft in one report
                flow = next(x for x in m.report("H").splitlines() if x.startswith("&status:flow|"))
                told = _tonnes(re.search(r"taken off your piles −([\d,.]+) t", flow).group(1))
                assert abs(told - sum(_tonnes(x) for x in re.findall(r" ([\d,.]+) t Ni", line))) <= 0.25, (flow, line)
    Match.replay(_tape(471), on_rouse=on)
    assert seen


def test_a_theft_carried_on_to_another_rock_is_not_told_twice():
    """Review of PR 101: tape 431, rouse 7, said 9.6 t by site under a flow line of 6.9 t."""
    got = []

    def on(m, *_):
        lines = m.report("H").splitlines()
        taken = next((x for x in lines if x.startswith("&status:taken|")), None)
        if taken:
            flow = next(x for x in lines if x.startswith("&status:flow|"))
            told = _tonnes(re.search(r"taken off your piles −([\d,.]+) t", flow).group(1))
            got.append((m.rouse, abs(told - sum(_tonnes(x) for x in re.findall(r" ([\d,.]+) t Ni", taken)))))
    Match.replay(_tape(431), on_rouse=on)
    assert 7 in dict(got) and all(d <= 0.25 for _, d in got), got


@settings(max_examples=20, deadline=None)
@given(ants=st.integers(1, 600), pile=st.integers(0, 60), stay=st.floats(0, 0.9))
def test_ants_called_stranded_never_launch(ants, pile, stay):
    """Review of PR 101: 500 t of ants on 30 t of pellets were written off, and 43 t left an hour later."""
    from sn5.hive_dialect import _camps, _movable, _stranded
    m = Match(7, "race", {"H": "mind"}, 4, rules="5.22")
    w = m.world
    camp, other = _camps(w)[:2]
    for pool in (w.rocks[camp].pool, w.hive.sites[camp].pellets):
        for k in pool:
            pool[k] = 0
    site = w.hive.sites[camp]
    site.pellets["slag"] = pile * T
    site.castes["worker"] = {k: g * ants // 20 for k, g in site.castes["worker"].items()}
    stranded, most = _stranded(w, camp), _movable(w, camp)
    m.submit("H", f"{{state:weighted|forage NEST[{1 - stay:.2f}]|forage {other}[{stay:.2f}]|}}")
    left = [e for e in w.events if e["kind"] == "cohort_launch" and e["frm"] == camp]
    assert not (stranded and left), (ants, pile, left[:1])
    assert sum(e["workers_t"] + e["soldiers_t"] for e in left) * T <= most + T, (ants, pile, most, left)


def test_a_drone_sent_on_mid_cut_still_robbed_the_first_rock():
    m = Match(7, "race", {"P": "rules", "H": "rules"}, 1, rules="5.22")
    w = m.world
    from sn5.hive_dialect import _camps, _lifted_at
    camp = _camps(w)[0]
    far = next(r for r in sorted(w.rocks) if r not in w.hive.sites)
    base = {"t": w.t, "ship": "D1"}
    w.events += [dict(base, kind="cutting", rock=camp), dict(base, kind="arrive", at=far),
                 dict(base, kind="chunk_cut", rock=far, ni_t=1.0), dict(base, kind="lifted", rock=far, ni_t=1.0, t_=1.0)]
    assert _lifted_at(w, w.events[-1]) == camp


def test_the_pace_line_names_ice_when_ice_is_what_brood_lacks():
    """13 of 48 hives sat on nickel with no ice and were told that ore set the pace, or nothing."""
    m = Match(7, "race", {"H": "mind"}, 4, rules="5.22")
    nest = m.world.hive.sites[NEST]
    nest.castes["worker"] = {k: g // 4 for k, g in nest.castes["worker"].items()}  # too few to graze what brood drinks
    nest.larder.update(fe=300 * T, ni=60 * T, ice=0)
    m.submit("H", "{state:weighted|forage NEST[1.0]|}\n{state:weighted|brood worker[1.0]|}")
    r = m.report("H")
    line = next(x for x in r.splitlines() if x.startswith("&status:pace|"))
    assert "brood waits on ice" in line and "ore eaten" not in line


def test_ants_on_a_dead_rock_are_called_stranded_and_open_no_window():
    m = Match(7, "race", {"H": "mind"}, 4, rules="5.22")
    w = m.world
    from sn5.hive_dialect import _camps, _stranded
    camp = _camps(w)[0]
    pool, site = w.rocks[camp].pool, w.hive.sites[camp]
    assert not _stranded(w, camp)
    for k in pool:
        pool[k] = 0
    assert not _stranded(w, camp)  # its 40 t of pellets still move 20 t of ants
    for k in site.pellets:
        site.pellets[k] = 0
    assert _stranded(w, camp)
    w.hive.stuck = [[camp, NEST]]
    r = m.report("H")
    assert f"stranded, and still counted in the shares: 20.0 t at {camp}" in r
    assert f"&window|{camp}" not in r and f"out of reach from {camp}" not in r


def test_the_legends_still_do_not_say_what_a_hive_learns_by_losing():
    legend = "\n".join(x for x in Match(7, "race", {"H": "mind"}, 2, rules="5.22").report("H").splitlines()
                       if x.startswith("legend:"))
    for word in ("steal", "stolen", "rob", "thief", "poach", "raid"):
        assert not re.search(rf"\b{word}", legend, re.I), word


def test_orders_echo_and_read_as_written():
    w = World(7, "race", "5.22")
    for text in ("haul M-03 cruise[11.5]", "haul M-03 then M-05 chunk[300] cruise[10]"):
        o, bad = parse(w, f"D1 → {text}\nbuild → drone [{text}]")
        assert not bad and order_words(o["tasks"]["D1"]) == text
        assert order_words(o["builds"][0]["task"]) == text


def test_a_drone_adrift_is_not_offered_a_trip():
    w = World(7, "race", "5.22")
    w.set_task("D1", {"do": "haul", "rock": "M-03", "cruise": 10e3})
    d = w.ships["D1"]
    while d.at is not None:
        w.step()
    assert "docks in" in report(w, "P")
    d.fuel = 0
    line = next(x for x in report(w, "P").splitlines() if x.startswith("&status:D1|"))
    assert "adrift" in line and "round trip" not in line


def test_the_rule_seats_read_the_new_reports():
    m = Match(23, "race", {"P": "mind", "H": "mind"}, 3, rules="5.22")
    while not m.done:
        for s in ("P", "H"):
            m.report(s)
            m.submit(s, rules_reply(m.world, s))

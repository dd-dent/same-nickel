"""Rules 5.26: a column that is late is not put off again (third review of PR 105)."""

import pytest

from sn5 import cfg, hive_dialect
from sn5.hive import NEST, body_of, body_pellets
from sn5.mass import G_PER_T as T
from sn5.world import World
from test_rules_525 import left


def owed(rules, nest=30, camp=0):
    """A gang gone to the last ant, its column due at h20, and NEST closed until h24."""
    w = World(7, "race", rules, seats=("P", "H"))
    w.mode, hv = "sandbox", w.hive
    rid = next(r for r in hv.home if r not in hv.sites)
    other = next(s for s in sorted(hv.sites) if s != NEST)
    for s, g in ((NEST, nest), (other, camp)):
        hv.sites[s].castes["worker"], hv.sites[s].pellets = body_of(g * T), body_pellets(500 * T)
    for s in set(hv.sites) - {NEST, other}:
        hv.sites[s].castes["worker"] = body_of(0)
    for d in w.ships.values():
        d.task = {"do": "hold"}
    hv.weights["forage"], hv.weights["guard"], hv.weights["brood"] = {rid: 1000}, {NEST: 1000}, {"bank": 1000}
    hv.weights["march"] = {rid: {"gather": 10 * T, "behind": 20, "back": 0}}
    hv.sent[rid], hv.weights["hold"] = [0, False], {NEST: 24}
    return w, rid, other


@pytest.mark.parametrize("rules, waits", [("5.25", True), ("5.26", False)])
def test_a_second_gang_does_not_put_off_a_late_column(rules, waits):
    w, rid, other = owed(rules)
    w.run_hours(22)
    w.hive.weights["guard"] = {rid: 1000}
    w.hive.sites[other].castes["soldier"] = body_of(12 * T)
    w.run_hours(1)
    assert left(w, rid, "soldiers_t")
    w.run_hours(4)
    assert (not left(w, rid, "workers_t")) is waits


@pytest.mark.parametrize("rules, both", [("5.25", False), ("5.26", True)])
def test_a_column_has_left_when_all_of_it_has(rules, both):
    w, rid, other = owed(rules, camp=30)
    w.run_hours(22)
    assert [e["frm"] for e in left(w, rid, "workers_t")] == [other]
    w.run_hours(4)
    assert (NEST in [e["frm"] for e in left(w, rid, "workers_t")]) is both


def test_workers_too_few_to_walk_do_not_hold_the_column_open():
    """PR 106's review: 5 t left at NEST, under the floor, and the next column went with no wait."""
    w, rid, other = owed("5.26", nest=5, camp=30)
    w.hive.weights["hold"] = {}
    w.run_hours(23)
    assert [e["frm"] for e in left(w, rid, "workers_t")] == [other]
    assert rid not in w.hive.sent  # gone, and its gang with it: the next one waits for the next gang


def test_a_column_filled_past_a_site_on_hold_has_left():
    """PR 106's reviews: one camp was refused, the other sent all that were wanted, and it still counted as owed."""
    w, rid, a = owed("5.26")
    hv = w.hive
    b = next(s for s in sorted(hv.sites) if s not in (NEST, a, rid))
    for s in (NEST, a, b):
        hv.sites[s].castes["worker"] = body_of(0)
    hv.weights["forage"], hv.weights["hold"] = {NEST: 800, rid: 200}, {a: 200}
    w.run_hours(19)
    for s, g in ((NEST, 100), (a, 60), (b, 50)):
        hv.sites[s].castes["worker"], hv.sites[s].pellets = body_of(g * T), body_pellets(500 * T)
    w.run_hours(4)
    assert [e["frm"] for e in left(w, rid, "workers_t")] == [b] and rid not in hv.sent


def test_an_offer_keeps_the_marches_that_stand():
    w, rid, other = owed("5.26")
    w.hive.sites[NEST].castes["soldier"], w.hive.sites[other].castes["soldier"] = body_of(40 * T), body_of(2 * T)
    near = next(r for r in w.hive.home if r not in w.hive.sites and r != rid)
    w.hive.weights["march"] = {other: {"gather": 5 * T, "behind": 0, "back": 0}}
    w.fog["H"]["felt"].append({"kind": "glow", "site": NEST, "rock": near, "hours": 1, "first_h": 0, "last_h": int(w.t / cfg.HOUR)})
    line, = hive_dialect._march_offer(w)
    assert f"{{state:march|{other} gather 5 t, workers 0 h behind|{near} gather " in line

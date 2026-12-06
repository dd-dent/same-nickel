"""Rules 5.16: a store under working mandibles is not a store (round 15).

{state:intensity|checking[0.8]|} Two hive rematches in round 15 won early by stowing into the
rock they were eating: the cache counted as kept the hour it landed, and the ants ate it back
within a day. And `hold` said nothing leaves a site while a stow into the site's own rock went on.
From 5.16 a cache counts as kept only in a rock no workers of the hive are eating, and a hold
stops a site stowing into its own rock. Nothing else moves.
"""

from sn5.hive import NEST, Site
from sn5.hive_dialect import report as hive_report
from sn5.mass import G_PER_T
from sn5.match import Match
from sn5.seats import rules_reply
from sn5.world import World
from test_properties import books_balance

T = G_PER_T


def _cached(rules, workers):
    w = World(7, "race", rules, ("P", "H"))
    w.hive.bank = 10 * T
    rock = w.rocks["M-05"]
    rock.cache["ni"] = 7 * T
    if workers:
        site = w.hive.sites.setdefault("M-05", Site("M-05"))
        site.castes["worker"]["fe"] += 5 * T
    return w


def test_a_cache_under_workers_is_not_kept():
    assert _cached("5.15", workers=True).hive.kept(_cached("5.15", workers=True)) == 17 * T  # 5.15 counted it
    w = _cached("5.16", workers=True)
    assert w.hive.kept(w) == 10 * T
    rep = hive_report(w)
    assert "kept 10.0 t (banked 10.0 t, stowed 0.0 t)" in rep
    assert "not kept while your workers eat here" in rep
    w = _cached("5.16", workers=False)
    assert w.hive.kept(w) == 17 * T


def _stowing_in_place(rules, hold):
    """A site with a larder over its carry line and a stow share for its own rock."""
    w = World(7, "race", rules, ("H",))
    hv = w.hive
    site = hv.sites.setdefault("M-05", Site("M-05"))
    rock = w.rocks["M-05"]
    rock.pool["fe"] -= 50 * T  # hollow it out by hand: 50 t of room (books are not checked here)
    rock.hollow = getattr(rock, "hollow", 0) + 50 * T
    site.larder["fe"] += 40 * T
    site.larder["ni"] += 10 * T
    hv.nest.pool["fe"] -= 40 * T  # workers made of NEST's grams, so the books hold
    site.castes["worker"]["fe"] += 40 * T
    hv.weights["stow"] = {"M-05": 1000}
    if hold:
        hv.weights["hold"] = {"M-05": 100}
    return w


def test_hold_stops_a_stow_into_its_own_rock():
    for rules, hold, stows in (("5.15", True, True), ("5.16", True, False), ("5.16", False, True)):
        w = _stowing_in_place(rules, hold)
        for _ in range(int(2 * 3600 / 10)):  # two hours of 10 s steps
            w.step()
            if any(e["kind"] == "stowed" for e in w.events):
                break
        assert any(e["kind"] == "stowed" for e in w.events) == stows, (rules, hold)


def test_rule_seats_play_515s_match():
    out = {}
    for rules in ("5.15", "5.16"):
        m = Match(404, "race", {"P": "rules", "H": "rules"}, rouses=14, rules=rules)
        out[rules] = [{k: v for k, v in s.items() if k not in ("h", "hash")} for s in m.summaries]
        books_balance(m.world)
    assert out["5.15"] == out["5.16"]

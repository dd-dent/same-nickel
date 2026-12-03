"""The hive (rules 5.2): the books, the tape, the door, the crawl.

{state:intensity|checking[0.8]|} Rule-seat results here say a mode
terminates, nothing about balance.
"""

import json
import math

import pytest
from hypothesis import given, note
from hypothesis import strategies as st

from conftest import MAX_ROUSES
from sn5 import cfg, flight
from sn5.detmath import atan2, log
from sn5.hive import NEST, Cohort, body_of, shares
from sn5.hive_dialect import parse
from sn5.match import Match, Refused
from sn5.mass import G_PER_T, total
from sn5.system import Rail
from sn5.world import World
from strategies import GARBAGE
from test_properties import EMPTY, SEEDS, books_balance

H = {"H": "rules"}


# -- deterministic math the crawl leans on

@given(y=st.floats(-1e12, 1e12), x=st.floats(-1e12, 1e12))
def test_atan2_agrees_with_libm_to_a_few_ulp(y, x):
    assert abs(atan2(y, x) - math.atan2(y, x)) <= 4e-15


@given(x=st.floats(1e-300, 1e300))
def test_log_agrees_with_libm(x):
    assert abs(log(x) - math.log(x)) <= 4e-16 * max(1.0, abs(math.log(x)))


@given(grams=st.integers(0, 10**12), weights=st.dictionaries(
    st.sampled_from(["NEST", "M-01", "M-02", "M-07", "M-24"]), st.integers(0, 1000), min_size=1))
def test_shares_hand_out_every_gram_and_never_more(grams, weights):
    out = shares(grams, weights)
    if sum(weights.values()) == 0:
        assert sum(out.values()) == 0
        return
    assert sum(out.values()) == grams
    tot = sum(weights.values())
    for k, w in weights.items():
        assert abs(out[k] - grams * w / tot) <= 1.0


@given(g=st.integers(0, 10**12))
def test_a_body_is_its_grams(g):
    b = body_of(g)
    assert total(b, ("fe", "ni", "ice")) == g and min(b.values()) >= 0


# -- the gate

def test_the_hive_needs_rules_5_2():
    for rules in ("5.0", "5.1"):
        with pytest.raises(ValueError, match="5.2"):
            World(7, "race", rules, seats=("H",))


def test_nest_is_drawn_after_the_rocks():
    a, b = World(7, "race", "5.2"), World(7, "race", "5.2", seats=("P", "H"))
    assert [r.to_json() for r in a.rocks.values()] == [r.to_json() for r in b.rocks.values()]
    assert "hive" not in a.to_json() and "ice_grazed" not in a.ledger
    nest = b.hive.nest.rail
    assert cfg.FIELD_R[0] <= nest.radius <= cfg.FIELD_R[1]
    # out of the station's sight at the start: across the giant, give or take 0.5 rad
    gap = abs(atan2(*reversed(nest.pos(0.0))))
    assert gap >= math.pi - 0.5 - 1e-9


# -- the books and the tape

def test_rules_hive_terminates_with_every_gram_booked():
    m = Match(31, "race", H, rules="5.2")
    w = m.world
    assert m.done
    books_balance(w)
    assert w.over and w.over["winner"] == "H", m.summaries[-1]
    assert w.hive.bank >= cfg.HIVE["target_bank"]
    kinds = {e["kind"] for e in w.events}
    assert {"cohort_launch", "cohort_arrive", "bored"} <= kinds


def test_a_hive_tape_replays_bit_for_bit():
    m = Match(7, "race", H, rouses=6, rules="5.2")
    tape = json.loads(json.dumps(m.to_tape()))
    again, problems = Match.replay(tape)
    assert problems == []
    assert again.world.hive.to_json() == m.world.hive.to_json()


def _weighted(verb, items):
    return "{state:weighted|" + "|".join(f"{verb} {k}[{w}]" for k, w in items) + "|}"


@st.composite
def hive_reply(draw, world):
    targets = [NEST] + sorted(world.rocks)
    lines = [EMPTY]
    for verb in ("forage", "guard"):
        if draw(st.booleans()):
            pick = draw(st.lists(st.sampled_from(targets), min_size=1, max_size=4, unique=True))
            cuts = sorted(draw(st.lists(st.integers(0, 1000), min_size=len(pick) - 1,
                                        max_size=len(pick) - 1)))
            ws = [b - a for a, b in zip([0] + cuts, cuts + [1000])]
            if not any(ws):
                ws[0] = 1000
            lines.append(_weighted(verb, [(t, f"{w / 1000:.3f}") for t, w in zip(pick, ws)]))
    if draw(st.booleans()):
        a = draw(st.integers(0, 1000))
        b = draw(st.integers(0, 1000 - a))
        lines.append("{state:weighted|brood worker[%.3f]|brood soldier[%.3f]|bank[%.3f]|}"
                     % (a / 1000, b / 1000, (1000 - a - b) / 1000))
    return "\n".join(lines)


@given(seed=SEEDS, rouses=st.integers(1, MAX_ROUSES), data=st.data())
def test_any_hive_orders_conserve_every_gram_and_replay(seed, rouses, data):
    m = Match(seed, "race", {"H": "mind"}, rouses, rules="5.2")
    steps = {"n": 0}

    def hourly(w):
        steps["n"] += 1
        if steps["n"] % cfg.STEPS_PER_H == 0:
            books_balance(w)

    m.world.observer = hourly
    while not m.done:
        hostile = data.draw(st.floats(0, 1)) < 0.2
        text = data.draw(GARBAGE) if hostile else data.draw(hive_reply(m.world))
        note(f"rouse {m.rouse}: {text!r}")
        try:
            m.submit("H", text)
        except Refused as e:
            assert e.refusals
            m.submit("H", EMPTY)
        books_balance(m.world)
    m.world.observer = None
    again, problems = Match.replay(json.loads(json.dumps(m.to_tape())))
    assert problems == []


# -- the door

def _parse(text):
    w = World(7, "race", "5.2", seats=("H",))
    w.rocks["M-02"].pool = {"slag": 0, "fe": 0, "ni": 0}  # spent (the books don't matter here)
    return parse(w, text)


def test_weights_parse_to_thousandths():
    orders, refusals = _parse(
        "{state:weighted|forage NEST[0.6]|forage M-07[0.4]|}\n"
        "{state:weighted|brood worker[0.333]|brood soldier[0.333]|bank[0.333]|}")
    assert refusals == []
    assert orders["hive"]["forage"] == {"NEST": 600, "M-07": 400}
    assert sum(orders["hive"]["brood"].values()) == 1000


@pytest.mark.parametrize("line, fix", [
    ("{state:weighted|guard NEST[0.7]|raid RING[0.3]|}", "no probe in this match"),
    ("{state:weighted|forage NEST[0.6]|forage M-07[0.6]|}", "sum to 1"),
    ("{state:weighted|forage M-99[1.0]|}", "rock id"),
    ("{state:weighted|forage NEST[0.5]|guard NEST[0.5]|}", "one verb per state"),
    ("{state:weighted|bank M-07[1.0]|}", "bank takes no target"),
    ("D1 → haul M-03", "the hive speaks in weights"),
    ("{state:weighted|forage NEST[lots]|}", "weight is a number"),
    ("{state:weighted|forage|}", "VERB TARGET[weight]"),
    ("{state:weighted|forage M-02[1.0]|}", "M-02 is spent"),
])
def test_the_door_refuses_with_the_fix(line, fix):
    _, refusals = _parse(line)
    assert refusals and fix in refusals[0], refusals


def test_the_hive_report_renders_every_rouse():
    m = Match(7, "sandbox", {"H": "mind"}, rouses=3, rules="5.2")
    while not m.done:
        text = m.report("H")
        assert text.startswith("{state:report|hive|") and "{branch:reply|" in text
        m.submit("H", "{state:weighted|forage NEST[0.5]|forage M-01[0.5]|}")


# -- the crawl

def _crawler(frm, t, pellets_t, dry_t=50):
    castes = {"worker": body_of(dry_t * G_PER_T), "soldier": body_of(0)}
    k = Cohort("K1", "A", "B", castes, body_of(0), {"slag": pellets_t * G_PER_T, "fe": 0, "ni": 0}, "test")
    k.x, k.y, k.vx, k.vy = frm.state(t)
    return k


@pytest.mark.parametrize("r0, ph0, r1, ph1", [
    (108e6, 0.0, 104e6, 0.6),  # a near rock ahead
    (108e6, 0.0, 110e6, -1.2),  # behind, a little outside
    (100e6, 0.0, 106e6, 2.9),  # nearly round the giant
])
def test_a_crawler_with_pellets_for_the_trip_arrives(r0, ph0, r1, ph1):
    src, dst = Rail(r0, ph0), Rail(r1, ph1)
    k = _crawler(src, 0.0, 75)
    x, y = src.pos(0.0)
    tx, ty = dst.pos(0.0)
    need = flight.crawl_dv(r0, r1, atan2(x * ty - y * tx, x * tx + y * ty))
    assert need <= cfg.HIVE["ve"] * log(125 / 50)
    t = 0.0
    for _ in range(int(200 * cfg.HOUR / cfg.DT)):
        arrived, *_ = flight.crawl_step(k, dst, t, cfg.DT)
        t += cfg.DT
        assert k.x * k.x + k.y * k.y > cfg.R_GIANT ** 2
        if arrived:
            break
    assert arrived, f"still out at {t / cfg.HOUR:.0f} h with {k.prop / G_PER_T:.1f} t of pellets"
    assert k.prop > 0


def test_a_crawl_the_pellets_cannot_make_waits_and_says_so():
    w = World(7, "sandbox", "5.2", seats=("H",))
    pile = w.hive.sites[NEST].pellets
    w.hive.sites[NEST].larder["fe"] += pile.pop("fe") + pile.pop("slag")  # keep the books whole
    pile.update(slag=0, fe=0)
    w.ni0, w.mass0 = w.nickel_total(), w.mass_total()
    far = max(w.rocks, key=lambda r: abs(atan2(*reversed(w.rocks[r].rail.pos(0.0)))
                                          - atan2(*reversed(w.hive.nest.rail.pos(0.0)))))
    w.hive.set_weights("forage", {NEST: 100, far: 900})
    w.run_hours(1)
    assert not w.hive.cohorts
    assert any(e["kind"] == "out_of_reach" for e in w.events)
    books_balance(w)


def test_a_report_for_a_seat_the_table_lacks_is_refused():
    assert Match(3, "race", {"P": "mind"}, rouses=1, rules="5.2").report("H").startswith("&refused|no seat H|")
    assert Match(3, "race", {"H": "mind"}, rouses=1, rules="5.2").report("P").startswith("&refused|no seat P|")


def test_a_hand_made_hive_tape_under_5_1_fails_cleanly():
    tape = Match(7, "race", H, rouses=1, rules="5.2").to_tape()
    tape["rules"] = "5.1"
    m, problems = Match.replay(tape)
    assert m is None and "5.2" in problems[0]


# -- 5.3: the home rock stops paying on its own (playtest round 3)

STAY_HOME = ("{state:weighted|forage NEST[1.0]|}\n"
             "{state:weighted|brood worker[0.2]|brood soldier[0.0]|bank[0.8]|}")


@pytest.mark.parametrize("seed", [7, 31])
def test_under_5_3_staying_home_cannot_win_and_foraging_can(seed):
    home = Match(seed, "race", {"H": "mind"}, rules="5.3")
    while not home.done:
        home.submit("H", STAY_HOME)
    assert not home.world.over and home.world.hive.bank < cfg.HIVE["target_bank"] // 2
    out = Match(seed, "race", H, rules="5.3")
    assert out.world.over and out.world.over["winner"] == "H", out.summaries[-1]
    books_balance(out.world)


def test_a_5_3_forage_site_pellets_its_iron_and_carries_nickel():
    w = World(7, "sandbox", "5.3", seats=("H",))
    site_fe = []

    def look(w):
        for sid, s in w.hive.sites.items():
            if sid != NEST and s.bored:
                site_fe.append(s.larder["fe"])

    w.hive.set_weights("forage", {NEST: 300, "M-01": 700})
    w.observer = look
    w.run_hours(120)
    assert site_fe and max(site_fe) == 0
    books_balance(w)


def test_nest_eats_at_most_its_5_3_faces():
    w = World(7, "sandbox", "5.3", seats=("H",))
    before = w.hive.nest.mass
    w.run_hours(1)
    assert before - w.hive.nest.mass <= w.k("HIVE")["nest_eat_max"]
    assert w.k("HIVE")["nest_eat_max"] < cfg.HIVE["site_eat_max"]


def test_a_lost_cohort_keeps_its_last_position_in_the_stream():
    from sn5.stream import hive_frame
    w = World(7, "sandbox", "5.2", seats=("H",))
    k = _crawler(w.hive.nest.rail, 0.0, 10)
    k.x, k.y = 50e6, -3e6
    w.hive.lost.append(k)
    (lost,) = hive_frame(w)["lost"]
    assert (lost["id"], lost["x"], lost["y"]) == ("K1", 50e6, -3e6)


def test_under_5_4_a_nest_at_share_0_waits_for_a_whole_cohort():
    # playtest r4 (tape 27): NEST at share 0 with brood running launched a 1 t cohort an hour
    for rules, most in (("5.3", None), ("5.4", 1)):
        w = World(7, "sandbox", rules, seats=("H",))
        w.hive.set_weights("forage", {"M-01": 1000})
        w.hive.set_weights("brood", {"worker": 1000})
        w.run_hours(14)
        small = [e for e in w.events if e["kind"] == "cohort_launch" and e["frm"] == NEST
                 and e["workers_t"] < cfg.HIVE["cohort_g"] / G_PER_T]
        if most is None:
            assert len(small) > 1, "5.3 keeps its trickle, so its tapes replay"
        else:
            assert len(small) <= most
        books_balance(w)

"""What the hive is shown must add up (playtest round 3, rules 5.2).

Every hive seat asked the same things: which number is the score, where the
day's nickel went, and why a forage share never moved. The probe seats asked
for one word per build stage and a count of cuts per rock.
"""

import re

from hypothesis import given, note, settings
from hypothesis import strategies as st

from conftest import MAX_ROUSES
from sn5 import cfg
from sn5.hive import NEST
from sn5.mass import G_PER_T
from sn5.match import Match
from sn5.seats import rules_reply
from test_hive import EMPTY, SEEDS, hive_reply


def _t(report, label):
    m = re.search(rf"\|{label} ([\d,.]+) t", report)
    return float(m.group(1).replace(",", "")) if m else None


def _s(report, label):
    """A signed column (+1.2 t / −1.2 t); absent is 0."""
    m = re.search(rf"\|{label} ([+−])([\d,.]+) t", report)
    return float(m.group(2).replace(",", "")) * (1 if m.group(1) == "+" else -1) if m else 0.0


@given(seed=SEEDS, rouses=st.integers(1, MAX_ROUSES), data=st.data())
def test_the_flow_line_adds_up_to_what_the_hive_holds(seed, rouses, data):
    m = Match(seed, "race", {"H": "mind"}, rouses, rules="5.2")
    bank = m.world.hive.bank
    while not m.done:
        rock_ni = {rid: r.pool["ni"] for rid, r in m.world.rocks.items()} | {NEST: m.world.hive.nest.pool["ni"]}
        text = data.draw(hive_reply(m.world))
        note(text)
        m.submit("H", text)
        r = m.report("H")
        assert "{branch:flow" in r
        flow = next(x for x in r.split("\n") if x.startswith("&status:flow|"))
        # banked on the flow line is the change in the bank, to the 0.1 t shown
        assert abs(_s(flow, "bank") - (m.world.hive.bank - bank) / G_PER_T) <= 0.051
        bank = m.world.hive.bank
        # where the kept nickel went sums to what was kept, within rounding of four figures
        kept = _t(flow, "Ni won")
        bodies = float(re.search(r"\(Ni ([\d,.]+) t\)", flow).group(1).replace(",", ""))
        assert abs(kept - (_s(flow, "bank") + bodies + _s(flow, "larders and carriers"))) <= 0.21
        # and, independently, kept is what the rocks lost in nickel times the share workers keep
        # (each hourly bite floors to the gram; only ants eat rock in 2a; nothing fell in)
        if not m.world.hive.lost:
            ni_now = {rid: r.pool["ni"] for rid, r in m.world.rocks.items()} | {NEST: m.world.hive.nest.pool["ni"]}
            eaten = sum(rock_ni[k] - ni_now[k] for k in ni_now)
            assert abs(kept - eaten * cfg.HIVE["ni_keep_pct"] / 100 / G_PER_T) <= 0.15, (kept, eaten)
        # a quiet since block says so instead of looking empty
        since = r.split("{branch:since")[1].split("{branch_end:since}")[0]
        assert ("&status:quiet" in since) == (not re.search(r"^h\d", since, re.M))


def test_sandbox_shows_the_score_and_status_names_only_this_tables_numbers():
    m = Match(31, "sandbox", {"H": "mind"}, 2, rules="5.2")
    assert "&status:goal|sandbox: bank all the Ni you can at NEST|banked" in m.report("H")
    s = m.status()
    assert "hive_bank_t" in s and "ni_banked_t" not in s and "drones" not in s
    p = Match(7, "race", {"P": "mind"}, 2)
    assert "ni_banked_t" in p.status() and "hive_bank_t" not in p.status()


def test_a_share_too_small_to_launch_says_why_it_waits():
    # round 3, sandbox 31: forage M-04[0.3] moved no one for days; the since block was empty
    m = Match(31, "sandbox", {"H": "mind"}, 3, rules="5.2")
    m.submit("H", EMPTY + "\n{state:weighted|forage NEST[0.85]|forage M-04[0.15]|}")
    r = m.report("H")
    line = next(x for x in r.split("\n") if x.startswith("&status:forage|"))
    assert "M-04 wants" in line and "waits: it is 13.3 t short, and a cohort is at least 50.0 t" in line


def test_nest_says_when_more_workers_add_nothing():
    m = Match(7, "race", {"H": "mind"}, 6, rules="5.2")
    while m.rouse < 5:
        m.submit("H", EMPTY + "\n{state:weighted|brood worker[1.0]|}")
    nest = next(x for x in m.report("H").split("\n") if x.startswith(f"&status:{NEST}|"))
    w = m.world.hive.sites[NEST].grams("worker")
    full = cfg.HIVE["site_eat_max"] * 1000 // cfg.HIVE["eat_permille"]
    assert ("eat nothing more here" in nest) == (w > full)


def test_probe_flow_counts_cuts_per_rock_and_builds_say_one_word_per_stage():
    m = Match(404, "race", {"P": "mind"}, 6)
    m.submit("P", "D1 → haul M-15\nbuild → furnace, refinery, refinery")
    m.submit("P", rules_reply(m.world))
    r = m.report("P")
    day = [e for e in m.world.events if e["t"] >= 24 * cfg.HOUR and e["kind"] == "chunk_cut"]
    cut = next(x for x in r.split("\n") if x.startswith("&status:cut|"))
    for rock in {e["rock"] for e in day}:
        n = sum(1 for e in day if e["rock"] == rock)
        assert f"{rock} {n} chunk" in cut
    assert "&status:queue|" in r or len([b for b in m.world.builds if b["stage"] == "wait"]) < 2
    assert not re.search(r"^h[\d.]+ (cast|casting|assembled)\|", r, re.M)
    assert not re.search(r"&status:build\|\w+\|(cast|assemble)\|", r)


def test_a_small_shortfall_from_a_big_donor_still_says_why_it_waits():
    # review of PR #15: the engine sends min(spare, shortfall), so 26 t to M-04 never leaves
    # even when NEST has hundreds spare; the first draft of the line said nothing
    m = Match(31, "sandbox", {"H": "mind"}, 3, rules="5.2")
    m.world.hive.sites[NEST].castes["worker"]["fe"] += 400 * G_PER_T
    m.submit("H", EMPTY + "\n{state:weighted|forage NEST[0.5]|forage M-04[0.05]|forage M-05[0.45]|}")
    line = next(x for x in m.report("H").split("\n") if x.startswith("&status:forage|"))
    m04 = next(b for b in line.split("|") if b.startswith("M-04 wants"))
    assert "has 0.0 t" not in m04 or "waits" in m04, line


@settings(max_examples=3, deadline=None)
@given(seed=st.sampled_from([7, 404]), data=st.data())
def test_515_flow_adds_up_with_stows_and_theft(seed, data):
    """Round 15: seats read 'banked −70.7 t' and 'Ni kept −41.3 t' after a theft or a stow,
    while their goal line rose, and 'ate 4,237 t' while the stranger cut NEST. Every column now
    has its own place: what was won is bank + bodies + larders + stowed + what was taken."""
    m = Match(seed, "race", {"P": "rules", "H": "mind"}, 14, rules="5.15")
    stowing = "\n{state:weighted|hollow M-05[0.5]|}\n{state:weighted|stow M-05[0.5]|stow NEST[0.5]|}"
    first, robbed = True, False
    while not m.done:
        m.submit("H", rules_reply(m.world, "H") + (stowing if first else ""))
        first = False
        if m.done:
            break
        flow = next(x for x in m.report("H").split("\n") if x.startswith("&status:flow|"))
        note(flow)
        won = _t(flow, "Ni won")
        bodies = float(re.search(r"\(Ni ([\d,.]+) t\)", flow).group(1).replace(",", ""))
        parts = (_s(flow, "bank") + bodies + _s(flow, "larders and carriers") + _s(flow, "stowed in rocks")
                 - _s(flow, "taken off your piles"))
        assert won is not None and won >= -0.05 and abs(won - parts) <= 0.31, flow
        robbed |= "taken off your piles" in flow
        hours = float(re.search(r"^&status:flow\|(\d+) h", flow).group(1))
        cap = sum(m.world.k("HIVE")["nest_eat_max" if sid == NEST else "site_eat_max"] for sid in m.world.hive.sites)
        assert _t(flow, "ate") <= cap / G_PER_T * hours + 0.05, flow  # what ants can eat, not the stranger's cut
    assert robbed  # review: both seeds are robbed within 14 rouses, so the theft column is exercised

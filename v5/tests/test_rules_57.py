"""Rules 5.7: what the arbor tournament found (tapes 36-43).

{state:intensity|checking[0.8]|} Each test names the tape or seat that found it.
"""

import math

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from sn5 import cfg, flight
from sn5.dialect import _ORDER_WHO, parse, report
from sn5.hive import NEST
from sn5.hive_dialect import parse as hive_parse
from sn5.mass import G_PER_T
from sn5.world import World
from test_properties import books_balance

TALLY_SEED = 2195925609  # tape 41: D1 lost at h5.4 with a 400 t chunk at cruise[10]


# -- the gate

@pytest.mark.parametrize("rules", ["5.4", "5.6"])
def test_older_rules_keep_no_spare(rules):
    w = World(7, "race", rules)
    assert "spare" not in w.to_json() and w.spare == 0


# -- cruise guard

def test_periapsis_of_a_circle_is_its_radius_and_a_fall_is_deep():
    r = 1e8
    v = math.sqrt(cfg.GM / r)
    assert flight.periapsis(r, 0.0, 0.0, v) == pytest.approx(r, rel=1e-9)
    assert flight.periapsis(r, 0.0, -1000.0, 0.3 * v) < 0.2 * r


@pytest.mark.parametrize("rules, survives", [("5.5", False), ("5.7", True)])
def test_tallys_opening_haul(rules, survives):
    w = World(TALLY_SEED, "race", rules, seats=("P", "H"))
    w.set_task("D1", {"do": "haul", "rock": "M-14", "chunk": 400 * G_PER_T, "cruise": 10_000.0})
    w.run_hours(12)
    lost = any(e["kind"] == "lost" and e.get("ship") == "D1" for e in w.events)
    assert lost is not survives
    if survives:
        assert any(e["kind"] == "chunk_delivered" for e in w.events)
    books_balance(w)


# -- spare hull

def test_a_lost_fleet_gets_its_spare_hull():
    w = World(7, "race", "5.7")
    assert w.spare == 1
    d1 = w.ships.pop("D1")
    w.lost.append(d1)  # as the giant would; its grams stay on the books
    w.step()
    (e,) = [e for e in w.events if e["kind"] == "spare_rolled"]
    assert e["ship"] == "D2" and w.spare == 0 and w.ships["D2"].fuel == 0
    assert "&status:spare" not in report(w, "P")
    books_balance(w)
    w.ships.clear()
    w.step()
    assert not w.ships  # one spare, once


def test_57_books_the_spare_in_its_state():
    assert World(7, "race", "5.7").to_json()["spare"] == 1


def test_the_guard_never_floors_below_a_deep_targets_orbit():
    assert flight._floor(7.2e7, 6.5e7, 0.0) == pytest.approx(6.5e7)
    assert flight._floor(7.2e7, 1.05e8, 0.0) == 7.2e7


def test_periapsis_outbound_is_here_and_retrograde_matches_prograde():
    r = 1e8
    v = math.sqrt(cfg.GM / r)
    assert flight.periapsis(r, 0.0, 100.0, v) == r
    assert flight.periapsis(r, 0.0, -100.0, -0.8 * v) == pytest.approx(flight.periapsis(r, 0.0, -100.0, 0.8 * v))


def test_the_report_names_the_spare():
    assert "&status:spare|1 hull mothballed at RING" in report(World(7, "race", "5.7"), "P")


# -- hive: a share of 0 empties the site, NEST too (KESTREL, tape 37)

@pytest.mark.parametrize("rules, moves", [("5.5", False), ("5.7", True)])
def test_nest_at_share_zero_moves_out(rules, moves):
    w = World(7, "race", rules, seats=("H",))
    hv = w.hive
    rid = min(w.rocks, key=lambda r: flight_gap(w, r))
    hv.set_weights("forage", {rid: 1000})
    nest = hv.sites[NEST]
    for k in nest.castes["worker"]:  # KESTREL's 41 t: turn the rest into soldiers, grams kept
        g = nest.castes["worker"][k] * 19 // 60
        nest.castes["worker"][k] -= g
        nest.castes["soldier"][k] += g
    assert cfg.HIVE_ZERO_MIN <= nest.grams("worker") < cfg.HIVE["cohort_g"]
    w.run_hours(2)
    launched = [e for e in w.events if e["kind"] == "cohort_launch" and e["frm"] == NEST
                and e.get("workers_t", 1) > 0]
    assert bool(launched) is moves
    books_balance(w)


def flight_gap(w, rid):
    from sn5.hive import gap_to
    return abs(gap_to(w, NEST, rid))


# -- the door: a sign-off is not an order (RILL, TALLY)

def test_a_potato_signoff_is_not_refused():
    w = World(7, "race", "5.7", seats=("P", "H"))
    orders, refusals = parse(w, "D1 → haul M-03\n🥔")
    assert refusals == [] and orders["tasks"]["D1"]["rock"] == "M-03"
    orders, refusals = hive_parse(w, "{state:weighted|forage NEST[1.0]|}\n🥔 ✨")
    assert refusals == []



_MARKS = st.lists(st.sampled_from(["[context:sn5 rouse 0 of 10|probe]", "[context:first_light]",
                                   "&pattern:refine_first|", "&status:ready|"]), max_size=4)


@given(probe=_MARKS, hive=_MARKS)
def test_a_choff_frame_line_is_not_refused(probe, hive):
    """PROTEGE's match 8 bounced twice on one [context:...] line; framing orders nothing."""
    w = World(7, "race", "5.7", seats=("P", "H"))
    base, refusals = parse(w, "D1 → haul M-03 chunk[400]\nF1 → start[fit]")
    assert refusals == []
    orders, refusals = parse(w, "\n".join(probe + ["D1 → haul M-03 chunk[400]"] + probe + ["F1 → start[fit]"]))
    assert refusals == [] and orders == base
    hb, refusals = hive_parse(w, "{state:weighted|forage NEST[1.0]|}")
    orders, refusals = hive_parse(w, "\n".join(hive + ["{state:weighted|forage NEST[1.0]|}"] + hive))
    assert refusals == [] and orders == hb


# -- report: say what binds

def test_the_report_says_when_refining_binds():
    w = World(7, "race", "5.7")
    w.stock["alloy_fe"] += 5_000 * G_PER_T  # a report-only check; the books are not asked
    text = report(w, "P", end_t=w.t + 48 * cfg.HOUR)
    line = next(l for l in text.splitlines() if "refining binds" in l)
    assert "refines before the match ends" in line and "build → refinery" in line


def test_the_report_says_how_long_a_rouse_runs():
    assert f"each rouse runs {cfg.ROUSE_H} game hours" in report(World(7, "race", "5.7"), "P")


@given(kind=st.sampled_from(["coupled", "scoop"]))
def test_coupling_a_queued_furnace_says_it_is_queued(kind):
    """FENNEC (match 9) and KESTREL (tournament) both ordered coupled F2 while F2 was queued."""
    w = World(7, "race", "5.7")
    w.stock["ni"] += 10_000 * G_PER_T
    w.stock["fe"] += 10_000 * G_PER_T
    orders, refusals = parse(w, "build → furnace")
    assert refusals == []
    w.builds.append(orders["builds"][0] if isinstance(orders["builds"][0], dict) else {"kind": "furnace", "stage": "wait"})
    _, refusals = parse(w, f"build → {kind} F2")
    assert refusals and "F2 is not standing yet" in refusals[0] and "#1" in refusals[0]
    _, refusals = parse(w, f"build → {kind} F9")
    assert refusals and "not standing yet" not in refusals[0]


@given(word=st.sampled_from(["log", "note", "Log", "NOTE"]),
       prose=st.text(st.characters(codec="utf-8", exclude_characters="\n\r"), max_size=80))
def test_log_and_note_with_a_colon_are_prose_not_orders(word, prose):
    """FENNEC lost match 9's rouse 8 twice to «log: h192. Rested D1 …»."""
    w = World(7, "race", "5.7", seats=("P", "H"))
    base, refusals = parse(w, "D1 → haul M-03")
    assert refusals == []
    orders, refusals = parse(w, f"D1 → haul M-03\n{word}: {prose}")
    assume(not _ORDER_WHO.match(prose))
    assert refusals == [] and orders["tasks"] == base["tasks"] and orders["builds"] == base["builds"]
    kept = orders["log"][-1] if word.lower() == "log" else orders["note"]
    assert kept == prose.strip()
    horders, refusals = hive_parse(w, f"{{state:weighted|forage NEST[1.0]|}}\n{word}: {prose}")
    assert refusals == []
    hkept = horders["log"][-1] if word.lower() == "log" else horders["note"]
    assert hkept == prose.strip()


@given(word=st.sampled_from(["log", "note"]), who=st.sampled_from(["D1", "F2", "build", "cancel"]))
def test_an_order_hidden_in_a_note_is_refused_not_filed(word, who):
    w = World(7, "race", "5.7", seats=("P", "H"))
    orders, refusals = parse(w, f"{word}: {who} → haul M-03")
    assert refusals and "was not taken" in refusals[0]


def test_an_arrow_with_a_bad_who_says_so():
    w = World(7, "race", "5.7", seats=("P", "H"))
    _, refusals = parse(w, "Plan: D1 → haul M-03")
    assert refusals and "WHO must be a unit" in refusals[0]


def test_fennecs_rouse_8_line_reads_and_a_colon_order_says_why_it_was_not_read():
    w = World(7, "race", "5.7", seats=("P", "H"))
    orders, refusals = parse(w, "D1 → haul M-03\nlog: h192. Rested D1 at 74 h on shift. Queued coupled F2 "
                                "so both loops refine. Endgame is melt and refine.")
    assert refusals == [] and orders["log"] and orders["log"][0].startswith("h192.")
    _, refusals = parse(w, "D1: haul M-03")
    assert refusals and "has a colon where an order has an arrow" in refusals[0]

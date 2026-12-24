"""Playtest round 5 (rules 5.8 and 5.9, tapes 48-53): what the seats found.

{state:intensity|checking[0.8]|} Report and tooling fixes only; no rules bump.
"""

import json
from pathlib import Path

from sn5.match import Match

TAPES = Path(__file__).parent.parent / "tapes"


def test_neither_seat_reads_the_others_score_in_status():
    m = Match(7, "race", {"P": "mind", "H": "rules"}, rouses=2)
    assert "hive_bank_t" in m.status() and "ni_banked_t" in m.status()
    assert "hive_bank_t" not in m.status("P") and "ni_banked_t" in m.status("P")
    assert "ni_banked_t" not in m.status("H") and "hive_bank_t" in m.status("H")


def test_a_lone_side_keeps_its_whole_status():
    m = Match(7, "race", {"P": "mind"}, rouses=2)
    assert m.status("P") == m.status()


def test_the_hive_does_not_count_the_probes_cuts_as_eaten():
    # SEDGE, tape 53, rouse 9: "ate 1,307.6 t" while M-02 ate 4.4 t/h; the probe cut 1,200 t
    tape = json.loads((TAPES / "53-r59-seed7-race-hive-haiku.json").read_text())
    tape["replies"] = [r for r in tape["replies"] if r["rouse"] < 9]
    tape.pop("summaries", None)
    m, _ = Match.replay(tape)
    lines = m.report("H").splitlines()
    flow = next(l for l in lines if l.startswith("&status:flow"))
    ate = float(flow.split("|ate ")[1].split(" t")[0].replace(",", ""))
    assert ate < 24 * 10, flow  # one rock's cap is 10 t/h
    lost = next(l for l in lines if l.startswith("&status:rock_lost"))
    assert "M-02 1,200.0 t" in lost and "drone" not in lost and "probe" not in lost


def _cut_world():
    from sn5.world import World
    w = World(7, "race", "5.9", seats=("P", "H"))
    d1 = w.ships["D1"]
    d1.at = "M-03"
    w.set_task("D1", {"do": "haul", "rock": "M-03"})
    return w, d1


def _drop(w, mass0):
    return {r: mass0[r] - w.rocks[r].mass for r in mass0 if mass0[r] != w.rocks[r].mass}


def test_a_cut_abandoned_mid_saw_is_still_booked_to_its_rock():
    # review of round 5: a drone re-tasked mid-cut leaves with its part-chunk
    from sn5.hive_dialect import _probe_took, snapshot
    w, d1 = _cut_world()
    for _ in range(30):
        w.step()
    snap = snapshot(w)
    mass0 = {r: w.rocks[r].mass for r in w.rocks}
    for _ in range(30):
        w.step()
    w.set_task("D1", {"do": "home"})
    while d1.at is not None:
        w.step()
    for _ in range(5):
        w.step()
    assert d1.at is None and d1.cutting
    assert _probe_took(w, snap) == _drop(w, mass0)


def test_a_cut_carried_to_another_rock_books_to_the_rock_it_began_on():
    from sn5.hive_dialect import _probe_took, snapshot
    w, d1 = _cut_world()
    snap = snapshot(w)
    mass0 = {r: w.rocks[r].mass for r in w.rocks}
    for _ in range(30):
        w.step()
    w.set_task("D1", {"do": "haul", "rock": "M-04"})
    for _ in range(20000):
        w.step()
        if any(e["kind"] == "chunk_cut" for e in w.events):
            break
    (cut,) = [e for e in w.events if e["kind"] == "chunk_cut"]
    assert cut["rock"] == "M-04"
    took, drop = _probe_took(w, snap), _drop(w, mass0)
    assert sum(took.values()) == sum(drop.values())  # every gram is booked somewhere
    assert took.get("M-03", 0) >= drop["M-03"]


# -- round 6 (rules 5.10, tapes 55-60)

def test_the_d_line_says_the_launch_floor_and_whats_aboard():
    # KILN, tape 55: "stock 168 kg" while both drones would soon wait at RING for 250 kg
    tape = json.loads((TAPES / "55-r510-seed11-race-opus.json").read_text())
    tape["replies"] = [r for r in tape["replies"] if r["rouse"] < 6]
    tape.pop("summaries", None)
    m, _ = Match.replay(tape)
    line = next(l for l in m.report("P").splitlines() if l.startswith("&status:deuterium"))
    assert "kg more aboard ships" in line and "leaves RING with 250 kg aboard" in line and "in 30 h" in line


def test_the_slot_hint_says_the_queue_not_a_pitch():
    from sn5.dialect import report
    from sn5.world import World
    w = World(7, "race", "5.10")
    w.queue_build("drone")
    w.queue_build("furnace")
    text = report(w, "P")
    assert "ran a day ahead" not in text
    assert "builds wait in one line, about" in text and "ordered now it stands in about" in text


# -- round 7b: the report fixes seats asked for
def test_d_line_forecasts_from_the_first_rouse():
    from sn5.world import World
    from sn5.dialect import report
    w = World(7, "race", "5.10")
    line = next(x for x in report(w, "P").split("\n") if x.startswith("&status:deuterium"))
    assert "the stock is 37 full-thrust hours" in line


def test_hold_says_where_and_build_echo_is_not_a_standing_order():
    from sn5.world import World
    from sn5.dialect import report
    w = World(7, "race", "5.10")
    rep = report(w, "P")
    assert "standing: hold (at RING)" in rep
    assert "each line queues one more build; already queued or building: empty" in rep


def test_attention_names_a_long_shift_and_idle_furnaces():
    import json
    from sn5.match import Match
    tape = json.loads((Path(__file__).resolve().parents[1] / "tapes" / "65-r7b-seed7-race-sonnet-offer.json").read_text())
    seen = {}

    def on(m, _):
        seen[m.rouse] = [x for x in m.report("P").split("\n") if x.startswith("&status:attention")]
    Match.replay(tape, on_rouse=on)
    assert any(x.startswith("&status:attention|D1 on shift 72 h|") for x in seen[3])
    assert any(x.startswith("&status:attention|deuterium under 250 kg at RING in about") and "none is coming" in x
               for x in seen[3] + seen[4])  # round 8: warn before the first column, not after the stock is 0
    assert not any("hauling binds" in x for x in seen[6])  # stranded on D: the fix is a column


def test_d_wall_counts_the_launch_floor():
    from sn5 import cfg
    from sn5.dialect import _attention
    from sn5.world import World
    w = World(7, "race", "5.10")
    w.columns.append(object())
    w.t = 24 * cfg.HOUR
    d1 = next(iter(w.ships.values()))
    d1.d_burned = int(24 * (10_000 + cfg.COLUMN_G_PER_H))  # net 10 kg/h after the column
    w.stock["d"] = 300_000
    att = _attention(w, None, 0, 0)
    assert any(x.startswith("&status:attention|deuterium under 250 kg at RING in about 5 h") for x in att), att

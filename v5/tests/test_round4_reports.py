"""What round 4's seats (rules 5.3) misread, checked on their own tapes.

The capacity line counted refineries but not coupled Mond loops; a casting
build said "4.0 h left" when assembly still followed; hive cohort lines said
"out 47 h", and rock grades did not say Ni was a share of metal.
"""

import json
import pathlib
import re

from sn5 import cfg
from sn5.hive import BODY
from sn5.mass import total
from sn5.match import Match

TAPES = pathlib.Path(__file__).resolve().parent.parent / "tapes"


def _replay(name, seat, check):
    """Run check(world, report) at every rouse of a tape; the world is live, so check in place."""
    tape = json.loads((TAPES / name).read_text())
    n = []
    Match.replay(tape, on_rouse=lambda m, _r: (check(m.world, m.report(seat)), n.append(1)))
    assert len(n) >= tape["replies"][-1]["rouse"]


def test_capacity_counts_coupled_loops_and_builds_give_time_to_done():
    def check(world, report):
        cap = next(x for x in report.split("\n") if x.startswith("&status:capacity|"))
        m = re.search(r"plus (\d+) coupled", cap)
        assert (int(m.group(1)) if m else 0) == len(world.coupled), cap
        building = [b for b in world.builds if b["stage"] in ("cast", "assemble")]
        lines = [x for x in report.split("\n") if x.startswith("&status:build|") and "done in" in x]
        assert len(lines) == len(building)
        for b, line in zip(building, lines):
            spec = world.k("BUILDS")[b["kind"]]
            want = b["left"] + (spec["assemble_h"] * cfg.HOUR if b["stage"] == "cast" else 0)
            assert f"done in {want / cfg.HOUR:.1f} h" in line, line


    _replay("29-r53-seed7-race-opus.json", "P", check)


def test_hive_lines_say_since_launch_of_metal_and_which_rocks_hold_workers():
    def check(world, report):
        lines = report.split("\n")
        for k in world.hive.cohorts:
            line = next(x for x in lines if x.startswith(f"&status:{k.id}|"))
            assert re.search(r"\|\d+ h since launch\|", line), line
        for rid in world.rocks:
            line = next(x for x in lines if x.startswith(f"&rock|{rid}|"))
            assert "of ore, Ni" in line and "of metal|" in line
            here = rid in world.hive.sites and total(world.hive.sites[rid].castes["worker"], BODY) > 0
            assert ("|workers here|" in line) == here, line

    _replay("25-r53-seed7-race-hive-opus.json", "H", check)


def test_a_rock_cut_fast_is_flagged_before_it_is_spent():
    # tape 30: D2 and D3 cut six chunks a day from M-13 and went idle with no warning
    seen = {}

    def check(world, report):
        lines = report.split("\n")
        seen[world.t // cfg.HOUR] = ([x for x in lines if x.startswith("&status:attention|M-13 has")],
                                     [x for x in lines if x.startswith("&status:cut|")])

    _replay("30-r53-seed404-race-sonnet.json", "P", check)
    warned = [h for h, (att, _) in seen.items() if att]
    spent = min(h for h, (_, cut) in seen.items() if any(re.search(r"\|M-13 [^|]*now spent", c) for c in cut))
    assert warned and min(warned) < spent
    assert "were cut last rouse" in seen[min(warned)][0][0]

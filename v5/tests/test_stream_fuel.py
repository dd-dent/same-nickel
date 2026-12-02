"""The spectator stream's hourly ledger closes under rules 5.4 (deuterium): view only."""

import json
import pathlib

from sn5.stream import stream

TAPE = pathlib.Path(__file__).resolve().parent.parent / "tapes" / "32-seed2026-race-rules-5.4.json"
KEYS = ("slag", "fe", "ni", "ice", "exhaust", "alloy_fe", "alloy_ni", "d")


def test_fuel_ledger_folds():
    lines = stream(json.loads(TAPE.read_text()))
    assert lines[-1]["verified"]
    ledgers = [x for x in lines if x["type"] == "ledger"]
    assert ledgers and all("d_sieved_g" in lg and "defect_g" in lg for lg in ledgers)
    assert ledgers[-1]["d_sieved_g"] > 0 and ledgers[-1]["defect_g"] > 0
    for lg in ledgers:
        held = sum(v for p in lg["holders"].values() for k, v in p.items() if k in KEYS)
        out = lg["ice_skimmed_g"] + lg.get("ice_grazed_g", 0)
        assert held - out - lg["d_sieved_g"] + lg["defect_g"] == lg["mass_g"]

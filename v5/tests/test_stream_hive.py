"""The spectator stream carries the hive (rules 5.2): view only, so the tape still verifies."""

import json
import pathlib

from sn5.stream import stream

TAPE = pathlib.Path(__file__).resolve().parent.parent / "tapes" / "16-seed31-race-hive-rules-5.2.json"


def test_hive_stream_lines():
    lines = stream(json.loads(TAPE.read_text()))
    head, end = lines[0], lines[-1]
    assert end["verified"]
    assert head["probe"] is False and head["hive"]["nest"]["id"] == "NEST"
    assert head["hive"]["target_bank_g"] > 0
    frames = [x for x in lines if x["type"] == "frame"]
    assert all("hive" in f for f in frames)
    flying = {k["id"] for f in frames for k in f["hive"]["cohorts"]}
    launched = {e["cohort"] for e in lines if e["type"] == "event" and e["kind"] == "cohort_launch"}
    assert flying == launched
    # every burn that starts also stops, in time order, per cohort
    burns = {}
    for b in (x for x in lines if x["type"] == "burn"):
        burns.setdefault(b["cohort"], []).append(b["on"])
    assert burns and all(seq[::2] == [True] * len(seq[::2]) and seq[1::2] == [False] * len(seq[1::2])
                         and len(seq) % 2 == 0 for seq in burns.values())
    # the hourly fold closes with the grazed ice taken out, as mass_total does
    for lg in (x for x in lines if x["type"] == "ledger"):
        held = sum(v for p in lg["holders"].values() for k, v in p.items()
                   if k in ("slag", "fe", "ni", "ice", "exhaust", "alloy_fe", "alloy_ni"))
        assert held - lg["ice_skimmed_g"] - lg["ice_grazed_g"] == lg["mass_g"]


def test_kept_rides_the_hive_frame_from_515():
    """Console ask (2026-12-07): the page can't compute kept from cache_g, which is all metal."""
    old = [x for x in stream(json.loads(TAPE.read_text())) if x["type"] == "frame"]
    assert all("kept_g" not in f["hive"] for f in old)
    tape = TAPE.parent / "306-poach-seed7-race-hive-opus-race1-m1.json"
    lines = stream(json.loads(tape.read_text()))
    assert lines[-1]["verified"]
    frames = [x for x in lines if x["type"] == "frame"]
    assert all(f["hive"]["kept_g"] >= f["hive"]["bank_g"] for f in frames)
    assert frames[-1]["hive"]["kept_g"] >= 100_000_000  # this hive won by keeping 100 t

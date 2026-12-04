"""The spectator stream's fog books are snapshots: a frame never shows a sense from its future."""

import json
import pathlib

from sn5.stream import stream

TAPE = pathlib.Path(__file__).resolve().parent.parent / "tapes" / "47-seed7-race-crews-rules-5.9.json"


def test_fog_frames_are_snapshots():
    lines = stream(json.loads(TAPE.read_text()))
    assert lines[-1]["verified"]
    frames = [x for x in lines if x["type"] == "frame" and "fog" in x]
    assert frames
    for f in frames:
        now_h = f["t"] / 3600
        for e in f["fog"]["P"] + f["fog"]["H"]:
            assert e["last_h"] <= now_h + 0.5, (f["t"], e)

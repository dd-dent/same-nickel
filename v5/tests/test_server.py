import pytest

from sn5.server import MatchServer
from sn5.stream import stream


def test_server_round_trip_and_reload(tmp_path):
    srv = MatchServer(tmp_path)
    m = srv.match_new(seed=5, rouses=3)
    mid = m["id"]
    assert "reply" in srv.report(mid)
    bad = srv.orders(mid, "P", "D1 → dance")
    assert not bad["ok"] and bad["refused"]
    ok = srv.orders(mid, "P", "D1 → haul M-03\nbuild → drone")
    assert ok["ok"] and ok["rouse"] == 1
    again = MatchServer(tmp_path)  # a cold start replays the tape from disk
    assert again.status(mid) == srv.status(mid)
    assert again.report(mid) == srv.report(mid)
    assert any(e["kind"] == "depart" for e in again.events(mid))


def test_bad_ids_are_refused(tmp_path):
    srv = MatchServer(tmp_path)
    for mid in ("../etc/passwd", "", "a b"):
        try:
            srv.status(mid)
            raise AssertionError(mid)
        except KeyError:
            pass


def test_stream_shape(tmp_path):
    srv = MatchServer(tmp_path)
    mid = srv.match_new(seed=5, rouses=2, seats={"P": "rules"})["id"]
    import json
    tape = json.loads((tmp_path / f"{mid}.json").read_text())
    lines = stream(tape, every_s=3600.0)
    assert lines[0]["type"] == "system" and len(lines[0]["rocks"]) == 25  # 24 field rocks and 5.11's oddity
    assert lines[-1]["type"] == "end" and lines[-1]["verified"]
    frames = [x for x in lines if x["type"] == "frame"]
    assert len(frames) >= 47
    ts = [x["t"] for x in lines if "t" in x and x["type"] in ("frame", "event")]
    assert ts == sorted(ts)


def test_stream_frames_carry_exact_conservation(tmp_path):
    import json
    srv = MatchServer(tmp_path)
    mid = srv.match_new(seed=8, rouses=3, seats={"P": "rules"})["id"]
    tape = json.loads((tmp_path / f"{mid}.json").read_text())
    frames = [x for x in stream(tape, every_s=7200.0) if x["type"] == "frame"]
    assert len({f["mass_g"] for f in frames}) == 1
    assert len({f["ni_g"] for f in frames}) == 1


def test_stream_is_self_contained_for_a_viewer(tmp_path):
    import json
    from pathlib import Path
    tape = json.loads((Path(__file__).parents[1] / "tapes" / "02-seed2026-race-claude.json").read_text())
    lines = stream(tape)
    kinds = {x["type"] for x in lines}
    assert {"system", "report", "reply", "plan", "event", "frame", "ledger", "rouse", "end"} <= kinds
    assert lines[0]["works"]["furnace"]["first"]
    reps = [x for x in lines if x["type"] == "reply"]
    assert len(reps) == len(tape["replies"]) and reps[0]["raw"] == tape["replies"][0]["raw"]
    rouses = [x for x in lines if x["type"] == "rouse"]
    assert [r["hash"] for r in rouses] == [s["hash"] for s in tape["summaries"]]
    f = next(x for x in lines if x["type"] == "frame" and any(s["at"] is None for s in x["ships"]))
    s = next(s for s in f["ships"] if s["at"] is None)
    assert "vx" in s and "ax" in s
    # a plan from a departure predicts the real arrival to within a few minutes
    arrivals = {}
    for x in lines:
        if x["type"] == "event" and x["kind"] == "arrive":
            arrivals.setdefault(x["ship"], []).append(x["t"])
    p = next(x for x in lines if x["type"] == "plan")
    real = min(t for t in arrivals[p["ship"]] if t >= p["t"])
    assert abs(p["t_arrive"] - real) <= 600.0
    for led in (x for x in lines if x["type"] == "ledger"):
        total = sum(sum(h.values()) for h in led["holders"].values())
        assert total - led["ice_skimmed_g"] == led["mass_g"]


def test_stream_closes_on_the_final_state():
    import json
    from pathlib import Path
    from sn5.stream import stream
    tape = json.loads((Path(__file__).parent.parent / "tapes" / "02-seed2026-race-claude.json").read_text())
    lines = stream(tape)
    assert lines[0]["furnace"]["focal_m"] > 0
    assert lines[-1]["type"] == "end" and lines[-1]["verified"]
    last = lines[-2]
    assert last["type"] == "frame"
    assert last["stock_g"]["ni"] >= 300_000_000  # the win shows at the win, not 600 s earlier
    for f in last["furnaces"]:
        assert f["stage_since_s"] is not None and f["stage_since_s"] <= last["t"]


def test_a_mind_and_rules_table_survives_a_restart(tmp_path):
    """Found by the hostile-seat machine: the rules seat's waiting reply was
    submitted twice on reload (once by the replay, once from disk) and refused."""
    from sn5.match import state_hash
    srv = MatchServer(tmp_path)
    mid = srv.match_new(seed=0, mode="sandbox", rouses=3, seats={"P": "mind", "Q": "rules"})["id"]
    assert srv.status(mid)["waiting_on"] == ["P"]
    srv.orders(mid, "P", "{state:intensity|waiting[0.5]|}")
    h = state_hash(srv._get(mid).world)
    again = MatchServer(tmp_path)
    assert again.status(mid) == srv.status(mid)
    assert state_hash(again._get(mid).world) == h


def test_match_new_refuses_seeds_a_tape_id_cannot_carry(tmp_path):
    srv = MatchServer(tmp_path)
    for seed in (-1, 2**32, 10**60, True, "7"):
        with pytest.raises(ValueError):
            srv.match_new(seed=seed)
    assert srv.match_list() == [] and srv._live == {}
    with pytest.raises(KeyError):
        srv.status(["a"])


def test_a_rules_seat_that_asks_for_a_report_gets_one(tmp_path):
    """Deep run, PR 48: a rules seat that is neither P nor H, asking during or after the
    match, crashed the ghost line and the close. Hooks speak to minds; a rules seat gets the report."""
    from sn5.server import MatchServer
    s = MatchServer(tmp_path)
    mid = s.match_new(seed=751, mode="sandbox", rouses=2, seats={"P": "mind", "Q": "rules"})["id"]
    assert s.report(mid, "Q")
    s.orders(mid, "P", "")
    assert s.report(mid, "Q")
    while not s.status(mid)["done"]:
        s.orders(mid, "P", "")
    assert s.report(mid, "Q") and "{branch:close" in s.report(mid, "P")

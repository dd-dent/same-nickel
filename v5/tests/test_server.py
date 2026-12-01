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
    assert lines[0]["type"] == "system" and len(lines[0]["rocks"]) == 24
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

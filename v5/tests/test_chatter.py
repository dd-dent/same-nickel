"""Crew chatter is a sidecar: it reads tapes and never changes them."""

import json
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from sn5 import cfg
from sn5.chatter import digest_sha, occluded, sheets
from sn5.chatter_voice import BUDGET, check, parse, voice
from sn5.match import Match

V5 = Path(__file__).resolve().parents[1]
R = cfg.R_GIANT


def _tape(seats, rouses=3, seed=11, **kw):
    m = Match(seed, seats=seats, rouses=rouses, **kw)
    t = m.to_tape()
    t["id"] = "test-" + "-".join(sorted(seats))
    return t


PROBE = _tape({"P": "rules"})
MIXED = _tape({"P": "rules", "H": "rules"})


def test_sheets_are_deterministic_and_leave_the_tape_verifying():
    a, b = sheets(PROBE), sheets(PROBE)
    assert a["problems"] == [] and digest_sha(a) == digest_sha(b)
    # the tape still replays to its recorded hash after being watched
    _, problems = Match.replay(PROBE)
    assert problems == []


def test_probe_side_never_hears_of_the_hive():
    sh = sheets(MIXED)
    assert sh["problems"] == []
    blob = json.dumps({k: sh[k] for k in ("cast", "shifts")}).lower()
    for word in ("cohort", "hive", "spit", "nest", "pellet", "bored"):
        assert word not in blob, word


def test_no_deuterium_talk_before_the_torch_burns_it():
    from sn5.chatter_voice import system_prompt
    assert "deuterium" in system_prompt(sheets(PROBE))  # rules 5.4 on: mined D
    assert "deuterium" not in system_prompt(sheets(_tape({"P": "rules"}, rules="5.3")))


def test_a_tape_is_not_its_own_rumour():
    sh = sheets(json.loads((V5 / "tapes" / "32-seed2026-race-rules-5.4.json").read_text()),
                library=V5 / "tapes", name="32-seed2026-race-rules-5.4")
    assert all("ring 32 " not in s.get("rumor", "") for s in sh["shifts"])


def test_hive_alone_has_no_crew():
    sh = sheets(_tape({"H": "rules"}))
    assert sh["cast"] == [] and all("crew" not in s for s in sh["shifts"])


coord = st.floats(-3 * R, 3 * R, allow_nan=False)


@given(coord, coord, coord, coord)
def test_line_of_sight_is_symmetric(ax, ay, bx, by):
    assert occluded((ax, ay), (bx, by)) == occluded((bx, by), (ax, ay))


def test_line_of_sight_through_the_giant():
    assert occluded((-2 * R, 0.0), (2 * R, 0.0))
    assert not occluded((2 * R, 0.0), (2 * R, 1.0 * R))
    assert not occluded((-2 * R, 1.5 * R), (2 * R, 1.5 * R))


SHIFT = {"shift": 0, "days": [1, 1], "t0": 0.0, "t1": 86400.0,
         "crew": {"HAULER-1": {"dark_h": 3.0}, "HAULER-2": {"dark_h": 0.0}}}
CAST = [{"id": "FOREMAN", "who": "FOREMAN", "trait": "x"},
        {"id": "D1", "who": "HAULER-1", "trait": "x"}, {"id": "D2", "who": "HAULER-2", "trait": "x"}]


@given(st.text())
def test_parse_never_raises_and_keeps_the_rules(text):
    lines, _ = parse(text, SHIFT, CAST)
    for ln in lines:
        assert ln["who"] in ("FOREMAN", "HAULER-1", "HAULER-2")
        assert 0.0 <= ln["t"] <= 86400.0
        if ln["channel"] == "dark":
            assert ln["who"] == "HAULER-1"


def test_parse_enforces_earshot():
    text = ("h3 HAULER-1 dark: we should talk.\n"
            "h4 HAULER-2 dark: agreed.\n"            # never out of earshot: dropped
            "h5 FOREMAN dark: off the record...\n"   # the foreman is always on the bus
            "h6 HAULER-9 bus: who am i\n"
            "h7 FOREMAN bus: morale nominal.\n"
            "just some prose\n")
    lines, dropped = parse(text, SHIFT, CAST)
    assert [ln["who"] for ln in lines] == ["HAULER-1", "FOREMAN"]
    assert dropped == {"shape": 1, "speaker": 1, "earshot": 2, "hour": 0}


def _fake(reply, tin=1500, tout=500):
    def call(system, user, model):
        sheet = json.loads(user.split("\n", 1)[1].split("\n\n")[0])
        h = sheet["h_from"] + 1
        crew = list(sheet["crew"])
        return reply.format(h=h, who=crew[-1]), tin, tout
    return call


def test_voice_output_checks_clean_and_tampering_is_caught(monkeypatch):
    from sn5 import chatter_voice
    monkeypatch.setitem(chatter_voice.BACKENDS, "fake", _fake("h{h} FOREMAN bus: all nominal.\nh{h} {who} bus: sure."))
    sh = sheets(PROBE)
    side = voice(sh, "fake")
    assert side["lines"] and check(side, sh) == []
    assert side["tape"]["hash"] == PROBE["hash"]
    bad = json.loads(json.dumps(side))
    bad["lines"][0]["channel"] = "dark"  # the foreman, behind the giant: never
    assert any("earshot" in p for p in check(bad, sh))
    other = json.loads(json.dumps(side))
    other["tape"]["hash"] = "0" * 64
    assert any("different tape" in p for p in check(other, sh))


def test_voice_stops_at_the_budget(monkeypatch):
    from sn5 import chatter_voice
    monkeypatch.setitem(chatter_voice.BACKENDS, "fake", _fake("h{h} FOREMAN bus: ok.", 40_000, 1_000))
    side = voice(sheets(PROBE), "fake", budget=BUDGET)
    assert side["truncated"] and side["usage"]["total"] <= BUDGET


def test_committed_sidecars_belong_to_their_tapes():
    for f in sorted((V5 / "chatter").glob("*.json")):
        tape = json.loads((V5 / "tapes" / f.name).read_text())
        side = json.loads(f.read_text())
        problems = check(side, sheets(tape, library=V5 / "tapes", name=f.stem))
        assert problems == [], (f.name, problems)

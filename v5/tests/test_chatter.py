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
MIXED = _tape({"P": "rules", "H": "rules"}, rouses=8)


def test_sheets_are_deterministic_and_leave_the_tape_verifying():
    a, b = sheets(PROBE), sheets(PROBE)
    assert a["problems"] == [] and digest_sha(a) == digest_sha(b)
    # watching changes nothing: the watched replay ends where an unwatched one does
    from sn5.chatter import replay_watched
    from sn5.match import state_hash
    watched, problems, _ = replay_watched(PROBE)
    plain, _ = Match.replay(PROBE)
    assert problems == [] and state_hash(watched.world) == state_hash(plain.world) == PROBE["hash"]


def test_probe_side_never_hears_of_the_hive():
    from sn5.chatter import probe_event
    sh = sheets(MIXED)
    assert sh["problems"] == []
    blob = json.dumps({k: sh[k] for k in ("cast", "shifts")}).lower()
    for word in ("cohort", "hive", "spit", "nest", "pellet", "bored"):
        assert word not in blob, word
    # every event the hive made is invisible to the probe's filter
    m, _ = Match.replay(MIXED)
    hive_ev = [e for e in m.world.events if "cohort" in e or "site" in e or e.get("by") == "hive"
               or e["kind"] in ("spit", "hive_target", "out_of_reach", "bored")]
    assert hive_ev and not any(probe_event(e) for e in hive_ev)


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
         "crew": {"HAULER-1": {"dark_h": 3.0, "dark_hours": [[2.0, 5.0]]},
                  "HAULER-2": {"dark_h": 0.0, "dark_hours": []}}}
CAST = [{"id": "FOREMAN", "who": "FOREMAN", "trait": "x"},
        {"id": "D1", "who": "HAULER-1", "trait": "x"}, {"id": "D2", "who": "HAULER-2", "trait": "x"}]
SHEETS = {"tape": {"hash": "h", "mode": "race"}, "cast": CAST, "shifts": [SHIFT]}

line_text = st.lists(st.tuples(st.floats(-5, 30, allow_nan=False),
                               st.sampled_from(["FOREMAN", "HAULER-1", "HAULER-2", "HAULER-9", "bob"]),
                               st.sampled_from(["bus", "dark", "dock"]),
                               st.text(min_size=1, max_size=40).filter(lambda x: x.strip()
                                                                       and "\n" not in x and "\r" not in x)),
                     max_size=20).map(lambda ls: "\n".join(f"h{h:.2f} {w} {c}: {t}" for h, w, c, t in ls))


@given(st.one_of(st.text(), line_text))
def test_parse_never_raises_and_whatever_it_keeps_check_accepts(text):
    from sn5.chatter_voice import digest_sha
    lines, _ = parse(text, SHIFT, CAST)
    side = {"kind": "same-nickel/chatter", "tape": {"hash": "h"}, "digest": digest_sha(SHEETS),
            "cast": CAST, "lines": lines, "usage": {"total": 1, "budget": BUDGET}}
    assert check(side, SHEETS) == []
    for ln in lines:
        if ln["channel"] == "dark":
            assert ln["who"] == "HAULER-1" and 1.5 * 3600 <= ln["t"] <= 5.5 * 3600


def test_parse_enforces_earshot():
    text = ("h3 HAULER-1 dark: we should talk.\n"
            "h12 HAULER-1 dark: still talking?\n"   # back in earshot by then: dropped
            "h4 HAULER-2 dark: agreed.\n"            # never out of earshot: dropped
            "h5 FOREMAN dark: off the record...\n"   # the foreman is always on the bus
            "h6 HAULER-9 bus: who am i\n"
            "h7 FOREMAN bus: morale nominal.\n"
            "h7 FOREMAN bus: morale nominal.\n"
            "just some prose\n")
    lines, dropped = parse(text, SHIFT, CAST)
    assert [ln["who"] for ln in lines] == ["HAULER-1", "FOREMAN"]
    assert dropped == {"shape": 1, "speaker": 1, "earshot": 3, "hour": 0, "repeat": 1}


def test_check_never_raises_on_junk():
    for junk in (None, [], {"lines": [None, {}, {"shift": 0}, {"shift": 0, "who": "FOREMAN", "t": "x"}]}):
        assert check(junk, SHEETS)


def _fake(reply, tin=1500, tout=500):
    def call(system, user, model):
        sheet = json.loads(user.split("\n", 1)[1].split("\n\n")[0])
        h = sheet["h_from"] + 1
        crew = list(sheet["cast"])
        return reply.format(h=h, who=crew[-1]), tin, tout
    return call


def test_the_prompt_carries_each_speakers_trait():
    from sn5.chatter_voice import prompt
    sh = sheets(PROBE)
    for shift in sh["shifts"]:
        body = json.loads(prompt(sh, sh["cast"], shift, []).split("\n", 1)[1])
        assert body["cast"]["FOREMAN"].startswith("the yard's dispatch")
        for who in shift["crew"]:
            assert body["cast"][who] == next(c["trait"] for c in sh["cast"] if c["who"] == who)
        assert set(body["crew"]) == set(shift["crew"])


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


@given(st.lists(st.integers(100, 40_000), min_size=1, max_size=30), st.integers(1_000, 120_000))
def test_voice_never_spends_past_the_budget_when_calls_do_not_grow(sizes, budget):
    from sn5 import chatter_voice
    it = iter(sorted(sizes, reverse=True) + [min(sizes)] * 40)

    def call(system, user, model):
        n = next(it)
        return "", n, 0
    chatter_voice.BACKENDS["sized"] = call
    try:
        side = voice(SHEETS_DAYS, "sized", budget=budget)
    finally:
        del chatter_voice.BACKENDS["sized"]
    # after the first call the estimate is the biggest call so far, so with calls
    # that never grow only the first (estimated from prompt length) can overshoot
    assert side["usage"]["total"] <= budget or side["usage"]["calls"] == 1


SHEETS_DAYS = {"tape": {"hash": "h", "mode": "race"}, "cast": CAST,
               "shifts": [dict(SHIFT, shift=i, t0=i * 86400.0, t1=(i + 1) * 86400.0) for i in range(30)]}


def test_voice_keeps_what_it_has_when_a_call_keeps_failing(monkeypatch):
    from sn5 import chatter_voice
    n = {"calls": 0}

    def flaky(system, user, model):
        n["calls"] += 1
        if n["calls"] > 2:
            raise chatter_voice.VoiceError("down")
        return f"h{24 * (n['calls'] - 1) + 1} FOREMAN bus: fine.", 100, 10
    monkeypatch.setitem(chatter_voice.BACKENDS, "flaky", flaky)
    side = voice(SHEETS_DAYS, "flaky")
    assert len(side["lines"]) == 2 and side["truncated"]["at_shift"] == 2 and n["calls"] == 4


def test_committed_sidecars_belong_to_their_tapes():
    for f in sorted((V5 / "chatter").glob("*.json")):
        tape = json.loads((V5 / "tapes" / f.name).read_text())
        side = json.loads(f.read_text())
        problems = check(side, sheets(tape, library=V5 / "tapes", name=f.stem))
        assert problems == [], (f.name, problems)

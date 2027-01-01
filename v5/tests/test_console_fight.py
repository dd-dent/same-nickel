"""The console's fights (v5/console/fight.js) and the shelf's words for a match (build_data.py).

{state:intensity|ringside[0.6]|}
Read from the streams the page ships, so what is checked is what the spectator gets.
"""

import base64
import gzip
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

V5 = Path(__file__).resolve().parents[1]
CONSOLE = V5 / "console"
sys.path.insert(0, str(CONSOLE))
import build_data  # noqa: E402
import publish_map  # noqa: E402

from sn5 import cfg  # noqa: E402

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
BROKE = "499-r28-seed15289-race-sonnet-v-sonnet"  # two fights at one rock; the second breaks the rig
DRIVEN = "490-r26-seed78681-race-sonnet-v-sonnet"  # a rig broken with nobody by, then a drone driven off


def lines(tape):
    raw = gzip.decompress(base64.b64decode((CONSOLE / "data" / f"{tape}.jsonl.gz.b64").read_bytes()))
    return [json.loads(x) for x in raw.splitlines() if x]


def node(code, given):
    r = subprocess.run(["node", "-e", "const Fight = require(process.argv[1]), X = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
                        + code, str(CONSOLE / "fight.js")], input=json.dumps(given), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def fights(events, tmax):
    return node("console.log(JSON.stringify(Fight.list(X[0], X[1])))", [events, tmax])


@needs_node
@pytest.mark.parametrize("tape", [BROKE, DRIVEN])
def test_every_fight_has_its_start_its_toll_and_its_end(tape):
    all_ = lines(tape)
    ev = [e for e in all_ if e["type"] == "event"]
    over = [e for e in ev if e["kind"] == "fought"]
    got = fights(ev, ev[-1]["t"])
    assert over and [(f["rock"], f["t1"], f["end"]) for f in got if f["end"]] == [(e["at"], e["t"], e["end"]) for e in over]
    for e in ev:
        if e["kind"] in ("under_fire", "rig_under_fire", "driven_off"):  # each lies inside one fight, and is in it
            who = e.get("rig") or e["ship"]
            assert [f for f in got if f["rock"] == e["rock"] and f["t0"] <= e["t"] <= f["t1"] and who in f["ships"] + f["rigs"]], e
    broke = [e for e in ev if e["kind"] == "rig_lost"]
    assert [x["id"] for f in got for x in f["lost"]] == [e["rig"] for e in broke]
    assert sum(f["soldiers_t"] + f["workers_t"] for f in got) == pytest.approx(sum(e["soldiers_lost_t"] + e["workers_lost_t"] for e in over))


@needs_node
def test_a_fight_the_whistle_cut_short_and_a_drone_lost_at_its_rock():
    ev = [{"kind": "under_fire", "t": 100, "ship": "D1", "rock": "M-02"},
          {"kind": "lost", "t": 400, "ship": "D1", "cause": "its hull gave out at M-02"},
          {"kind": "lost", "t": 500, "ship": "D2", "cause": "fell into the giant"}]
    (f,) = fights(ev, 900)
    assert (f["rock"], f["t0"], f["t1"], f["end"]) == ("M-02", 100, 900, None)
    assert f["lost"] == [{"id": "D1", "t": 400}]


@needs_node
def test_slugs_leave_their_rock_and_meet_ring():
    all_ = lines(BROKE)
    head = next(x for x in all_ if x["type"] == "system")
    frames = [x for x in all_ if x["type"] == "frame"]
    rail = {r["id"]: r["rail"] for r in head["rocks"]} | {head["station"]["id"]: head["station"]["rail"]}
    thrown = {(s["rig"], s["due"]) for f in frames for s in f["sling"]}
    got = node("const S = Fight.slugs(X.frames, id => X.rail[id], X.ring);"
               "console.log(JSON.stringify(S.map(s => ({ ...s, a: Fight.slugPos(s, s.t0), b: Fight.slugPos(s, s.due) }))))",
               {"frames": frames, "rail": rail, "ring": head["station"]["id"]})

    def pos(rid, t):
        r = rail[rid]
        return [r["radius"] * math.cos(r["phase0"] + r["n"] * t), r["radius"] * math.sin(r["phase0"] + r["n"] * t)]

    lo, hi = cfg.BY_RULES["5.28"]["RIG"]["flight_h"]
    assert {(s["rig"], s["due"]) for s in got} == thrown and len(got) == len(thrown) > 50
    for s in got:
        ring = head["station"]["id"]
        assert math.dist(s["a"], pos(s["rock"], s["t0"])) < 1 and math.dist(s["b"], pos(ring, s["due"])) < 1
        # the hour it was thrown is ours; the engine's own flight time from that hour has to give the tape's `due`
        (x, y), (a, b) = pos(s["rock"], s["t0"]), pos(ring, s["t0"])
        gap = abs(math.atan2(x * b - y * a, x * a + y * b)) / math.pi
        assert s["due"] - s["t0"] == pytest.approx((lo + (hi - lo) * gap) * 3600, abs=30)


def test_the_teleprinter_has_words_for_every_event():
    """An event the engine can emit must not reach the spectator as raw JSON."""
    src = "".join(p.read_text() for p in (V5 / "src" / "sn5").glob("*.py"))
    kinds = set(re.findall(r'\bemit\(\s*"(\w+)"', src))
    page = (CONSOLE / "index.html").read_text()
    say = page[page.index("const SAY={"):page.index("let lastTTY")]
    assert {"fought", "rig_out"} <= kinds and not {k for k in kinds if f"{k}:e=>" not in say}


@pytest.mark.parametrize("stem, probe, hive, arm", [
    (BROKE, "a Sonnet mind", "a Sonnet mind", "round 28"),
    ("460-league-seed512-race-opus-v-haiku", "an Opus mind", "a Haiku mind", "holiday league"),
    ("351-bucket-chord-seed59-race-probe-rill-vs-hive-the-limb", "RILL, a colony seat", "THE-LIMB, a colony seat", "a bucket match"),
    ("350-bucket-m1-race-probe-sonnet-vs-hive-haiku", "a Sonnet mind", "a Haiku mind", "bucket match 1")])
def test_who_sat_where(stem, probe, hive, arm):
    assert build_data.seat_words(stem) == {"seat_labels": {"P": probe, "H": hive}, "arm": arm}


def test_every_tape_is_on_one_shelf_and_every_shelf_links_to_the_others():
    data, shelved = CONSOLE / "data", []
    for here, s in build_data.SHELVES.items():
        ids = [x["id"] for x in json.loads((data / s["index"]).read_text())]
        assert ids and all(build_data.shelf(Path(f"{i}.json")) == here for i in ids)
        shelved += ids
        card = json.loads((data / s["card"]).read_text())
        assert card == build_data.shelf_card(here)  # moved a cut or an address? rerun build_data.py
        assert [o["url"] for o in card["others"]] == [o["url"] for k, o in build_data.SHELVES.items() if k != here]
    assert all(s["url"].startswith("https://claude.ai/artifact/") for s in build_data.SHELVES.values())
    assert sorted(shelved) == sorted(p.stem for p in [*build_data.TAPES.glob("*.json"), *build_data.TAPES.glob("long/*.json")])


def test_the_publish_parts_carry_a_whole_shelf_and_drop_only_what_others_hold(tmp_path):
    for here, s in build_data.SHELVES.items():
        parts = publish_map.parts(here, build_data.SHELVES, drop=True, into=tmp_path / here)
        files = {f["as"]: Path(f["path"]) for p in parts for f in p["files"]}
        gone = {x for p in parts for x in p["remove"]}
        ids = [x["id"] for x in json.loads(files["data/index.json"].read_text())]
        assert all(f"data/{i}{t}" in files for i in ids for t in (".json", ".jsonl.gz.b64"))
        assert all(f.exists() for f in files.values()) and gone and not gone & files.keys()
        assert all(len(p["files"]) <= 256 and sum(Path(f["path"]).stat().st_size for f in p["files"]) < 64e6 for p in parts)
        assert f"<title>{s['title']}</title>" in files["index.html"].read_text()
        assert set(re.findall(r'<script src="([^"]+)">', files["index.html"].read_text())) <= files.keys()


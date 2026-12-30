"""The console's fog (v5/console/fog.js): sightings read back out of a stream's own frames.

{state:intensity|squinting[0.6]|}
The frames keep twelve entries a book and only each entry's latest hour. The console must still get every
sighting the exact cut has (v5/fog/build_fog.py), from the same spot, and read strengths the same way.
"""

import base64
import gzip
import importlib.util
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

V5 = Path(__file__).resolve().parents[1]
CONSOLE, FOG = V5 / "console", V5 / "fog"
TAPE = "312-arbor-match9-seed16489783-race-fennec-vs-bard"
_spec = importlib.util.spec_from_file_location("build_fog_c", FOG / "build_fog.py")
bf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bf)

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs node")


def node(code, *args, stdin=""):
    head = "require(process.argv[1]); require(process.argv[2]);\n"
    r = subprocess.run(["node", "-e", head + code, str(CONSOLE / "splat.js"), str(CONSOLE / "fog.js"), *args],
                       input=stdin, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


HARVEST = """
const L = require('fs').readFileSync(0, 'utf8').split('\\n').filter(Boolean).map(JSON.parse);
const sys = L.find(l => l.type === 'system'), FR = L.filter(l => l.type === 'frame');
const rail = { [sys.station.id]: sys.station.rail, NEST: sys.hive && sys.hive.nest.rail };
for (const r of sys.rocks) rail[r.id] = r.rail;
const pos = (id, t) => {
  if (rail[id]) { const r = rail[id], a = r.phase0 + r.n * t; return [r.radius * Math.cos(a), r.radius * Math.sin(a)]; }
  const f = FR.find(f => f.t >= t), s = f && f.ships.find(s => s.id === id);
  return s && (rail[s.at] ? pos(s.at, t) : [s.x, s.y]);
};
console.log(JSON.stringify(Fog.harvest(FR, sys.station.id, pos).map(({ e, ...s }) => s)));
"""


def key(s):
    return s["side"], s["kind"], s["id"], s["h"], s.get("bearing"), s.get("at")


def test_the_console_reads_back_every_sighting_of_the_exact_cut():
    text = gzip.decompress(base64.b64decode((CONSOLE / "data" / f"{TAPE}.jsonl.gz.b64").read_text())).decode()
    got = {key(s): s for s in node(HARVEST, stdin=text)}
    want = {key(s): s for s in json.loads((FOG / "data" / f"{TAPE}.json").read_text())["sights"]}
    assert got.keys() == want.keys()
    for k, s in want.items():
        if "from" in s:
            assert math.dist(got[k]["from"], s["from"]) < 0.1, k
            assert got[k]["lo"] == pytest.approx(s["lo"], abs=0.011) and got[k]["hi"] == pytest.approx(s["hi"], abs=0.011), k


def test_strengths_read_as_the_engine_means_them():
    from sn5 import cfg, senses, signals

    got = node("console.log(JSON.stringify(['heat','kin'].map(k => ['faint','bright','blinding'].map(s => Fog.band(k, s)))))")
    for lo_hi, strength in zip(got[0], ("faint", "bright", "blinding")):
        assert lo_hi == pytest.approx(bf.hive_band(strength), abs=0.011)
    tug = signals.waste_heat_w(senses.TUG_THRUST, cfg.TUG["ve"], cfg.TUG["eff"])
    for (lo, hi), strength in zip(got[1], ("faint", "bright", "blinding")):
        assert senses._strength(signals.flux(tug, (lo + hi) / 2 * 1e6)) == strength


def test_glows_rigs_and_kin():
    """Tape 312 has none: a rig and a glow name their rock, and one steady heat stays one contact as its bearing turns."""
    felt = [{"kind": "rig", "site": "M-02", "rock": "M-02", "bearing": None, "strength": None, "first_h": 1, "last_h": 1},
            {"kind": "glow", "site": "M-02", "rock": "M-05", "bearing": "ahead", "strength": "faint", "first_h": 1, "last_h": 1},
            {"kind": "kin", "site": "M-02", "bearing": "ahead", "strength": "faint", "first_h": 1, "last_h": 1}]
    turned = [felt[0] | {"last_h": 2}, felt[2] | {"last_h": 2, "bearing": "outward"}]
    frames = [{"fog": {"P": [], "H": h}} for h in (felt, felt, turned)] + [{}]
    got = node("const S = Fog.harvest(JSON.parse(process.argv[3]), 'RING', () => [1.1e8, 0]);"
               "console.log(JSON.stringify([S.length, S.filter(s => s.at).map(s => s.at), Splat.live(S, 'H', 2).map(s => [s.id, s.h])]))",
               json.dumps(frames))
    assert got[0] == 5 and got[1] == ["M-02", "M-05", "M-02"]
    assert sorted(got[2]) == [["glow M-05", 1], ["kin M-02", 2], ["rig M-02", 2]]


def test_paint_is_finite_and_leaves_the_giant_alone():
    got = node("""
const s = { h: 0, side: 'P', id: 'X1', kind: 'burn', from: [110, 0], bearing: 'ahead', lo: 5, hi: 60, src: [] };
const D = Fog.ink([s], 6, 0.0379, 60.268, () => null), n = 100, px = new Uint8ClampedArray(n * n * 4);
Fog.paint(D, px, n, n, [-150, 150, 3, 0, 0, -3], [95, 212, 232], 60.268, 1);
let lit = 0, inside = 0;
for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) if (px[4 * (j * n + i) + 3] > 20) { lit++; if (Math.hypot(-150 + 3 * i, 150 - 3 * j) < 58) inside++; }
console.log(JSON.stringify([D.every(Number.isFinite), lit, inside]));""")
    assert got[0] and got[1] > 100 and got[2] == 0


def test_the_console_and_the_fog_page_share_one_belief_model():
    assert (CONSOLE / "splat.js").read_bytes() == (FOG / "splat.js").read_bytes()

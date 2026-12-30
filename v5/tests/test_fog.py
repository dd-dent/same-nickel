"""The fog page's cut (v5/fog/build_fog.py) and its belief model (v5/fog/splat.js).

{state:intensity|guarding[0.7]|}
The data is a pure function of the tape, listening leaves the engine as it was, every probe
sighting holds the truth, and the splats are finite, on the map and never inside the giant.
"""

import importlib.util
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

from sn5 import senses

FOG = Path(__file__).resolve().parents[1] / "fog"
_spec = importlib.util.spec_from_file_location("build_fog", FOG / "build_fog.py")
bf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bf)
DATA = {m["tape"]: json.loads((FOG / "data" / f"{m['tape']}.json").read_text()) for m in bf.MATCHES}


@pytest.mark.parametrize("tape", [m["tape"] for m in bf.MATCHES])
def test_committed_data_is_what_the_cut_makes(tape, tmp_path):
    before = senses.sense
    bf.main([tape.split("-")[0]], out=tmp_path)
    assert senses.sense is before
    for p in tmp_path.iterdir():
        assert p.read_bytes() == (FOG / "data" / p.name).read_bytes(), f"{p.name} is stale: rerun fog/build_fog.py"


def test_no_stray_data_files():
    assert {p.name for p in (FOG / "data").iterdir()} == {"index.json"} | {f"{t}.json" for t in DATA}


def _bin(s, p):
    return senses.bearing(*s["from"], *p)


def test_a_probe_sighting_always_holds_the_truth():
    for d in DATA.values():
        for s in d["sights"]:
            if s["kind"] != "burn":
                continue
            r = math.dist(s["from"], s["true"][0])
            assert s["lo"] - 0.1 <= r <= s["hi"] + 0.1
            assert r < 0.5 or _bin(s, s["true"][0]) == s["bearing"]


def test_every_heat_has_its_own_torches_behind_it():
    """The distance is the page's reading. The word keeps a run's brightest hour, so it may say
    nearer than the truth, never farther. A torch is behind one feeling an hour, never two."""
    for d in DATA.values():
        credited = set()
        for s in d["sights"]:
            if s["kind"] == "heat":
                assert s["src"] and len(s["src"]) == len(s["true"])
                assert min(math.dist(s["from"], p) for p in s["true"]) >= s["lo"] - 0.1
                assert not credited & {(s["h"], i) for i in s["src"]}
                credited |= {(s["h"], i) for i in s["src"]}


def test_the_cut_refuses_what_the_page_cannot_draw():
    tape = next((FOG.parent / "tapes").glob("499-*.json"))  # rules 5.28, with a rig in it
    before = senses.sense
    with pytest.raises(ValueError, match="can't draw"):
        bf.cut(json.loads(tape.read_text()))
    assert senses.sense is before


JS = """
require(process.argv[1]); const fs = require('fs'), S = Splat;
for (const f of process.argv.slice(2)) {
  const d = JSON.parse(fs.readFileSync(f));
  for (const s of d.sights) {
    if (S.pinned(s)) { if (!d.rails[s.at]) throw Error('no rail ' + s.at); continue; }
    const g = S.grains(s, d.R);
    if (!g.length) throw Error('no grains: ' + JSON.stringify(s));
    if (JSON.stringify(g) !== JSON.stringify(S.grains(s, d.R))) throw Error('not deterministic');
    for (const p of g) if (!(p.r >= d.R && p.r <= S.RMAX && p.s > 0)) throw Error('off the map');
    if (s.kind === 'burn') { // the cloud itself covers the truth, not just the noted band
      const [x, y] = s.true[0], q = g.some(p => Math.hypot(x - p.r * Math.cos(p.th), y - p.r * Math.sin(p.th)) < 2.5 * p.s + 0.5);
      if (!q) throw Error('truth outside the cloud: ' + JSON.stringify(s));
    }
    const a0 = S.aged(s, g, 0, d.GM), a1 = S.aged(s, g, S.keep(s) / 2, d.GM);
    a0.forEach((p, i) => { if (![...p, ...a1[i]].every(Number.isFinite) || a1[i][2] < p[2] || a1[i][3] < p[3]) throw Error('a smear got surer by waiting'); });
  }
  for (const h of [0, 50, 100, 1e4]) for (const side of ['P', 'H'])
    for (const s of S.live(d.sights, side, h)) if (s.h > h || h - s.h >= S.keep(s)) throw Error('from the future, or stale');
}
// same ink however wide: a drop well inside the grid sums to its weight
for (const [sr, sa] of [[1.2, 1.2], [5, 9], [10, 30]]) {
  const D = new Float32Array(S.NR * S.NT); S.drop(D, 100, 1, sr, sa, 1); let q = 0;
  for (let i = 0; i < S.NR; i++) for (let j = 0; j < S.NT; j++) q += D[i * S.NT + j] * (S.R0 + i) * 2 * Math.PI / S.NT;
  if (Math.abs(q - 1) > 0.05) throw Error('ink ' + q);
}
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
def test_splats_are_sound():
    r = subprocess.run(["node", "-e", JS, str(FOG / "splat.js"), *(str(FOG / "data" / f"{t}.json") for t in DATA)],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr

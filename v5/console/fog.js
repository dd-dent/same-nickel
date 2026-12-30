// The console's fog: from the stream's fog books to sightings, and from sightings to an image.
// The belief model itself is splat.js (the fog page's file, v5/fog/splat.js); this file only feeds it and paints it.
// Lengths Mm, times hours, angles radians. test_console_fog.py runs harvest() in node against the exact cut.
(function (g) {
  const S = g.Splat, TAU = Math.PI * 2;
  // The hive feels a strength, never a range. If the heat was one drone's torch (4.2 GW of plume light), or for `kin`
  // one slag tug's driver (4.4 MW of waste heat), the strength says how far off it was. The page's reading, not the hive's.
  const FLUX = { faint: [1e-9, 1e-7], bright: [1e-7, 1e-5], blinding: [1e-5, Infinity] }, POWER = { heat: 4.2e9, kin: 4444450 };
  const band = (kind, strength) => FLUX[strength].map(f => Math.sqrt(POWER[kind] / (4 * Math.PI * f)) / 1e6).reverse();

  // One sighting for each hour a book's entry was renewed. A frame carries the last twelve entries of each book, each
  // with only its latest hour, so the older hours come from the older frames. `pos(id, t)` is where a body was, in metres.
  function harvest(frames, ring, pos) {
    const seen = new Set(), out = [];
    const add = (s, frm, e) => {
      const k = `${s.side}|${s.id}|${s.h}|${frm}|${e.bearing}`;
      if (seen.has(k)) return;
      seen.add(k);
      if (!s.at) {
        const p = pos(frm, s.h * 3600);
        if (!p || !S.BINS.includes(e.bearing)) return;
        s.from = [p[0] / 1e6, p[1] / 1e6]; s.bearing = e.bearing;
      }
      out.push(s);
    };
    for (const f of frames) {
      if (!f.fog) continue;
      for (const c of f.fog.P || []) {
        const s = { h: +c.last_h, side: 'P', id: c.label, kind: c.kind, frm: c.frm, src: [].concat(c.src || []), e: { ...c } };
        if (c.kind === 'touch') s.at = c.at; else { s.lo = +c.lo_mm; s.hi = +c.hi_mm; }
        add(s, c.frm === 'telescope' ? ring : c.frm, c);
      }
      for (const e of f.fog.H || []) {
        const far = e.kind === 'heat' || e.kind === 'kin', at = far ? null : e.rock || e.site;
        const s = { h: +e.last_h, side: 'H', id: `${e.kind} ${at || e.site}${e.kind === 'heat' ? ' ' + e.bearing : ''}`, kind: e.kind, frm: e.site, src: [], e: { ...e } };
        if (far) { if (!FLUX[e.strength]) continue; [s.lo, s.hi] = band(e.kind, e.strength); } else s.at = at;
        add(s, e.site, e);
      }
    }
    return out.sort((a, b) => a.h - b.h);
  }

  // the ink of the live sightings on splat.js's polar grid. `rail(id)` is [radius, angle] of a rock at hour h
  const G = new WeakMap(), grid = new Float32Array(S.NR * S.NT);
  const grains = (s, R) => { let q = G.get(s); if (!q) G.set(s, q = S.grains(s, R)); return q; };
  function ink(live, h, GM, R, rail) {
    grid.fill(0);
    for (const s of live) {
      const age = h - s.h, w = 1 - age / S.keep(s);
      if (S.pinned(s)) { const r = rail(s.at); if (r) S.drop(grid, r[0], r[1], 1.4, 1.4, w); continue; }
      const a = S.aged(s, grains(s, R), age, GM);
      for (const [r, th, sr, sa] of a) S.drop(grid, r, th, sr, sa, w / a.length);
    }
    return grid;
  }
  const middle = (s, h, GM, R) => { const q = grains(s, R); if (!q.length) return null; const c = S.centre(S.aged(s, q, h - s.h, GM)); return [c[0] * Math.cos(c[1]), c[0] * Math.sin(c[1])]; };

  // Paint the grid into an RGBA buffer of w x h pixels. The map from pixel to ring plane is affine: [x0, y0] at the first
  // pixel, plus [ax, ay] a column and [bx, by] a row, in Mm. The tone is the fog page's: a log of ink, white-hot at the top.
  // The last 8 Mm fade out, so the edge of the grid doesn't read as an edge of the ants' world.
  const KK = 2e4, VM = Math.log1p(0.11 * KK);
  function paint(D, px, w, h, m, col, R, fade) {
    const { NR, NT, R0 } = S, [x0, y0, ax, ay, bx, by] = m;
    for (let j = 0, o = 0; j < h; j++) for (let i = 0; i < w; i++, o += 4) {
      const x = x0 + i * ax + j * bx, y = y0 + i * ay + j * by, r = Math.sqrt(x * x + y * y), u = r - R0;
      px[o + 3] = 0;
      if (r < R - 1 || u < 0 || u >= NR - 1) continue;
      const v = (Math.atan2(y, x) / TAU + 1) % 1 * NT, i0 = u | 0, j0 = (v | 0) % NT, j1 = (j0 + 1) % NT, fu = u - i0, fv = v - (v | 0);
      const a = i0 * NT, b = a + NT, d = (D[a + j0] * (1 - fv) + D[a + j1] * fv) * (1 - fu) + (D[b + j0] * (1 - fv) + D[b + j1] * fv) * fu;
      if (d < 1e-7) continue;
      const l = Math.min(1, Math.log1p(d * KK) / VM), hot = Math.max(0, l - 0.45) / 0.55 * 0.8;
      px[o] = col[0] + (255 - col[0]) * hot; px[o + 1] = col[1] + (255 - col[1]) * hot; px[o + 2] = col[2] + (255 - col[2]) * hot;
      px[o + 3] = 255 * fade * Math.min(1, (NR - 1 - u) / 8) * Math.min(1, Math.pow(l, 0.85) * 1.15);
    }
  }

  g.Fog = { harvest, band, ink, middle, paint };
})(typeof window === 'undefined' ? globalThis : window);

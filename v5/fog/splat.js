// The belief model: one sighting in, a cloud of soft blobs out. Pure functions, no page, no clock,
// no Math.random: the same sighting at the same hour always gives the same cloud.
// Angles are radians counterclockwise, lengths Mm, times hours. test_fog.py runs this file in node.
(function (g) {
  const RMAX = 150, NR = 100, R0 = 50, NT = 360, NA = 8, NB = 20;
  const TAU = Math.PI * 2, BINS = ['ahead', 'ahead-outward', 'outward', 'behind-outward', 'behind', 'behind-giantward', 'giantward', 'ahead-giantward'];
  // how fast each kind of thing may leave the spot, km/s, and how long the page keeps the smear, h
  const KIND = {
    burn: { v: 0.25, keep: 24, coast: true },   // ants: pushed once, then they fall round the giant like the rocks do
    kin: { v: 0.25, keep: 24, coast: true },
    heat: { v: 15, keep: 4, coast: false },     // a torch: 15 km/s is an ordinary cruise for one
  };
  const PIN = { P: 24, H: 4 };                  // touches and glows sit on a named rock
  const mod = (a, n) => ((a % n) + n) % n;
  const omega = (GM, r) => Math.sqrt(GM / (r * r * r)) * 3600; // rad/h on a circular orbit; GM in Mm^3/s^2

  function clear(sx, sy, tx, ty, R) { // the giant is in the way, or not (signals.line_clear)
    const dx = tx - sx, dy = ty - sy, dd = dx * dx + dy * dy;
    const u = dd ? Math.min(1, Math.max(0, -(sx * dx + sy * dy) / dd)) : 0;
    return Math.hypot(sx + u * dx, sy + u * dy) >= R;
  }

  // A sighting's grains at the hour it was made: spread evenly over its 45 degree bearing and evenly in the
  // logarithm of its range band, minus whatever is inside or behind the giant, or off the map.
  function grains(s, R) {
    const [sx, sy] = s.from, r = Math.hypot(sx, sy), ox = sx / r, oy = sy / r;
    const mid = BINS.indexOf(s.bearing) * Math.PI / 4;
    const lo = Math.max(s.lo, 0.3), hi = Math.max(Math.min(s.hi, 2 * RMAX), lo * 1.5), L = Math.log(hi / lo), out = [];
    for (let i = 0; i < NA; i++) for (let j = 0; j < NB; j++) {
      const a = mid + ((i + 0.5) / NA - 0.5) * Math.PI / 4, d = lo * Math.exp((j + 0.5) / NB * L);
      const p = Math.cos(a) * d, q = Math.sin(a) * d;           // along prograde, along outward
      const x = sx - oy * p + ox * q, y = sy + ox * p + oy * q, rr = Math.hypot(x, y);
      if (rr < R || rr > RMAX || !clear(sx, sy, x, y, R)) continue;
      out.push({ r: rr, th: Math.atan2(y, x), s: Math.max(0.9, 0.6 * d * Math.max(Math.PI / 4 / NA, L / NB)) });
    }
    return out;
  }

  const pinned = s => !!s.at;
  const keep = s => pinned(s) ? PIN[s.side] : KIND[s.kind].keep;

  // where the grains are `age` hours later, and how wide: [r, theta, sigma_r, sigma_along] each
  function aged(s, gs, age, GM) {
    const k = KIND[s.kind], v = k.v * 3.6; // Mm per hour
    return gs.map(g => {
      const w = omega(GM, g.r);
      const gr = k.coast ? Math.min(v * age, 2 * v / w) : v * age, ga = (k.coast ? 3 : 1) * v * age;
      return [g.r, g.th + w * age, Math.hypot(g.s, gr), Math.hypot(g.s, ga)];
    });
  }

  // the last sighting of each contact still on the page at hour t
  function live(sights, side, t) {
    const last = new Map();
    for (const s of sights) { if (s.h > t) break; if (s.side === side) last.set(s.id, s); }
    return [...last.values()].filter(s => t - s.h < keep(s));
  }

  // add one splat to a polar grid of ink per square Mm; every sighting brings the same ink, however wide it is
  function drop(D, r, th, sr, sa, w) {
    const i0 = Math.max(0, Math.floor(r - 3 * sr - R0)), i1 = Math.min(NR - 1, Math.ceil(r + 3 * sr - R0)), dt = TAU / NT;
    const st = Math.min(sa / r, 1.2), n = Math.min(NT / 2 - 1, Math.ceil(3 * st / dt)), c = mod(th, TAU) / dt, c0 = Math.round(c);
    const amp = w / (TAU * sr * st * r), row = new Float32Array(2 * n + 1);
    for (let j = -n; j <= n; j++) { const u = (c0 + j - c) * dt / st; row[j + n] = Math.exp(-u * u / 2); }
    for (let i = i0; i <= i1; i++) {
      const u = (R0 + i - r) / sr, a = amp * Math.exp(-u * u / 2), b = i * NT;
      for (let j = -n; j <= n; j++) D[b + mod(c0 + j, NT)] += a * row[j + n];
    }
  }

  function centre(ps) { // the grain nearest the middle, so the mark always sits on the smear, never on the giant
    let c = 0, s = 0, r = 0;
    for (const p of ps) { c += Math.cos(p[1]); s += Math.sin(p[1]); r += p[0]; }
    const R = r / ps.length, a = Math.atan2(s, c), far = p => (p[0] - R) ** 2 + (2 * R * Math.sin((p[1] - a) / 2)) ** 2;
    return ps.reduce((best, p) => far(p) < far(best) ? p : best);
  }

  g.Splat = { RMAX, NR, R0, NT, KIND, PIN, BINS, omega, clear, grains, aged, live, keep, pinned, drop, centre };
})(typeof window === 'undefined' ? globalThis : window);

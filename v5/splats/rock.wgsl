// The rock is one function of place and hour: what `solid` says is negative is rock. Splats, shadows, ants' footing
// and the saw cuts all ask it, so they can't disagree. There is no mesh and nothing is sorted: each frame the GPU
// halves cells that the surface passes through until one is about a pixel or two wide, and leaves a splat in it.
//
// The way of working (one density field, cells refined on demand, nearest splat wins and then a filter blends the
// neighbours) is learned from mote.gs by 3merillon, MIT, https://github.com/3merillon/mote. No code of it is used.

struct U {
  vp: mat4x4f,
  eye: vec4f,      // w: pixels per metre at one metre
  right: vec4f,    // w: tangent of half the width
  up: vec4f,       // w: tangent of half the height
  fwd: vec4f,      // w: near
  sun: vec4f,      // w: 1 in sunlight, 0 in the giant's shadow
  sat: vec4f,      // w: sine of the giant's angular radius
  now: vec4f,      // hour, seconds on the wall, pixels a cell may cover, headlamp
  rig: vec4f,      // x of the finished face, x of the slice under the wire, z of the wire, 0 none 1 up 2 wreck
  bowl: vec4f,     // the middle of the face the hive eats, how far round it the rock is chewed
  door: vec4f,     // the mouth of its tunnel, on another side
  dug: vec4f,      // metres of gallery, cuts done, cut whose block is leaving or -1, splat size
  leave: vec4f,    // how far that block has gone
  kerf: vec4f,     // plane being sawn
  kerfq: vec4f,    // way the saw goes, how far it got (w < -90: no saw)
  drone: vec4f,    // where, w: 0 not here
  droned: vec4f,   // which way it faces
  foot: vec4f,     // rig's foot, w: rig mirror turn
  footn: vec4f,
  size: vec4f,     // radii of the ellipsoid, scale
  count: vec4f,    // waves, flats, dents, segments
  share: vec4f,    // olivine by volume, workers, soldiers at the camp, soldiers at a fight
  fight: vec4f,    // where the fight is, w: 1 while it lasts
  waves: array<vec4f, 12>,
  flats: array<vec4f, 6>,
  dents: array<vec4f, 16>,
  cuts: array<vec4f, 16>,
  segs: array<vec4f, 48>,   // start+radius, end+metres before it, length
}
@group(0) @binding(0) var<uniform> u: U;

const SKIN = 0u; const SAWN = 1u; const SLICED = 2u; const DUG = 3u; const CHEWED = 4u; const STEEL = 5u; const FILM = 6u; const TANK = 7u; const WIRE = 8u;
struct Hit { d: f32, id: u32 }

// -- noise
fn pcg3(v0: vec3u) -> vec3u {
  var v = v0 * 1664525u + 1013904223u;
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  v ^= v >> vec3u(16u);
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  return v;
}
fn rnd3(p: vec3i) -> vec3f { return vec3f(pcg3(bitcast<vec3u>(p + 40000))) / 4294967295.0; }
fn noise(p: vec3f) -> f32 {
  let i = vec3i(floor(p)); let f = fract(p);
  let w = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  var s = 0.0;
  for (var k = 0; k < 8; k++) {
    let o = vec3i(k & 1, (k >> 1) & 1, k >> 2);
    let g = rnd3(i + o) * 2.0 - 1.0;
    let t = mix(1.0 - w, w, vec3f(o));
    s += dot(g, f - vec3f(o)) * t.x * t.y * t.z;
  }
  return s * 1.2;
}
struct Cell { id: vec3f, near: f32, edge: f32 }
fn crystals(p: vec3f) -> Cell {
  let i = vec3i(floor(p)); let f = fract(p);
  var a = 9.0; var b = 9.0; var id = vec3f(0.0);
  for (var k = 0; k < 27; k++) {
    let o = vec3i(k % 3, (k / 3) % 3, k / 9) - 1;
    let r = rnd3(i + o);
    let v = vec3f(o) + 0.15 + 0.7 * r - f;
    let d = dot(v, v);
    if (d < a) { b = a; a = d; id = fract(r * vec3f(17.3, 31.7, 23.1) + r.yzx); } else if (d < b) { b = d; }
  }
  return Cell(id, sqrt(a), sqrt(b) - sqrt(a));
}

// -- the rock as it was found: the same sums as `base` in build.py
fn smax(a: f32, b: f32, k: f32) -> f32 { let h = max(k - abs(a - b), 0.0) / k; return max(a, b) + h * h * k * 0.25; }
fn smin(a: f32, b: f32, k: f32) -> f32 { return -smax(-a, -b, k); }
fn base(p0: vec3f) -> f32 {
  let p = p0 / u.size.w;
  let r = u.size.xyz;
  let q = p / r; let k0 = length(q);
  var d = k0 * (k0 - 1.0) / max(length(q / r), 1e-6);
  if (d > 3.0) { return d * u.size.w * 0.8; }
  for (var i = 0u; i < u32(u.count.x); i++) { let w = u.waves[2u * i]; d += u.waves[2u * i + 1u].x * sin(dot(p, w.xyz) + w.w); }
  for (var i = 0u; i < u32(u.count.y); i++) { d = smax(d, dot(p, u.flats[i].xyz) - u.flats[i].w, 0.7); }
  for (var i = 0u; i < u32(u.count.z); i++) { d = smax(d, u.dents[i].w - length(p - u.dents[i].xyz), 0.35); }
  return d * u.size.w;
}
// Roughness of the skin. `h` is the cell that asks: waves too short for it are left out.
fn rough(p: vec3f, h: f32) -> f32 {
  var s = 0.0; var wl = 2.6;
  for (var i = 0; i < 8; i++) {
    if (wl < 2.5 * h) { break; }
    let n = noise(p / wl + f32(i) * 7.7);
    s += wl * select(0.075 * n, 0.085 * (0.28 - abs(n)), i % 2 == 1);
    wl *= 0.47;
  }
  return s;
}
fn bites(p: vec3f, h: f32) -> f32 {
  var s = 0.09 * noise(p * 2.1);
  if (h < 0.09) { s += 0.055 * (0.5 - crystals(p * 5.5).near); }
  if (h < 0.02) { s += 0.008 * noise(p * 31.0); }
  return s;
}
fn gallery(p: vec3f) -> f32 {
  var d = 99.0;
  for (var i = 0u; i < u32(u.count.w); i++) {
    let a = u.segs[3u * i]; let b = u.segs[3u * i + 1u]; let ln = u.segs[3u * i + 2u].x;
    if (u.dug.x <= b.w) { break; }
    let ab = b.xyz - a.xyz;
    let t = clamp(dot(p - a.xyz, ab) / (ln * ln), 0.0, min(1.0, (u.dug.x - b.w) / ln));
    d = smin(d, length(p - a.xyz - ab * t) - a.w, 0.12);
  }
  return d;
}
fn rock(p: vec3f, h: f32, cuts: u32) -> Hit {
  var r = Hit(base(p), SKIN);
  if (r.d > 1.5) { return r; }
  if (h < 0.9 && abs(r.d) < 0.7) { r.d += rough(p, h); }
  if (u.rig.x < 90.0) {
    let face = max(p.x - u.rig.x, min(p.x - u.rig.y, p.z - u.rig.z));
    if (face > r.d) { r = Hit(face, SLICED); }
  }
  for (var i = 0u; i < cuts; i++) {
    let c = dot(p, u.cuts[i].xyz) - u.cuts[i].w;
    if (c > r.d) { r = Hit(c, SAWN); }
  }
  let away = length(p - u.bowl.xyz);
  if (u.bowl.w > 0.0 && away < u.bowl.w + 1.7) {
    let c = u.bowl.w - away + select(0.0, 2.0 * bites(p, h), h < 0.5);
    if (c > r.d) { r = Hit(c, CHEWED); }
  }
  if (u.dug.x > 0.0 && length(p - u.door.xyz) < 7.5) {
    let g = gallery(p);
    if (g < 1.7) {      // a metre-wide cell this far off may still hold some wall
      let c = -(g + select(0.0, bites(p, h), h < 0.5));
      if (c > r.d) { r = Hit(c, DUG); }
    }
  }
  if (u.kerfq.w > -90.0) {
    let k = max(abs(dot(p, u.kerf.xyz) - u.kerf.w) - 0.035, dot(p, u.kerfq.xyz) - u.kerfq.w);
    if (-k > r.d) { r = Hit(-k, SAWN); }
  }
  return r;
}

// -- machines, in the same field
fn capsule(p: vec3f, a: vec3f, b: vec3f, r: f32) -> f32 { let ab = b - a; let t = clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0); return length(p - a - ab * t) - r; }
fn box(p: vec3f, b: vec3f, r: f32) -> f32 { let q = abs(p) - b + r; return length(max(q, vec3f(0.0))) + min(max(q.x, max(q.y, q.z)), 0.0) - r; }
fn near(a: Hit, d: f32, id: u32) -> Hit { if (d < a.d) { return Hit(d, id); } return a; }
fn rigged(pw: vec3f, h: f32) -> Hit {
  let thin = max(0.022, 0.6 * min(h, 0.12));      // a wire no thinner than the cell that looks for it, or it falls between cells
  var out = Hit(99.0, STEEL);
  let state = u.rig.w;
  if (state < 0.5) { return out; }
  let far = length(pw - u.foot.xyz - u.footn.xyz * 2.0);
  let up = u.footn.xyz;
  let ex = normalize(vec3f(1.0, 0.0, 0.0) - up * up.x); let ey = cross(up, ex);
  if (far < 6.0) {
    let v = pw - u.foot.xyz;
    var p = vec3f(dot(v, ex), dot(v, ey), dot(v, up));
    if (state > 1.5) { let c = 0.76; let s = 0.65; p = vec3f(c * p.x - s * (p.z - 0.2), p.y, s * p.x + c * (p.z - 0.2) + 0.55); }
    var q = p; q.y = abs(q.y);
    out = near(out, capsule(q, vec3f(-0.15, 0.25, 1.5), vec3f(-1.0, 1.05, -0.25), 0.075), STEEL);
    out = near(out, capsule(q, vec3f(0.25, 0.25, 1.5), vec3f(1.05, 0.75, -0.25), 0.075), STEEL);
    out = near(out, box(p - vec3f(0.0, 0.0, 1.75), vec3f(0.62, 0.5, 0.38), 0.06), TANK);
    out = near(out, max(box(p - vec3f(-0.75, 0.0, 1.7), vec3f(0.3, 0.32, 0.25), 0.04), -box(p - vec3f(-0.9, 0.0, 1.7), vec3f(0.3, 0.24, 0.17), 0.02)), STEEL);
    out = near(out, max(length(p.xz - vec2f(0.0, 1.32)) - 0.16, abs(p.y) - 2.3), STEEL);        // the driver, slinging along the rail
    out = near(out, max(length(p.xz - vec2f(0.0, 1.32)) - 0.27, abs(abs(p.y) % 0.5 - 0.25) - 0.05 + max(0.0, abs(p.y) - 2.2) * 9.0), TANK);
    out = near(out, capsule(p, vec3f(0.0, 0.0, 2.0), vec3f(0.0, 0.0, 3.35), 0.07), STEEL);
    // the film mirror turns with the sun
    let sl = vec3f(dot(u.sun.xyz, ex), dot(u.sun.xyz, ey), dot(u.sun.xyz, up));
    let m = p - vec3f(0.0, 0.0, 3.5); let ax = dot(m, sl); let rad = length(m - sl * ax);
    let torn = select(0.0, 0.5 * noise(p * 1.7), state > 1.5);
    out = near(out, max(abs(ax - 0.10 * rad * rad + 0.05) - 0.018, rad - 1.7 + torn), FILM);
    out = near(out, length(vec2f(rad - 1.7, ax - 0.24)) - 0.035 + torn, STEEL);
  } else { out.d = far - 5.4; }
  if (state < 1.5) {   // the wire saw: a boom out over the edge, two lines down, one wire across
    let x = u.rig.y; let a = u.foot.xyz + up * 1.9; let tip = vec3f(x, 0.0, 8.6);
    out = near(out, capsule(pw, a, tip, 0.06), STEEL);
    let q = vec3f(pw.x, abs(pw.y), pw.z);
    out = near(out, capsule(q, vec3f(x, 0.0, 8.6), vec3f(x, 8.2, 8.6), max(0.045, thin)), STEEL);
    out = near(out, capsule(q, vec3f(x, 8.2, 8.6), vec3f(x, 8.2, u.rig.z), thin), WIRE);
    out = near(out, capsule(q, vec3f(x, 0.0, u.rig.z), vec3f(x, 8.2, u.rig.z), thin), WIRE);
    out = near(out, length(q - vec3f(x, 8.2, 8.6)) - 0.13, TANK);
  }
  return out;
}
fn droned(pw: vec3f) -> Hit {
  var out = Hit(99.0, TANK);
  if (u.drone.w < 0.5) { return out; }
  let v = pw - u.drone.xyz; let far = length(v);
  if (far > 5.0) { out.d = far - 4.2; return out; }
  let ez = u.droned.xyz; let ex = normalize(cross(ez, vec3f(0.31, 0.2, 0.93))); let ey = cross(ez, ex);
  let p = vec3f(dot(v, ex), dot(v, ey), dot(v, ez));
  var q = p; q = vec3f(abs(q.xy), q.z);
  if (q.y > q.x) { q = q.yxz; }
  out = near(out, box(p - vec3f(0.0, 0.0, 0.5), vec3f(0.55, 0.55, 0.45), 0.12), TANK);
  out = near(out, length(q - vec3f(1.02, 0.0, 1.55)) - 0.62, TANK);
  out = near(out, max(length(p.xy) - 0.14, abs(p.z - 1.6) - 1.3), STEEL);
  out = near(out, max(abs(length(p.xy) - 0.18 - 0.42 * clamp((p.z - 2.7) / 0.9, 0.0, 1.0)) - 0.03, abs(p.z - 3.15) - 0.45), STEEL);
  out = near(out, capsule(q, vec3f(0.5, 0.0, 0.35), vec3f(1.55, 0.0, 0.1), 0.06), STEEL);
  out = near(out, capsule(q, vec3f(1.55, 0.0, 0.1), vec3f(1.35, 0.0, -0.95), 0.05), STEEL);
  return out;
}
fn solid(p: vec3f, h: f32) -> Hit {
  let done = u32(u.dug.y);
  var r = rock(p, h, done);
  if (u.dug.z >= 0.0) {            // the block on its way out: rock as it was before the cut, on the far side of it
    let c = u.cuts[u32(u.dug.z)]; let q = p - u.leave.xyz;
    let side = c.w - dot(q, c.xyz);
    if (side < max(r.d, 0.0) + 1.0) {
      var b = rock(q, h, done - 1u);
      if (side > b.d) { b = Hit(side, SAWN); }
      if (b.d < r.d) { r = b; }
    }
  }
  let a = rigged(p, h); if (a.d < r.d) { r = a; }
  let b = droned(p); if (b.d < r.d) { r = b; }
  return r;
}

// -- the volume: a coarse copy of the field for shadows and for how much sky a place sees
@group(1) @binding(0) var volume_out: texture_storage_3d<rgba16float, write>;
@compute @workgroup_size(4, 4, 4) fn bake(@builtin(global_invocation_id) g: vec3u) {
  let n = f32(textureDimensions(volume_out).x);
  let p = ((vec3f(g) + 0.5) / n * 2.0 - 1.0) * REACH;
  textureStore(volume_out, g, vec4f(clamp(solid(p, 1.0).d, -4.0, 4.0), 0.0, 0.0, 1.0));
}
//CUT
// -- cells: halved until they are small on screen
struct Counts { now: u32, next: atomic<u32>, leaves: atomic<u32>, splats: atomic<u32>, most: u32 }
@group(1) @binding(0) var<storage, read> cells: array<vec2u>;
@group(1) @binding(1) var<storage, read_write> smaller: array<vec2u>;
@group(1) @binding(2) var<storage, read_write> leaves: array<vec2u>;
@group(1) @binding(3) var<storage, read_write> n: Counts;
fn middle(c: vec2u) -> vec4f {
  let size = exp2(-f32(c.y >> 16u));
  return vec4f((vec3f(vec3u(c.x & 0xffffu, c.x >> 16u, c.y & 0xffffu)) + 0.5) * size - WORLD, size);
}
fn seen(m: vec4f) -> bool {
  let v = m.xyz - u.eye.xyz; let z = dot(v, u.fwd.xyz); let r = m.w * 1.8;
  return z > -r && abs(dot(v, u.right.xyz)) < (z + r) * u.right.w + r && abs(dot(v, u.up.xyz)) < (z + r) * u.up.w + r;
}
fn sort(c: vec2u) {
  let m = middle(c);
  if (!seen(m)) { return; }
  let d = solid(m.xyz, m.w).d;
  if (abs(d) > 1.32 * m.w + select(0.0, 0.25, m.w > 0.4)) { return; }
  let to = u.eye.xyz - m.xyz; let far = length(to);
  let away = max(far - m.w, u.fwd.w);
  let level = c.y >> 16u;
  let last = (m.w * u.eye.w / away <= u.now.z && level > 1u) || level >= FINEST;
  if ((last || level == 4u) && far > 3.0 * m.w) {      // rock that gets deeper towards the eye is a far side
    let step = min(m.w, 0.03);
    if (solid(m.xyz + to / far * step, m.w).d - d < -0.55 * step) { return; }
  }
  if (!last) {
    let i = atomicAdd(&n.next, 1u);
    if (i < arrayLength(&smaller)) { smaller[i] = c; return; }      // no room to halve it: it stays coarse, it does not go missing
  }
  if (abs(d) > 1.0 * m.w) { return; }
  let i = atomicAdd(&n.leaves, 1u);
  if (i < arrayLength(&leaves)) { leaves[i] = c; }
}
@compute @workgroup_size(4, 4, 4) fn root(@builtin(global_invocation_id) g: vec3u) { sort(vec2u(g.x | (g.y << 16u), g.z)); }
// Only cells with surface in them are listed, so the list stays well under what one dispatch may start (65,535 groups;
// one group more and the GPU starts none, which once made the whole rock vanish at some distances).
@compute @workgroup_size(64) fn halve(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= min(n.now, arrayLength(&cells))) { return; }
  let c = cells[g.x]; let level = (c.y >> 16u) + 1u;
  let q = vec3u(c.x & 0xffffu, c.x >> 16u, c.y & 0xffffu) * 2u;
  for (var k = 0u; k < 8u; k++) {
    let a = q + vec3u(k & 1u, (k >> 1u) & 1u, k >> 2u);
    sort(vec2u(a.x | (a.y << 16u), a.z | (level << 16u)));
  }
}
//CUT
// -- how many to do next
struct Counts { now: u32, next: u32, leaves: u32, splats: u32, most: u32, rock: u32 }
@group(1) @binding(0) var<storage, read_write> n: Counts;
@group(1) @binding(1) var<storage, read_write> args: array<u32>;
@compute @workgroup_size(1) fn turn() { n.most = max(n.most, n.next); n.now = min(n.next, ROOM); n.next = 0u; args[0] = (n.now + 63u) / 64u; args[1] = 1u; args[2] = 1u; }
@compute @workgroup_size(1) fn turn_leaves() { n.now = min(n.leaves, LEAVES); args[0] = (n.now + 63u) / 64u; args[1] = 1u; args[2] = 1u; }
// The rock's splats come first in the list. While nothing but ants moves they are kept, and only the ants are done again.
@compute @workgroup_size(1) fn keep() { n.rock = min(n.splats, SPLATS); }
@compute @workgroup_size(1) fn again() { n.splats = n.rock; }
@compute @workgroup_size(1) fn turn_draw() { args[4] = 4u; args[5] = min(n.splats, SPLATS); args[6] = 0u; args[7] = 0u; }
//CUT
// -- what a splat looks like, and the light on it
struct Counts { now: u32, next: u32, leaves: u32, splats: atomic<u32>, most: u32 }
struct Splat { at: vec3f, size: f32, n: u32, rg: u32, b: u32, id: u32 }
struct Ant { at: vec3f, big: f32, way: vec3f, kind: f32, up: vec3f, gait: f32 }
@group(1) @binding(0) var<storage, read> leaves: array<vec2u>;
@group(1) @binding(1) var<storage, read_write> splats: array<Splat>;
@group(1) @binding(2) var<storage, read_write> n: Counts;
@group(1) @binding(3) var volume: texture_3d<f32>;
@group(1) @binding(4) var smooth_: sampler;
@group(1) @binding(5) var<storage, read> ants: array<Ant>;

struct Look { tint: vec3f, rough: f32, n: vec3f, metal: f32, glow: vec3f, through: f32 }

fn volume_at(p: vec3f) -> f32 {
  let q = clamp(p, vec3f(-REACH), vec3f(REACH));
  return textureSampleLevel(volume, smooth_, q / REACH * 0.5 + 0.5, 0.0).x + length(p - q);
}
fn shade_from(p: vec3f, l: vec3f, far: f32) -> f32 {
  var t = 0.1; var s = 1.0;
  for (var i = 0; i < 34; i++) {
    let d = volume_at(p + l * t);
    s = min(s, 0.5 + 0.5 * d / (0.05 + 0.025 * t));
    if (s < 0.01) { return 0.0; }
    t += clamp(d, 0.09, 1.6);
    if (t > far) { break; }
  }
  s = clamp(s, 0.0, 1.0);
  return s * s * (3.0 - 2.0 * s);
}
fn open_sky(p: vec3f, m: vec3f) -> f32 {
  var s = 0.0; var w = 0.6;
  for (var i = 1; i < 6; i++) { let h = 0.13 * f32(i * i); s += w * clamp((h - volume_at(p + m * h)) / h, 0.0, 1.0); w *= 0.62; }
  return clamp(1.0 - 0.78 * s, 0.0, 1.0);
}
fn tangent(m: vec3f) -> vec3f { return normalize(cross(m, select(vec3f(0.0, 0.0, 1.0), vec3f(1.0, 0.0, 0.0), abs(m.z) > 0.8))); }

// Nickel iron as it looks polished and etched: crystals of metal a couple of metres across, each crossed by plates
// lying four ways, and olivine in the share the tape gives this rock.
fn fresh(p: vec3f, m: vec3f, h: f32, id: u32) -> Look {
  var k: Look;
  let bend = p + 0.09 * vec3f(noise(p * 2.3), noise(p * 2.3 + 9.0), noise(p * 2.3 + 21.0));
  let c = crystals(bend * 2.7);
  let green = c.id.x < u.share.x * 1.12 && c.edge > 0.05;
  let grain = crystals(p * 0.42 + 3.3);
  k.metal = 1.0; k.n = m; k.rough = 0.36; k.through = 0.0; k.glow = vec3f(0.0);
  if (green) {
    // glass, not paint: dark at the rim, lit from within, crossed by cracks
    let deep = smoothstep(0.05, 0.42, c.edge);
    let crack = smoothstep(0.07, 0.0, abs(noise(p * 9.0 + c.id * 30.0))) * smoothstep(0.03, 0.008, h);
    let cloud = 0.5 + 0.5 * noise(p * 5.0 + c.id * 50.0);
    k.tint = mix(vec3f(0.13, 0.17, 0.025), vec3f(0.36, 0.23, 0.035), c.id.y * c.id.y * 0.9);
    k.tint *= mix(0.45, 1.25, deep) * mix(0.55, 1.25, cloud) * (1.0 + 0.9 * crack);
    k.metal = 0.0; k.rough = 0.10 + 0.25 * crack; k.through = mix(0.2, 2.2, deep * cloud);
    k.n = normalize(m + 0.14 * (c.id - 0.5) + 0.25 * crack * (c.id.zxy - 0.5));
  } else {
    // a frame of its own for each crystal of metal
    let a = normalize(grain.id - 0.5); let b = tangent(a); let cc = cross(a, b);
    let q = vec3f(dot(p, a), dot(p, b), dot(p, cc)) * 0.577;
    let ways = array<vec3f, 4>(vec3f(1.0, 1.0, 1.0), vec3f(-1.0, 1.0, 1.0), vec3f(1.0, -1.0, 1.0), vec3f(1.0, 1.0, -1.0));
    let t0 = tangent(m);
    var best = -1.0; var way = 0; var line = 1.0;
    for (var i = 0; i < 4; i++) {
      let s = dot(q, ways[i]) * 15.0 + 0.12 * noise(p * 1.1 + f32(i) * 5.0);
      let r = rnd3(vec3i(i32(floor(s)), i, i32(grain.id.x * 999.0)));
      let here = r.x + 0.16 * noise(p * 1.4 + f32(i) * 9.0);      // now one way wins, now another
      if (here > best) { best = here; way = i; line = min(fract(s), 1.0 - fract(s)); }
    }
    let fine = smoothstep(0.05, 0.014, h);
    let tone = fract(best * 7.3);
    k.tint = vec3f(0.62, 0.585, 0.53) * mix(1.0, mix(0.72, 1.12, tone) * mix(0.55, 1.0, smoothstep(0.02, 0.12, line)), fine);
    k.rough = mix(0.46, 0.34 + 0.2 * tone, fine);
    k.n = normalize(m + fine * (0.13 * (rnd3(vec3i(way, 3, i32(grain.id.y * 99.0))) - 0.5) + 0.05 * (tone - 0.5) * t0) + 0.08 * (grain.id - 0.5));
    if (c.edge < 0.05 && c.id.x < u.share.x * 1.12) { k.tint *= 0.4; k.rough = 0.5; }
  }
  // what the saw leaves: straight lines under the wire, arcs under the drone's blade
  let t = tangent(m);
  let s = select(length(p - m * dot(p, m) + 6.0 * t) * 34.0, p.z * 40.0 + 0.5 * noise(p * 0.8), id == SLICED);
  let marks = smoothstep(0.03, 0.01, h) * (0.5 + 0.5 * noise(vec3f(s * 0.21, 1.0, 1.0)));
  k.n = normalize(k.n + select(t, vec3f(0.0, 0.0, 1.0), id == SLICED) * 0.13 * marks * sin(s));
  k.tint *= 0.93 + 0.1 * marks;
  return k;
}
fn look_of(p: vec3f, m: vec3f, h: f32, id: u32) -> Look {
  var k: Look; k.n = m; k.glow = vec3f(0.0); k.through = 0.0;
  switch id {
    case SAWN, SLICED: { return fresh(p, m, h, id); }
    case DUG, CHEWED: {
      let f = fresh(p, m, max(h, 0.02), id);
      let grime = smoothstep(-0.35, 0.4, noise(p * 5.0) + 0.5 * noise(p * 17.0));
      k = f;
      k.tint = mix(f.tint * 0.75, vec3f(0.115, 0.085, 0.07), 0.35 + 0.5 * grime);
      k.metal = f.metal * (1.0 - 0.75 * grime); k.rough = mix(0.38, 0.75, grime); k.through *= 0.4;
      return k;
    }
    case STEEL: { k.tint = vec3f(0.42, 0.43, 0.45); k.metal = 1.0; k.rough = 0.38; return k; }
    case FILM: { k.tint = vec3f(0.95, 0.9, 0.78); k.metal = 1.0; k.rough = 0.13; return k; }
    case WIRE: { k.tint = vec3f(0.8, 0.75, 0.7); k.metal = 1.0; k.rough = 0.4; k.glow = vec3f(0.9, 0.4, 0.12) * u.sun.w * 0.5; return k; }
    case TANK: {
      let worn = smoothstep(0.1, 0.5, noise(p * 6.0) + 0.4 * noise(p * 21.0));
      k.tint = mix(vec3f(0.78, 0.74, 0.66), vec3f(0.3, 0.27, 0.24), worn * 0.6); k.metal = 0.1; k.rough = 0.5; return k;
    }
    default: {
      let a = noise(p * 0.55); let b = noise(p * 2.7 + 4.0); let c = noise(p * 13.0);
      k.tint = mix(vec3f(0.135, 0.105, 0.082), vec3f(0.215, 0.135, 0.08), smoothstep(-0.2, 0.45, a + 0.5 * b));
      k.tint = mix(k.tint, vec3f(0.27, 0.235, 0.20), 0.7 * smoothstep(0.12, 0.5, b + 0.35 * c));
      k.tint *= 0.82 + 0.5 * c;
      let fleck = smoothstep(0.32, 0.5, noise(p * 9.0 + 30.0) + 0.25 * c);
      k.metal = 0.25 + 0.6 * fleck; k.rough = mix(0.72, 0.42, fleck); k.tint = mix(k.tint, vec3f(0.45, 0.4, 0.35), 0.6 * fleck);
      return k;
    }
  }
}
fn lobe(m: vec3f, v: vec3f, l: vec3f, k: Look) -> vec3f {
  let nl = max(dot(m, l), 0.0); let nv = max(dot(m, v), 0.03); let hv = normalize(l + v);
  let nh = max(dot(m, hv), 0.0); let a = k.rough * k.rough; let a2 = a * a;
  let dd = nh * nh * (a2 - 1.0) + 1.0; let D = a2 / (3.1416 * dd * dd);
  let gk = a * 0.5; let G = 1.0 / ((nl * (1.0 - gk) + gk) * (nv * (1.0 - gk) + gk));
  let f0 = mix(vec3f(0.045), k.tint, k.metal);
  let F = f0 + (1.0 - f0) * pow(1.0 - max(dot(hv, v), 0.0), 5.0);
  let shine = D * G * 0.25;
  return (F * shine / (1.0 + mix(0.5, 2.0, k.metal) * shine) + (1.0 - F) * (1.0 - k.metal) * k.tint / 3.1416) * nl;
}
fn giant_light() -> f32 { return 0.5 - 0.5 * dot(u.sun.xyz, u.sat.xyz); }   // how much of the side we see is in day
fn lit(p: vec3f, m: vec3f, k: Look, warm: f32) -> vec3f {
  let v = normalize(u.eye.xyz - p);
  let from_ = p + m * 0.16;
  var c = k.glow;
  let ao = open_sky(p + m * 0.02, m);
  if (u.sun.w > 0.0) {
    let facing = dot(m, u.sun.xyz);
    if (facing > -0.15 || k.through > 0.0) {
      let s = shade_from(from_, u.sun.xyz, 22.0) * u.sun.w;
      c += SUN * s * (1.0 - 0.45 * k.metal) * lobe(k.n, v, u.sun.xyz, k);
      c += SUN * s * k.through * k.tint * (0.045 + 0.0 * k.tint) * (1.0 + 1.5 * pow(max(dot(-v, u.sun.xyz), 0.0), 3.0)) * smoothstep(-0.15, 0.3, facing);
    }
  }
  // light off the giant, from a disc sixty degrees across, and what metal shows of it
  let g = giant_light(); let glowing = vec3f(1.0, 0.83, 0.58) * 0.55 * g * g;
  let wrap = max(0.35 + 0.65 * dot(k.n, u.sat.xyz), 0.0);
  c += glowing * ao * wrap * k.tint * (1.0 - 0.8 * k.metal) * 0.8;
  let r = reflect(-v, k.n); let edge = 0.12 + k.rough * 0.9;
  let disc = smoothstep(0.866 - edge, 0.866 + 0.4 * edge, dot(r, u.sat.xyz));
  let f0 = mix(vec3f(0.045), k.tint, k.metal);
  c += glowing * ao * ao * disc * f0 * 1.5;
  c += ao * (k.tint * 0.012 + f0 * 0.02 * exp2(-pow(r.z * 5.0, 2.0)) * vec3f(1.0, 0.94, 0.85));      // the ring, edge on, and the stars
  if (u.now.w > 0.0) {
    let to = u.eye.xyz + 0.05 * u.up.xyz - 0.07 * u.right.xyz - p; let far = length(to); let l = to / far;
    let cone = smoothstep(0.55, 0.95, dot(-l, u.fwd.xyz));
    c += u.now.w * vec3f(1.0, 0.97, 0.92) * cone / (far * far + 0.35) * lobe(k.n, v, l, k) * 3.0;
    c += u.now.w * k.through * k.tint * cone / (far * far + 0.35) * 0.12;
  }
  c += warm * (1.0 - ao) * k.tint * vec3f(1.0, 0.34, 0.10);
  return c;
}
fn put(at: vec3f, size: f32, m: vec3f, c: vec3f, id: u32) {
  let i = atomicAdd(&n.splats, 1u);
  if (i >= arrayLength(&splats)) { return; }
  let e = clamp(c, vec3f(0.0), vec3f(60.0));
  splats[i] = Splat(at, size, pack4x8snorm(vec4f(m, 0.0)), pack2x16float(e.xy), pack2x16float(vec2f(e.z, 0.0)), id);
}
@compute @workgroup_size(64) fn emit(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= n.now) { return; }
  let c = leaves[g.x]; let h = exp2(-f32(c.y >> 16u));
  let mid = (vec3f(vec3u(c.x & 0xffffu, c.x >> 16u, c.y & 0xffffu)) + 0.5) * h - WORLD;
  var p = mid; var m = vec3f(0.0); var hit: Hit;
  let e = 0.45 * h;
  for (var i = 0; i < 2; i++) {
    let a = solid(p + e * vec3f(1.0, -1.0, -1.0), h); let b = solid(p + e * vec3f(-1.0, -1.0, 1.0), h);
    let cc = solid(p + e * vec3f(-1.0, 1.0, -1.0), h); let d = solid(p + e, h);
    var grad = a.d * vec3f(1.0, -1.0, -1.0) + b.d * vec3f(-1.0, -1.0, 1.0) + cc.d * vec3f(-1.0, 1.0, -1.0) + d.d * vec3f(1.0);
    let steep = max(length(grad), 1e-6); m = grad / steep;
    let mean = 0.25 * (a.d + b.d + cc.d + d.d);
    let step = mean / max(steep / (4.0 * e), 0.5);
    if (abs(step) > 1.5 * h) { return; }
    p -= m * step;
  }
  if (any(abs(p - mid) > vec3f(0.56 * h))) { return; }
  let to = u.eye.xyz - p;
  if (dot(m, to) < -0.12 * length(to)) { return; }
  hit = solid(p - m * 0.25 * h, h);
  let warm = select(0.0, 0.10, hit.id == DUG);
  let moved = select(p, p - u.leave.xyz, u.dug.z >= 0.0 && hit.id != STEEL && length(p - u.leave.xyz) < 12.0 && dot(p - u.leave.xyz, u.cuts[u32(max(u.dug.z, 0.0))].xyz) > u.cuts[u32(max(u.dug.z, 0.0))].w - 0.02);
  put(p, h, m, lit(p, m, look_of(moved, m, h, hit.id), warm), hit.id);
}
// An ant is 512 splats: three balls of a body, six legs that step, a jaw. Metal and ice, warm inside.
@compute @workgroup_size(64) fn stand(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) j: u32) {
  let who = w.x + 64u * w.y; let i = j + 64u * w.z;
  if (who >= arrayLength(&ants)) { return; }
  let a = ants[who];
  if (a.big <= 0.0) { return; }
  if (i >= 224u && i % 2u == 1u && a.big * u.eye.w < 25.0 * length(a.at - u.eye.xyz)) { return; }      // far off, half the leg will do
  let side = normalize(cross(a.up, a.way)); let up = a.up; let way = normalize(cross(side, up));
  var q: vec3f; var m: vec3f; var size: f32; var glow = vec3f(0.0); var dim = 1.0; var thin = false; let soldier = a.kind > 0.5;
  if (i < 224u) {
    let part = select(select(2u, 1u, i < 152u), 0u, i < 104u); let first = array<u32, 3>(0u, 104u, 152u)[part]; let many = array<f32, 3>(104.0, 48.0, 72.0)[part];
    let f = (f32(i - first) + 0.5) / many; let z = 1.0 - 2.0 * f; let t = 2.39996 * f32(i - first);
    m = vec3f(z, sqrt(max(1.0 - z * z, 0.0)) * vec2f(cos(t), sin(t)));
    let r = array<vec3f, 3>(vec3f(0.31, 0.19, 0.18), vec3f(0.19, 0.10, 0.10), vec3f(0.17, 0.16, 0.12))[part] * select(1.0, 1.3, soldier && part == 2u);
    q = vec3f(array<f32, 3>(-0.44, 0.02, 0.36)[part], 0.0, 0.25 + 0.05 * f32(part == 0u)) + m * r;
    size = 2.3 * r.y / sqrt(many) * 1.3; m = normalize(m / r);
    if (part == 0u) { let band = smoothstep(0.35, 0.95, sin(q.x * 27.0 + 0.6)); glow = vec3f(1.0, 0.24, 0.045) * 0.5 * band; dim = 1.0 - 0.6 * band; }
    if (part == 2u && m.x > 0.2 && abs(abs(m.y) - 0.62) < 0.24 && m.z > 0.05) { dim = 0.06; }
  } else if (i < 464u) {
    let leg = (i - 224u) / 40u; let bit = f32((i - 224u) % 40u) / 39.0 * 2.0; let s = select(-1.0, 1.0, leg % 2u == 1u); let row = f32(leg / 2u) - 1.0;
    let beat = a.gait + 3.14159 * f32((leg / 2u + leg) % 2u); let swing = 0.13 * sin(beat); let lift = 0.07 * max(0.0, cos(beat));
    let knee = vec3f(0.24 * row + 0.5 * swing, s * 0.32, 0.40); let toe = vec3f(0.42 * row + swing, s * 0.56, lift);
    q = mix(mix(vec3f(0.09 * row, s * 0.07, 0.23), knee, min(bit, 1.0)), toe, max(bit - 1.0, 0.0));
    thin = true; size = mix(0.027, 0.019, bit * 0.5);
  } else {
    let s = select(-1.0, 1.0, i % 2u == 1u); let f = f32((i - 464u) / 2u) / 23.0;
    q = vec3f(0.50 + 0.17 * f, s * (0.09 + 0.05 * sin(f * 3.1) - 0.07 * f), 0.21); thin = true; size = 0.02 * select(1.0, 1.6, soldier);
  }
  let at = a.at + a.big * (way * q.x + side * q.y + up * q.z); var world = normalize(way * m.x + side * m.y + up * m.z);
  if (thin) { world = normalize(u.eye.xyz - at); }
  if (dot(world, u.eye.xyz - at) < -0.2 * length(u.eye.xyz - at)) { return; }
  var k: Look; k.n = world; k.tint = select(vec3f(0.17, 0.115, 0.08), vec3f(0.27, 0.085, 0.045), soldier); k.tint *= dim; k.metal = 0.5; k.rough = 0.36; k.glow = glow; k.through = 0.0;
  if (thin) { k.n = normalize(world + up); }
  put(at, a.big * size, world, lit(at + world * 0.05, k.n, k, 0.05), 20u);
}
//CUT
// -- where the ants stand: they walk by the clock on the wall, and the field tells them where the floor is
struct Ant { at: vec3f, big: f32, way: vec3f, kind: f32, up: vec3f, gait: f32 }
@group(1) @binding(0) var<storage, read_write> ants: array<Ant>;
fn grad(p: vec3f) -> vec3f {
  let e = 0.05; let c = u32(u.dug.y);
  return normalize(rock(p + e * vec3f(1.0, -1.0, -1.0), 0.05, c).d * vec3f(1.0, -1.0, -1.0) + rock(p + e * vec3f(-1.0, -1.0, 1.0), 0.05, c).d * vec3f(-1.0, -1.0, 1.0)
    + rock(p + e * vec3f(-1.0, 1.0, -1.0), 0.05, c).d * vec3f(-1.0, 1.0, -1.0) + rock(p + e, 0.05, c).d * vec3f(1.0) + 1e-6);
}
// The ants' road: from the eaten face over the skin to the door and down the tunnel, out on one side and back on the other.
fn on_gallery(s: f32) -> array<vec3f, 2> {
  var at = u.segs[0].xyz; var way = vec3f(1.0, 0.0, 0.0);
  for (var i = 0u; i < 6u; i++) {
    let a = u.segs[3u * i]; let b = u.segs[3u * i + 1u]; let ln = u.segs[3u * i + 2u].x;
    if (s >= b.w) { way = (b.xyz - a.xyz) / ln; at = a.xyz + way * min(s - b.w, ln); }
  }
  return array<vec3f, 2>(at, way);
}
// Where number `k` stands when many stand in rings: each ring as full as bodies allow. Gives radius, turn, and the ring's number.
fn in_rings(k0: f32, first: f32, gap: f32, body: f32, part: f32) -> vec3f {
  var k = k0; var a = first; var ring = 0.0;
  for (var i = 0; i < 24; i++) {
    let wide = select(a, 6.2 * sin(0.6 + (a - 3.8) / 6.2), a > 3.8);      // past the eaten face the rings run round the rock
    let room = max(floor(part * 6.283 * wide / body), 1.0);
    if (k < room) { return vec3f(a, (k + 0.5) / room, ring); }
    k -= room; a += gap; ring += 1.0;
  }
  return vec3f(-1.0, 0.0, 0.0);
}
@compute @workgroup_size(16) fn walk(@builtin(global_invocation_id) g: vec3u) {
  let i = g.x; if (i >= arrayLength(&ants)) { return; }
  let r = rnd3(vec3i(i32(i), 77, 5)); let r2 = rnd3(vec3i(i32(i), 12, 9));
  let workers = ceil(u.share.y); let guards = ceil(u.share.z); let here = f32(i);
  ants[i].big = 0.0;
  if (here >= workers + guards) { return; }
  let soldier = here >= workers; let mad = soldier && u.fight.w > 0.0;
  let t = u.now.y * 0.2;
  var from_: vec3f; var down: vec3f; var way: vec3f; var big = select(0.66, 0.88, soldier) * (0.9 + 0.2 * r2.z); var step = t * 40.0;
  let face = u.bowl.xyz; let o = normalize(face); let door = u.door.xyz; let out = normalize(door);
  let over = normalize(door - face - o * dot(door - face, o)); let wide = cross(o, over);      // from the face towards the door, and across
  // the road, in metres from its end on the eaten face
  let rim = face + over * u.bowl.w * 0.8; let skin = length(door - rim) * 1.1; let deep = max(min(u.dug.x, u.segs[16].w) - 1.0, 0.0);
  let ends = skin + deep; let road = select(0.0, min(floor(2.0 * ends / 1.3), 0.5 * workers), u.dug.x > 1.5);
  let across = normalize(cross(out, normalize(door - rim)));
  if (here < road) {
    let s = fract(t / (2.0 * ends) + here / road) * 2.0 * ends; let back = s > ends;
    let x = select(s, 2.0 * ends - s, back); let side = select(1.0, -1.0, back);
    if (x > skin) {
      let q = on_gallery(x - skin + 1.0); way = q[1] * side;
      from_ = q[0]; down = normalize(across - q[1] * dot(across, q[1])) * side;
      big *= 0.9;
    } else {
      let f = x / skin; let lift = normalize(mix(o, out, f));
      from_ = mix(rim, door, f) + across * side * 0.5 + lift * 3.0; down = -lift; way = normalize(door - rim) * side;
    }
  } else if (!soldier) {
    let edge = u.bowl.w * 0.8; let q = in_rings(here - road, 0.5, 0.74, 1.16, 0.94);
    var a: f32; var turn: f32; var nose: f32;
    if (q.x > 0.0 && q.x < edge) {                            // eating: walking rings on the face
      let round = select(1.0, -1.0, (q.z % 2.0) > 0.5);
      a = q.x + 0.1 * (r.z - 0.5); turn = 6.283 * (q.y + 0.37 * q.z) + t / q.x * round; nose = select(3.1416, 0.0, round > 0.0) + 0.5 * (r.x - 0.5);
    } else {                                                  // past its edge they wait, any way round, each with room to stand, and leave the road free
      var fed = 0.0; for (var k = 0.5; k < edge; k += 0.74) { fed += max(floor(5.906 * k / 1.16), 1.0); }
      let j = here - road - fed;
      a = sqrt((edge + 0.45) * (edge + 0.45) + (j + 0.5) * 0.36); turn = 6.283 * (0.05 + 0.9 * fract((j + 0.5) * 0.618034));
      nose = 6.283 * r.x + 0.25 * sin(t * 1.5 + r.z * 6.0); step = 0.6 * sin(t * 2.0 + r.x * 6.0);
    }
    let rad = over * cos(turn) + wide * sin(turn); let along = wide * cos(turn) - over * sin(turn);
    way = along * cos(nose) + rad * sin(nose);
    if (a > 3.8) { let b = 0.6 + (a - 3.8) / 6.2; down = -(o * cos(b) + rad * sin(b)); from_ = face - o * 5.0 - down * 9.5; way = along * cos(nose) + cross(along, -down) * sin(nose); }
    else { from_ = face + o * 2.4 + rad * a; down = -o; }
  } else if (!mad) {                                          // soldiers stand about the door, clear of the road
    let q = in_rings(here - workers, 1.5, 0.95, 1.5, 0.6); if (q.x < 0.0) { return; }
    let road_way = normalize(door - rim - out * dot(door - rim, out)); let other = cross(out, road_way);
    let turn = 6.283 * 0.6 * (q.y - 0.5) + 0.04 * sin(t + r.x * 6.0); step = 0.6 * sin(t + r.x * 6.0);
    let rad = road_way * cos(turn) + other * sin(turn);
    from_ = door + out * 2.8 + rad * q.x; down = -out; way = other * cos(turn) - road_way * sin(turn);
  } else {                                                    // round what they came to fight, climbing over one another
    let up = u.footn.xyz; let a = tangent_(up); let b = cross(up, a);
    let turn = r2.y * 6.283 + (t * 0.5 / (0.6 + 2.0 * r.y)) * select(1.0, -1.0, r2.z > 0.5) + 0.35 * sin(t * 0.7 + r.z * 40.0);
    let away = 1.5 + 2.3 * r.y + 0.12 * sin(t + r.z * 20.0);
    from_ = u.fight.xyz + up * 2.4 + away * (a * cos(turn) + b * sin(turn)); down = -up; way = normalize(u.fight.xyz - from_ + up * 2.4);
  }
  var x = 0.0; let c = u32(u.dug.y);
  for (var k = 0; k < 22; k++) { let d = rock(from_ + down * x, 0.04, c).d; x += 0.8 * d; if (d < 0.004 || x > 8.5) { break; } }
  if (x > 8.0) { return; }
  let at = from_ + down * x; let eye = at - u.eye.xyz; let z = dot(eye, u.fwd.xyz);
  if (z < -1.2 || abs(dot(eye, u.right.xyz)) > (z + 1.2) * u.right.w + 1.2 || abs(dot(eye, u.up.xyz)) > (z + 1.2) * u.up.w + 1.2) { return; }      // out of the picture
  let up = grad(at);
  way = normalize(way - up * dot(way, up) + 1e-5);
  ants[i] = Ant(at, big * smoothstep(0.55, 1.2, length(eye)), way, f32(soldier), up, step + r.x * 6.0);
}
fn tangent_(m: vec3f) -> vec3f { return normalize(cross(m, select(vec3f(0.0, 0.0, 1.0), vec3f(1.0, 0.0, 0.0), abs(m.z) > 0.8))); }
//CUT
// -- drawing: the nearest splat takes the pixel, then all splats close behind it are blended over it
struct Splat { at: vec3f, size: f32, n: u32, rg: u32, b: u32, id: u32 }
@group(1) @binding(0) var<storage, read> splats: array<Splat>;
struct V { @builtin(position) at: vec4f, @location(0) q: vec2f, @location(1) @interpolate(flat) c: vec3f }
fn disc(v: u32, i: u32, lean: f32) -> V {
  let s = splats[i]; let m = normalize(unpack4x8snorm(s.n).xyz + 1e-6);
  let to = u.eye.xyz - s.at; let far = length(to);
  // seen edge on a disc is a line: tilt those a little towards the eye
  let v0 = to / far; let face = normalize(m + v0 * max(0.0, 0.35 - dot(m, v0)));
  let a = normalize(cross(face, select(vec3f(0.0, 0.0, 1.0), vec3f(1.0, 0.0, 0.0), abs(face.z) > 0.8))); let b = cross(face, a);
  let q = vec2f(f32(v & 1u), f32(v >> 1u)) * 2.0 - 1.0;
  let r = max(s.size * 1.45, 0.95 * far / u.eye.w) * u.dug.w;
  let p = s.at + r * (a * q.x + b * q.y);
  var o: V; o.at = u.vp * vec4f(p, 1.0); o.q = q;
  if (lean > 0.0) { let z = u.vp * vec4f(p + v0 * lean * r, 1.0); o.at.z = z.z / z.w * o.at.w; }
  o.c = vec3f(unpack2x16float(s.rg), unpack2x16float(s.b).x);
  return o;
}
@vertex fn nearest(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> V { return disc(v, i, 0.0); }
@fragment fn mark(i: V) { if (dot(i.q, i.q) > 0.55) { discard; } }
@vertex fn close(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> V { return disc(v, i, 1.6); }
@fragment fn blend(i: V) -> @location(0) vec4f { let r = dot(i.q, i.q); if (r > 1.0) { discard; } let w = exp(-3.6 * r) - 0.027; return vec4f(i.c * w, w); }
//CUT
// -- glows: sparks, slugs, spat slag. Added on top, hidden by what is nearer
@group(1) @binding(0) var<storage, read> glows: array<vec4f>;
struct V { @builtin(position) at: vec4f, @location(0) q: vec2f, @location(1) c: vec3f }
@vertex fn halo(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> V {
  let a = glows[2u * i]; let q = vec2f(f32(v & 1u), f32(v >> 1u)) * 2.0 - 1.0;
  let to = u.eye.xyz - a.xyz; let r = max(a.w, 1.6 * length(to) / u.eye.w);
  var o: V; o.at = u.vp * vec4f(a.xyz + r * (u.right.xyz * q.x + u.up.xyz * q.y) + normalize(to) * min(0.1, 0.3 * length(to)), 1.0);
  o.q = q; o.c = glows[2u * i + 1u].xyz; return o;
}
@fragment fn shine(i: V) -> @location(0) vec4f { let r = dot(i.q, i.q); if (r > 1.0) { discard; } let w = exp(-5.0 * r) - 0.0067; return vec4f(i.c * w, 0.0); }
//CUT
// -- the sky, and the eye
@group(1) @binding(0) var sums: texture_2d<f32>;
@group(1) @binding(1) var light: texture_2d<f32>;
fn sky(d: vec3f) -> vec3f {
  var c = vec3f(0.0);
  // stars
  let s = d * 190.0; let cell = floor(s); let r = rnd3(vec3i(cell));
  if (r.x > 0.988) { let f = length(fract(s) - 0.5 - 0.5 * (r.yzx - 0.5)); c += smoothstep(0.32, 0.0, f) * mix(vec3f(1.0, 0.8, 0.6), vec3f(0.7, 0.85, 1.0), r.y) * (0.15 + 1.6 * pow(r.z, 7.0)); }
  // the giant, at its true size from this rail: 60 degrees of sky
  let b = dot(d, u.sat.xyz); let sin_r = u.sat.w; let cos_r = sqrt(1.0 - sin_r * sin_r);
  if (b > cos_r - 0.004) {
    let t = b - sqrt(max(b * b - cos_r * cos_r, 0.0));     // distance in units of the way to its middle
    let m = normalize(d * t - u.sat.xyz); let day = dot(m, u.sun.xyz);
    let y = m.z; let w = y + 0.006 * noise(vec3f(m.xy * 5.0, y * 30.0));
    let bands = 0.5 + 0.5 * sin(w * 21.0 + 2.0 * sin(w * 9.0)) * 0.55 + 0.35 * noise(vec3f(1.0, 2.0, w * 38.0));
    var tone = mix(vec3f(0.60, 0.44, 0.25), vec3f(0.93, 0.79, 0.55), bands); tone = mix(tone, vec3f(0.45, 0.47, 0.42), smoothstep(0.62, 1.0, abs(y)));
    let lane = exp(-pow((abs(y) - 0.02) * 26.0, 2.0)); // the ring's shadow lies across the middle
    let limb = pow(max(dot(m, -d), 0.0), 0.35);
    let edge = smoothstep(cos_r - 0.0012, cos_r + 0.0012, b);
    c = mix(c, tone * (max(day, 0.0) * 0.62 * limb * (1.0 - 0.5 * lane) + 0.004) + vec3f(1.0, 0.5, 0.2) * 0.05 * exp(-pow(day * 12.0, 2.0)), edge);
  }
  // the ring from inside its own plane: a line of light, brighter towards the sun
  let to_sun = max(dot(d, u.sun.xyz), 0.0);
  let grit = 0.6 + 0.8 * noise(vec3f(atan2(d.y, d.x) * 90.0, d.z * 900.0, 3.0));
  c += vec3f(0.95, 0.86, 0.72) * exp(-abs(d.z) * 420.0) * (0.10 + 0.5 * pow(to_sun, 6.0)) * grit * (0.25 + 0.75 * u.sun.w);
  if (u.sun.w > 0.0) { let q = acos(clamp(dot(d, u.sun.xyz), -1.0, 1.0)); c += u.sun.w * SUN * (6.0 * smoothstep(0.0032, 0.0018, q) + 0.05 * exp(-q * 34.0) + 0.012 * exp(-q * 7.0)); }
  return c;
}
fn film(x0: vec3f) -> vec3f { let x = x0 * 1.05; return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), vec3f(0.0), vec3f(1.0)); }
@vertex fn whole(@builtin(vertex_index) v: u32) -> @builtin(position) vec4f { return vec4f(f32(v & 1u) * 4.0 - 1.0, f32(v >> 1u) * 4.0 - 1.0, 0.0, 1.0); }
@fragment fn show(@builtin(position) at: vec4f) -> @location(0) vec4f {
  let res = vec2f(textureDimensions(sums)); let p = vec2i(at.xy);
  let s = textureLoad(sums, p, 0);
  let q = (at.xy / res * 2.0 - 1.0) * vec2f(1.0, -1.0);
  let d = normalize(u.fwd.xyz + u.right.xyz * q.x * u.right.w + u.up.xyz * q.y * u.up.w);
  var c = vec3f(0.0); let a = smoothstep(0.02, 0.5, s.w);
  if (a < 1.0) { c = sky(d) * (1.0 - a); }
  if (s.w > 0.0) { c += a * s.rgb / s.w; }
  c += textureLoad(light, p, 0).rgb;
  let grain = (rnd3(vec3i(p, 3)).x - 0.5) / 255.0;
  return vec4f(pow(film(c), vec3f(1.0 / 2.2)) + grain, 1.0);
}

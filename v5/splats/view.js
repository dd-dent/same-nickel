// The rock on the tape's clock: where the sun is, what has been taken, who is there; and the camera.
import { start } from './engine.js';
const $ = i => document.getElementById(i), q = new URLSearchParams(location.search);
const D = await (await fetch(new URL('data/497-M-17.json', import.meta.url))).json();
const col = Object.fromEntries(D.cols.map((c, i) => [c, i])), R = D.rows;
const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), ease = t => t * t * (3 - 2 * t);
const add = (a, b, s = 1) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s], sub = (a, b) => add(a, b, -1), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = a => Math.hypot(...a), unit = a => { const l = len(a) || 1; return a.map(x => x / l); };

// ---- the tape
function row(h) {
  let i = clamp(Math.floor((h - R[0][0]) / (R[1][0] - R[0][0])), 0, R.length - 2);
  while (i < R.length - 2 && R[i + 1][0] <= h) i++; while (i > 0 && R[i][0] > h) i--;
  const a = R[i], b = R[i + 1], t = clamp((h - a[0]) / (b[0] - a[0]), 0, 1), o = {};
  D.cols.forEach((c, k) => { o[c] = lerp(a[k], b[k], t); });
  const wide = 15.2, key = v => Math.floor(v / 100) + Math.min(v % 100, wide) / wide;     // slices one after another
  const k = lerp(key(a[1]), key(b[1]), t); o.layer = Math.floor(k); o.deep = (k - o.layer) * wide; o.rig_on = a[col.rig_on];
  return o;
}
function sky(h) {
  const r = D.rail, th = r.phase0 + r.n * h * 3600, x = r.radius * Math.cos(th), y = r.radius * Math.sin(th);
  const along = -(x * -r.sun[0] + y * -r.sun[1]), side = Math.abs(x * r.sun[1] - y * r.sun[0]);
  const inside = r.giant_r - side, dark = along < 0 ? clamp(0.5 + inside / 4e5, 0, 1) : 0;    // the shadow is a cylinder, as on the tape
  // the rock keeps one face to the giant (not on the tape): the giant stands still in its sky and the sun goes round
  const G = Math.PI * 1.17, turn = G - (th + Math.PI), s = Math.atan2(r.sun[1], r.sun[0]) + turn;
  return { sun: [Math.cos(s), Math.sin(s), 0], lit: 1 - dark, sat: [Math.cos(G), Math.sin(G), 0], sin: r.giant_r / r.radius };
}
const span = D.hours, runs = D.segs.slice(0, 6);
const DOOR = D.door, OUT = unit(DOOR), FIELD = D.field, FOOT = D.foot, FOOTN = unit([-0.25, -0.05, 1]);
const cutsDone = h => D.cuts.filter(c => c.h <= h).length;

// ---- one block of numbers for the shaders, in the order of `struct U`
const S = D.shape, still = [];
{
  const w = []; for (const [a, b, c, amp, ph] of S.waves) w.push([a, b, c, ph], [amp, 0, 0, 0]); while (w.length < 12) w.push([0, 0, 0, 0]);
  const f = S.flats.map(x => x); while (f.length < 6) f.push([0, 0, 0, 99]);
  const d = S.dents.map(([a, b, c, rad, deep]) => { const n = [a, b, c], l = 1 / Math.sqrt(n.reduce((s, x, i) => s + (x / S.radii[i]) ** 2, 0)); return [...n.map(x => x * (l + rad - deep)), rad]; }); while (d.length < 16) d.push([0, 0, 99, 0]);
  const c = D.cuts.map(x => [...x.n, x.s]); while (c.length < 16) c.push([0, 0, 1, 99]);
  const s = []; for (const [ax, ay, az, r, bx, by, bz, st, ln] of D.segs) s.push([ax, ay, az, r], [bx, by, bz, st], [ln, 0, 0, 0]); while (s.length < 48) s.push([0, 0, 0, 0]);
  still.push(...w.flat(), ...f.flat(), ...d.flat(), ...c.flat(), ...s.flat());
}
const olivine = ((1 - D.metal) / 3.3) / ((1 - D.metal) / 3.3 + D.metal / 7.9);

// ---- where the rock is, for the camera only: the smooth part of `rock` in rock.wgsl
const smax = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.max(a, b) + h * h * k * 0.25; };
const dents = S.dents.map(([a, b, c, rad, deep]) => { const n = [a, b, c], l = 1 / Math.sqrt(n.reduce((s, x, i) => s + (x / S.radii[i]) ** 2, 0)); return [n.map(x => x * (l + rad - deep)), rad]; });
function depth(p0) {      // metres to the nearest surface, negative inside rock
  const o = row(hour), p = p0.map(x => x / S.scale), g = p.map((x, i) => x / S.radii[i]), k0 = len(g);
  let d = k0 * (k0 - 1) / Math.max(len(g.map((x, i) => x / S.radii[i])), 1e-6);
  if (d > 3) return d * S.scale * 0.8;
  for (const [a, b, c, amp, ph] of S.waves) d += amp * Math.sin(p[0] * a + p[1] * b + p[2] * c + ph);
  for (const [a, b, c, w] of S.flats) d = smax(d, p[0] * a + p[1] * b + p[2] * c - w, 0.7);
  for (const [c, rad] of dents) d = smax(d, rad - len(sub(p, c)), 0.35);
  d *= S.scale;
  if (o.rig_key > 0) { const face = D.x_hi - o.layer * D.layer; d = Math.max(d, p0[0] - face, Math.min(p0[0] - face + D.layer, p0[2] - D.top + o.deep)); }
  for (const c of D.cuts) if (c.h <= hour) d = Math.max(d, dot(p0, c.n) - c.s);
  if (o.bowl > 0) d = Math.max(d, o.bowl - len(sub(p0, FIELD)));
  for (const s of D.segs) if (o.dug > s[7]) { const a = s.slice(0, 3), ab = sub(s.slice(4, 7), a), t = clamp(dot(sub(p0, a), ab) / s[8] ** 2, 0, Math.min(1, (o.dug - s[7]) / s[8])); d = Math.max(d, s[3] - len(sub(p0, add(a, ab, t)))); }
  return d;
}
const ROOM = 0.22;
function clear(p, way) { for (let i = 0; i < 60 && depth(p) < ROOM; i++) p = add(p, way, Math.max(0.06, ROOM - depth(p))); return p; }      // back out of the rock the way it came

// ---- camera
const HOME = { yaw: -0.25, pitch: 0.2, dist: 27, at: [0, 0, 0.6] };
const cam = { mode: 'orbit', ...HOME, eye: [0, 0, 0], look: [0, 0], ride: 0, vel: [0, 0, 0], goal: null };
const dirOf = (y, p) => [Math.cos(p) * Math.cos(y), Math.cos(p) * Math.sin(y), Math.sin(p)];
const path = [add(DOOR, OUT, 5.5), add(DOOR, OUT, 2.2), ...[runs[0].slice(0, 3), ...runs.slice(0, 5).map(s => s.slice(4, 7))]];
function along(t) { const n = path.length - 1, x = clamp(t, 0, 0.9999) * n, i = Math.floor(x), f = x - i, p = k => path[clamp(k, 0, n)], [a, b, c, d] = [p(i - 1), p(i), p(i + 1), p(i + 2)]; return b.map((_, k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * f + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * f * f + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * f ** 3)); }
const reach = dug => { let s = 0, i = 0; for (; i < 5; i++) { if (dug < runs[i][7] + runs[i][8]) { s = Math.max(0, (dug - runs[i][7]) / runs[i][8]); break; } } return clamp((2 + i + s - 0.35) / (path.length - 1), 0.12, 0.97); };
function pose(dug) {
  if (cam.mode === 'orbit') { const f = dirOf(cam.yaw, cam.pitch); return { eye: clear(add(cam.at, f, cam.dist), f), fwd: f.map(x => -x) }; }
  if (cam.mode === 'ride') {
    const t = ease(0.5 - 0.5 * Math.cos(Math.min(cam.ride, 1) * Math.PI)) * reach(dug), eye = along(t);
    let f = unit(sub(along(Math.min(t + 0.07, 1)), eye)); if (t > 0.93) f = unit(sub(along(0.999), along(0.9)));
    const y = Math.atan2(f[1], f[0]) + cam.look[0], p = clamp(Math.asin(f[2]) + cam.look[1], -1.5, 1.5); return { eye, fwd: dirOf(y, p) };
  }
  return { eye: cam.eye, fwd: dirOf(cam.yaw, cam.pitch) };
}
function toFly() { if (cam.mode === 'fly') return; const p = pose(row(hour).dug); cam.eye = p.eye; cam.yaw = Math.atan2(p.fwd[1], p.fwd[0]); cam.pitch = Math.asin(clamp(p.fwd[2], -1, 1)); cam.mode = 'fly'; mark(''); }
const VIEWS = {
  whole: () => ({ ...HOME }),
  cut: () => { const n = cutsDone(hour), c = D.cuts[Math.max(0, n - 1)], a = Math.atan2(c.n[1], c.n[0]) + 0.35; const m = c.n.map(x => x * c.s); return { yaw: a, pitch: clamp(Math.asin(c.n[2]) + 0.12, -1.2, 1.2), dist: 8.5, at: m.map((x, i) => lerp(x, c.mid[i] - c.n[i] * (dot(c.mid, c.n) - c.s), 0.8)) }; },
  rig: () => ({ yaw: -1.15, pitch: 0.42, dist: 11, at: add(FOOT, [0.8, 0, 1.4]) }),
  door: () => ({ yaw: Math.atan2(OUT[1], OUT[0]) - 0.3, pitch: 0.34, dist: 6.5, at: add(DOOR, OUT, -0.3) }),
};
function mark(v) { document.querySelectorAll('#views button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === v)); }
function go(v) {
  mark(v);
  if (v === 'ride') { cam.mode = 'ride'; cam.ride = 0; cam.look = [0, 0]; if (hour < 70) setHour(95); return; }
  const to = VIEWS[v](); if (cam.mode !== 'orbit') { Object.assign(cam, to, { mode: 'orbit', goal: null }); return; }
  while (to.yaw - cam.yaw > Math.PI) to.yaw -= 2 * Math.PI; while (to.yaw - cam.yaw < -Math.PI) to.yaw += 2 * Math.PI; cam.goal = to;
}

// ---- the page's controls
let hour = +(q.get('h') ?? 59.8), playing = !q.has('still'), rate = 1 / 6, lamp = 'auto', sunHeld = null, dots = 1, wall = +(q.get('wall') ?? 0);
const line = $('hours'); line.max = span; line.step = 0.01;
function setHour(h) { hour = clamp(h, 0, span); line.value = hour; }
const RATES = [[1 / 6, '10 min a second'], [1, '1 hour a second'], [4, '4 hours a second']];
$('play').onclick = () => { playing = !playing; if (playing && hour >= span) setHour(0); };
$('rate').onclick = () => { const i = (RATES.findIndex(r => r[0] === rate) + 1) % 3; rate = RATES[i][0]; $('rate').textContent = RATES[i][1]; };
line.oninput = () => { hour = +line.value; };
$('sun').onclick = () => { sunHeld = sunHeld ? null : { ...sky(hour), lit: 1 }; $('sun').setAttribute('aria-pressed', !!sunHeld); };
$('dots').onclick = () => { dots = dots === 1 ? 0.36 : 1; $('dots').setAttribute('aria-pressed', dots !== 1); };
$('hide').onclick = () => $('hide').setAttribute('aria-pressed', document.body.classList.toggle('hush'));
$('lamp').onclick = () => { lamp = lamp === 'auto' ? 'on' : lamp === 'on' ? 'off' : 'auto'; $('lamp').textContent = 'Lamp ' + lamp; };
$('views').onclick = e => { const v = e.target.closest('button')?.dataset.v; if (v) go(v); };
const marks = [...D.cuts.map(c => [c.h, 'cut', `Drone cuts ${Math.round(c.t)} t`]), [D.rig[0], 'rig', 'Rig bolted on'], [D.rig[1], 'war', 'Rig broken'], ...D.fights.filter(f => f[2] === 'drone').map(f => [f[0], 'war', 'Drone driven off'])];
for (const [h, k, t] of marks) { const b = document.createElement('button'); b.className = 'mark ' + k; b.style.left = h / span * 100 + '%'; b.title = `Hour ${Math.round(h)}: ${t}`; b.setAttribute('aria-label', b.title); b.onclick = () => { setHour(h - (k === 'cut' ? 1.2 : 0.05)); }; $('marks').append(b); }

const cv = $('gl'), held = new Set(), fingers = new Map(); let pinch = 0;
cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); fingers.set(e.pointerId, [e.clientX, e.clientY]); cam.goal = null; });
cv.addEventListener('pointerup', e => { fingers.delete(e.pointerId); pinch = 0; }); cv.addEventListener('pointercancel', e => { fingers.delete(e.pointerId); pinch = 0; });
cv.addEventListener('pointermove', e => {
  const p = fingers.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; fingers.set(e.pointerId, [e.clientX, e.clientY]);
  if (fingers.size === 2) { const [a, b] = [...fingers.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoom(pinch / d); pinch = d; return; }
  if (cam.mode === 'orbit') { cam.yaw -= dx * 0.006; cam.pitch = clamp(cam.pitch + dy * 0.006, -1.5, 1.5); }
  else if (cam.mode === 'ride') { cam.look[0] += dx * 0.004; cam.look[1] += dy * 0.004; }
  else { cam.yaw += dx * 0.004; cam.pitch = clamp(cam.pitch + dy * 0.004, -1.5, 1.5); }
});
const zoom = k => { cam.goal = null; if (cam.mode === 'orbit') { cam.dist = clamp(cam.dist * k, 1.2, 60); if (k < 1) cam.dist = Math.max(cam.dist, len(sub(pose(0).eye, cam.at))); } };
cv.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(e.deltaY * 0.0012)); }, { passive: false });
const MOVE = { KeyW: [0, 1], KeyS: [0, -1], KeyA: [1, -1], KeyD: [1, 1], KeyE: [2, 1], KeyQ: [2, -1] };
addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey || e.altKey) return; if (MOVE[e.code]) { held.add(e.code); toFly(); } if (e.code === 'Space' && e.target.tagName !== 'BUTTON') { e.preventDefault(); $('play').click(); } });
addEventListener('keyup', e => held.delete(e.code)); addEventListener('blur', () => held.clear());

// ---- what is said on the tape, nearest the hour
const plain = s => s.replace(/^\[[^|]*\|/, '').replace(/\]$/, '').replace(/^◊\s*/, '');
let said = -1;
function talk() {
  let i = -1; D.says.forEach((s, k) => { if (s[0] <= hour) i = k; }); if (i === said) return; said = i;
  for (const seat of ['H', 'P']) { let last = null; for (const s of D.says) if (s[0] <= hour && s[1] === seat) last = s; $('say' + seat).textContent = last ? plain(last[2][0]) : ''; $('when' + seat).textContent = last ? `hour ${Math.round(last[0])}` : ''; }
}
const fmt = (x, d = 0) => x.toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d });

// ---- a frame
let eng, last = performance.now(), target = +(q.get('px') ?? 1.9), ratio = +(q.get('dpr') ?? Math.min(devicePixelRatio, 2)), slow = 0, quick = 0, bakedKey = '';
const block = []; let lastDrone = [0, 0, 0];
function build(px = ratio, keep = false) {
  const o = row(hour), k = sunHeld ?? sky(hour), W = eng.w, H = eng.h, done = cutsDone(hour), vis = D.visits.find(v => hour >= v[0] - 0.12 && hour <= v[1] + 0.4);
  const P = pose(o.dug), f = P.fwd, r = unit(cross(f, [0, 0, 1])), up = cross(r, f), tall = cam.mode === 'ride' ? 0.72 : W < H ? 0.62 : 0.40, ty = tall, tx = tall * W / H;
  const near = 0.02, E = P.eye;
  // clip from world, depth near/z: nearest is 1, far off is 0
  const vp = [r[0] / tx, up[0] / ty, 0, f[0], r[1] / tx, up[1] / ty, 0, f[1], r[2] / tx, up[2] / ty, 0, f[2], -dot(r, E) / tx, -dot(up, E) / ty, near, -dot(f, E)];
  const c = D.cuts.find(c => c.saw.some(s => hour >= s[0] && hour < s[1])) ?? null;
  let kerf = [0, 0, 1, 0], way = [0, 0, 1, -99], tip = null, dv = null, dn = null, leave = [0, 0, 0], leaving = -1;
  const waiting = c ?? D.cuts.find(x => x.saw.length > 1 && hour >= x.saw[0][1] && hour < x.h);      // a cut left half way stays open
  if (waiting) {
    const total = waiting.saw.reduce((s, a) => s + a[1] - a[0], 0), got = waiting.saw.reduce((s, a) => s + clamp(hour, a[0], a[1]) - a[0], 0) / total;
    const n = waiting.n, d = unit(cross(n, [n[2], n[0], n[1]])), m = sub(waiting.mid, n.map(x => x * (dot(waiting.mid, n) - waiting.s))), at = dot(m, d) + lerp(-waiting.reach, waiting.reach, got);
    kerf = [...n, waiting.s]; way = [...d, at]; if (c) tip = [add(m, d, at - dot(m, d)), cross(n, d), waiting.reach];
  }
  if (vis) {
    const x = D.cuts.find(c => c.h > vis[0] && Math.abs(c.h - vis[1]) < 0.1) ?? D.cuts.find(c => c.saw.some(s => Math.abs(s[1] - vis[1]) < 0.1)), rigTrip = Math.abs(vis[1] - D.rig[0]) < 0.1;
    dn = x ? x.n : FOOTN; const base = x ? add(x.mid, x.n, x.tip + 0.85) : add(FOOT, FOOTN, 5.6);
    const away = hour < vis[0] ? ((vis[0] - hour) / 0.12) ** 2 * 30 : hour > vis[1] ? ((hour - vis[1]) / 0.4) ** 2 * 34 : 0; dv = add(base, dn, away);
    const cut = x && Math.abs(x.h - vis[1]) < 0.1 && hour >= x.h ? x : null; if (cut && away < 25) { leaving = D.cuts.indexOf(cut); leave = dn.map(z => z * away); }
  }
  const state = hour < D.rig[0] ? 0 : hour < D.rig[1] ? 1 : hour < 196.4 ? 2 : 0;
  const face = o.rig_key > 0 ? D.x_hi - o.layer * D.layer : 99;
  const fight = D.fights.find(x => hour >= x[0] && hour <= x[1]), ANT = 0.25;      // tonnes in an ant: a guess, the same one as the sprite view's
  const workers = Math.min(o.workers_t / ANT, 200), guards = Math.min(o.soldiers_t / ANT, 180), nAnts = q.has('noants') ? 0 : Math.ceil(workers + guards);
  const inside = cam.mode === 'ride' && cam.ride > 0.25 || len(sub(E, DOOR)) < 1.2, lampOn = lamp === 'on' ? Math.max(1, 0.3 * Math.max(0, len(E) - 7) ** 2) : lamp === 'off' ? 0 : Math.max(inside ? 0.9 : 0, (1 - k.lit) * 0.3 * Math.max(1, Math.max(0, len(sub(E, cam.mode === 'orbit' ? cam.at : [0, 0, 0])) - (cam.mode === 'orbit' && len(cam.at) > 2 ? 0 : 6)) ** 2));
  block.length = 0;
  block.push(...vp, ...E, H / 2 / ty, ...r, tx, ...up, ty, ...f, near, ...k.sun, k.lit, ...k.sat, k.sin, hour, wall, target * px, lampOn,
    face, face - D.layer, D.top - o.deep, state, ...FIELD, o.bowl, ...DOOR, 0, o.dug, done, leaving, dots, ...leave, 0, ...kerf, ...way, ...(dv ?? [0, 0, 0]), dv ? 1 : 0, ...(dn ?? [0, 0, 1]), 0,
    ...FOOT, 0, ...FOOTN, 0, ...S.radii, S.scale, S.waves.length, S.flats.length, S.dents.length, D.segs.length, olivine, workers, guards, 0, ...FOOT, fight ? 1 : 0, ...still);
  // sparks and thrown things, added as light
  const g = [], glow = (p, s, c) => g.push(...p, s, ...c, 0), rnd = i => { const x = Math.sin(i * 127.1 + 11.7) * 43758.5; return x - Math.floor(x); };
  if (tip) for (let i = 0; i < 26; i++) { const s = (rnd(i + Math.floor(wall * 9) * 31) - 0.5) * 2 * tip[2] * 0.7; glow(add(tip[0], tip[1], s), 0.07 + 0.12 * rnd(i + 5), [3.2, 1.5, 0.45]); }
  if (state === 1 && o.rig_on) {
    const x = face - D.layer, zz = D.top - o.deep; for (let i = 0; i < 24; i++) glow([x + 0.05, (rnd(i + Math.floor(wall * 11) * 17) - 0.5) * 10, zz], 0.05 + 0.1 * rnd(i + 9), [2.6, 1.0, 0.25]);
    const e = unit(sub([1, 0, 0], FOOTN.map(x => x * FOOTN[0]))), y = cross(FOOTN, e), b = (wall % 1); for (let i = 0; i < 9; i++) glow(add(add(FOOT, FOOTN, 1.32), y, 2.3 + b * 6 + i * 6), 0.09 + 0.02 * i, [2.4 * (1 - i / 10), 0.8 * (1 - i / 10), 0.2]);
  }
  if (fight) { const aim = fight[2] === 'rig' ? add(FOOT, FOOTN, 1.8) : dv ?? FOOT; for (let i = 0; i < 40; i++) { const a = rnd(i) * 6.28, u = (wall * 0.9 + rnd(i + 70)) % 1, s = add(FOOT, [Math.cos(a) * (1.8 + 1.6 * rnd(i + 3)), Math.sin(a) * (1.8 + 1.6 * rnd(i + 3)), 0.1]), p = add(s, sub(aim, s), u); p[2] += Math.sin(u * 3.14) * 0.35; glow(p, 0.07, [3, 0.9, 0.2]); } }
  const key = [o.rig_key, o.bowl, o.dug, done, leaving, leave[0], way[3], state, dv?.[0], k.sun[0]].map(x => (+x || 0).toFixed(2)).join();
  const grow = !keep || !!(vis && (leaving >= 0 || dv && len(sub(dv, lastDrone)) > 0.01)); lastDrone = dv ?? [0, 0, 0];      // a drone on the move is part of the field
  const fresh = grow && key !== bakedKey; if (grow) bakedKey = key;
  return { u: new Float32Array(block), g: new Float32Array(g), n: Math.min(nAnts, eng.ANTS), fresh, grow, o, k };
}
function hud(o, k) {
  $('h').textContent = Math.floor(hour); line.value = hour; line.setAttribute('aria-valuetext', `hour ${Math.floor(hour)}`);
  $('play').textContent = playing ? 'Pause' : 'Play';
  const drone = D.cuts.reduce((s, c) => s + (c.h <= hour ? c.t : 0), 0), all = R[0][col.mass_t];
  for (const [id, v] of [['left', o.mass_t], ['drone', drone], ['rig', o.rig_t], ['ate', o.eaten_t + o.hollow_t]]) { $('b_' + id).style.width = v / all * 100 + '%'; $('v_' + id).textContent = fmt(v) + ' t'; }
  $('v_dug').textContent = fmt(o.hollow_t / 4.5, 1) + ' m³'; $('light').textContent = sunHeld ? 'sun held still' : k.lit > 0.5 ? 'in sunlight' : 'in the giant’s shadow';
  $('count').textContent = eng.stats.splats ? fmt(eng.stats.splats / 1000) + ',000 splats' : ''; talk();
}
// Draw as little as shows. Nothing moves: nothing is drawn. Only the clock runs: 30 pictures a second of ants, and the
// rock's own splats (the costly part) ten times a second. The camera moves: everything, with the screen up to 60.
const PIXELS = 4.5e6, full = () => Math.min(devicePixelRatio, 2), fits = (r, most) => Math.min(r, Math.sqrt(most / Math.max(1, cv.clientWidth * cv.clientHeight)));
let busy = false, drawn = 0, grown = 0, sigCam = '', sigAll = '', calm = 0, sharp = false, work = { frames: 0, grown: 0 };
function tick(now) {
  requestAnimationFrame(tick);
  if (busy || document.hidden) { last = now; return; }
  const dt = Math.min(0.1, (now - last) / 1000); last = now;
  if (cam.goal) { let far = 0; for (const k of ['yaw', 'pitch', 'dist']) { const d = cam.goal[k] - cam[k]; cam[k] += d * Math.min(1, dt * 4); far += Math.abs(d); } cam.at = cam.at.map((x, i) => lerp(x, cam.goal.at[i], Math.min(1, dt * 4))); if (far < 0.002) cam.goal = null; }
  if (cam.mode === 'ride') cam.ride = Math.min(1, cam.ride + dt / 16);
  if (held.size) { const p = pose(0), r = unit(cross(p.fwd, [0, 0, 1])), ax = [p.fwd, r, [0, 0, 1]], v = Math.max(0.6, Math.min(8, (len(cam.eye) - 5) * 0.7)); for (const c of held) { const to = add(cam.eye, ax[MOVE[c][0]], MOVE[c][1] * v * dt), e = 0.05; let d = depth(to); if (d < ROOM && d < depth(cam.eye)) { const n = unit([0, 1, 2].map(i => depth(to.map((x, j) => x + (i === j) * e)) - depth(to.map((x, j) => x - (i === j) * e)))); cam.eye = add(to, n, ROOM - d); } else cam.eye = to; } }
  if (playing) { wall += dt; setHour(hour + dt * rate); if (hour >= span) playing = false; }
  const view = [cam.mode, cam.yaw, cam.pitch, cam.dist, ...cam.at, ...cam.eye, cam.ride, ...cam.look, cv.clientWidth, cv.clientHeight, devicePixelRatio, dots, lamp, !!sunHeld, target, ratio].join(), all = view + hour;
  const turned = view !== sigCam, stirred = all !== sigAll;
  if (stirred) { calm = now; sharp = false; } else if (sharp || now - calm < 200) return;
  if (stirred && now - drawn < (turned ? 15 : 31)) return;
  const crisp = !stirred, most = crisp ? 1.2e7 : PIXELS, px = fits(crisp ? full() : ratio, most);      // once it is still, one picture at the screen's full sharpness
  sigCam = view; sigAll = all; drawn = now; sharp = crisp;
  const W = Math.max(64, Math.round(cv.clientWidth * px)), H = Math.max(64, Math.round(cv.clientHeight * px)); eng.size(W, H); eng.w = W; eng.h = H;
  const f = build(px, now - grown < 95 && !turned && !crisp); hud(f.o, f.k); if (f.grow) { grown = now; work.grown++; } work.frames++; busy = true;
  eng.frame(f.u, f.g, f.n, f.fresh, f.grow).finally(() => {
    busy = false; frames++;
    if (q.has('px') || crisp || !f.grow) return;                       // keep the load down: coarser splats first, then fewer pixels
    const ms = eng.stats.ms, load = eng.stats.load;
    if (load > 0.9) { target = Math.min(12, target * Math.min(1.5, 1.1 * Math.sqrt(load))); eng.stats.load = 0; slow = quick = 0; return; }     // out of room: at once, not after a while
    if (ms > 16) { slow++; quick = 0; } else if (ms < 7) { quick++; slow = 0; } else slow = quick = 0;
    if (slow > 5) { slow = 0; if (target < 3.2) target *= 1.12; else ratio = Math.max(0.8, ratio * 0.88); }
    if (quick > 60) { quick = 0; if (ratio < full() - 0.01) ratio = Math.min(full(), ratio * 1.12); else if (target > 1.9 && load < 0.7) target = Math.max(1.9, target / 1.08); }
  });
}
let frames = 0;
try {
  eng = await start(cv, { small: q.has('small'), onstep: s => { $('wait').textContent = 'Growing the rock: ' + s + '…'; }, onerror: m => { console.error(m); $('oops').hidden = false; $('oops').textContent = m.slice(0, 400); } });
  document.body.classList.add('on'); line.value = hour; if (q.get('v')) { go(q.get('v')); if (cam.goal) { Object.assign(cam, cam.goal); cam.goal = null; } if (q.has('ride')) cam.ride = +q.get('ride'); }
  addEventListener('hashchange', () => { const v = location.hash.slice(1); if (v === 'ride' || VIEWS[v]) go(v); }); const v = location.hash.slice(1); if (v === 'ride' || VIEWS[v]) go(v); else if (!q.get('v')) mark('whole');
  window.splats = { eng, cam, get frames() { return frames; }, setHour, stats: eng.stats, get tune() { return [target, ratio]; }, work, depth };
  if (q.has('once')) {      // for a picture without a screen: one frame, read back at once
    const [W, H] = q.get('once').split('x').map(Number); eng.size(W, H); eng.w = W; eng.h = H;
    window.shoot = () => { const f = build(); hud(f.o, f.k); const done = eng.frame(f.u, f.g, f.n, true); const png = cv.toDataURL(); return done.then(() => png); };
  } else requestAnimationFrame(tick);
} catch (e) { console.error(e); document.body.classList.add('none'); $('wait').textContent = e.message; }

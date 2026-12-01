/* Same Nickel v2: deterministic engine. No DOM, no randomness after map generation.
   A match is (seed, parsed replies per rouse); any tape replays exactly.
   The two sides are different animals: the probe builds a chain (rig → pile → drone → furnace) and
   commands named units under policies; the hive sets weights and the swarm allocates itself. */
(function (root) {
  'use strict';
  const CFG = {
    V: 4, ROUSE: 24, MAX_ROUSES: 20, TARGET: 1800, AT: 0.05, ECL_PERIOD: 20, ECL_DARK: 4, HOME_FIX: 3,
    BORE: 24, PILE_CAP: 60, ALARM_H: 12,
    P: {
      home: 'RING', hull: 120, pd: 6, sense: 3,
      kinds: {
        drone: { cost: 20, hours: 6, hp: 3, atk: 0, speed: 1, cargo: 20 },
        lancer: { cost: 30, hours: 8, hp: 6, atk: 2.5, speed: 1.2, cargo: 0 },
        rig: { cost: 30, hours: 6, hp: 8, atk: 0, speed: 0.7, cargo: 0, cut: 5, anchor: 3 }
      },
      furnace: { cost: 40, hours: 10, rate: 5 }
    },
    A: {
      home: 'NEST', hull: 60, pd: 1.5, sense: 1.2, yield: 0.65, chambers: 3,
      kinds: {
        worker: { cost: 5, hours: 2, hp: 1, atk: 0, speed: 0.8, cargo: 4, cut: 2 },
        soldier: { cost: 8, hours: 3, hp: 1.5, atk: 0.7, speed: 1, cargo: 0 }
      }
    }
  };
  function rng32(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
  const other = S => (S === 'P' ? 'A' : 'P');
  const kindOf = u => CFG[u.side].kinds[u.kind];
  const sunlit = h => (h % CFG.ECL_PERIOD) < CFG.ECL_PERIOD - CFG.ECL_DARK;
  const rockIds = s => Object.keys(s.sites).filter(id => id[0] === 'M');
  const r1 = n => Math.round(n * 10) / 10;
  const roeFor = (side, id) => side.policy.roeAt[id] || side.policy.roe;

  const MODES = ['race', 'exodus', 'deathmatch'];
  function newGame(seed, mode, v) {
    seed = (seed >>> 0) || 1;
    const r = rng32(seed);
    const sites = { RING: { x: 0, y: 0, home: 'P' }, NEST: { x: 26, y: r1(r() * 4 - 2), home: 'A' } };
    const rocks = [];
    for (let c = 0; c < 5; c++) {
      const cx = 5 + c * 4, cy = r() * 7 - 3.5; let n = 0, guard = 0;
      while (n < 4 && guard++ < 800) {
        const x = cx + (r() - 0.5) * 3.2, y = cy + (r() - 0.5) * 4.4;
        if (Math.abs(y) > 6.3 || !rocks.every(q => Math.hypot(q.x - x, q.y - y) >= 1.15)) continue;
        rocks.push({ x: r1(x), y: r1(y), ni: Math.round(200 + r() * 200) }); n++;
      }
    }
    rocks.sort((a, b) => a.x - b.x);
    rocks.forEach((q, i) => { sites['M-' + String(i + 1).padStart(2, '0')] = { x: q.x, y: q.y, ni: q.ni, ni0: q.ni, took: { P: 0, A: 0 }, rig: null, pile: 0, bore: 0, wreck: { P: 0, A: 0 }, hot: 0 }; });
    const base = () => ({ bank: 0, hull: 0, know: { rocks: {}, contact: null, home: null, fix: 0 }, mined: {}, gap: {}, gapFrom: {}, sight: {}, lastSeen: {}, peak: 0, seenNow: [], evIdx: 0, bet: null, ledger: [], lastGraded: null, note: '', n: 0, stats: { delivered: 0, lost: 0, killed: 0, built: 0, salvaged: 0 }, bankPrev: 0, iv: { inn: 0, spent: 0, eaten: 0, salv: 0 } });
    const P = Object.assign(base(), { bank: 80, hull: CFG.P.hull, ore: 0, furnaces: 1, queue: [], policy: { escort: 0, fallback: [], reserve: 0, onFire: 'flee', roe: 'hold', roeAt: {} } });
    const A = Object.assign(base(), { hull: CFG.A.hull, pools: { worker: 30, soldier: 0 }, hatching: [], forage: {}, guard: {}, split: { worker: 0.6, soldier: 0.1, bank: 0.3 }, policy: { alarm: 0, roe: 'hold', roeAt: {} }, alarm: { at: null, until: 0 } });
    A.know.home = 0; P.bankPrev = P.bank;
    const s = { v: v === 3 ? 3 : CFG.V, mode: MODES.includes(mode) ? mode : 'race', seed, hour: 0, rouse: 0, sites, units: [], events: [], over: null, sides: { P, A } };
    for (const S of ['P', 'A']) for (const id of rockIds(s)) s.sides[S].know.rocks[id] = { ni: sites[id].ni, at: 0 };
    for (let i = 0; i < 4; i++) spawn(s, 'P', 'drone');
    spawn(s, 'P', 'rig');
    for (let i = 0; i < 12; i++) spawn(s, 'A', 'worker');
    for (let i = 0; i < 4; i++) spawn(s, 'A', 'soldier');
    return s;
  }
  function spawn(s, S, kind) {
    const side = s.sides[S], home = s.sites[CFG[S].home]; side.n++;
    const id = ({ drone: 'D', lancer: 'L', rig: 'R', worker: 'w', soldier: 's' })[kind] + side.n;
    const u = { id, side: S, kind, x: home.x, y: home.y, hp: CFG[S].kinds[kind].hp, cargo: 0, order: { do: 'home', at: CFG[S].home }, phase: 'go', since: s.rouse };
    s.units.push(u); return u;
  }
  function ev(s, vis, type, d) { s.events.push(Object.assign({ h: s.hour, vis, type }, d)); }
  function moveTo(u, t, speed) { const d = dist(u, t); if (d <= speed) { u.x = t.x; u.y = t.y; return true; } u.x += (t.x - u.x) / d * speed; u.y += (t.y - u.y) / d * speed; return false; }
  function setOrder(s, u, o) { u.order = { do: o.do, at: o.at }; u.since = s.rouse; u.next = null; u.phase = (o.do === 'haul' || o.do === 'forage') ? (u.cargo + (u.scrap || 0) >= kindOf(u).cargo - 1e-9 ? 'back' : 'out') : 'go'; }
  // nickel and diming: every body is its build nickel, and a kill leaves that nickel lying where it fell
  const wreckOf = site => (site && site.wreck ? site.wreck.P + site.wreck.A : 0);
  // rules v3 counted a rig on a dead rock as live, which sent drones on one last empty trip; v4 asks for something to carry
  const live = (s, site) => !!(site && ((site.rig && (s.v === 3 || site.ni > 0)) || site.pile > 0 || wreckOf(site) > 0));
  function feed(s, n) { const A = s.sides.A, sp = A.split; A.bank += n * sp.bank; A.pools.worker += n * sp.worker; A.pools.soldier += n * sp.soldier; A.iv.inn += n; }
  function drop(s, id, side, t) {
    const site = s.sites[id];
    if (site.home === 'P') { s.sides.P.ore += t; s.sides.P.stats.salvaged += t; } else if (site.home === 'A') { feed(s, t); s.sides.A.stats.salvaged += t; } else site.wreck[side] += t;
  }
  function scoop(site, room, mine) { let got = 0; for (const k of [mine, other(mine)]) { const m = Math.max(0, Math.min(room - got, site.wreck[k])); site.wreck[k] -= m; got += m; } return got; }

  function fallback(s, u, from, why) {
    for (const id of s.sides.P.policy.fallback) if (id !== from && live(s, s.sites[id]) && !(s.sites[id].hot > s.hour)) { setOrder(s, u, { do: 'haul', at: id }); ev(s, 'P', 'fallback', { unit: u.id, from, to: id, why }); return; }
    u.order = { do: 'home', at: 'RING' }; u.phase = 'go'; u.next = null; ev(s, 'P', 'idle', { unit: u.id, at: from, why });
  }
  function unload(s, u) {
    const side = s.sides[u.side], sc = u.scrap || 0; if (u.cargo <= 0 && sc <= 0) return;
    if (u.side === 'P') { side.ore += u.cargo; side.iv.inn += u.cargo; } else feed(s, u.cargo * CFG.A.yield + sc);
    side.stats.delivered += u.cargo + sc; u.cargo = 0; u.scrap = 0;
  }

  function act(s, u) {
    const k = kindOf(u), home = s.sites[CFG[u.side].home], o = u.order, side = s.sides[u.side];
    if (u.kind === 'rig') {
      if (o.do !== 'anchor') { moveTo(u, home, k.speed); return; }
      const rock = s.sites[o.at];
      if (!moveTo(u, rock, k.speed)) return;
      if (!rock.rig && rock.ni > 0) { rock.rig = { id: u.id, hp: u.hp, left: k.anchor }; u.gone = true; ev(s, 'P', 'anchor', { unit: u.id, at: o.at }); }
      else { ev(s, 'P', 'rigblocked', { unit: u.id, at: o.at }); u.order = { do: 'home', at: 'RING' }; }
      return;
    }
    if (o.do === 'haul') {
      const rock = s.sites[o.at];
      if (u.phase === 'out') { if (moveTo(u, rock, k.speed)) u.phase = 'load'; return; }
      if (u.phase === 'load') {
        const got = scoop(rock, k.cargo - u.cargo, 'P'); if (got) { u.cargo += got; side.stats.salvaged += got; side.iv.salv += got; }
        const take = Math.min(k.cargo - u.cargo, rock.pile); rock.pile -= take; u.cargo += take;
        if (u.cargo >= k.cargo - 1e-9) { u.phase = 'back'; return; }
        const coming = (rock.rig && (rock.ni > 0 || rock.pile > 0)) || s.units.some(x => x.kind === 'rig' && x.order.do === 'anchor' && x.order.at === o.at);
        if (!coming && rock.pile <= 0 && wreckOf(rock) <= 0) { if (u.cargo > 0) { u.phase = 'back'; u.next = 'fallback'; } else fallback(s, u, o.at, rock.rig ? 'dry' : 'no rig'); }
        return;
      }
      if (moveTo(u, home, k.speed)) { unload(s, u); if (u.next === 'fallback' || !live(s, rock)) fallback(s, u, o.at, 'spent'); else u.phase = 'out'; }
      return;
    }
    if (o.do === 'forage') {
      const rock = s.sites[o.at];
      if (u.phase === 'out') { if (moveTo(u, rock, k.speed)) u.phase = 'work'; return; }
      if (u.phase === 'work') {
        const room = k.cargo - u.cargo - (u.scrap || 0);
        if (wreckOf(rock) > 0) { const m = scoop(rock, Math.min(k.cut, room), 'A'); u.scrap = (u.scrap || 0) + m; side.stats.salvaged += m; side.iv.salv += m; }
        else if (rock.pile > 0) { const m = Math.min(k.cut, room, rock.pile); rock.pile -= m; u.cargo += m; rock.took.P -= m; rock.took.A += m; s.sides.P.iv.eaten += m; side.iv.eaten += m; }
        else if (rock.ni <= 0) { u.phase = 'back'; return; }
        else if (rock.bore < CFG.BORE) { rock.bore += 1; if (rock.bore >= CFG.BORE) ev(s, 'A', 'bud', { at: o.at }); }
        else { const m = Math.min(k.cut, room, rock.ni); rock.ni -= m; u.cargo += m; rock.took.A += m; side.mined[o.at] = (side.mined[o.at] || 0) + m; if (rock.ni <= 1e-9) rock.ni = 0; }
        if (u.cargo + (u.scrap || 0) >= k.cargo - 1e-9 || (rock.ni <= 0 && rock.pile <= 0 && wreckOf(rock) <= 0)) u.phase = 'back';
        return;
      }
      if (moveTo(u, home, k.speed)) { unload(s, u); u.phase = 'out'; }
      return;
    }
    if (o.do === 'hold') { moveTo(u, s.sites[o.at], k.speed); return; }
    if (o.do === 'escort') { moveTo(u, s.sites[u.esc || 'RING'], k.speed); return; }
    if (moveTo(u, home, k.speed)) { unload(s, u); if (u.hp < k.hp) u.hp = Math.min(k.hp, u.hp + 1); }
  }

  function rigs(s) {
    const P = s.sides.P, k = CFG.P.kinds.rig;
    for (const id of rockIds(s)) {
      const rock = s.sites[id]; if (!rock.rig) continue;
      if (rock.rig.left > 0) { rock.rig.left--; continue; }
      const m = Math.max(0, Math.min(k.cut, rock.ni, CFG.PILE_CAP - rock.pile));
      rock.ni -= m; rock.pile += m; rock.took.P += m; P.mined[id] = (P.mined[id] || 0) + m;
      if (rock.ni <= 1e-9 && rock.ni !== 0) rock.ni = 0;
      if (rock.ni === 0 && !rock.dry) { rock.dry = s.hour; ev(s, 'P', 'dry', { at: id }); }
    }
  }
  function buildP(s) {
    const P = s.sides.P, q = P.queue; if (!q.length) return;
    const it = q[0], spec = it.kind === 'furnace' ? CFG.P.furnace : CFG.P.kinds[it.kind];
    if (it.left == null) {
      if (P.bank - spec.cost >= P.policy.reserve && P.bank >= spec.cost) { P.bank -= spec.cost; P.iv.spent += spec.cost; it.left = spec.hours; }
      else { if (!it.warned) { it.warned = 1; ev(s, 'P', 'stall', { kind: it.kind, need: spec.cost + P.policy.reserve }); } return; }
    }
    it.left--;
    if (it.left <= 0) {
      q.shift(); P.stats.built++;
      if (it.kind === 'furnace') { P.furnaces++; ev(s, 'P', 'built', { kind: 'furnace' }); return; }
      const u = spawn(s, 'P', it.kind); if (it.then) setOrder(s, u, it.then);
      ev(s, 'P', 'built', { kind: it.kind, unit: u.id, then: it.then || null });
    }
  }
  function broodA(s) {
    const A = s.sides.A, K = CFG.A.kinds;
    while (A.hatching.length < CFG.A.chambers) {
      const can = ['worker', 'soldier'].filter(k => A.pools[k] >= K[k].cost).sort((a, b) => A.pools[b] / K[b].cost - A.pools[a] / K[a].cost)[0];
      if (!can) break;
      A.pools[can] -= K[can].cost; A.iv.spent += K[can].cost; A.hatching.push({ kind: can, left: K[can].hours });
    }
    for (const h of A.hatching) h.left--;
    for (let i = 0; i < A.hatching.length;) { if (A.hatching[i].left <= 0) { spawn(s, 'A', A.hatching.splice(i, 1)[0].kind); A.stats.built++; } else i++; }
  }
  // largest-remainder split of n bodies over weights
  function shares(w, n) {
    const ids = Object.keys(w), sum = ids.reduce((a, k) => a + w[k], 0); if (!ids.length || sum <= 0) return {};
    const sc = sum > 1 ? 1 / sum : 1, out = {}, rem = []; let used = 0;
    for (const k of ids) { const x = w[k] * sc * n, f = Math.floor(x + 1e-9); out[k] = f; used += f; rem.push([x - f, k]); }
    let left = Math.round(Math.min(1, sum) * n) - used; rem.sort((a, b) => b[0] - a[0] || (a[1] < b[1] ? -1 : 1));
    for (const [, k] of rem) { if (left <= 0) break; out[k]++; left--; }
    return out;
  }
  function assign(s, us, want, verb, restAt) {
    const have = {}, free = [];
    for (const u of us) { const at = u.order.at; if (u.order.do === verb && want[at] && (have[at] || 0) < want[at]) have[at] = (have[at] || 0) + 1; else free.push(u); }
    for (const at of Object.keys(want)) {
      let need = want[at] - (have[at] || 0); if (need <= 0) continue;
      free.sort((a, b) => (dist(a, s.sites[at]) - dist(b, s.sites[at])) || (a.id < b.id ? -1 : 1));
      while (need > 0 && free.length) { setOrder(s, free.shift(), { do: verb, at }); need--; }
    }
    for (const u of free) if (u.order.do !== 'home') setOrder(s, u, { do: 'home', at: restAt });
  }
  function allocAnts(s) {
    const A = s.sides.A, ws = s.units.filter(u => u.side === 'A' && u.kind === 'worker'), ss = s.units.filter(u => u.side === 'A' && u.kind === 'soldier');
    const fw = {}; let tot = 0, ok = 0;
    for (const id of Object.keys(A.forage)) { tot += A.forage[id]; const site = s.sites[id]; if (site && (site.ni > 0 || site.pile > 0 || wreckOf(site) > 0)) { fw[id] = A.forage[id]; ok += A.forage[id]; } }
    if (ok > 0 && tot > ok) for (const id of Object.keys(fw)) fw[id] *= Math.min(1, tot) / ok;   // dead trails hand their bodies to the live ones
    assign(s, ws, shares(fw, ws.length), 'forage', 'NEST');
    const want = {}; let pool = ss.length;
    if (A.policy.alarm > 0 && A.alarm.at && s.hour < A.alarm.until) { const k = Math.min(pool, Math.round(A.policy.alarm * ss.length)); if (k > 0) { want[A.alarm.at] = k; pool -= k; } }
    const g = shares(A.guard, pool); for (const id of Object.keys(g)) if (g[id] > 0 && s.sites[id]) want[id] = (want[id] || 0) + g[id];
    assign(s, ss, want, 'hold', 'NEST');
  }
  function allocEscort(s) {
    const P = s.sides.P, ls = s.units.filter(u => u.side === 'P' && u.kind === 'lancer' && u.order.do === 'escort');
    if (!ls.length) return;
    const cnt = {}; for (const u of s.units) if (u.side === 'P' && u.order.do === 'haul') cnt[u.order.at] = (cnt[u.order.at] || 0) + 1;
    const n = P.policy.escort, need = {};
    if (n > 0) for (const id of Object.keys(cnt)) need[id] = Math.ceil(cnt[id] / n);
    // rocks that drew fire in the last day come first, then the busiest
    const hot = id => (s.sites[id].hot > s.hour ? 1 : 0), order = Object.keys(need).sort((a, b) => hot(b) - hot(a) || cnt[b] - cnt[a] || (a < b ? -1 : 1)), pool = ls.slice(), got = {};
    for (const id of order) { let k = need[id]; while (k > 0 && pool.length) { pool.sort((a, b) => ((b.esc === id) - (a.esc === id)) || dist(a, s.sites[id]) - dist(b, s.sites[id]) || (a.id < b.id ? -1 : 1)); got[pool.shift().id] = id; k--; } }
    for (const u of ls) u.esc = got[u.id] || 'RING';
  }

  function combat(s) {
    const P = s.sides.P, A = s.sides.A;
    for (const id of Object.keys(s.sites)) {
      const site = s.sites[id], here = { P: [], A: [] };
      for (const u of s.units) if (!u.gone && dist(u, site) < CFG.AT) here[u.side].push(u);
      const atk = { P: here.P.reduce((a, u) => a + kindOf(u).atk, 0) + (site.home === 'P' ? CFG.P.pd : 0), A: here.A.reduce((a, u) => a + kindOf(u).atk, 0) + (site.home === 'A' ? CFG.A.pd : 0) };
      // lancers collapse an unguarded bud
      if (site.bore > 0 && !here.A.length && roeFor(P, id) === 'free') {
        const n = here.P.filter(u => u.kind === 'lancer').length;
        if (n) { const was = site.bore; site.bore = Math.max(0, site.bore - 4 * n); if (was >= CFG.BORE && site.bore < CFG.BORE) ev(s, '*', 'collapse', { at: id }); }
      }
      const tgtP = here.P.length > 0 || !!site.rig || site.home === 'P', tgtA = here.A.length > 0 || site.home === 'A';
      if (!here.P.length && !here.A.length) continue;
      if (site.home === 'P' && !here.A.length) continue;
      if (site.home === 'A' && !here.P.length) continue;
      const fire = (roeFor(P, id) === 'free' && atk.P > 0 && tgtA) || (roeFor(A, id) === 'free' && atk.A > 0 && tgtP);
      if (!fire || !(tgtP && tgtA)) continue;
      if (atk.A > 0 && !site.home) site.hot = s.hour + 24;
      const hits = [], hull = {}; let rigHit = 0;
      let dmg = atk.P;
      for (const t of here.A.slice().sort((a, b) => (kindOf(b).atk > 0) - (kindOf(a).atk > 0))) { if (dmg <= 0) break; const d = Math.min(dmg, t.hp); hits.push([t, d]); dmg -= d; }
      if (dmg > 0 && site.home === 'A') hull.A = dmg;
      dmg = atk.A;
      for (const t of here.P.slice().sort((a, b) => (kindOf(b).atk > 0) - (kindOf(a).atk > 0))) { if (dmg <= 0) break; const d = Math.min(dmg, t.hp); hits.push([t, d]); dmg -= d; }
      if (dmg > 0 && site.rig) { rigHit = Math.min(dmg, site.rig.hp); site.rig.hp -= rigHit; dmg -= rigHit; }
      if (dmg > 0 && site.home === 'P') hull.P = dmg;
      const lost = [], fled = [];
      for (const [t, d] of hits) t.hp -= d;
      for (const [t] of hits) if (t.hp <= 1e-9 && !t.gone) { t.gone = true; s.sides[t.side].stats.lost++; s.sides[other(t.side)].stats.killed++; lost.push({ id: t.id, side: t.side, kind: t.kind, did: t.order.do, since: t.since }); drop(s, id, t.side, kindOf(t).cost + t.cargo + (t.scrap || 0)); }
      let rigLost = null;
      if (site.rig && site.rig.hp <= 1e-9) { rigLost = site.rig.id; site.rig = null; P.stats.lost++; A.stats.killed++; drop(s, id, 'P', CFG.P.kinds.rig.cost); }
      for (const O of Object.keys(hull)) s.sides[O].hull = Math.max(0, s.sides[O].hull - hull[O]);
      if (lost.some(u => u.side === 'A')) A.alarm = { at: id, until: s.hour + CFG.ALARM_H };
      if (P.policy.onFire === 'flee' && site.home !== 'P' && atk.A > atk.P) for (const u of here.P) if (u.kind === 'drone' && !u.gone) { fled.push(u.id); fallback(s, u, id, 'fire'); if (u.order.do === 'haul' && u.cargo > 0) u.phase = 'back'; }
      ev(s, '*', 'fight', { at: id, lost, fled, atk: { P: r1(atk.P), A: r1(atk.A) }, hull, rigHit: r1(rigHit), rigLost });
    }
    s.units = s.units.filter(u => !u.gone);
  }

  function knownSites(s, S) { return Object.keys(s.sites).filter(id => !(s.sites[id].home && s.sites[id].home !== S && s.sides[S].know.home == null)); }
  function nearestSite(s, S, p) { let best = null, bd = 1e9; for (const id of knownSites(s, S)) { const d = dist(p, s.sites[id]); if (d < bd) { bd = d; best = id; } } return best; }
  function sense(s, S) {
    const side = s.sides[S], O = other(S), R = CFG[S].sense;
    const eyes = s.units.filter(u => u.side === S).concat([s.sites[CFG[S].home]]);
    if (S === 'P') for (const id of rockIds(s)) if (s.sites[id].rig) eyes.push(s.sites[id]);
    const seen = s.units.filter(u => u.side === O && eyes.some(e => dist(e, u) <= R));
    side.seenNow = seen.map(u => u.id);
    if (seen.length) {
      if (side.know.contact == null) { side.know.contact = s.hour; ev(s, S, 'contact', { n: seen.length, near: nearestSite(s, S, seen[0]) }); }
      side.peak = Math.max(side.peak, seen.length);
      const tick = {};
      for (const u of seen) { const near = nearestSite(s, S, u), on = dist(u, s.sites[near]) < CFG.AT, c = tick[near] || (tick[near] = { w: 0, f: 0, wa: 0, fa: 0 }); if (kindOf(u).atk > 0) { c.f++; if (on) c.fa++; } else { c.w++; if (on) c.wa++; } }
      for (const id of Object.keys(tick)) { const g = side.sight[id] || (side.sight[id] = { w: 0, f: 0, wa: 0, fa: 0, first: s.hour, last: s.hour }), c = tick[id]; g.w = Math.max(g.w, c.w); g.f = Math.max(g.f, c.f); g.wa = Math.max(g.wa || 0, c.wa); g.fa = Math.max(g.fa || 0, c.fa); g.last = s.hour; side.lastSeen[id] = { w: c.w, f: c.f, wa: c.wa, fa: c.fa, h: s.hour }; }
      if (side.know.home == null && ++side.know.fix >= CFG.HOME_FIX) { side.know.home = s.hour; const h = s.sites[CFG[O].home]; ev(s, S, 'homefix', { x: h.x, y: h.y, how: 'trail' }); }
    }
    const oh = s.sites[CFG[O].home];
    if (side.know.home == null && eyes.some(e => dist(e, oh) <= R)) { side.know.home = s.hour; ev(s, S, 'homefix', { x: oh.x, y: oh.y, how: 'sight' }); }
    for (const id of rockIds(s)) {
      const rock = s.sites[id]; if (!eyes.some(e => dist(e, rock) <= R)) continue;
      const k = side.know.rocks[id], gap = k.ni - (side.mined[id] || 0) - rock.ni;
      if (gap > 0.01) { if (!side.gap[id]) side.gapFrom[id] = k.at; side.gap[id] = (side.gap[id] || 0) + gap; }
      k.ni = rock.ni; k.at = s.hour + 1; side.mined[id] = 0;
      if (S === 'P') k.bore = rock.bore; else { k.rig = !!rock.rig; k.pile = rock.pile; }
      k.wreck = { P: rock.wreck.P, A: rock.wreck.A };
    }
  }
  function end(s, winner, reason) { s.over = { winner, reason, hour: s.hour }; ev(s, 'S', 'over', { winner, reason }); }
  function checkEnd(s) {
    const P = s.sides.P, A = s.sides.A, T = CFG.TARGET, by = (a, b) => (Math.abs(a - b) < 1e-9 ? 'draw' : (a > b ? 'P' : 'A'));
    if (P.hull <= 0 || A.hull <= 0) return end(s, P.hull <= 0 && A.hull <= 0 ? 'draw' : (P.hull <= 0 ? 'A' : 'P'), 'hull');
    const late = s.hour >= CFG.ROUSE * CFG.MAX_ROUSES;
    if (s.mode === 'deathmatch') {   // only a dead home wins; the clock goes to the healthier hull, then to the bigger kill count
      if (late) { const h = by(P.hull / CFG.P.hull, A.hull / CFG.A.hull); return end(s, h !== 'draw' ? h : by(P.stats.killed, A.stats.killed), 'time'); }
      return;
    }
    if (s.mode === 'exodus') {       // the probe wins by leaving; the hive wins if it never does
      if (P.bank >= T) return end(s, 'P', 'target');
      if (late) return end(s, 'A', 'time');
    } else {
      if (P.bank >= T || A.bank >= T) return end(s, P.bank >= T && A.bank >= T ? by(P.bank, A.bank) : (P.bank >= T ? 'P' : 'A'), 'target');
      if (late) return end(s, by(P.bank, A.bank), 'time');
    }
    const pipe = rockIds(s).some(id => s.sites[id].ni > 0 || s.sites[id].pile > 0 || wreckOf(s.sites[id]) > 0) || P.ore > 0 || s.units.some(u => u.cargo > 0 || u.scrap > 0);
    const raid = s.units.some(u => (u.order.do === 'hold' || u.order.do === 'escort') && s.sites[u.order.at] && s.sites[u.order.at].home === other(u.side));
    if (!pipe && !raid) return end(s, s.mode === 'exodus' ? 'A' : by(P.bank, A.bank), 'dry');
  }
  function step(s) {
    if (s.over) return s;
    buildP(s); broodA(s); allocAnts(s); allocEscort(s);
    for (const u of s.units.slice()) act(s, u);
    s.units = s.units.filter(u => !u.gone);
    rigs(s);
    if (sunlit(s.hour)) { const P = s.sides.P, m = Math.min(P.ore, P.furnaces * CFG.P.furnace.rate); P.ore -= m; P.bank += m; }
    combat(s); sense(s, 'P'); sense(s, 'A');
    s.hour++; checkEnd(s);
    return s;
  }

  // ---- orders: a door that can refuse, and says how to fix it ----
  function normSite(v) { let t = String(v == null ? '' : v).trim().toUpperCase(); const m = t.match(/^M[-_ ]?(\d{1,2})$/); if (m) t = 'M-' + m[1].padStart(2, '0'); return t; }
  const num = (v, lo, hi, d) => { const x = Number(v); return isFinite(x) ? Math.max(lo, Math.min(hi, x)) : d; };
  function normOrder(s, kind, a) {
    if (!a || typeof a !== 'object') return { err: 'order needs a verb' };
    const d = String(a.do || '').toLowerCase();
    if (d === 'home' || d === 'idle') return { order: { do: 'home', at: 'RING' } };
    if (d === 'escort') return kind === 'lancer' ? { order: { do: 'escort', at: 'RING' } } : { err: `${kind} cannot escort; lancers do` };
    const at = normSite(a.at), ok = knownSites(s, 'P');
    if (!ok.includes(at)) return { err: `no known site "${a.at}"` };
    if (d === 'haul' || d === 'mine') return kind !== 'drone' ? { err: `${kind} cannot haul` } : at[0] !== 'M' ? { err: `haul needs a rock, not ${at}` } : { order: { do: 'haul', at } };
    if (d === 'anchor') return kind !== 'rig' ? { err: `${kind} cannot anchor; build rig@rock` } : at[0] !== 'M' ? { err: 'anchor needs a rock' } : { order: { do: 'anchor', at } };
    if (d === 'hold' || d === 'guard' || d === 'scout' || d === 'strike') return kind === 'rig' ? { err: 'rig: use anchor <rock>' } : { order: { do: 'hold', at } };
    return { err: `unknown verb "${a.do}" (haul · hold · escort · anchor · home)` };
  }
  function roeInto(pol, o, notes) {
    if (o.roe != null) { const r = String(o.roe).toLowerCase(); if (r === 'hold' || r === 'free') pol.roe = r; else notes.push(`roe[${o.roe}] ignored (hold|free)`); }
    if (o.roeAt && typeof o.roeAt === 'object') { const m = {}; for (const k of Object.keys(o.roeAt).slice(0, 24)) { const r = String(o.roeAt[k]).toLowerCase(), id = normSite(k); if (r === 'hold' || r === 'free') m[id] = r; } pol.roeAt = m; }
  }
  function weights(s, o, verbOk, notes, label) {
    const out = {}; if (!o || typeof o !== 'object') return null;
    const ok = knownSites(s, 'A');
    for (const k of Object.keys(o).slice(0, 24)) { const id = normSite(k), w = num(o[k], 0, 1, 0); if (!ok.includes(id) || !verbOk(id)) { notes.push(`${label} ${k}: no such target`); continue; } if (w > 0) out[id] = w; }
    const sum = Object.values(out).reduce((a, b) => a + b, 0);
    if (sum > 1.001) { for (const k of Object.keys(out)) out[k] /= sum; notes.push(`${label} weights summed ${r1(sum)}; scaled to 1`); }
    return out;
  }
  function applyOrders(s, S, o) {
    const side = s.sides[S], notes = [];
    if (!o || typeof o !== 'object') return notes;
    if (S === 'P') {
      const pol = side.policy, p = o.policy && typeof o.policy === 'object' ? o.policy : {};
      roeInto(pol, p, notes);
      if (p.escort != null) pol.escort = Math.round(num(p.escort, 0, 50, 0));
      if (p.reserve != null) pol.reserve = num(p.reserve, 0, 5000, 0);
      if (p.onFire != null) { const f = String(p.onFire).toLowerCase(); if (f === 'flee' || f === 'stay') pol.onFire = f; else notes.push(`on_fire[${p.onFire}] ignored (flee|stay)`); }
      if (Array.isArray(p.fallback)) pol.fallback = p.fallback.map(normSite).filter(id => id[0] === 'M' && s.sites[id]).slice(0, 20);
      if (Array.isArray(o.assign)) for (const a of o.assign.slice(0, 120)) {
        const u = a && s.units.find(x => x.side === 'P' && x.id.toUpperCase() === String(a.unit).toUpperCase());
        if (!u) { const rk = a && rockIds(s).find(id => s.sites[id].rig && s.sites[id].rig.id.toUpperCase() === String(a.unit).toUpperCase()); notes.push(rk ? `${a.unit} is anchored at ${rk} for good and takes no orders; to cut another rock write build → rig@M-nn` : `no unit "${a && a.unit}"`); continue; }
        const r = normOrder(s, u.kind, a);
        if (r.err) notes.push(`${u.id}: ${r.err}`); else if (r.order.do !== u.order.do || r.order.at !== u.order.at) setOrder(s, u, r.order);
      }
      if (Array.isArray(o.build)) {
        const keep = side.queue.filter(it => it.left != null), add = [];
        for (const b of o.build.slice(0, 10)) {
          const kind = String(typeof b === 'string' ? b : (b && b.kind)).toLowerCase();
          if (!['drone', 'lancer', 'rig', 'furnace'].includes(kind)) { notes.push(`cannot build "${kind}" (rig · drone · lancer · furnace)`); continue; }
          let then = null;
          if (kind === 'rig') { const r = normOrder(s, 'rig', { do: 'anchor', at: b && (b.at || (b.then && b.then.at)) }); if (r.err) { notes.push(`rig: ${r.err}; write rig@M-nn`); continue; } then = r.order; }
          else if (b && b.then && kind !== 'furnace') { const r = normOrder(s, kind, b.then); if (r.err) notes.push(`build ${kind}: ${r.err}`); else then = r.order; }
          add.push({ kind, left: null, then });
        }
        side.queue = keep.concat(add);
      }
    } else {
      roeInto(side.policy, o, notes);
      if (o.alarm != null) side.policy.alarm = num(o.alarm, 0, 1, 0);
      const f = weights(s, o.forage, id => id[0] === 'M', notes, 'forage'); if (f) side.forage = f;
      const g = weights(s, o.guard, () => true, notes, 'guard'); if (g) side.guard = g;
      if (o.split && typeof o.split === 'object') {
        const sp = { worker: num(o.split.worker, 0, 1, 0), soldier: num(o.split.soldier, 0, 1, 0), bank: num(o.split.bank, 0, 1, 0) }, sum = sp.worker + sp.soldier + sp.bank;
        if (sum <= 0) notes.push('brood/bank weights were all zero; kept the old split');
        else { if (Math.abs(sum - 1) > 0.01) notes.push(`brood/bank weights summed ${r1(sum)}; scaled to 1`); side.split = { worker: sp.worker / sum, soldier: sp.soldier / sum, bank: sp.bank / sum }; }
      }
    }
    return notes;
  }
  function setBet(s, S, b) {
    const side = s.sides[S]; if (!b || typeof b !== 'object') return null;
    let metric = String(b.metric || '').trim(); const m = metric.match(/^rock:\s*(.+)$/i);
    if (m) { const id = normSite(m[1]); if (!s.sites[id] || id[0] !== 'M') return `bet metric "${b.metric}" names no rock`; metric = 'rock:' + id; }
    else { metric = metric.toLowerCase(); if (!['bank', 'units', 'contacts'].includes(metric)) return `bet metric "${b.metric}" unknown (bank · units · contacts · rock:M-nn)`; }
    const op = b.op === '<=' || b.op === '<' || b.op === '≤' ? '<=' : '>=', value = Number(b.value);
    if (!isFinite(value)) return 'bet needs a number';
    side.bet = { metric, op, value, p: num(b.p, 0.01, 0.99, 0.5), h: s.hour }; return null;
  }
  function metricNow(s, S, metric) { const side = s.sides[S]; return metric === 'bank' ? r1(side.bank) : metric === 'units' ? s.units.filter(u => u.side === S).length : metric === 'contacts' ? side.peak : r1(s.sites[metric.slice(5)].ni); }
  function grade(s) {
    for (const S of ['P', 'A']) {
      const side = s.sides[S]; side.lastGraded = null; if (!side.bet) continue;
      const b = side.bet, actual = metricNow(s, S, b.metric), hit = b.op === '>=' ? actual >= b.value : actual <= b.value;
      const g = Object.assign({}, b, { actual, hit, brier: Math.pow(b.p - (hit ? 1 : 0), 2), gradedAt: s.hour });
      side.ledger.push(g); side.lastGraded = g; side.bet = null;
    }
  }
  function mark(s) { for (const S of ['P', 'A']) { const side = s.sides[S]; side.evIdx = s.events.length; side.gap = {}; side.gapFrom = {}; side.sight = {}; side.peak = 0; side.iv = { inn: 0, spent: 0, eaten: 0, salv: 0 }; side.bankPrev = side.bank; } s.rouse++; }
  function apply(s, S, reply) {
    const side = s.sides[S], notes = []; if (!reply || typeof reply !== 'object') return notes;
    if (typeof reply.note === 'string') side.note = reply.note.slice(0, 900);
    notes.push(...applyOrders(s, S, reply.orders));
    if (reply.bet) { const e = setBet(s, S, reply.bet); if (e) notes.push(e); }
    for (const n of notes) ev(s, S, 'refused', { text: n });
    return notes;
  }
  function siteAt(s, u) { for (const id of Object.keys(s.sites)) if (dist(u, s.sites[id]) < CFG.AT) return id; return null; }

  function view(s, S) {
    const side = s.sides[S], O = other(S), home = s.sites[CFG[S].home], R = CFG[S].sense;
    const own = s.units.filter(u => u.side === S), seen = s.units.filter(u => side.seenNow.includes(u.id)), groups = {};
    for (const u of seen) { const near = nearestSite(s, S, u), on = dist(u, s.sites[near]) < CFG.AT, g = groups[near] || (groups[near] = { near, w: 0, f: 0, wa: 0, fa: 0 }); if (kindOf(u).atk > 0) { g.f++; if (on) g.fa++; } else { g.w++; if (on) g.wa++; } }
    const eh = side.know.home != null ? s.sites[CFG[O].home] : null, led = side.ledger;
    const v = {
      side: S, mode: s.mode, hour: s.hour, rouse: s.rouse + 1, lastRouse: s.rouse, maxRouses: CFG.MAX_ROUSES, target: CFG.TARGET,
      bank: r1(side.bank), hull: r1(side.hull), hull0: CFG[S].hull, policy: JSON.parse(JSON.stringify(side.policy)), sunlit: sunlit(s.hour),
      nextDark: (() => { for (let h = s.hour; h < s.hour + 40; h++) if (!sunlit(h)) return h; return null; })(),
      iv: { inn: r1(side.iv.inn), spent: r1(side.iv.spent), eaten: r1(side.iv.eaten), salv: r1(side.iv.salv) }, dBank: r1(side.bank - side.bankPrev), nUnits: own.length, transit: r1(own.reduce((a, u) => a + u.cargo + (u.scrap || 0), 0)),
      units: own.map(u => ({ id: u.id, kind: u.kind, hp: r1(u.hp), hp0: kindOf(u).hp, x: r1(u.x), y: r1(u.y), cargo: r1(u.cargo), order: u.order, esc: u.esc || null, phase: u.phase, at: siteAt(s, u), eta: Math.ceil(dist(u, s.sites[u.order.do === 'escort' ? (u.esc || 'RING') : u.order.at] || home) / kindOf(u).speed) })),
      rocks: rockIds(s).map(id => {
        const site = s.sites[id], k = side.know.rocks[id];
        const row = { id, x: site.x, y: site.y, dist: r1(dist(home, site)), est: r1(k.ni), seenAt: k.at, gap: r1(side.gap[id] || 0), gapFrom: side.gapFrom[id], wreck: k.wreck ? { own: r1(k.wreck[S]), their: r1(k.wreck[O]) } : { own: 0, their: 0 }, hot: S === 'P' && site.hot > s.hour };
        if (S === 'P') { row.rig = site.rig ? { id: site.rig.id, hp: r1(site.rig.hp), left: site.rig.left } : null; row.pile = (site.rig || dist(home, site) <= R || own.some(u => dist(u, site) <= R)) ? r1(site.pile) : null; row.bore = k.bore ? r1(k.bore / CFG.BORE) : 0; }
        else { row.bore = r1(Math.min(1, site.bore / CFG.BORE)); row.rig = !!k.rig; row.pile = r1(k.pile || 0); }
        return row;
      }),
      home: { id: CFG[S].home, x: home.x, y: home.y }, enemyHome: eh ? { id: CFG[O].home, x: eh.x, y: eh.y, dist: r1(dist(home, eh)), since: side.know.home } : null,
      contactSince: side.know.contact, contacts: Object.values(groups), sight: JSON.parse(JSON.stringify(side.sight)), lastSeen: JSON.parse(JSON.stringify(side.lastSeen)),
      events: s.events.slice(side.evIdx).filter(e => e.vis === S || e.vis === '*'),
      graded: side.lastGraded, brier: led.length ? led.reduce((a, g) => a + g.brier, 0) / led.length : null, bets: led.length, note: side.note, over: s.over
    };
    if (S === 'P') { v.ore = r1(side.ore); v.furnaces = side.furnaces; v.queue = side.queue.map(it => ({ kind: it.kind, left: it.left, then: it.then || null })); }
    else { v.pools = { worker: r1(side.pools.worker), soldier: r1(side.pools.soldier) }; v.hatching = side.hatching.map(h => ({ kind: h.kind, left: h.left })); v.forage = Object.assign({}, side.forage); v.guard = Object.assign({}, side.guard); v.split = Object.assign({}, side.split); v.alarm = side.alarm.at && s.hour < side.alarm.until ? side.alarm.at : null; }
    return v;
  }
  function replay(seed, record, onTick, mode, v) {
    const s = newGame(seed, mode, v);
    for (const r of record) { if (s.over) break; grade(s); mark(s); apply(s, 'P', r.P); apply(s, 'A', r.A); for (let i = 0; i < CFG.ROUSE && !s.over; i++) { step(s); if (onTick) onTick(s); } }
    return s;
  }
  const SN = { CFG, MODES, newGame, step, grade, mark, apply, view, replay, sunlit, dist, kindOf, rockIds, siteAt, other, knownSites, normSite };
  root.SN = SN;
  if (typeof module !== 'undefined' && module.exports) module.exports = SN;
})(typeof globalThis !== 'undefined' ? globalThis : this);

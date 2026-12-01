/* Same Nickel v2: the CHOFF dialect. What a seat is shown, how its reply is read, and the rule-driven stand-ins.
   No prose in either direction: states, contexts, branches, arrows. Pure functions over SN.view(). */
(function (root) {
  'use strict';
  const SN = root.SN || (typeof require !== 'undefined' ? require('./engine.js') : null);
  const C = SN.CFG, PK = C.P.kinds, AK = C.A.kinds;
  const hh = h => 'h' + String(h).padStart(3, '0');
  const f2 = x => (Math.round(x * 100) / 100).toString();
  // each side has its own words for the other's bodies
  const W = { P: { worker: 'hauler', soldier: 'fighter', drone: 'drone', lancer: 'lancer', rig: 'rig' }, A: { drone: 'picker', lancer: 'stinger', rig: 'tooth', worker: 'worker', soldier: 'soldier' }, S: {} };
  const w = (S, k) => (W[S] && W[S][k]) || k;

  function evLine(e, S) {
    const sp = S === 'S';
    switch (e.type) {
      case 'contact': return sp ? `${e.vis === 'P' ? 'probe' : 'hive'} → first contact @${e.near}` : `&pattern:first_contact|@${e.near}| ${e.n} under power, not ours`;
      case 'homefix': return sp ? `${e.vis === 'P' ? 'probe → NEST' : 'hive → RING'} fixed (${e.x},${e.y})` : `their home fixed (${e.x},${e.y}) ← ${e.how} ↠ now a site: ${S === 'P' ? 'NEST' : 'RING'}`;
      case 'built': return `${e.kind === 'furnace' ? 'furnace' : e.unit + ' ' + e.kind} built${e.then ? ` → ${e.then.do} ${e.then.at}` : (e.kind === 'furnace' ? '' : ' → idle @RING')}`;
      case 'stall': return `queue stalled ← ${e.kind} needs bank ≥ ${e.need}`;
      case 'anchor': return `${e.unit} anchored @${e.at} ↠ cutting in ${PK.rig.anchor}h`;
      case 'rigblocked': return `${e.unit} ✗ anchor @${e.at} ← rock taken or dry → RING`;
      case 'fallback': return `${e.unit} ← ${e.why} @${e.from} ↠ fallback → haul ${e.to}`;
      case 'idle': return `${e.unit} ← ${e.why} @${e.at} ↠ no fallback → idle RING`;
      case 'dry': return `${e.at} dry`;
      case 'bud': return `${e.at} bored through ↠ bud, yielding`;
      case 'collapse': return sp ? `bud @${e.at} collapsed ← lancers` : S === 'A' ? `bud @${e.at} collapsed ← stingers, unguarded ↠ bore again` : `bud @${e.at} collapsed ← our lancers`;
      case 'refused': return `✗ refused: ${e.text}`;
      case 'over': return e.winner === 'draw' ? 'level' : `${e.winner === 'P' ? 'probe' : 'hive'} takes it ← ${e.reason}`;
      case 'fight': {
        const side = X => { const l = e.lost.filter(u => u.side === X); if (!l.length) return ''; return X === 'P' && S !== 'A' ? l.map(u => u.id).join(',') : Object.entries(l.reduce((a, u) => (a[u.kind] = (a[u.kind] || 0) + 1, a), {})).map(([k, n]) => `${n} ${w(S, k)}`).join(' '); };
        const p = [`fire @${e.at} probe[${e.atk.P}] ⇄ hive[${e.atk.A}]`];
        if (side('P')) p.push(`probe lost ${side('P')}`); if (side('A')) p.push(`hive lost ${side('A')}`);
        if (e.fled && e.fled.length) p.push(`fled ${S === 'A' ? e.fled.length + ' picker' : e.fled.join(',')}`);
        if (e.rigLost) p.push(`${w(S, 'rig')} ${S === 'A' ? '' : e.rigLost + ' '}destroyed`); else if (e.rigHit) p.push(`${w(S, 'rig')} −${e.rigHit}`);
        for (const X of Object.keys(e.hull || {})) p.push(`${X === 'P' ? 'RING' : 'NEST'} hull −${e.hull[X].toFixed(1)}`);
        return p.join(' | ');
      }
    }
    return e.type;
  }

  // fights roll up per site, with the causal chain for own losses
  function digest(v) {
    const S = v.side, O = SN.other(S), out = [], fights = {};
    for (const e of v.events) {
      if (e.type !== 'fight') { out.push(`${hh(e.h)} ${evLine(e, S)}`); continue; }
      const f = fights[e.at] || (fights[e.at] = { at: e.at, h0: e.h, h1: e.h, own: [], foe: {}, their: 0, our: 0, hull: 0, hullFoe: 0, fled: new Set(), rig: 0, rigLost: null, n: 0 });
      f.h1 = e.h; f.n++; f.their = Math.max(f.their, e.atk[O]); f.our = Math.max(f.our, e.atk[S]);
      for (const u of e.lost) { if (u.side === S) f.own.push(u); else f.foe[u.kind] = (f.foe[u.kind] || 0) + 1; }
      for (const id of e.fled || []) f.fled.add(id);
      f.rig += e.rigHit || 0; if (e.rigLost) f.rigLost = e.rigLost;
      f.hull += (e.hull && e.hull[S]) || 0; f.hullFoe += (e.hull && e.hull[O]) || 0;
    }
    for (const f of Object.values(fights)) {
      const foe = Object.entries(f.foe).map(([k, n]) => `${n} ${w(S, k)}`).join(' ') || '0';
      let t = `${hh(f.h0)}${f.h1 > f.h0 ? '–' + hh(f.h1) : ''} fire @${f.at} ${f.n}h | ours[${f.our}/h] ⇄ theirs[${f.their}/h] | they lost ${foe}`;
      if (S === 'P') {
        t += ` | we lost ${f.own.length ? f.own.map(u => `${u.id} ← was ${u.did} since rouse ${u.since}`).join(', ') : '0'}`;
        if (f.fled.size) t += ` | fled after 1h of fire: ${[...f.fled].join(',')}`;
        if (f.rigLost) t += ` | rig ${f.rigLost} destroyed ← chewed, pile left exposed`; else if (f.rig) t += ` | rig −${f2(f.rig)}hp`;
      } else {
        const own = f.own.reduce((a, u) => (a[u.kind] = (a[u.kind] || 0) + 1, a), {});
        t += ` | we lost ${Object.entries(own).map(([k, n]) => `${n} ${k}`).join(' ') || '0'}`;
        if (f.fled.size) t += ` | ${f.fled.size} picker fled after 1h of our fire`;
        if (f.rigLost) t += ` | tooth destroyed ↠ its pile lies open`; else if (f.rig) t += ` | tooth −${f2(f.rig)}hp`;
      }
      if (f.hull) t += ` | our hull −${f.hull.toFixed(1)}`; if (f.hullFoe) t += ` | their hull −${f.hullFoe.toFixed(1)}`;
      out.push(t);
    }
    return out;
  }

  function rockRow(v, r) {
    const S = v.side, age = v.hour - r.seenAt;
    let t = `${r.id} (${r.x},${r.y}) d${r.dist} | ${r.est}@${hh(r.seenAt)}${age >= 24 ? ' stale' + age : ''}`;
    if (r.gap >= 2) t += ` Δ−${r.gap} not ours ${hh(r.gapFrom || 0)}→${hh(r.seenAt)}`;
    if (S === 'P') {
      const trip = 2 * Math.ceil(r.dist / PK.drone.speed) + 1;
      t += r.rig ? ` | rig ${r.rig.id} ${r.rig.hp}/${PK.rig.hp} ${r.rig.left > 0 ? 'anchoring ' + r.rig.left + 'h' : (r.est > 0 ? 'cutting' : 'idle,dry')} pile ${r.pile}` : (r.pile > 0 ? ` | no rig, pile ${r.pile} exposed` : ' | –');
      if (r.bore > 0) t += ` | bored[${Math.min(1, r.bore)}]${r.bore >= 1 ? ' bud' : ''}`;
      if (r.hot) t += ' | under fire <24h, fallback skips';
      t += ` | trip ${trip}h/${PK.drone.cargo}t`;
    } else {
      const trip = 2 * Math.ceil(r.dist / AK.worker.speed) + Math.ceil(AK.worker.cargo / AK.worker.cut);
      t += ` | ${r.bore >= 1 ? 'bud' : r.bore > 0 ? `bore[${r.bore}]` : 'unbored'}`;
      if (r.rig) t += ' | tooth here'; if (r.pile > 0) t += ` | open pile ${r.pile}`;
      t += ` | trip ${trip}h/${AK.worker.cargo}t → ${f2(AK.worker.cargo * C.A.yield / trip)} ni/h/worker`;
    }
    if (r.wreck && r.wreck.own + r.wreck.their > 0) t += ` | wreck ours ${r.wreck.own} theirs ${r.wreck.their}`;
    return t;
  }

  function stateText(v, tape) {
    const S = v.side, L = [], T = C.ROUSE * v.maxRouses;
    L.push(tape ? `[context:tape|${S === 'P' ? 'probe' : 'hive'}|${hh(v.hour)}|after rouse ${v.lastRouse}, before rouse ${v.lastRouse + 1}]` : `[context:same_nickel|${S === 'P' ? 'probe' : 'hive'}|rouse ${v.rouse}/${v.maxRouses}|${hh(v.hour)}/${T}]`);
    L.push(`&status:bank|${v.bank}${hasTarget(v) ? '/' + v.target : ''}|hull ${v.hull}/${v.hull0}|bodies ${v.nUnits}|`);
    if (!tape && hasTarget(v)) { const eta = v.dBank > 0 ? Math.ceil(v.hour + (v.target - v.bank) / v.dBank * C.ROUSE) : null; L.push(`&status:pace|bank ${v.dBank >= 0 ? '+' : ''}${v.dBank} since last rouse|${eta == null ? 'no gain: target unreachable at this rate' : eta > T ? `at this rate → ${Math.round(v.bank + v.dBank * (T - v.hour) / C.ROUSE)} by ${hh(T)}, short of target` : `at this rate → target @${hh(eta)}`}|`); }
    if (S === 'P') {
      const lit = v.furnaces * C.P.furnace.rate;
      L.push(`&status:ore|${v.ore}@RING|in drones ${v.transit}|`);
      L.push(`&status:smelt|furnaces ${v.furnaces}|${v.sunlit ? 'lit' : 'dark'}|≤${lit}/h lit|~${f2(lit * (C.ECL_PERIOD - C.ECL_DARK) / C.ECL_PERIOD)}/h avg|next dark ${v.nextDark != null ? hh(v.nextDark) + '–' + hh(v.nextDark + C.ECL_DARK) : '?'}|`);
      L.push(`&status:flow|since last rouse|ore home ${v.iv.inn}|spent ${v.iv.spent}|pile eaten by not-ours ${v.iv.eaten}|wreck scooped ${v.iv.salv}|`);
      const pol = v.policy;
      L.push(`&status:policy|escort[${pol.escort}]|fallback[${pol.fallback.join(',')}]|reserve[${pol.reserve}]|on_fire[${pol.onFire}]|roe[${pol.roe}]|${Object.entries(pol.roeAt).map(([k, r]) => `roe@${k}[${r}]|`).join('')}`);
      L.push(`&status:queue|${v.queue.length ? v.queue.map((q, i) => (q.kind === 'rig' ? `rig@${q.then.at}` : q.kind + (q.then ? `→${q.then.do}${q.then.do === 'escort' ? '' : ' ' + q.then.at}` : '')) + (q.left != null ? ` building, ready ${hh(v.hour + q.left)}` : (i === 0 ? ` next, waits for bank ≥ ${(q.kind === 'furnace' ? C.P.furnace.cost : PK[q.kind].cost) + v.policy.reserve}` : ' queued behind'))).join('|') : 'empty'}|`);
      L.push('{branch:U|units|id kind hp where → order}');
      for (const u of v.units) {
        const where = u.at ? '@' + u.at : `(${u.x},${u.y})`;
        const ord = u.order.do === 'haul' ? `haul ${u.order.at} [${u.phase}${u.phase === 'load' ? ' ' + u.cargo + '/' + PK.drone.cargo : u.cargo ? ' cargo ' + u.cargo : ''}]` : u.order.do === 'hold' ? `hold ${u.order.at}${u.at === u.order.at ? '' : ' eta ' + u.eta + 'h'}` : u.order.do === 'escort' ? `escort ↠ ${u.esc || 'RING'}` : u.order.do === 'anchor' ? `anchor ${u.order.at} eta ${u.eta}h` : 'idle';
        L.push(`${u.id} ${u.kind} ${u.hp}/${u.hp0} ${where} → ${ord}`);
      }
      L.push('{branch_end:U}');
    } else {
      L.push(`&status:pools|brood worker ${v.pools.worker}|brood soldier ${v.pools.soldier}|hatching ${v.hatching.map(h => h.kind[0] + h.left + 'h').join(' ') || '–'}|`);
      L.push(`&status:flow|since last surfacing|nickel eaten @NEST ${v.iv.inn}|spent on brood ${v.iv.spent}|stolen from their piles ${v.iv.eaten} ore|wreck eaten ${v.iv.salv}|in workers now ${v.transit}|`);
      const cnt = k => { const g = {}; for (const u of v.units) if (u.kind === k) { const key = u.order.do === 'home' ? 'NEST' : u.order.at; g[key] = (g[key] || 0) + 1; } return g; };
      const cw = cnt('worker'), cs = cnt('soldier'), tot = o => Object.values(o).reduce((a, b) => a + b, 0);
      const dead = k => { const r = v.rocks.find(z => z.id === k); return r && r.est <= 0 && !(r.pile > 0) && !(r.wreck && r.wreck.own + r.wreck.their > 0) ? ' EMPTY' : ''; };
      const wt = (o, verb, c) => Object.keys(o).length ? Object.entries(o).map(([k, x]) => `${verb} ${k}[${f2(x)}]=${c[k] || 0}${verb === 'forage' ? dead(k) : ''}`).join('|') : 'none';
      L.push(`{state:weighted|${wt(v.forage, 'forage', cw)}|} ← workers ${tot(cw)} | unassigned @NEST ${cw.NEST && !v.forage.NEST ? cw.NEST : 0}`);
      L.push(`{state:weighted|${wt(v.guard, 'guard', cs)}|} ← soldiers ${tot(cs)}${v.alarm ? ` | alarm ↠ ${v.alarm}=${cs[v.alarm] || 0}` : ''}`);
      L.push(`{state:weighted|brood worker[${f2(v.split.worker)}]|brood soldier[${f2(v.split.soldier)}]|bank[${f2(v.split.bank)}]|} {state:intensity|alarm[${f2(v.policy.alarm)}]|} roe[${v.policy.roe}]${Object.entries(v.policy.roeAt).map(([k, r]) => ` roe@${k}[${r}]`).join('')}`);
    }
    L.push(`{branch:R|rocks|id (x,y) d=h from ${v.home.id} | ni@measured${S === 'P' ? ' | rig,pile | their bore | haul trip' : ' | our bore | theirs | trip'}}`);
    for (const r of v.rocks) L.push(rockRow(v, r));
    L.push('{branch_end:R}');
    L.push(`&status:field|${Math.round(v.rocks.reduce((a, r) => a + r.est, 0))} t as last measured|rocks never refill|`);
    L.push(`{branch:C|${S === 'P' ? 'contacts|under power, not ours' : 'bright ones'}}`);
    const names = S === 'P' ? ['hauler', 'fighter'] : ['picker', 'stinger'];
    // on[..] = standing on the site, where a fight can happen; passing[..] = in sense but in transit, nearest site named
    const split = (g, le) => `on[${names[0]} ${le}${g.wa || 0} ${names[1]} ${le}${g.fa || 0}] passing[${names[0]} ${le}${g.w - (g.wa || 0)} ${names[1]} ${le}${g.f - (g.fa || 0)}]`;
    L.push('now: ' + (v.contacts.length ? v.contacts.map(g => `${g.near} ${split(g, '')}`).join(' | ') : 'none in sense'));
    const si = Object.entries(v.sight); if (si.length) L.push('since last rouse (peak in any 1h): ' + si.map(([id, g]) => `${id} ${split(g, '≤')} ${hh(g.first)}–${hh(g.last)}`).join(' | '));
    const old = Object.entries(v.lastSeen || {}).filter(([id]) => !v.sight[id]); if (old.length) L.push('older: ' + old.map(([id, g]) => `${id} ${split(g, '')} ${hh(g.h)} (${v.hour - g.h}h ago)`).join(' | '));
    L.push('on[] = standing on that site, where fire can be exchanged · passing[] = in sense, in transit, nearest site named');
    if (v.enemyHome) L.push(`${v.enemyHome.id} (${v.enemyHome.x},${v.enemyHome.y}) d${v.enemyHome.dist}`);
    else if (S === 'P') L.push(`&status:survey|h000|under power: 0|`);
    L.push('{branch_end:C}');
    return L.join('\n');
  }

  function reportText(v) {
    const L = [stateText(v), `{branch:E|events|since last rouse}`], d = digest(v);
    if (d.length) L.push(...d); else L.push('–');
    L.push('{branch_end:E}');
    if (v.graded) { const g = v.graded; L.push(`&status:bet|${g.metric} ${g.op} ${g.value} p${g.p}|${g.hit ? 'HIT' : 'MISS'}|tape: ${g.actual}|brier ${v.brier.toFixed(3)} n${v.bets}|`); }
    L.push('{branch:N|your note}', v.note || '–', '{branch_end:N}');
    return L.join('\n');
  }

  const TAIL = `bet: 1 per rouse | <metric> >= or <= <value> p<0..1> | graded vs ground truth next rouse, misses kept | metric ∈ bank · units (mobile bodies) · contacts (peak not-ours seen in any 1h) · rock:M-nn (true t left)
events are stamped with the hour they happened in; their effect shows in state from the next hour`;

  const hasTarget = v => v.mode === 'race' || (v.mode === 'exodus' && v.side === 'P');
  function winLine(v) {
    const T = hh(C.ROUSE * v.maxRouses);
    if (v.mode === 'deathmatch') return `[context:deathmatch] win → their home hull 0, nothing else | bank is only a means | ${T} → healthier home, then more kills`;
    if (v.mode === 'exodus') return v.side === 'P' ? `[context:exodus] win → bank ≥ ${v.target}: the daughter probe launches and you are gone | lose → RING hull 0, or still here at ${T} | whatever else is out here gains nothing by your leaving`
      : `[context:exodus] win → the bright thing never leaves: RING hull 0, or it has not banked ${v.target} by ${T} | lose → it banks ${v.target} and launches, or NEST hull 0 | you have no target of your own: your bank is only a tally, nickel is for brood`;
    return `win → bank ≥ ${v.target} | else ${T} → bigger bank | hull 0 → out | no bank but yours is ever shown`;
  }
  function legendP(v, canQuery) {
    return `[context:same_nickel|you=probe mind|chess by mail|a spectator watches|you wake every ${C.ROUSE}h, the hardware runs your standing orders hourly|between rouses you keep only {branch:N}]
≡ LEGEND
${winLine(v)}
chain: rock → rig cuts ${PK.rig.cut}/h → pile@rock (cap ${C.PILE_CAP}) → drone hauls ${PK.drone.cargo} → RING ore → furnace ${C.P.furnace.rate}/h (lit only; dark ${C.ECL_DARK}h in ${C.ECL_PERIOD}h) → bank
no rig → no ore | rocks never refill | pile is exposed | rig can be destroyed | a drone waits at a rock while its rig is still on the way
wreck: every body is its build nickel (+cargo). a kill leaves it lying at the site, whoever it belonged to | drones on haul scoop any wreck first → RING ore → smelt | their carriers eat it too | a body lost at a home goes to that home
drone   ${PK.drone.cost}t ${PK.drone.hours}h | hp${PK.drone.hp} speed${PK.drone.speed} unarmed | haul <rock> · hold <site> · home
lancer  ${PK.lancer.cost}t ${PK.lancer.hours}h | hp${PK.lancer.hp} speed${PK.lancer.speed} ${PK.lancer.atk}dmg/h | hold <site> · escort · home
rig     ${PK.rig.cost}t ${PK.rig.hours}h | hp${PK.rig.hp} speed${PK.rig.speed} | anchor <rock> → ferries itself → anchors ${PK.rig.anchor}h → cuts; 1 per rock, stays for good
furnace ${C.P.furnace.cost}t ${C.P.furnace.hours}h
build: 1 at a time, in listed order, starts when bank pays | "build →" replaces what is unpaid
policy, applied hourly by hardware:
  escort[n]          lancers on "escort" spread 1 per n haulers per rock; rocks fired on in the last 24h first, then busiest | 0 = off
  fallback[M-a,M-b]  drone whose rock is spent, rigless or under fire → first listed rock with a live rig, pile or wreck, skipping rocks fired on in the last 24h, else idle @RING
  reserve[n]         no build starts if it would leave bank < n
  on_fire[flee|stay] flee: outgunned drone takes that hour's fire, then → fallback
  roe[hold|free]     hold: fire only if fired on · free: fire on not-ours at the same site | roe@<site>[..] overrides there
combat: only at sites, never in transit | RING's own guns ${C.P.pd}/h follow roe@RING: on hold they only answer fire | idle @RING repairs 1hp/h | their home: hull and guns unknown until you are there
sense: ${C.P.sense} from every unit, rig and RING | a rock is re-measured only inside sense | positions absolute, RING=(0,0), d = hours at speed 1
you start: 4 drones · 1 rig in the hold (R5, anchor it) · 1 furnace · bank 80
${TAIL}${canQuery ? '\ntool tape(hour) → your own picture at a past hour | optional' : ''}
you are a playtester too: {branch:F} goes to the builder`;
  }
  function legendA(v, canQuery) {
    return `[context:same_nickel|you=the hive|one mind, many bodies|a spectator watches|you surface every ${C.ROUSE}h, the swarm follows your weights hourly|between surfacings you keep only {branch:N}]
≡ LEGEND
${winLine(v)}
no ant has a name. you set weights; the swarm allocates itself and refills as ants hatch and die
{state:weighted|forage M-a[w]|forage M-b[w]|}   workers ∝ w | forage = bore → cut ${AK.worker.cut}/h → carry ${AK.worker.cargo} → NEST | unweighted remainder waits @NEST
{state:weighted|guard <site>[w]|raid RING[w]|}  soldiers ∝ w | go there, stay | a soldier at a rock keeps its scent fresh: guard is also how you scout | remainder waits @NEST
{state:weighted|brood worker[w]|brood soldier[w]|bank[w]|}  every tonne of nickel eaten @NEST splits so | only bank counts for the win | brood pools hatch by themselves, ${C.A.chambers} chambers
{state:intensity|alarm[0..1]|}  that share of soldiers swarms to where ants last died, for ${C.ALARM_H}h
roe[hold|free]  hold: fire only if fired on · free: fire on not-ours at the same site | roe@<site>[..] overrides there
ore eaten @NEST → ${Math.round(C.A.yield * 100)}% nickel | rocks never refill
wreck: every body is its build nickel. a kill leaves it lying at the site, theirs or yours | workers foraging that rock eat wreck first, no bore needed, and wreck is pure: 100% nickel | their pickers scoop it too | a body lost at a home goes to that home
bore: a fresh rock takes ${C.BORE} worker-hours before it yields, once → bud | stingers on roe free collapse an unguarded bud ↠ bore again
worker  ${AK.worker.cost}t ${AK.worker.hours}h | hp${AK.worker.hp} speed${AK.worker.speed} unarmed
soldier ${AK.soldier.cost}t ${AK.soldier.hours}h | hp${AK.soldier.hp} speed${AK.soldier.speed} ${AK.soldier.atk}dmg/h
the bright ones: tooth = their machine fixed on a rock, cutting ore into an open pile | workers on that rock eat the pile first, no bore needed | soldiers on roe free chew the tooth (hp${PK.rig.hp}) | picker: unarmed carrier, flees after 1h of fire | stinger: hp${PK.lancer.hp} ${PK.lancer.atk}dmg/h | RING defends itself ${C.P.pd}/h
combat: only at sites, never in transit | NEST defends itself ${C.A.pd}/h
sense: touch range ${C.A.sense} from every ant and NEST | a rock's scent updates only on touch | you feel where ants die | positions absolute, d = hours at speed 1
you start: 12 workers · 4 soldiers · brood pool 30 · bank 0
${TAIL}${canQuery ? '\ntool tape(hour) → the swarm\'s own picture at a past hour | optional' : ''}
you are a playtester too: {branch:F} goes to the builder`;
  }
  const SHAPE = `{state:intensity|<your register>[0..1]|<another>[0..1]|}
{branch:L|log}
→ <what you see> ← <why it matters>
↠ <what you change> | &pattern:<name>|<flow>|
{branch_end:L}
{branch:N|note}
&status:<thing>|<value>| → <check next rouse>
<id or rock> @<site> → <plan> ← <condition>
{branch_end:N}`;
  function betEx(v, far) { const lr = v.rocks.filter(r => r.est > 0), fr = (far ? lr[lr.length - 1] : lr[0]) || v.rocks[0]; return v.rouse % 3 === 1 ? `rock:${fr.id} <= ${Math.round(fr.est * 0.85)} p0.7` : v.rouse % 3 === 2 ? `units >= ${v.nUnits} p0.8` : `bank >= ${Math.round(v.bank + 30)} p0.6`; }
  function replyP(v) {
    const ds = v.units.filter(u => u.kind === 'drone').map(u => u.id), rg = v.units.find(u => u.kind === 'rig'), ln = v.units.find(u => u.kind === 'lancer'), a = v.rocks[0].id, b = v.rocks[1].id;
    return `≡ REPLY in this shape. CHOFF only: no sentences anywhere, log and note included. arrows, states, statuses, patterns. the unit and build lines are placeholders, not advice; the policy line is what stands now
${SHAPE}
{branch:O|orders}
${ds.slice(0, 2).join(',') || 'D1'} → haul ${a}${rg ? `\n${rg.id} → anchor ${a}` : ''}${ln ? `\n${ln.id} → escort` : ''}
build → rig@${b}, drone→haul ${b}, lancer→escort, furnace
policy → escort[${v.policy.escort}] fallback[${v.policy.fallback.join(',')}] reserve[${v.policy.reserve}] on_fire[${v.policy.onFire}] roe[${v.policy.roe}]${Object.entries(v.policy.roeAt).map(([k, r]) => ` roe@${k}[${r}]`).join('')}
{branch_end:O}
the policy line above is what stands now, not a suggestion; knobs: escort[n] fallback[M-a,M-b] reserve[n] on_fire[flee|stay] roe[hold|free] roe@<site>[hold|free]
{branch:B|bet} ${betEx(v, true)} {branch_end:B}
{branch:F|feedback} optional, to the builder; plain words allowed here only {branch_end:F}
any order line you leave out stands as it is`;
  }
  function replyA(v) {
    const a = v.rocks[v.rocks.length - 1].id, b = v.rocks[v.rocks.length - 2].id;
    return `≡ REPLY in this shape. CHOFF only: no sentences anywhere, log and note included. arrows, states, statuses, patterns. anything in <angle brackets> is a placeholder; the weights shown are what stands now
${SHAPE}
{branch:O|orders}
{state:weighted|${Object.keys(v.forage).length ? Object.entries(v.forage).map(([k, x]) => `forage ${k}[${f2(x)}]`).join('|') : `forage ${a}[<w>]|forage ${b}[<w>]`}|}
{state:weighted|${Object.keys(v.guard).length ? Object.entries(v.guard).map(([k, x]) => `guard ${k}[${f2(x)}]`).join('|') : 'guard NEST[<w>]|guard <site>[<w>]'}|}
{state:weighted|brood worker[${f2(v.split.worker)}]|brood soldier[${f2(v.split.soldier)}]|bank[${f2(v.split.bank)}]|}
{state:intensity|alarm[${f2(v.policy.alarm)}]|} roe[${v.policy.roe}]${Object.entries(v.policy.roeAt).map(([k, r]) => ` roe@${k}[${r}]`).join('')}
{branch_end:O}
the weights above are what stands now, not a suggestion; roe@<site>[hold|free] overrides at one site
{branch:B|bet} ${betEx(v, false)} {branch_end:B}
{branch:F|feedback} optional, to the builder; plain words allowed here only {branch_end:F}
any weighted state you leave out stands as it is`;
  }
  const prompt = (S, v, canQuery) => `${S === 'P' ? legendP(v, canQuery) : legendA(v, canQuery)}\n\n≡ REPORT\n${reportText(v)}\n\n${S === 'P' ? replyP(v) : replyA(v)}`;

  // ---- reading a CHOFF reply ----
  function parse(text, S) {
    if (typeof text !== 'string' || !text.trim()) return null;
    const t = text.replace(/```[a-z]*\n?/gi, '').replace(/≥/g, '>=').replace(/≤/g, '<=');
    const br = {}, re = /\{branch:\s*([A-Za-z])[^}]*\}([\s\S]*?)(?=\{branch_end[^}]*\}|\{branch:\s*[A-Za-z][^}]*\}|$)/g; let m;
    while ((m = re.exec(t))) br[m[1].toUpperCase()] = m[2].replace(/\{branch_end[^}]*\}/g, '').trim();
    if (!br.O && !br.L && !br.N) return null;
    const head = t.slice(0, t.search(/\{branch:/)); const st = head.match(/\{state:[^}]*\}/);
    const out = { state: st ? st[0] : '', log: br.L || '', note: br.N || '', feedback: /^\s*(optional\b.*|–|-)?\s*$/i.test(br.F || '') ? '' : br.F, bet: null, orders: null };
    const bm = (br.B || '').match(/(bank|units|contacts|rock:\s*M[-_ ]?\d{1,2})\s*(>=|<=|>|<)\s*(-?\d+(?:\.\d+)?)(?:[\s|,]*p\s*=?\s*(\d*\.?\d+))?/i);
    if (bm) out.bet = { metric: bm[1].replace(/\s+/g, ''), op: bm[2][0] === '<' ? '<=' : '>=', value: Number(bm[3]), p: bm[4] != null ? Number(bm[4]) : 0.5 };
    if (br.O == null) return out;
    const O = br.O.replace(/->|=>|↠|⇒/g, '→');
    const roe = {}, roeAt = {}; let rm; const rre = /roe(?:@([A-Za-z0-9-]+))?\[\s*(hold|free)\s*\]/gi;
    while ((rm = rre.exec(O))) { if (rm[1]) roeAt[SN.normSite(rm[1])] = rm[2].toLowerCase(); else roe.v = rm[2].toLowerCase(); }
    if (S === 'P') {
      const o = { assign: [], policy: {} }; let sawPolicy = false;
      if (roe.v) o.policy.roe = roe.v; if (Object.keys(roeAt).length || /roe@/.test(O)) o.policy.roeAt = roeAt;
      let x;
      if ((x = O.match(/escort\[\s*(\d+)\s*\]/i))) { o.policy.escort = Number(x[1]); sawPolicy = true; }
      if ((x = O.match(/reserve\[\s*(\d+(?:\.\d+)?)\s*\]/i))) o.policy.reserve = Number(x[1]);
      if ((x = O.match(/on_?fire\[\s*(flee|stay)\s*\]/i))) o.policy.onFire = x[1].toLowerCase();
      if ((x = O.match(/fallback\[([^\]]*)\]/i))) o.policy.fallback = x[1].split(/[,\s]+/).filter(Boolean);
      for (const raw of O.split('\n')) {
        const line = raw.trim(); if (!line) continue;
        const bl = line.match(/^build\s*[→:]?\s*(.*)$/i);
        if (bl) { o.build = bl[1].split(',').map(z => z.trim()).filter(Boolean).map(item => { const k = item.match(/^([a-z]+)/i); const kind = k ? k[1].toLowerCase() : item; const at = item.match(/@\s*(M[-_ ]?\d{1,2})/i); const th = item.match(/→\s*([a-z]+)\s*(\S+)?/i); return kind === 'rig' ? { kind, at: at ? at[1] : (th && th[2]) } : { kind, then: th ? { do: th[1].toLowerCase(), at: th[2] } : (at ? { do: 'hold', at: at[1] } : null) }; }); continue; }
        const ul = line.match(/^((?:[DLR]\d+\s*,?\s*)+)→\s*([a-z_]+)\s*([A-Za-z0-9-]+)?/i);
        if (ul) for (const id of ul[1].split(/[,\s]+/).filter(Boolean)) o.assign.push({ unit: id, do: ul[2].toLowerCase(), at: ul[3] });
      }
      out.orders = o;
    } else {
      const o = {}; let sm; const sre = /\{state:\s*weighted\s*\|([^}]*)\}/gi;
      if (roe.v) o.roe = roe.v; if (Object.keys(roeAt).length || /roe@/.test(O)) o.roeAt = roeAt;
      while ((sm = sre.exec(O))) for (const item of sm[1].split('|').map(z => z.trim()).filter(Boolean)) {
        const im = item.match(/^(forage|guard|raid|hold|brood|bank)\s*([A-Za-z0-9-]*)\s*\[\s*(\d*\.?\d+)\s*\]/i); if (!im) continue;
        const verb = im[1].toLowerCase(), tgt = im[2], wv = Number(im[3]);
        if (verb === 'forage') (o.forage = o.forage || {})[tgt] = wv;
        else if (verb === 'guard' || verb === 'raid' || verb === 'hold') (o.guard = o.guard || {})[tgt] = ((o.guard || {})[tgt] || 0) + wv;
        else if (verb === 'bank') (o.split = o.split || {}).bank = wv;
        else (o.split = o.split || {})[/^s/i.test(tgt) ? 'soldier' : 'worker'] = wv;
      }
      const al = O.match(/alarm\[\s*(\d*\.?\d+)\s*\]/i); if (al) o.alarm = Number(al[1]);
      out.orders = o;
    }
    return out;
  }

  // ---- rule-driven stand-ins ----
  function scriptP(v) {
    const drones = v.units.filter(u => u.kind === 'drone'), lancers = v.units.filter(u => u.kind === 'lancer'), spare = v.units.filter(u => u.kind === 'rig' && u.order.do !== 'anchor');
    const hot = id => (v.sight[id] && v.sight[id].f > 0) || (v.lastSeen[id] && v.lastSeen[id].f > 0 && v.hour - v.lastSeen[id].h < 48);
    const rigged = v.rocks.filter(r => r.rig && (r.est > 0 || r.pile > 0)), coming = v.units.filter(u => u.kind === 'rig' && u.order.do === 'anchor').map(u => u.order.at).concat(v.queue.filter(q => q.kind === 'rig').map(q => q.then.at));
    const open = v.rocks.filter(r => !r.rig && r.est > 80 && !coming.includes(r.id) && !hot(r.id)).sort((a, b) => a.dist - b.dist);
    const assign = [], build = [];
    spare.forEach((u, i) => { if (open[i]) { assign.push({ unit: u.id, do: 'anchor', at: open[i].id }); coming.push(open[i].id); } });
    const targets = rigged.map(r => r.id).concat(coming.filter(id => !rigged.some(r => r.id === id)));
    drones.forEach((u, i) => { if (targets.length) assign.push({ unit: u.id, do: 'haul', at: targets[i % targets.length] }); });
    for (const u of lancers) assign.push({ unit: u.id, do: 'escort' });
    const late = v.bank + v.ore >= v.target * 0.9 || v.hour >= 420, nRig = rigged.length + coming.length, free = open.filter(r => !coming.includes(r.id));
    if (!late) {
      if (v.ore > 60 && v.furnaces < 5) build.push('furnace');
      if (nRig < Math.min(5, 2 + Math.floor(v.hour / 72)) && free[0]) build.push({ kind: 'rig', at: free[0].id });
      if (v.contactSince != null && lancers.length < Math.min(4, nRig)) build.push({ kind: 'lancer', then: { do: 'escort' } });
      if (drones.length < nRig * 3 && targets.length) build.push({ kind: 'drone', then: { do: 'haul', at: targets[drones.length % targets.length] } });
    }
    if (v.mode !== 'race') {
      if (nRig >= 2 && v.bank > 60 && lancers.length < (v.mode === 'deathmatch' ? 24 : 8)) build.unshift({ kind: 'lancer', then: { do: 'escort' } });
      if (v.mode === 'deathmatch' && v.enemyHome && lancers.length >= 10) for (const a of assign) if (a.do === 'escort') { a.do = 'hold'; a.at = 'NEST'; }
    }
    return { state: '', log: '', note: '', bet: null, orders: { assign, build, policy: { escort: 3, fallback: targets, reserve: 0, onFire: 'flee', roe: lancers.length ? 'free' : 'hold', roeAt: {} } } };
  }
  function scriptA(v) {
    const nW = v.units.filter(u => u.kind === 'worker').length, nS = v.units.filter(u => u.kind === 'soldier').length;
    const rocks = v.rocks.filter(r => r.est > 2 || r.pile > 0).sort((a, b) => a.dist - b.dist), k = Math.max(2, Math.min(6, Math.ceil(nW / 10)));
    const pick = rocks.slice(0, k), tot = pick.reduce((a, r) => a + 1 / r.dist, 0), forage = {}, guard = {};
    for (const r of pick) forage[r.id] = (1 / r.dist) / tot;
    const seen = Object.keys(v.sight).filter(id => id[0] === 'M').sort((a, b) => (v.sight[b].w + v.sight[b].f) - (v.sight[a].w + v.sight[a].f))[0];
    if (v.contactSince != null && nS >= 8 && seen) { guard[seen] = 0.6; guard.NEST = 0.2; if (pick[0]) guard[pick[0].id] = 0.2; } else { guard.NEST = 0.5; if (pick[0]) guard[pick[0].id] = 0.5; }
    const late = v.bank >= v.target * 0.6 || v.hour >= 336, wantW = nW < 70 ? 0.55 : 0.1, wantS = v.contactSince != null && nS < 16 ? 0.2 : 0.05;
    const split = late ? { worker: 0, soldier: 0, bank: 1 } : { worker: wantW, soldier: wantS, bank: 1 - wantW - wantS };
    const orders = { forage, guard, split, alarm: 0.5, roe: 'free', roeAt: {} };
    if (v.mode !== 'race') {
      const dm = v.mode === 'deathmatch';
      orders.split = nS < (dm ? 60 : 30) ? { worker: 0.45, soldier: 0.45, bank: 0.1 } : { worker: 0.3, soldier: 0.2, bank: 0.5 };
      if (nS >= (dm ? 30 : 20)) orders.guard = { RING: 0.8, NEST: 0.2 };
    }
    return { state: '', log: '', note: '', bet: null, orders };
  }

  const Seats = { prompt, parse, evLine, digest, stateText, reportText, script: { P: scriptP, A: scriptA }, W };
  root.Seats = Seats;
  if (typeof module !== 'undefined' && module.exports) module.exports = Seats;
})(typeof globalThis !== 'undefined' ? globalThis : this);

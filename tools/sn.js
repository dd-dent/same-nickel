#!/usr/bin/env node
/* Same Nickel without a browser: check the engine, verify tapes, and play a match by mail.
   A match file has the same shape as a tape copied from the page, so the page can load it.

     node tools/sn.js selftest
     node tools/sn.js verify tapes/05-*.json
     node tools/sn.js batch deathmatch 60
     node tools/sn.js new match.json --seed 7 --mode race
     node tools/sn.js report match.json P            # the CHOFF report and reply shape for that seat
     node tools/sn.js reply  match.json P reply.txt  # or "-" for stdin, or --rules to let the rules play it
     node tools/sn.js status match.json
*/
'use strict';
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..');

// Each rules version keeps its own engine. v3 tapes replay on the v4 engine, which gates its changes by version.
function load(v) {
  if (v < 2) throw new Error('v1 rules have no engine in this folder (see README)');
  const dir = path.join(ROOT, v === 2 ? 'v2' : 'v4');
  for (const k of Object.keys(require.cache)) if (k.startsWith(ROOT)) delete require.cache[k];
  delete globalThis.SN; delete globalThis.Seats;
  return { SN: require(path.join(dir, 'engine.js')), Seats: require(path.join(dir, 'seats.js')) };
}
const record = t => t.rouses.map(r => ({ P: (r && r.P) || {}, A: (r && r.A) || {} }));
const replay = (L, t) => L.SN.replay(t.seed, record(t), null, t.mode, t.v);
const hh = h => 'h' + String(h).padStart(3, '0');
const read = f => JSON.parse(fs.readFileSync(f, 'utf8'));

function verify(file) {
  const t = read(file), v = t.v || 1;
  if (v < 2) return { file, skip: 'v1 rules, no engine here' };
  const s = replay(load(v), t);
  const ok = Math.abs(s.sides.P.bank - t.final.P.bank) < 0.6 && Math.abs(s.sides.A.bank - t.final.A.bank) < 0.6 && (t.hour == null || t.hour === s.hour);
  return { file, ok, line: `v${v} ${t.mode || 'race'} → ${hh(s.hour)} probe ${s.sides.P.bank.toFixed(1)} hive ${s.sides.A.bank.toFixed(1)}${s.over ? ' · ' + s.over.winner + ' by ' + s.over.reason : ' · unfinished'}` };
}

function rulesMatch(L, seed, mode) {
  const { SN, Seats } = L, s = SN.newGame(seed, mode), rec = [];
  while (!s.over) {
    SN.grade(s); const vP = SN.view(s, 'P'), vA = SN.view(s, 'A'); SN.mark(s);
    const r = { P: Seats.script.P(vP), A: Seats.script.A(vA) }; rec.push(r);
    SN.apply(s, 'P', r.P); SN.apply(s, 'A', r.A);
    for (let k = 0; k < SN.CFG.ROUSE && !s.over; k++) SN.step(s);
  }
  return { s, rec };
}

function selftest() {
  let bad = 0; const L = load(4), { SN, Seats } = L;
  for (const mode of SN.MODES) for (let seed = 1; seed <= 8; seed++) {
    const { s, rec } = rulesMatch(L, seed, mode);
    if (JSON.stringify(SN.replay(seed, rec, null, mode)) !== JSON.stringify(s)) { console.log(`✗ replay differs: ${mode} seed ${seed}`); bad++; }
  }
  console.log(`${bad ? '✗' : '✓'} v${SN.CFG.V} is deterministic: ${SN.MODES.length} modes × 8 seeds replay exactly`);
  const p = Seats.parse('{state:intensity|calm[0.5]|}\n{branch:L|log}\n→ x\n{branch_end:L}\n{branch:O|orders}\nD1,D2 -> haul M-1\nbuild → rig@M-02, lancer→escort\npolicy → escort[2] roe[hold] roe@M-05[free]\n{branch_end:O}\n{branch:B|bet} bank >= 100 p0.7 {branch_end:B}', 'P');
  const a = Seats.parse('{branch:O}\n{state:weighted|forage M-20[0.5]|forage M-19[0.5]|}\n{state:weighted|guard NEST[1]|}\n{state:intensity|alarm[0.3]|} roe[free]\n{branch_end:O}', 'A');
  const okP = p && p.orders.assign.length === 2 && p.orders.build.length === 2 && p.orders.policy.escort === 2 && p.bet.value === 100;
  const okA = a && a.orders.forage['M-20'] === 0.5 && a.orders.alarm === 0.3 && a.orders.roe === 'free';
  if (!okP || !okA) bad++; console.log(`${okP && okA ? '✓' : '✗'} the CHOFF reply parser reads both dialects`);
  for (const junk of [null, 'x', {}, { orders: 5 }, { orders: { assign: 'no', build: [null, { kind: 'tank' }], policy: { escort: 'a' } } }, { orders: { forage: { 'M-99': 1 }, split: { worker: -1 } }, bet: { metric: 'rock:zz' } }]) {
    const s = SN.newGame(3); for (let r = 0; r < 4; r++) { SN.grade(s); SN.mark(s); SN.apply(s, 'P', junk); SN.apply(s, 'A', junk); for (let k = 0; k < SN.CFG.ROUSE; k++) SN.step(s); }
  }
  console.log('✓ garbage orders are refused without a crash');
  const dir = path.join(ROOT, 'tapes');
  for (const f of fs.readdirSync(dir).filter(x => x.endsWith('.json')).sort()) {
    const r = verify(path.join(dir, f));
    if (r.skip) console.log(`– ${f}: ${r.skip}`); else { if (!r.ok) bad++; console.log(`${r.ok ? '✓' : '✗'} ${f}: ${r.line}`); }
  }
  process.exit(bad ? 1 : 0);
}

function batch(mode, n) {
  const L = load(4), tally = { P: 0, A: 0, draw: 0 }, why = {}, hrs = [];
  for (let seed = 1; seed <= n; seed++) { const { s } = rulesMatch(L, seed, mode); tally[s.over.winner]++; why[s.over.reason] = (why[s.over.reason] || 0) + 1; hrs.push(s.over.hour); }
  hrs.sort((a, b) => a - b);
  console.log(`${mode}, rules against rules, ${n} seeds: probe ${tally.P} · hive ${tally.A} · level ${tally.draw} | ended by ${JSON.stringify(why)} | median end ${hh(hrs[n >> 1])}`);
}

// ---- play by mail ----
function save(file, t, L) {
  const s = replay(L, t), n = S => s.units.filter(u => u.side === S).length;
  t.hour = s.hour; t.result = s.over;
  t.final = Object.fromEntries(['P', 'A'].map(S => [S, { bank: +s.sides[S].bank.toFixed(1), units: n(S), lost: s.sides[S].stats.lost, bets: s.sides[S].ledger }]));
  fs.writeFileSync(file, JSON.stringify(t, null, 1));
  return s;
}
function mail(cmd, file, args) {
  if (cmd === 'new') {
    const opt = k => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : null; };
    const L = load(4), C = L.SN.CFG, mode = L.SN.MODES.includes(opt('mode')) ? opt('mode') : 'race';
    const t = { game: 'Same Nickel', v: C.V, mode, seed: Number(opt('seed')) || 1 + Math.floor(Math.random() * 999998), rules: { rouse_hours: C.ROUSE, target_t: C.TARGET, max_hours: C.ROUSE * C.MAX_ROUSES }, seats: { P: 'mail', A: 'mail' }, rouses: [], pending: {} };
    save(file, t, L); console.log(`new ${mode} match, seed ${t.seed} → ${file}. Next: report ${file} P, and report ${file} A`); return;
  }
  const t = read(file), L = load(t.v), { SN, Seats } = L, S = (args[0] || '').toUpperCase();
  const s = replay(L, t); t.pending = t.pending || {};
  if (cmd === 'status') { console.log(`${t.mode || 'race'} seed ${t.seed} · ${hh(s.hour)} · rouse ${t.rouses.length + 1} of ${SN.CFG.MAX_ROUSES} · probe ${s.sides.P.bank.toFixed(0)} hive ${s.sides.A.bank.toFixed(0)} · ${s.over ? 'over: ' + s.over.winner + ' by ' + s.over.reason : 'waiting on ' + (['P', 'A'].filter(x => !t.pending[x]).join(' and ') || 'nobody')}`); return; }
  if (S !== 'P' && S !== 'A') throw new Error('name a seat: P (probe) or A (hive)');
  if (s.over) throw new Error(`this match is over: ${s.over.winner} by ${s.over.reason} at ${hh(s.over.hour)}`);
  SN.grade(s); const view = SN.view(s, S);
  if (cmd === 'report') { console.log(Seats.prompt(S, view, false)); return; }
  if (cmd !== 'reply') throw new Error('unknown command ' + cmd);
  let reply;
  if (args.includes('--rules')) { reply = Seats.script[S](view); t.seats[S] = 'script'; }
  else {
    const text = fs.readFileSync(!args[1] || args[1] === '-' ? 0 : args[1], 'utf8'), p = Seats.parse(text, S);
    if (!p) throw new Error('no readable CHOFF reply in that text: it needs at least a {branch:O|orders} block. Nothing was recorded.');
    reply = { state: p.state, log: p.log, note: p.note, bet: p.bet, orders: p.orders, feedback: p.feedback, raw: text.slice(0, 6000) };
  }
  t.pending[S] = reply;
  if (!(t.pending.P && t.pending.A)) { fs.writeFileSync(file, JSON.stringify(t, null, 1)); console.log(`${S} recorded for rouse ${t.rouses.length + 1}. Waiting on ${S === 'P' ? 'A' : 'P'}.`); return; }
  t.rouses.push({ rouse: t.rouses.length + 1, hour: s.hour, P: t.pending.P, A: t.pending.A }); t.pending = {};
  const s2 = save(file, t, L), refused = s2.events.filter(e => e.type === 'refused' && e.h === s.hour).map(e => `${e.vis}: ${e.text}`);
  console.log(`both in. ran ${hh(s.hour)} → ${hh(s2.hour)} · probe ${s2.sides.P.bank.toFixed(0)} hive ${s2.sides.A.bank.toFixed(0)}${s2.over ? ' · over: ' + s2.over.winner + ' by ' + s2.over.reason : ''}`);
  for (const r of refused) console.log('  refused → ' + r);
}

const [cmd, a1, ...rest] = process.argv.slice(2);
try {
  if (cmd === 'selftest') selftest();
  else if (cmd === 'verify') { const r = verify(a1); console.log(r.skip ? `– ${r.skip}` : `${r.ok ? '✓ verified' : '✗ does not match what the tape recorded'}: ${r.line}`); process.exit(r.skip || r.ok ? 0 : 1); }
  else if (cmd === 'batch') batch(a1 || 'race', Number(rest[0]) || 60);
  else if (['new', 'report', 'reply', 'status'].includes(cmd) && a1) mail(cmd, a1, rest);
  else console.log(fs.readFileSync(__filename, 'utf8').split('*/')[0].split('\n').slice(1).join('\n'));
} catch (e) { console.error('✗ ' + e.message); process.exit(1); }

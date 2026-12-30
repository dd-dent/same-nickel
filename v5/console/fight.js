// Fights and slugs, read out of a stream (rules 5.23 on). Pure: the page draws what these return.
// On the tape: when the first spit lands, who was there, what each side lost, how it ended, and for a
// rig's slugs which hour's worth is in flight, from which rock, and when RING's track catches it.
// Ours: the way a slug takes in between. See Fight.slugPos.
const Fight = (() => {
  const AT = /gave out at (\S+)$/;
  const where = cause => { const m = AT.exec(String(cause || '')); return m ? m[1] : null; };

  // One entry per fight, in order: from the first spit (or the first ant sawn) to the engine's `fought`.
  function list(events, tmax) {
    const open = {}, out = [];
    const start = (rock, t) => open[rock] || (open[rock] = { rock, t0: t, t1: null, ships: [], rigs: [], driven: [], lost: [], end: null });
    const add = (xs, x) => { if (x && !xs.includes(x)) xs.push(x); };
    for (const e of events) {
      if (e.kind === 'under_fire') add(start(e.rock, e.t).ships, e.ship);
      else if (e.kind === 'rig_under_fire') add(start(e.rock, e.t).rigs, e.rig);
      else if (e.kind === 'driven_off') { const f = start(e.rock, e.t); add(f.ships, e.ship); f.driven.push({ id: e.ship, t: e.t, hull: e.hull_pct }); }
      else if ((e.kind === 'lost' || e.kind === 'rig_lost') && where(e.cause)) {
        const f = start(where(e.cause), e.t); add(e.rig ? f.rigs : f.ships, e.rig || e.ship); f.lost.push({ id: e.rig || e.ship, t: e.t });
      } else if (e.kind === 'fought') {
        const f = start(e.at, e.t); delete open[e.at];
        f.t0 = Math.min(f.t0, e.t - e.hours * 3600); f.t1 = e.t; f.end = e.end;
        Object.assign(f, { soldiers_t: +e.soldiers_lost_t || 0, workers_t: +e.workers_lost_t || 0, slag_t: +e.slag_spat_t || 0 });
        out.push(f);
      }
    }
    for (const f of Object.values(open)) { f.t1 = tmax; out.push(f); }  // the match ended in the middle of it
    return out.sort((a, b) => a.t0 - b.t0);
  }

  // Every hour's worth of slugs any frame saw in flight. `rail(id)` gives {radius, phase0, n}.
  // A rig's hour is booked as the hour strikes, so the throw is the hour before the frame that first shows it.
  // (The tape's `from` is no help: it is where the rock stands in that frame, not where it threw.)
  function slugs(frames, rail, ring) {
    const seen = new Map();
    for (const f of frames) for (const s of f.sling || []) {
      const key = s.rig + '|' + s.due;
      if (seen.has(key) || !rail(s.rock)) continue;
      const r = rail(s.rock), R = rail(ring), TAU = 2 * Math.PI, t0 = Math.floor(f.t / 3600) * 3600;
      const a0 = r.phase0 + r.n * t0, a1 = R.phase0 + R.n * s.due;
      const turn = a1 - a0 - TAU * Math.round((a1 - a0 - R.n * (s.due - t0)) / TAU);  // round the giant as far as an orbit carries it
      seen.set(key, { rig: s.rig, rock: s.rock, fe: s.fe, ni: s.ni, t0, due: s.due, a0, turn, r0: r.radius, r1: R.radius });
    }
    return [...seen.values()];
  }
  // Slugs go at 3 km/s or less against an orbit of some 18, so they mostly drift round with the ring.
  function slugPos(s, t) {
    const k = Math.min(1, Math.max(0, (t - s.t0) / Math.max(1, s.due - s.t0))), a = s.a0 + s.turn * k, r = s.r0 + (s.r1 - s.r0) * k;
    return [r * Math.cos(a), r * Math.sin(a)];
  }
  const at = (fights, rock, t) => fights.find(f => f.rock === rock && t >= f.t0 && t <= f.t1) || null;
  return { list, slugs, slugPos, at, where };
})();
if (typeof module !== 'undefined') module.exports = Fight;

// The hive's loose nickel: gathered, but neither banked at NEST nor walled into a rock, so it doesn't count
// towards the goal yet (rules 5.15 on). Pure and view-only: read from the hourly ledger, no stream needs it.
const Hoard = (() => {
  // Nickel a cohort carries. The ledger gives one pool for its bodies, cargo and pellets; a body is a tenth
  // nickel and four tenths ice, and what it carries home is nickel and ice.
  function aboard(k, pool) {
    const body = k.workers_g + k.soldiers_g, ice = Math.max(0, (pool.ice || 0) - body * .4);
    return Math.max(0, Math.min(k.cargo_g - ice, (pool.ni || 0) - body * .1));
  }
  // At the ledger's hour: every larder, rock cache, the bank and what is on the way, less what counts.
  function atHour(ledger, hive) {
    const H = ledger.holders || {}; let all = (H.bank && H.bank.ni) || 0;
    for (const [id, p] of Object.entries(H)) if (/:(larder|cache)$/.test(id)) all += p.ni || 0;
    for (const k of hive.cohorts) if (H[k.id]) all += aboard(k, H[k.id]);
    return Math.max(0, all - hive.kept_g);
  }
  // Between ledger hours `kept` moves and the ledger doesn't: nickel put away since then is no longer loose.
  // `then` is the hive in the frame at the ledger's hour, `now` the one on show. null: nothing to say.
  function loose(ledger, then, now) {
    if (!ledger || !then || !now || then.kept_g == null || now.kept_g == null) return null;
    return Math.max(0, atHour(ledger, then) - Math.max(0, now.kept_g - then.kept_g));
  }
  return { loose };
})();
if (typeof module !== 'undefined') module.exports = Hoard;

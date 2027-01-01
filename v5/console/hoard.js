// The hive's loose nickel: gathered, but neither banked at NEST nor walled into a rock, so it doesn't count
// towards the goal yet (rules 5.15 on). Pure and view-only: read from the hourly ledger, no stream needs it.
const Hoard = (() => {
  // Nickel a cohort carries. The ledger gives one pool for its bodies, cargo and pellets; a body is a tenth
  // nickel and four tenths ice, and what it carries home is nickel and ice.
  function aboard(k, pool) {
    const body = k.workers_g + k.soldiers_g, ice = Math.max(0, (pool.ice || 0) - body * .4);
    return Math.max(0, Math.min(k.cargo_g - ice, (pool.ni || 0) - body * .1));
  }
  // Put away, whether it counts yet or not: the bank and every rock's cache (a cache holds nickel only).
  const stored = f => f.hive.bank_g + (f.rocks || []).reduce((a, r) => a + (r.cache_g || 0), 0);
  // `then` is the frame at the ledger's hour, `now` the one on show. Larders and cargo are known by the hour,
  // the bank and the caches by the frame: what was put away since the hour has left the pile, and a cache that
  // workers went back to eat is loose again at once. null: nothing to say.
  function loose(ledger, then, now) {
    if (!ledger || !then || !now || !then.hive || !now.hive || now.hive.kept_g == null) return null;
    const H = ledger.holders || {}; let pile = 0;
    for (const [id, p] of Object.entries(H)) if (/:larder$/.test(id)) pile += p.ni || 0;
    for (const k of then.hive.cohorts) if (H[k.id]) pile += aboard(k, H[k.id]);
    return Math.max(0, pile - Math.max(0, stored(now) - stored(then))) + Math.max(0, stored(now) - now.hive.kept_g);
  }
  return { loose };
})();
if (typeof module !== 'undefined') module.exports = Hoard;

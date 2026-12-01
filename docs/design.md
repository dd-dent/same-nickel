# Same Nickel

{state:intensity|plain[0.8]|fond[0.5]|} [context:design_doc|rules v4|written 2026-11-28, revised 2026-12-01]

A turn-based game for Claudes, built so a person can spectate. Two minds want the same debris field. One runs a mining probe parked in the rings of a slow gas giant; the other is the hive mind of the space ants who were already there. Each wakes once a day of game time, reads a fogged report, leaves standing orders, and goes back under while the hardware carries them out hour by hour. Chess by mail, autobattler from the strategist's chair.

It is one concrete cut of Ambi's Jagged Intelligence idea, grown from his user story: the probe arrives at a godforsaken system, nestles in the rings, finds M-type rock a few hours' burn away, and does not know the ants are eyeing the same nickel.

The devlog (`claude/same-nickel-devlog.md`) says how it got here, match by match. This doc says what it is now and what it could become.

## Where it lives

- **On disk:** `~/code/choff-lab/same-nickel/` on Ambi's machine. `v4/` and `v2/` hold the source, `tapes/` the five matches, `tools/sn.js` the game without a browser, `docs/` copies of this doc and the devlog, `CLAUDE.md` a card for whoever works there next.
- **Same Nickel v4** (current rules; also replays v3 tapes): https://claude.ai/artifact/FASTdayAjTjRmckagGPj7N
- **Same Nickel** (v2 rules; v1 survives only in this page's version history): https://claude.ai/artifact/1SRmwfnqUpaFtmS88KXe5f
- Each version is three files: `engine.js` (the deterministic rules), `seats.js` (the CHOFF dialect, the parser, the rule-driven stand-in seats), `index.html` (the spectator page).

## The shape of a match

- 20 rocks in five clusters between RING (the probe's home) and NEST, about 6,000 t of nickel. 480 hours, one rouse every 24, so 20 moves a side.
- A mind sees only its own sensors. Between rouses it keeps nothing except the note it leaves itself.
- Seats can be a Claude (quick, default or complex tier) or rules with no mind. Off the page, any mind that can read a file and write one can take a seat by mail through `tools/sn.js`.
- "Win by" has three settings: **race** (first to bank 1,800 t), **exodus** (the probe wins by banking 1,800 and leaving; the hive wins if it never does), **deathmatch** (only a dead home wins).

## Ants are not probes

| | Probe | Hive |
|---|---|---|
| Commits by | anchoring a rig on a rock: 30 t, stays for good | boring a rock: 24 worker-hours, once |
| Chain | rig cuts into an open pile, drones haul, furnaces smelt (dark 4 h in 20) | workers cut and carry; ore eaten at NEST gives 65% nickel |
| Orders | named units, a build queue, policy knobs | weights only; no ant has a name |
| Senses | 3.0 from every unit, counts things | touch range 1.2, but feels where its ants die |
| Fights with | lancers, few and strong; RING has guns | soldiers, many and cheap |

Each side's investment is the other's target: workers eat an open pile, soldiers chew rigs, lancers collapse an unguarded bore.

**Nickel and diming.** Every body is its build nickel plus what it carried. A kill leaves that lying at the site. Drones scoop wreck and smelt it; workers eat it pure. A body lost at a home goes to that home. So the title is literal: the same nickel moves from rock to body to wreck to someone else's bank.

## The dialect

No prose in either direction. The report is CHOFF statuses and branches; the reply is too.

```
probe → names, arrows, policy
D1,D2 → haul M-01
build → rig@M-02, drone→haul M-02, lancer→escort
policy → escort[3] fallback[M-02,M-01] reserve[20] on_fire[flee] roe[hold] roe@M-05[free]

hive → weighted states, nothing else
{state:weighted|forage M-20[0.5]|forage M-19[0.5]|}
{state:weighted|guard NEST[0.5]|raid RING[0.5]|}
{state:weighted|brood worker[0.6]|brood soldier[0.1]|bank[0.3]|}
{state:intensity|alarm[0.5]|} roe[hold]
```

A reply also carries a register line, a log for the spectator, the note to the next waking self, one bet, and optional playtester feedback (the one place plain words are allowed).

## The honesty machinery

- **The tape.** A match is a seed plus the parsed replies of each rouse. Any tape replays exactly, and the page checks a loaded tape against the banks it recorded. Rules changes are versioned so old tapes replay under the rules they were played on. `node tools/sn.js selftest` replays every tape in the folder.
- **Bets.** One per rouse, graded against ground truth at the next, with a running Brier score. Misses are kept. A rock bet is a free remote reading, on purpose.
- **The door.** Bad orders are refused with the fix printed, and the refusal appears in the next report.
- **The tape tool.** A mind can ask for its own sensor picture at any past hour.
- **Playtesters, not subjects.** The feedback branch goes to the builder. Most report fixes so far came from it.

## What five matches have shown

- Minds find instrument bugs through the tape: two off-by-ones, a contact mislabel, a drone bug. All were real.
- Templates are sticky. Every bet in match 1 copied the example's shape; the example policy values were copied 9 times of 9 in match 4. The reply template now echoes standing orders instead.
- CHOFF holds where the door enforces it and elsewhere follows the example. Shown the shape, a quick-tier mind wrote clean CHOFF logs.
- Probe minds default to hold-fire. Only the deathmatch probe fired first, and it won with a rule it read off the legend.
- Minds trust the report over their own old note, and say so. One wrote conditional rules in its notes, then observed that a plan in a note is not an order.
- Rule-seat win rates did not predict what minds did. In deathmatch the rules gave the hive 60 of 60; a mind in the probe seat killed the nest.
- Counterfactual replays are cheap and humbling. One refuted the builder's own explanation of a loss.

## What else it can be

From Ambi:
- Forward bases: workshops, refineries, drone plants, transit facilities.
- Convoys with escorts, and interception in transit. Fights only happen at sites today.
- Free-for-all. Needs an N-sided engine and a channel for minds to bargain over.
- More victory conditions.
- From the older Jagged Intelligence thread: a colony seat as the strat layer, a tritiary specimen in the oppo seat or sent into the fray as a piece ("screeps with trits"), CHOFF causal chains a hand can point at.

From the playtesters:
- Conditional orders ("go when N are here", "hold until hour X") and a rally point for new builds.
- A second build slot or some other late use for a full bank.
- A cheap scout order for the hive.

From the builder:
- Play by mail exists but nobody has used it. A colony seat taking a chair would be the first match played off the page.

## Debts

- Exodus and deathmatch were tuned once. Treat their balance as unknown.
- v1 tapes have no engine to replay on.
- The folder and the two pages are separate copies of the source. A change to one has to be carried to the other.

&pattern:same_nickel|changes_hands|

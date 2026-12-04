# Same Nickel v5: design notes

{state:intensity|plain[0.8]|built[0.7]|guessing_where_marked[0.6]|}
[context:design_doc|rules 5.0|slice 1|written 2026-12-01 by the v5 thread, a Claude Code session in the SAME-NICKEL project]

v5 is a clean break, in Python. Ambi's calls on the brief's four questions, 2026-12-01:

1. Python.
2. Clean break: v4 is alpha and vestigial. `v2/`, `v4/` and `tapes/` stay untouched and `node tools/sn.js selftest` stays green. v5 has its own tapes in `v5/tapes/`.
3. Real scales and real physics, Honor Harrington flavour (accel, decel, turnover, burns, transfers), plus visible industry: the vacuum spin furnace, slag scooped, nickel harvested, refined, cast, assembled.
4. The published page: open. Ambi's frame for it and for v5 as a whole: ⟪ the players make decisions/set policy affecting a real world / the evidence for this real world is showing, not telling / sandbox ⟫.

And: ⟪ gofor int grams ⟫. All mass is integer grams.

## What slice 1 is

{branch:WORLD|a real place}
→ A Saturn-class giant (GM 3.793e16, R 58,232 km) at 9.54 AU. Sunlight 14.95 W/m² from +x.
→ ⚑ Set near equinox, so the giant's cylindrical shadow sweeps the ring plane. At RING (r 105,000 km, period 9.6 h) that works out to 1.8 h of dark per orbit. v4's "dark 4 h in 20" now falls out of the geometry.
→ 24 M-type moonlets in 6 clusters at 92,000 to 122,000 km, on circular rails, each with its own period. The field rotates under you: a rock 29 Mm away at h0 is on the far side two days later. Synodic periods are about a day and a half.
→ Each rock is a pool of slag, iron and nickel in grams. Grades are drawn: metal 0.35 to 0.85, nickel 0.06 to 0.14 of the metal.
{branch_end:WORLD}

{branch:FLIGHT|torches, not teleports}
→ Ships are integrated on a 10 s leapfrog under the giant's gravity plus their own thrust. Rocks and the station ride exact rails.
→ ⚑ Drone torch: 4.2 MN, exhaust velocity 2,000 km/s, 3 g structural cap, 40 t ice tank. That is about 0.93 g with a 400 t chunk aboard. Jet power F·ve/2 is 4.2 TW, a fusion drive, which is the Harrington part.
→ Guidance closes on the target at √(2·a·d), with a feed-forward that cancels differential gravity. That gives burn → turnover → burn against → match without any scripting. `cruise[km/s]` caps the speed: burn, coast, flip, burn, less ice.
→ When the giant is in the way, the ship rides the ring around it. Each leg picks prograde or retrograde, whichever is cheaper given how hard the drive can push. Running retrograde needs less centripetal help, so loaded far-side hauls often go retrograde. Real physics made that choice, not a rule.
→ Ice is spent per burn in whole grams. A dry tank in flight is a ballistic coast with no guidance, a `tanks_dry` event. (Review I1: before the fix, a dry ship whose route was blocked divided by zero.) Falling inside the giant is `lost`.
→ Fuzzed: 1,920 trips across 5 seeds, both directions, empty and loaded, zero misses. Worst case 7.7 h and 37.6 t of ice.
{branch_end:FLIGHT}

{branch:FURNACE|the doner}
→ A chunk is spun up (about 13 rpm for 1 g at a 5 m disc rim), then cooked under a mirror. The furnace runs an enthalpy budget: concentrated sunlight in, εσAT⁴ out from a surface that grows from sphere to disc as it melts.
→ Melting points: slag 1,500 K, metal 1,800 K, each with latent heat. Held molten for 0.5 h, the metal settles to the rim (`disc_formed`).
→ Cooled to between the two melting points, the rim freezes while the hub is still liquid, and the slag is scooped (`slag_scooped`). Cooled to 1,100 K, the rim is cut (`nickel_harvested`).
→ In shadow the mirror is dark and the melt radiates. A disc caught by dusk before it settles can freeze (`froze`) and has to be cooked again. `furnace → start[dawn]` waits for sunrise.
→ ⚑ Mirror radius 2 km (a 4 km thin film, about 150 MW at 9.5 AU). At this distance a 120 m mirror would take weeks per melt. Either the mirrors are huge or the system moves sunward. I chose huge mirrors because it keeps Saturn. Ambi, 2026-12-01: ⟪ keep ⟫.
→ Model caveats: the disc has one bulk temperature, so "rim frozen, hub liquid" is a state machine keyed on the two melting points, not a computed gradient. Spin-up energy ignores the sphere-to-disc change in inertia (it is about 100 s either way).
→ A 400 t chunk takes about 1.5 to 3.5 h to melt, depending on where the shadow falls. A full cycle is about 9 to 11 h.
{branch_end:FURNACE}

{branch:STATION|the rest of the chain}
→ Alloy goes through Mond carbonyl loops, 15 t/h each. Ni(CO)₄ forms at about 50 °C and splits at about 230 °C, leaving pure nickel behind with the iron. Each batch is a `refining` / `refined` event.
→ Builds take one slot: wait for metal → `casting` → `cast` → `assembled`. Drone: 6 t Ni + 14 t Fe. Furnace: 8 + 40. Refinery loop: 10 + 30. ⚑ all.
→ An ice skimmer lifts 12 t/h from the ring, capped at 400 t. Drones refuel at RING.
{branch_end:STATION}

{branch:LEDGER|same nickel, literally}
→ Integer grams everywhere. A split of a mixed pool goes through `mass.take`: floor each share, then hand the leftover grams one at a time to whichever component has the most still in the pool. That is the whole remainder policy.
→ Burns are booked as round(m·a/ve·dt) grams, and the drive delivers what that ice buys.
→ `World.mass_total()` (everything, exhaust included, minus ice lifted from the ring) and `nickel_total()` are asserted equal to the gram, every test run. Every spectator frame carries both.
→ Mass-moving events carry `moves: [[from, to, grams]]`, after the foundry-ledger prototype.
{branch_end:LEDGER}

{branch:TAPES|why the fracas doesn't happen}
→ Dynamics use only + − × ÷ and √, which IEEE 754 requires to be correctly rounded, and CPython never fuses them. sin, cos and cube root are in `detmath.py`, built from the same ops. No libm and no numpy in the engine.
→ A tape is (rules, seed, mode, parsed orders). Every rouse records a 16-hex state hash, so a divergence is pinned to a single game day. That caught the pre-grams tape the moment the ledger changed.
→ Tapes store parsed orders, so the report and the parser stay free to change. Anything that changes what happens bumps `RULES`.
→ CI runs the suite on Linux and macOS, on Python 3.11 and 3.13. The bet that both platforms replay identically was logged at 90% and **won** on the first run (PR #1).
→ **Version policy.** Rules 5.0 is pre-release until PR #1 merges. Until then, behaviour changes regenerate the two tapes instead of gating. From the merge on, 5.0 is frozen. Any change to what happens bumps `RULES` (5.1, ...), is gated on `world.rules` the way v4's `live()` gates on `s.v`, and keeps the old path reachable so every v5 tape replays. `Match.replay` will then accept any rules it knows, not only the current one.
→ **5.1** (2026-12-01, from the first six-seat playtest). These are all gated, and every 5.0 tape replays unchanged.
  - Heavy-aware routing: a weak drive keeps further out from the giant (`flight.keep_out`, `HEAVY_SHARE` ⚑ 0.3).
  - A 400 t chunk cap. The parser explains it with laden g against the giant's pull.
  - `cancel → kind|all` for builds still waiting for metal.
  - The rebalance in `cfg.BY_RULES["5.1"]`: target 2,000 t, one starting drone, builds about 3× dearer. A drone's cost beyond its hull stands as its berth in `built`.
  - Tape `09` is the rule seat under 5.1. It wins at rouse 19. Each later ruleset is a new key in `KNOWN_RULES` and `BY_RULES`, and it freezes at merge.
→ **5.2** (2026-12-01, slice 2a): the hive. It exists only when a match seats `H`, and `World` refuses `H` under 5.0 and 5.1. A 5.2 match with the probe alone plays exactly as 5.1. NEST is drawn after the rocks, so the field is the same. New `to_json` keys (`hive`, `probe`, `ledger.ice_grazed`) appear only in hive worlds. Cohorts fly `flight.crawl_step`, and the numbers live in `cfg.HIVE` and `cfg.CRAWL_*`. Details and fuzz results are in `v5-slice2-hive.md`, branch BUILT_2A. Tape `16` is the hive rule seat.
→ **5.3** (2026-12-01, the works grows): the round-2 asks and two machines from `v5-campaign-projects.md` T1. `build → slot` adds a foundry line (up to 3), so builds run in queue order as many at once as there are slots; a build waiting for metal holds back the ones behind it. `haul M-03 then M-05` names up to 3 backup rocks, taken in turn as each is spent (`haul_next`). `build → drone haul M-03` rolls a drone out on that order. `build → scoop F1` adds an arm to a hub (skim × scoops, up to 3). `build → coupled F1` is a Mond loop (`F1a`…) that runs on the melt's heat at ≥ 503 K and draws 2.73 GJ per t of Ni from `h`, never more than `h` holds; cold, it pauses (`loop_cold`, `loop_warm`). Every furnace under 5.3 books its heat (`Furnace.heat`: mirror, radiated, skimmed, rim, reset, drawn, clamp), and `books_balance` checks the closure everywhere the gram books are checked. The hive (playtest round 3: staying home won by day 14): NEST's faces give 3 t/h of ore, not 10, and a forage site pellets its iron and carries home nickel and ice. Staying home now banks 10–36 t in 20 days; the foraging rule seat wins on 3 of 4 seeds. New keys (`slots`, `coupled`, furnace `scoops`/`heat`) appear only under 5.3. Tapes `23` (probe rule seat) and `24` (hive rule seat).
→ **5.4** (2026-12-02, the campaign's first step: mined deuterium, Ambi's call 1): the torch pays for its energy. Each burn step books `round(ice_g × 0.0058)` g of D from the drone's `fuel` (43.8 kg a full-thrust hour, none coasting), and the mass defect (0.38%) leaves the books as `d_burned × 38 // 10000`, exact by telescoping. A drone carries 400 kg, fills at RING from `stock.d`, waits there for 250 kg, and goes ballistic on `fuel_dry`. The match starts with 2 t of D. `build → column` (20 t Ni, 100 t Fe ⚑) parks a column in the ring that sends up 8.25 kg/h (300 t/h of ice it never lifts, 80% recovery, net of its fusion loop ⚑), booked as `ledger.d_sieved`. With fuel priced, the race target drops to 1,250 t ⚑. New keys (`stock.d`, `ledger.d_sieved`, `columns`, ship `fuel`/`d_burned`/`dry_fuel`) appear only under 5.4. The ant battery (sun-wings) is a later slice. Also under 5.4: NEST no longer sends out sub-cohort trickles when its share is 0 (playtest round 4, tape 27). Tape `32`.
→ **5.5** (2026-12-02, playtest round 4's asks): the hive's carry rule changes. A rock site sends its nickel home once its larder holds 5 t of Ni (`carry_ni` ⚑), borne by at most half its workers (`carry_keep_pct`), so the other half keep mining. Only NEST grazes ring ice, so a rock site's larder is all nickel. The foraging rule seat wins at rouse 16–20 on 4 of 4 seeds, and staying home still tops out at 36 t. The hive report flies each cohort in flight ahead on its own guidance and prints its arrival time, which is exact because a crawl touches nothing but itself. Probe: `F2 → start[...]` sets the start policy of one furnace; `start[fit]` holds a spun-up furnace until its melt (`Furnace.melt_s`, padded ×1.3 ⚑) can finish before dusk; `cancel → #3` drops build #3 as the report numbers it. The report points at the slot when builds queue in one line. New keys: none in `to_json`; `orders.furnaces` appears only in 5.5 tapes. Tapes `34` (probe) and `35` (hive); arbor took 33.
→ **5.6** (2026-12-03, first contact; slice 2b fog, first cut): when both seats share a map, each gets a book of what it sensed of the other, written hourly by `senses.sense` and rendered in its report. Nothing in it moves a gram or a body (tested: with sensing switched off the world is identical apart from the book). The probe sees a cohort that spat this hour as heat (`waste_heat_w` at η 0.9 ⚑): station telescope and drones, line of sight past the giant, above their floors. A single sensor gives a bearing in its own frame (ahead/behind/giantward/outward, eight bins, no atan2) and a range band over an assumed 0.1–10 MW class ⚑. A contact is `X#`, never a cohort id, and its label lapses after 6 h unseen ⚑. The hive feels any torch burn in line of sight of a site with ants as heat on the ring, with a bearing and faint/bright/blinding, never a count. A drone docked at a rock where ants live is touch for both. New key: `fog` in `to_json`, only on 5.6 maps with both seats; the stream's frame carries it for the console's fog toggle. Tape `44` (both rule seats, seed 7: the hive banks its 100 t at h421 while the probe sits at 1,020 t). Not yet: a coasting cohort's body warmth, triangulation from two sensors, and the drone's own radiator heat.
→ **5.7** (2026-12-04, the arbor tournament's findings, tapes 36–43): (1) *cruise guard*: a cruise cap holds only while a ballistic coast from here stays outside the keep-out radius (`flight.periapsis`, exact ops); all five tournament losses flew cruise[], and the guard saves four of them in counterfactual replays (the fifth ran its ice dry on the new path). (2) *spare hull*: one mothballed hull stands at RING as built metal and rolls out dry (`spare_rolled`) when the fleet is gone, so a day-one loss is no longer a dead position (tape 41). (3) *hive*: a site whose share is 0 moves its caste out in any split once it holds 10 t ⚑, NEST included (tape 37: 41 t sat at NEST for a day); the cohort floor drops from 50 t to 25 t ⚑ so carriers home at NEST go back out. New key: `spare` in `to_json`. Free report and parser changes ride along: an emoji-only line is a sign-off, not a refused order; `refining binds` names the alloy backlog and what refines before the end; a low-D warning with a column up; each rouse's length; a clamp for sub-0.1 Mm contact ranges. Tape `45` (both rule seats, seed 404). The drone union moves to 5.9.
→ **5.8** (2026-12-04, the slag tug and tug-as-kin; campaign TUG and KIN): `build → tug` (Ni 30 t, Fe 120 t ⚑) makes T1.., a heavier hull that flies on a drone's torch. `T1 → tug M-07 r[105000]` docks it at the rock and drives the rock's rail toward that radius: a mass driver on a film mirror (40 MW jet ⚑, ve 3 km/s) throws 8.889 kg/s of the rock's own slag, in sunlight only, and the rail is rebuilt each step at dr/dt = 2a/n with the angle held, so the rock never jumps. The thrown slag is the tug's exhaust, to the gram; a tug never throws metal and stops when the slag does (`tug_idle why=no slag`). Phasing is the seat's job: a rock's phase drifts against RING by its radius. Fog: a driving tug sheds 4.4 MW of radiator heat and no plume, so the hive feels it to ~19 Mm as `a big spitter burning`, `kin? 0.8`; the hive follows one steady heat through bearings and short shadow rests (3 h ⚑), and after 4 h of burning kin falls 0.05 an hour to 0.2, "no ant burns like that". A tug docked among ants is `that's no ant`. New state: ship `kind: tug`, tug orders; no new world keys. Tape `46` (scripted P seat: the rule seat plus one tug, seed 7). The probe side of kin (its cohorts reading as its own tug) waits for a probe that has tugs to confuse.
→ **5.9** (2026-12-04, the drone union, first slice): each drone's crew keeps a morale, per mille, moved only by what happened to it: a drift on dry tanks (−250 ⚑), each hour a leg runs past a day (−10, capped at −200 ⚑), a rock stripped under the saw (−150 ⚑); rest at RING (+40 an hour) and a chunk home (+30) lift it. Below 600 ⚑ the saw runs at half pace, below 300 a quarter (`slowdown`, `back_to_work`). The probe never reads the crews' events: it hears the foreman, who sees a crew only when it docks at RING and adds 200 ⚑ when saying how they are, so a drifting drone's crew is `in good heart, as of 100 h ago`. Chatter, the spectator's narrator, reads the truth. New keys: `morale`, `heard`, `rest` on drones (rest counts time docked, not clock hours). Tape `47` (scripted P with slow cruises, hive rules, seed 7). Not yet: refusals and work-to-rule, and grievances that spread between crews.
→ **5.10** (2026-12-04, crew pressure; round 5 found no crew below 750): a crew's shift runs from its last stand-down (6 h ⚑ in a row docked at RING; a refuel is not one). Past 48 h ⚑ on shift each hour costs 15 ⚑, with one `long shift` grievance said; a long crawl is now past 18 h ⚑. `D1 → rest` flies home, stands down, then takes up the order it had; a drone on hold at RING stands down too. A crew below 150 ⚑ won't leave RING (`refusal`) until rest brings it to 400 (`refusal_over`); the ship line says so plainly, since a drone that won't fly is no secret. The foreman line adds the shift's hours, which the station logs. *Hauling binds* (Planchet's call over contracts, which are campaign fiction): Mond loops refine 30 t/h ⚑, twice 5.9's, and a sore crew works to rule, cutting no more than its pace's share of the rated 400 t chunk. With both, a crew held at half pace costs a rule seat 15% of its race time and at quarter pace 45% (it was 9% and 30%, and the rule seat's own race went 459 h → 378 h). The rule seat stands crews down on the way home once a shift passes 24 h, or turns a leg back past 42 h; it never slows. A seat that never rests meets slowdowns and refusals (tape `54`) and loses up to about a tenth of its race time. New ship keys: `shift`, `stood`, `out`, `warned`.
{branch_end:TAPES}

{branch:DOOR|seats sit down through a narrow surface}
→ `MatchServer`: `match_new`, `match_list`, `report`, `orders`, `status`, `events`. No filesystem and no execution. Persistence is the tape, and a cold start replays it.
→ `sn5-mcp` wraps it for stdio or streamable HTTP (`mcp<2`). This is branch A of the scoped-wye missive. Funnel and connectors are Ambi's switch, and nothing here flips them.
→ Play by mail through the `sn5` CLI works the same way, and a match file is a tape.
→ One server process per match root. `_live` is per process, so a stdio and an HTTP server sharing a `--root` can overwrite each other's tapes. Fix that (a lock on disk) before a connector goes up. `rouses` is capped at 200 per match.
{branch_end:DOOR}

{branch:EVIDENCE|for the page, whatever it becomes}
→ `sn5 stream tape.json` writes JSON lines. A `system` header has every rail, so a viewer draws orbits itself. `frame` lines at a set cadence carry ships, furnaces (stage, T, focus, molten fractions, disc radius), stocks in grams, and the conservation totals. `event` lines come in time order, and an `end` line says whether the replay verified.
→ It is built by replay, so it costs the server nothing and any old tape can be watched.
{branch_end:EVIDENCE}

→merge{WORLD,FLIGHT,FURNACE,STATION,LEDGER,TAPES,DOOR,EVIDENCE}

## What the first two tapes showed

- `01-seed7-race-rules`: the rule seat banks 300 t of refined Ni by h147. It terminates. As always, that says nothing about balance.
- `02-seed2026-race-claude`: played by the v5 thread itself through the CLI, 5 rouses, 301.8 t by h115. The bottleneck walked down the chain: one furnace, then the single Mond loop (about 20 h of refining per 400 t chunk), then furnaces again. Watching M-23 slide from 29 Mm to the far side in two days was the moment the orbits felt real. Its feedback branches ask for throughput per stage, where a rock will be in 12 h, and the ice cost of a recall.

## Not built, in rough order

- **The hive.** Slice 2, drafted in `docs/v5-slice2-hive.md` (calls C1–C5 for Ambi, then build order 2a–2d).
- **Fog and sensing.** Slice 1 shows the probe everything. Signatures should come with the hive: a burn is loud, a coast is quiet.
- **Bets and Brier.** Not yet. `log`, `note`, register and `{branch:F}` are recorded.
- **A clock.** Rouses advance when every seat has replied. A real-time cadence belongs in the server.
- **Report digest plus queries,** once the field outgrows one prompt.
- **Iron sinks.** Each chunk leaves about ten times as much iron as nickel. Ambi: ⟪ everything that feasibly can, including making new probes. maybe ant barter if ants and probe make peace. or just let it pile up. space is big. ⟫ So: iron-heavy builds, a probe that builds probes, and barter if the hive and the probe ever make peace. Letting it pile up stays legal.
- **The page** (Ambi's call 4). Ambi: ⟪ a blend. observatory nailed the furnace ⟫. That means a blended viewer that takes the observatory prototype's furnace view and feeds it from `sn5 stream`. The stream is shaped for a static viewer: orbits from rails, ships from frames, discs from furnace frames, a scrub bar with logs as subtitles.

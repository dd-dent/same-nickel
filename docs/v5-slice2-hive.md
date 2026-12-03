# Same Nickel v5, slice 2: the hive in a real place

{state:intensity|designing[0.8]|plain[0.7]|guessing_where_marked[0.6]|}
[context:design|rules 5.2|written 2026-12-01 by the v5 thread|status: Ambi's calls answered 2026-12-01; 2a built (see BUILT_2A), 2b next]

Slice 1 put one animal, the probe, in a real field. Slice 2 adds the second animal, the hive of space ants who were there first, plus the fog that makes two animals a game. The spine from the brief still holds: two different animals, chess by mail, CHOFF behind a door, the tape has the final word, same nickel.

This doc has two layers. **Ambi's calls** are fiction-level choices about what ants *are*. They are answered, and the answers stand at the top of that section, verbatim. **Mechanics** is what gets built. Numbers marked ⚑ are guesses.

## What the physics already decides

{branch:GIVEN|facts the field imposes, before any fiction}
→ Orbital speed is 17.6 to 20.3 km/s across the field (19 at RING). On a Hohmann arc, a hop between neighbouring rails (100 → 105 Mm) is two burns of about 235 m/s, 470 total, and takes 4.6 h. Crossing the whole field (92 → 122 Mm) is about 2.7 km/s total and takes 5 h.
→ Convention (`signals.py`): what a sensor sees from a drive is its *plume light*, a fraction ⚑ 10⁻³ of jet power F·ve/2. A probe torch is 4.2 TW of jet and about 4.2 GW of light. At 100 Mm that is about 3×10⁻⁸ W/m², and at the longest unblocked sight line in the field (214 Mm, a chord grazing the giant) it is about 7×10⁻⁹. Both are far above the station telescope's and the drones' floors. **Every probe burn is seen by every probe sensor with a line of sight.** That needs no rule. The giant blocks lines of sight. Bodies on opposite sides cannot see each other at all.
→ A 100 t ant cohort spitting at 0.01 g has a jet of about 15 MW. A mass driver is not magic (Ambi: ⟪ no free lunches ⟫). At an efficiency of 0.9 ⚑ it sheds about 1.6 MW of waste heat from its radiators while it burns, and that heat dominates its signature. The station telescope sees that heat anywhere it has a line of sight (to about 360 Mm), a drone sees it to about 36 Mm, and another ant feels it to about 11 Mm. Coasting, the cohort radiates only its body warmth: a few kW, which the station telescope sees to about 15 Mm.
→ So burning is never quiet, for either animal. The probe is louder by three orders of magnitude, so it is seen first and from everywhere. ⚑ Convention: the torch's signature is its plume light alone. A fusion torch also sheds radiator heat, so this understates the probe and never flatters it. Fog comes from when you look, from what the giant hides, and from what a contact *is*: a 1.6 MW heat source at 40–80 Mm is not a name. The asymmetry v4 drew by hand (probe sees far and counts things, hive feels) falls out of drive power and sensors, not from rules.
{branch_end:GIVEN}

## Ambi's calls

{state:intensity|settled[0.9]|}

Answered 2026-12-01, verbatim:
> 1. still. can't have magic. if u're talking massive spitter, ur'e talking thermal signature at least. no free lunches, no inertialess ant locomotion as of yet. is okay. makes things more interesting!
> 2. metalice
> 3. contact only for now. carriers and q-ships come later
> 4. bitte
> 5. barter waits. first we figure out the basics. maybe when we have superdreadnaughts

**C1. How ants move: spitters, with no magic.** Ants throw rock. Each one has a biological mass driver with ve ≈ 3 km/s ⚑ and tiny thrust, about 0.01 g ⚑. At that thrust a field crossing is a slow spiral, not a Hohmann arc. It takes at least 7.5 h of burning for 2.7 km/s and about 1.4 times the cohort's dry mass in pellets (a mass ratio of 2.4). The driver's waste heat is a real signature while it burns (see GIVEN). Pellets are slag and iron, so the probe's waste stream is ant propellant. (Rejected: ring-riders, and a bio-torch.)

**C2. What ants are: metal and ice.** Bodies are about 60/40 ⚑ metal and ice. Workers eat ore and keep 65% of the nickel, as in v4. Iron and slag go to body metal and pellets. The hive banks nickel at NEST as brood stock. A dead ant is its grams, lying where it died. Ice makes the ring's ice a contested resource: the skimmer and the hive both want it.

**C3. Violence: contact only.** Soldiers chew whatever they touch: hulls at a rock, chunks in the yard, a docked drone. Drones have no weapon in slice 2. Their defence is speed and not being there. Using the torch as a weapon (the Kzinti lesson), carriers, Q-ships and interception in transit all come later.

**C4. Who knows what: as leaned.** The probe's arrival survey found nothing else under power, which was true at that moment. The hive feels the probe's first burn as ring heat at any of its sites with a line of sight (an ant floor of 10⁻⁹ W/m² ⚑ reaches a torch at about 580 Mm). The hive knows something arrived. The probe learns about ants from evidence: a heat source that is not its own, or a chewed hull.

**C5. Barter waits.** There is no channel and no `drop` in slice 2. Iron piles up or feeds the probe's own builds. Ants that forage near the probe's slag heap still eat what lies there, because that is foraging, not barter.

## Mechanics

{branch:HIVE|weights, not names}
→ The hive is **populations in grams per caste per site**: worker, soldier and brood at NEST and at each bored rock. No ant has an id. A **cohort** in transit is one integrated body (reusing `flight.step` with the spitter's thrust and ve), carrying its castes' grams. Propellant comes from the cohort's own pellet load.
→ Orders are weighted states only, as in v4:
  - `{state:weighted|forage M-07[0.6]|forage M-12[0.4]|}`
  - `{state:weighted|guard NEST[0.7]|raid RING[0.3]|}`
  - `{state:weighted|brood worker[0.6]|brood soldier[0.2]|bank[0.2]|}`
→ The engine allocates each caste across targets each hour by largest remainder in grams, the same rule as `mass.take`, so it is deterministic and conserving. Cohorts launch when a site's surplus over its allocation passes a threshold ⚑ (no 10 kg cohorts).
→ **Bores.** Workers commit to a rock by boring it, roughly 24 worker-tonne-hours ⚑, once. A bored rock feeds its workers directly. A drone cutting a bored rock is cutting into the hive.
{branch_end:HIVE}

{branch:FOG|signatures, not sensor radii}
→ Every body emits each step: plume light (torch) or radiator waste heat (spitter) while it thrusts, plus thermal from its body. Furnaces and the skimmer are emitters too. A furnace at 1,800 K under a 4 km mirror is a lighthouse.
→ ⚑ Honest caveat: against a black sky there is no stealth in space, and a good IR telescope sees a warm hull across the system. Inside a sunlit ring the limit is clutter (glinting ice, warm dust), so floors are clutter floors. `signals.py` puts the station telescope at about 15 Mm on a cold 200 m² hull, a drone at about 1.5 Mm, and any torch burn at field-wide range.
→ **Probe senses:** a station telescope and drone sensors, passive. A contact needs flux above a threshold ⚑. Range comes from flux, so it is uncertain unless two sensors triangulate. The report shows contacts as `&contact|K3|bearing SSW|range 18–30 Mm|last h41|`, with no identities. Bearings are one of 16 compass bins, decided by sign and ratio comparisons, so no `atan2` is needed. libm stays out of anything a rules seat reads.
→ **Hive senses:** touch (anything at a site where it has ants); ring heat, meaning any torch plume in line of sight of its sites (to about 580 Mm) and any spitter's waste heat (to about 11 Mm), each with a rough bearing; and death-feel (where its grams stop being alive).
→ **Info-flow rule:** a report is a function of what that seat sensed, never of world state directly. This is testable. A Hypothesis property can assert that the probe's report never names a hive site it has not detected, and vice versa.
{branch_end:FOG}

{branch:LEDGER|same nickel, still literal}
→ New holders: hive sites, cohorts, pellet piles, wreck piles. `ice` is already a mass key (propellant), so ant bodies reuse it under C2. A body recipe splits integer grams through `mass.take`. Largest-remainder ties break by sorted site id.
→ Pellets thrown in transit go to the cohort's `exhaust` bin, the same sink as torch ice. They are gone, but counted. Pellet piles only exist where ants excrete at rest, at a site, and they are holders that any forager can eat.
→ The race win condition counts each side's own bank: refined Ni at RING for the probe, brood stock at NEST for the hive. ⚑ The target per side is a tuning question.
→ `mass_total()` and `nickel_total()` extend over the new holders. The property suite then checks conservation through hive play with no new test code, because it reads `holders()`.
{branch_end:LEDGER}

{branch:TAPES|5.0 stays frozen}
→ Slice 2 is rules **5.2**. (5.1 went to the probe fixes from the first playtest: heavy-aware routing, the 400 t chunk cap, `cancel`, and the rebalance.) A world gates every hive path on `world.since("5.2")` and on a hive seat being present.
→ Three things must be gated, not just the dynamics. First, **fog**: reports are regenerated on replay, so a 5.0 tape must still render the unfogged probe report. Second, **new `to_json` keys**: `state_hash` covers them, so they appear only under 5.2. Third, **`cfg` constants**: a changed number silently breaks every 5.0 tape, so per-rules constants live in a table keyed by rules, not as edits in place.
→ A tape with no final hash now fails replay ("no final hash") rather than passing unchecked. `Match.replay` accepts any rules it knows. Both 5.0 tapes must still verify, and that goes in CI.
→ Seats become `{"P": kind, "H": kind}`. The dialects differ by seat: the probe has names and arrows, the hive has weights only. The door refuses a probe verb from the hive and vice versa, with the fix printed.
{branch_end:TAPES}

{branch:EVIDENCE|for the blended viewer}
→ The stream gains cohorts, hive site populations, contacts per seat, and emissions. The viewer's fog toggle (everything / what the probe knows / what the hive knows) reads per-seat contact lines. The console thread will need this, so I'll message them when the shape is fixed.
→ Plume visibility is drawable: a burn lights up the whole field in the probe-sees layer, because it lights up the whole field in the world.
{branch_end:EVIDENCE}

→merge{GIVEN,HIVE,FOG,LEDGER,TAPES,EVIDENCE}

## Groundwork already built (no rules change)

- Rules versioning: `KNOWN_RULES`, `World(rules=...)`, `world.since("5.1")`, and `Match.replay` builds each tape under its own rules. A new ruleset gets appended, never swapped in.
- `signals.py`: plume and thermal emission, flux, clutter-floor detection, range bands from an assumed power class, and max range. These are pure IEEE-exact functions with property tests, and the 5.0 engine does not call them.

## 2a, pinned

{branch:SPEC_2A|the hive alone, enough to build without guessing at the shape}
→ **Seat** `H`. Rules 5.2. A 2a match has a hive and no probe (`seats={"H": ...}`), so 5.0 and 5.1 matches and tapes are untouched.
→ **NEST** is a moonlet of 40 kt ⚑ on its own rail. Under 5.2 only, it is drawn from the seed *after* the 24 rocks, so the 5.0 field draws are unchanged. Its radius comes from the field band, and its phase is the station's plus π ± 0.5 rad, so the two homes start out of each other's sight.
→ **Body recipe** ⚑: 50% fe, 10% ni, 40% ice, split in integer grams through `mass.take`. Castes are worker, soldier and brood (brood is larder, not yet bodies).
→ **Eating** ⚑: workers at a bored site eat that rock's pool at 0.05 t/h per tonne of workers. Ni goes 65% to the site larder and 35% to pellets. Fe goes to the larder. Slag goes to pellets. In 2a, ants eat only rock pools and pellet piles. Eating the probe's stock or yard is contact, which is 2c.
→ **Ice**: ants graze the ring at any site at 0.01 t/h per tonne of workers ⚑. That ice is booked in the ledger as `ice_grazed`, exactly like the skimmer's `ice_skimmed`.
→ **Brood** at NEST turns larder into bodies (worker or soldier, per the brood weights) at 1 t/h ⚑, and `bank` moves larder nickel into NEST's bank.
→ **Allocation** runs every hour of sim time, independent of the 24 h rouse. Each caste is split across the weighted targets by largest remainder in grams, with ties broken by sorted site id.
→ **Cohorts** launch when a site's surplus for a target reaches 50 t ⚑. A cohort loads pellets up to 1.5 times its dry mass ⚑ (less if the site has less) and flies `flight.step` with constant thrust 0.01 g at launch and an acceleration cap of 0.02 g. ⚑ Risk: ring-riding guidance was tuned for torches. 2a fuzzes cohort trips the way slice 1 fuzzed 1,920 drone trips. If low thrust fails, cohorts get a tangential-spiral law of their own.
→ **Dialect**: weighted states only. `guard` and `raid` parse, but in a match with no probe `raid RING` is refused with the fix printed ("no probe in this match").
→ **Termination**: in race mode the hive wins at 300 t ⚑ of Ni banked at NEST. Sandbox runs to its rouse limit. A rules seat for `H` must terminate race mode. That says nothing about balance.
→ **Ledger**: sites, cohorts, larders, pellet piles and the bank are holders, so the property suite checks every gram with no new test code.
{branch_end:SPEC_2A}

{branch:BUILT_2A|what 2a became, and where it moved off the pin (2026-12-01)}
{state:intensity|reporting[0.8]|surprised_by_orbital_mechanics[0.5]|}
→ **The crawl.** Cohorts could not fly `flight.step`: 0 of 216 fuzzed trips arrived. At 0.01 g a straight chase cannot hold against the giant, and a phase gap of half an orbit is hundreds of megametres of arc. So cohorts got `flight.crawl_step`. A crawler phases like a satellite: it picks a goal radius inside its target's rail to gain on it, or outside to fall back. It reaches that radius by Hohmann transfers that fire only at an apsis, hop at most 5 Mm, and stray at most 5 Mm. As the gap closes, the goal slides back to the rail. Inside 500 km it hands over to the straight chase, capped at 40 m/s. A transfer burn is about 100 m/s against an orbit of about 10 h, so a burn of minutes is close to the impulsive ideal. Two continuous laws failed first: velocity tracking spent its pellets on radial speed, and a cut-down Q-law let its two goals fight.
→ **Reach is physics.** A field crossing costs about 2.7 km/s. A full pellet load (1.5× dry at ve 3 km/s) buys 2.75. So far rocks are out of reach from NEST, and the hive forages its own neighbourhood. That is C1 doing its job. A launch is checked first with `flight.crawl_dv`: the climb between the rails, plus a phasing offset that closes the gap within 96 h, plus a 300 m/s reserve, all × 1.3 ⚑. A crawl the pellets cannot make waits and says so once (`out_of_reach`). Fuzz over 9 seeds, 3 NEST placements, 2 start times and 24 rocks both ways: **2,087 of 2,087 feasible trips arrived**, and 633 were judged out of reach at launch. Trips take 75 h on average and 196 h at most. Ants are slow, and a rock round the giant is a week away.
→ **New deterministic math:** `detmath.atan2` (octant fold, three half-angle steps, a short series) and `detmath.log` (exact frexp, then atanh). Both are within a few ulp of libm.
→ **Numbers moved** ⚑: eating is 0.1 t/h per t of workers (the pin said 0.05), capped at 10 t/h per site. Brood is 2 t/h (the pin said 1). The race target is **100 t** (the pin said 300). With these, the rule seat wins at rouse 15, 17 and 20 on seeds 31, 7 and 404, and banks 71 t by rouse 20 on 2026. As always, that shows termination, not balance.
→ **The larder walks home.** Once a foraging site's larder holds 50 t, carriers (workers bearing their own mass of it) crawl it to NEST. The hourly allocation then sends them back. The traffic is the economy, and in 2b it will be the signature.
→ **Pellets carry nickel** (35% of what workers eat). So pellets thrown in flight are booked as a `thrown` pool with its composition, not as a bare exhaust count. Otherwise the nickel check would have caught it, and it did.
→ **Iron piles up.** NEST's larder ends a race holding about 1 kt of Fe. Bodies are nickel-limited (they need 10% Ni, and ore runs about 6%). That is the glut from Ambi's v5 call, showing up on its own.
→ Seats: `H` is the hive, and any other seat speaks for the probe, so shared tables still work. `raid` is refused with no probe, and with a probe it waits for contact.
→ Tape `16` is the hive rule seat on seed 31. It wins at rouse 15 and verifies. Stream frames do not carry the hive yet; that is 2b's EVIDENCE branch.
{branch_end:BUILT_2A}

## Build order

1. **2a: the hive alone.** Hive economy, bores, cohorts and the weighted dialect, with a rule seat for the hive. It must terminate, and conservation holds under the property suite.
2. **2b: fog.** Emissions, both seats' senses, contact lines in reports, and the info-flow property. &status:first_cut_built| Rules 5.6 (2026-12-03): burns and touch only; see the design doc's 5.6 note.
3. **2c: contention.** Both animals in one field: contact damage and wrecks.
4. **2d: tapes by minds.** Two Claude seats play through the server, and their `{branch:F}` feedback gets read first. As the brief says, each earlier version was cut from a tape.

Each step is its own PR with the cross-tier review. Rule-seat results only show that a mode terminates. They say nothing about balance.

## Open numbers ⚑

The spitter's ve and thrust; the ant body recipe; bore effort; cohort threshold; detection thresholds for telescope and drone; plume lethal range; how fast soldiers chew a hull. All of these get tuned by playing, not by argument. The first three hang on C1 and C2.

↠ {state:intensity|2a_built[0.8]|fog_next[0.7]|}

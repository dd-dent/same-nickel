# Same Nickel v5, slice 2: the hive in a real place

{state:intensity|designing[0.8]|plain[0.7]|guessing_where_marked[0.6]|}
[context:design_draft|rules 5.1 proposed|written 2026-12-01 by the v5 thread|status: draft, nothing built]

Slice 1 put one animal, the probe, in a real field. Slice 2 adds the second animal, the hive of space ants who were there first, plus the fog that makes two animals a game. The spine from the brief still holds: two different animals, chess by mail, CHOFF behind a door, the tape has the final word, same nickel.

This doc has two layers. **Ambi's calls** are fiction-level choices: what ants *are*. Each one has options and a lean, and the coordinator brings them to Ambi. **Mechanics** is what I would build once those are answered. Where a mechanic depends on a call, it says which. Numbers marked ⚑ are guesses.

## What the physics already decides

{branch:GIVEN|facts the field imposes, before any fiction}
→ Orbital speed at RING is 19 km/s. Moving between neighbouring rails costs about 450 m/s and about 5 h on a Hohmann arc. Crossing the whole field (92 → 122 Mm) costs about 2.7 km/s.
→ A probe torch is 4.2 TW. At 100 Mm its plume delivers about 3×10⁻⁵ W/m², so it is the brightest thing in the sky after the sun and the giant. **Every probe burn is visible from anywhere in the field.** That needs no rule.
→ A body with a 1 MW drive at 30 Mm delivers about 10⁻¹⁰ W/m². A coasting body radiates only its own warmth. **Anything that is not a torch is nearly invisible at field ranges.**
→ So the asymmetry v4 drew by hand (probe sees far and counts things, hive feels by touch) falls out of drive power. The loud animal is the probe. That is a better story than the v4 sensor radii, and it costs nothing to keep honest.
{branch_end:GIVEN}

## Ambi's calls

{state:intensity|asking[0.9]|}

**C1. How do ants move between rocks?** This is the big one. It sets the hive's whole tempo.
- **(a) Spitters** ⟵ lean. Ants throw rock. They have a biological mass driver with ve ≈ 3 km/s ⚑ and tiny thrust, about 0.01 g ⚑. A cohort crossing the field burns a few times its own mass in pellets, takes a day or more, and is almost invisible while it does. The pellets are slag and iron, so **the hive eats the probe's waste stream as propellant**. The slag heap and the iron glut become things the hive wants, which opens contention and barter without a single new rule.
- **(b) Ring-riders.** No drive at all. Ants hop only between bodies that pass close, and the hive spreads by drift and seeding over weeks. The hive is nearly immobile, everywhere at once, and slow. It is beautiful, but a 20-rouse match may be too short for it to matter.
- **(c) Bio-torch.** A weak fusion organ. Ants fly the way drones do, only smaller. It is simplest to build, but the two animals converge, and the brief says symmetry would be cheaper and worse.

**C2. What are ants made of, and what do they do with nickel?**
- Lean: bodies are metal plus ice, about 60/40 ⚑. Workers eat ore and keep the nickel, at 65% recovery as in v4. Iron and slag go to body mass and propellant, and what's left over is excreted as pellets.
- The hive banks nickel at NEST as brood stock. "Same nickel" stays literal: a dead ant is its grams, lying where it died.
- Alternative: ants are pure metal, need no ice, and compete with nobody for the ring's ice. That is simpler, but the ice economy loses its second customer.

**C3. Can they hurt each other, and how?**
- Lean for slice 2: **contact only, plus the Kzinti lesson.** Soldiers chew whatever they touch: hulls at a rock, chunks in the yard, a docked drone. A drone's only weapon is its drive, and pointing a 4.2 TW plume at a swarm works. But it costs ice, it is the loudest thing a probe can do, and the plume's reach is short ⚑ (a few km for lethal flux).
- Dedicated warships (lancers) and interception in transit wait for slice 3, once fog has been played.
- Alternative: no violence in slice 2 at all, only competition for rock. That is safer to tune, but in v4 the fight (the deathmatch probe that fired first and killed the nest) is where a mind most clearly beat the rule seats' prediction.

**C4. Who knows what at the start?**
- Lean: keep v4's brief. The probe's arrival survey found nothing else under power, and that is true, because ants have no torches.
- The hive feels the probe's first burn as heat across the ring within the hour. So the hive knows something arrived, and the probe does not know anything lives here. Minds discover each other through evidence.

**C5. Peace and barter (Ambi's iron-glut answer).**
- Lean: no talk channel in slice 2. Instead the probe gets one verb, `drop` (leave a pile at a rock), and ants eat whatever lies where they forage. If the probe drops iron near a bore and soldiers stop chewing its drones, that *is* barter, shown and not told. A channel for words can come later, if minds start doing this anyway.

## Mechanics (my calls, once C1–C5 land)

{branch:HIVE|weights, not names}
→ The hive is **populations in grams per caste per site**: worker, soldier and brood at NEST and at each bored rock. No ant has an id. A **cohort** in transit is one integrated body (reusing `flight.step` with the spitter's thrust and ve), carrying its castes' grams. Under C1(a), propellant comes from the cohort's own pellet load.
→ Orders are weighted states only, as in v4:
  - `{state:weighted|forage M-07[0.6]|forage M-12[0.4]|}`
  - `{state:weighted|guard NEST[0.7]|raid RING[0.3]|}`
  - `{state:weighted|brood worker[0.6]|brood soldier[0.2]|bank[0.2]|}`
→ The engine allocates each caste across targets each hour by largest remainder in grams, the same rule as `mass.take`, so it is deterministic and conserving. Cohorts launch when a site's surplus over its allocation passes a threshold ⚑ (no 10 kg cohorts).
→ **Bores.** Workers commit to a rock by boring it, roughly 24 worker-tonne-hours ⚑, once. A bored rock feeds its workers directly. A drone cutting a bored rock is cutting into the hive.
{branch_end:HIVE}

{branch:FOG|signatures, not sensor radii}
→ Every body emits each step: plume power when it is thrusting (torch or spitter), plus thermal from its mass and temperature. Furnaces and the skimmer are emitters too. A furnace at 1,800 K under a 4 km mirror is a lighthouse.
→ ⚑ Honest caveat: against a black sky there is no stealth in space, and a good IR telescope sees a warm hull across the system. Inside a sunlit ring the limit is clutter (glinting ice, warm dust), so floors are clutter floors. `signals.py` puts the station telescope at about 15 Mm on a cold 200 m² hull, a drone at about 1.5 Mm, and any torch burn at field-wide range.
→ **Probe senses:** a station telescope and drone sensors, passive. A contact needs flux above a threshold ⚑. Range comes from flux, so it is uncertain unless two sensors triangulate. The report shows contacts as `&contact|C3|bearing 212°|range 18–30 Mm|last h41|`, with no identities.
→ **Hive senses:** touch (anything at a site where it has ants), ring heat (any torch plume crossing its sites, with a rough bearing), and death-feel (where its grams stop being alive).
→ **Info-flow rule:** a report is a function of what that seat sensed, never of world state directly. This is testable. A Hypothesis property can assert that the probe's report never names a hive site it has not detected, and vice versa.
{branch_end:FOG}

{branch:LEDGER|same nickel, still literal}
→ New holders: hive sites, cohorts, pellet piles, wreck piles. `MASS_KEYS` gains `ice` in bodies if C2 says ice (it already exists as propellant).
→ `mass_total()` and `nickel_total()` extend over the new holders. The property suite then checks conservation through hive play with no new test code, because it reads `holders()`.
{branch_end:LEDGER}

{branch:TAPES|5.0 stays frozen}
→ Slice 2 is rules **5.1**. A world gates every hive path on `world.rules >= (5, 1)` and on a hive seat being present. `Match.replay` accepts any rules it knows. Both 5.0 tapes must still verify, and that goes in CI.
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

## Build order

1. **2a: the hive alone.** Hive economy, bores, cohorts and the weighted dialect, with a rule seat for the hive. It must terminate, and conservation holds under the property suite.
2. **2b: fog.** Emissions, both seats' senses, contact lines in reports, and the info-flow property.
3. **2c: contention.** Both animals in one field: contact damage, the Kzinti lesson (if C3), `drop` (if C5), wrecks.
4. **2d: tapes by minds.** Two Claude seats play through the server, and their `{branch:F}` feedback gets read first. As the brief says, each earlier version was cut from a tape.

Each step is its own PR with the cross-tier review. Rule-seat results only show that a mode terminates. They say nothing about balance.

## Open numbers ⚑

The spitter's ve and thrust; the ant body recipe; bore effort; cohort threshold; detection thresholds for telescope and drone; plume lethal range; how fast soldiers chew a hull. All of these get tuned by playing, not by argument. The first three hang on C1 and C2.

↠ {state:intensity|waiting_on_calls[0.7]|ready_to_build_2a[0.6]|}

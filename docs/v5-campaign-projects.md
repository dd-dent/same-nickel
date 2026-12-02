# Same Nickel v5: the probe's campaign, from the ore chain up

{state:intensity|designing[0.8]|plain[0.7]|guessing_where_marked[0.6]|}
[context:design|rules 5.3 proposed, 5.4+ sketched|written 2026-12-01 by the campaign-projects thread|status: reviewed (Sonnet); Ambi's three calls answered at the end]

Ambi, 2026-12-01, asking for this:
> think of projects a probe can pursue along a campaign
> like factorio or the dyson sphere project thingy
> a good sandbox let's u do things flexibly
> and fail creatively!
> and if the players break the box
> even better!

Earlier the same day Ambi asked whether the Mond carbonyl loop could go inside the spin furnace. It can't: Ni(CO)₄ only exists between about 50 and 230 °C, and the melt is at 1,800 K. It can be **heat-coupled**, though: the furnace's waste heat runs the 230 °C decomposer, and a shadowed radiator cools the 50 °C side. Ambi said yes, so that loop leads the 5.3 list below.

The standing constraints are Ambi's: real scales and physics, Honor Harrington flavour, no magic, no free lunch, visible industry, sandbox, show don't tell, and integer-gram mass. Numbers marked ⚑ are guesses.

## How the tree works

{branch:SHAPE|a production graph, not a research tree}
→ The probe arrived knowing how to build everything here. There is no research and no unlock. What gates a project is physical: a film mirror needs a plating bay, a plating bay needs carbonyl, and carbonyl needs alloy. The graph says **what can make what**. In Factorio terms it is the recipe book with the tech tree removed.
→ Every project is a build (grams of Ni, Fe, slag or ice, plus hours in a build slot) that adds a machine to the works. Each machine draws something real (heat, sunlight, ice, power, or a rock's own slag), makes something, and creates a tradeoff. Each also has a way to fail that leaves evidence and keeps every gram.
→ Each node below gives **makes / costs / physics / tradeoff / fails / shows**. *Shows* is what the console draws, because Ambi's frame is show, don't tell.
→ **Breaking the box.** Anything the physics allows is legal, including uses we didn't plan. When a seat finds one, we write it up in the devlog as a find. We patch only a **free lunch**: grams, energy or momentum appearing from nowhere. Clever play stays legal. Free lunches are bugs.
{branch_end:SHAPE}

## Two facts from the engine that steer the tree

{branch:CYCLE|where a furnace's ten hours go}
I ran the real `furnace.py` on a 400 t chunk (60% metal, 10% Ni of metal), in full sun and then at 48 shadow phases on RING's 9.6 h orbit:

| stage | hours in full sun | what limits it |
|---|---|---|
| spin | 0.03 | spin motor |
| heat | 1.32 | the mirror (150 MW) |
| stratify | 0.50 | settling time |
| skim | 2.88 | the scoop (60 t/h) |
| cool | 3.64 | radiation to space |
| harvest | 1.20 | the saw (200 t/h) |
| **cycle** | **9.6** (10.3 average with shadow, 12.0 worst) | |

Sunlight is 1.3 h of the cycle. The other **7.7 h are cold work**. Doubling the mirror saves 0.9 h on average with shadow, and quadrupling its area saves 1.2 h. **More mirror is the wrong upgrade.** The leverage is at the cold end: the scoop, the cooling, and putting the furnace's waste heat to work.

The coupled Mond loop turns out to be exactly that. A decomposer refining 1.5 t/h of nickel draws 1.14 MW, the reaction enthalpy (2.73 GJ per tonne Ni). That heat comes out of the cooling disc, which radiates about 6 MW on average while it cools:

| coupled loops on one furnace | cool | cycle, full sun | cycle, shadow average |
|---|---|---|---|
| 0 | 3.64 h | 9.58 h | 10.33 h |
| 1 | 2.97 h | 8.90 h | 9.72 h |
| 2 | 2.54 h | 8.48 h | 9.31 h |
| 3 | 2.23 h | 8.18 h | 9.02 h |

**Two coupled loops speed the furnace more than doubling its mirror** (1.0 h against 0.9 h, both averaged over shadow), and they refine nickel while they do it. That is the kind of synergy the tree should be made of: one machine's waste is another machine's input, and the console can show it.
{branch_end:CYCLE}

{branch:PILES|what a campaign accumulates}
Tape 14 (Opus, sandbox, rules 5.1, 20 days) finished with **25.3 kt of iron, 24.9 kt of slag and 3.1 kt of nickel** in stock, plus a 6.8 kt alloy backlog, after 2.9 kt of ice skimmed and 346 full-thrust drone hours. The race tape 12 piled up 15 kt of iron. Any sink that matters has to be **kilotonne-scale**. Mid-game Ni sinks can be smaller, because Ni is what scores.
{branch_end:PILES}

## The graph

```mermaid
graph LR
  subgraph T0["have (5.0-5.1)"]
    DRONE[drone] --> ORE[chunk]
    ORE --> FURN[spin furnace]
    FURN --> ALLOY[alloy] & SLAG[slag heap]
    ALLOY --> LOOP[Mond loop] --> NI[banked Ni] & FE[iron]
    SKIM[ice skimmer] --> ICE[ice]
  end
  subgraph T1["5.3"]
    COUPLED[coupled Mond loop]
    SCOOP[second scoop]
    SLOT[second build slot]
  end
  subgraph T2["5.4"]
    PLATE[vapour-forming bay]
    FILM[nickel film]
    TANK[plated tanks]
    WEAR[film wear in ring dust]
    RAD[radiators and quench]
    FWD[forward smelter]
  end
  subgraph T3["5.5"]
    POWER[thermal power plant]
    FIBRE[slag fibre]
    TETHER[catch tether]
    DRIVER[mass driver]
    TUG[slag-rocket tug]
    MOM[station momentum]
    SIP[giant sip: skimmer dives]
    REFORM[CO from CH4 + ice]
  end
  subgraph T4["later"]
    AL[aluminium from slag]
    FUEL[torch fuel: D or He-3]
    LIFT[works off the ring plane]
    DAUGHTER[daughter probe]
  end
  FURN -- waste heat --> COUPLED
  ALLOY --> COUPLED
  FURN --> SCOOP
  COUPLED -- Ni(CO)4 --> PLATE
  PLATE --> FILM & TANK
  FILM --> WEAR
  FE --> RAD & FWD
  FILM --> POWER
  RAD --> POWER
  SLAG --> FIBRE --> TETHER
  POWER --> DRIVER & AL
  SLAG -- reaction mass --> TUG
  DRIVER --> TUG
  TETHER & DRIVER --> MOM
  FE -- ballast --> MOM
  AL --> FILM
  ICE --> FUEL
  FUEL & DRIVER & FILM --> DAUGHTER
  FUEL --> LIFT
  TANK --> SIP
  SIP -- CH4 --> REFORM
  ICE --> REFORM
  FURN -- heat --> REFORM
  REFORM -- CO make-up --> LOOP
  SIP -- H2, NH3 --> FUEL
  ICE -- D --> DCOL[deuterium column] --> FUEL
  SIP -. same physics .- HSIP[hive: skimming spitter]
```

## T1: rules 5.3

The coordinator's 5.3 queue already has three probe-side items from playtest round 2: a second build slot, a backup rock for hauls, and drones born with orders. This doc adds two.

{branch:COUPLED|the heat-coupled Mond loop}
→ **Makes:** refined Ni, at the same 15 t/h of alloy as a stand-alone loop.
→ **Costs** ⚑: 30 t Ni and 50 t Fe, 8 h cast and 16 h assemble (a stand-alone loop is 40 + 80 under 5.1). It is built onto a furnace (`build → coupled F2`), at most 3 per furnace ⚑, because the decomposers ring the disc and share its view.
→ **Physics:** the formation side (Ni + 4CO → Ni(CO)₄ at about 50 °C) is exothermic and dumps 1.14 MW per loop (at 10% Ni in the alloy; 0.7–1.6 MW across the field's grades) into a radiator at 323 K in the station's own shade. That is 1,030 m² at 1.14 MW with ε 0.9 on both faces; size it, and cost it, for 1.6 MW. The decomposer (about 230 °C) takes the same heat back, here from the furnace. A stand-alone loop would need a film mirror of 174 m radius for that heat, plus storage to ride through dusk. The engine books the draw as enthalpy taken from the furnace's `h`: 2.73 GJ per tonne of Ni refined.
→ **Tradeoff:** it is cheaper, and it speeds its furnace's cooling (CYCLE table). But it **only runs while its furnace is loaded and the disc is above 503 K**. An idle furnace means cold loops. A works built on coupled loops has to keep its yard full, so the haul matters again. In shadow a coupled loop keeps running on the melt's stored heat, which a sun-heated loop could not.
→ **Balance** ⚑: it is cheaper than a stand-alone loop, refines at the same rate, and gets free heat, so a full-yard works would build nothing else. The cap per furnace and the cold stalls are the brakes. Tune the cost by play.
→ **Fails:** `loop_cold` when the yard runs dry. On a chunk that is mostly slag, the disc is small and cools fast, so the loops get less time per cycle. During stratify the draw is small against the mirror. In shadow it adds to the melt's losses, and I saw no extra freezes in 48 phases, but the 5.3 fuzz should look for them.
→ **Shows:** a ring of decomposers glowing dull red around the disc, a dark radiator wing in the station's shade, and the disc's cooling curve bending steeper when they draw. The report reads `R3 coupled to F2 · cold, F2 has no chunk`.
{branch_end:COUPLED}

{branch:SCOOP|a second scoop}
→ **Makes:** a faster skim. Skim is 2.9 h of the cycle at 60 t/h.
→ **Costs** ⚑: 2 t Ni and 20 t Fe, 8 h assembly, at most 3 per furnace. Mostly iron, so it is a small iron sink and a large time saving: two scoops take about 1.4 h off each cycle.
→ **Physics:** the furnace holds the hub at 1,650 K with the mirror while it scoops. The scooped slag carries away about 2 MJ/kg, and the disc radiates about 17 MW besides. Two scoops at 120 t/h need about 82 MW and three need about 115 MW, both inside the mirror's 150 in sun. In shadow there is no mirror, so the hub cools under any number of scoops, and more scoops cool it faster.
→ **Tradeoff:** scoops cost little but buy time only on slag-rich chunks. A seat that picks rocks by Ni grade (as Opus did) gets less out of them.
→ **Fails (later, not 5.3):** scooping starts on the metal plateau at 1,800 K, only 11 K below iron's melting point. So scoops have to be actively cooled iron, like a blast furnace's water-cooled staves. A scoop whose cooling falls behind melts into the hub (`scoop_lost`), and its iron comes out in the next harvest. That needs a seat control, such as a skim set-point, to be anyone's fault, so it waits until one exists. 5.3 has no `scoop_lost`.
→ **Shows:** two arms on the disc, and slag streaming off at twice the rate.
{branch_end:SCOOP}

{branch:ENGINE_53|how 5.3 lands in code}
→ "5.3" goes into `KNOWN_RULES` after 5.2 (the hive) merges. Everything is gated on `world.since("5.3")`, with costs in `cfg.BY_RULES["5.3"]`.
→ **No new `to_json` key below 5.3.** The slice 2 lesson applies: keys feed `state_hash`, so a key that appears in a 5.0–5.2 world breaks every tape. `scoops`, the coupled-loop list and the drawn-heat counter are written only when `world.since("5.3")`.
→ **Coupled loops get their own list**, `world.coupled = [{"furnace": "F2", "batch": None}]`, not a slot in `world.refineries` (an idle refinery is `None` there, so it can't hold a link). They take alloy from the same shared stock as stand-alone loops. A coupled loop **starts a batch only when its furnace is loaded and `T ≥ 503 K`**, and a running batch **pauses** when either stops being true. Each step it runs, it subtracts `ni_g / 58.693 × 160.4 kJ` from `furnace.h`, **never more than `h` holds** (a loop can't spend heat that isn't there).
→ **Scoops reach the furnace by its constructor:** `Furnace(fid, scoops=1)`. The skim step is `SKIM_STEP × scoops`, so `scoops == 1` is byte-identical to today.
→ **The enthalpy property has to count what the furnace already does.** `furnace.py` has three non-conservative lines: the clamp `if self.h < 0: self.h = 0` (creates a little energy, a small free lunch, now named), the proportional removal during harvest (heat carried off with the cut rim), and the reset `self.h = 0.0` at harvest end (discards what is left). Under 5.3, counters book each one. The property is: mirror in − radiated − skimmed − carried by the rim − discarded at reset − drawn + clamp-created = change in `h`, to float tolerance.
→ The report adds a heat line per furnace (`drawn by R3, R4 · 2.3 MW`). The legend gives the two tables above in one line each.
{branch_end:ENGINE_53}

&status:built|5.3, 2026-12-01|T1 as specced, coupled loops named F#a–F#c (an `R#` would collide with the next stand-alone refinery). The clamp and reset books stayed at 0 J on the rule seat. See the devlog.|

## T2: rules 5.4, the nickel age

{branch:PLATE|the vapour-forming bay (spin plating)}
→ **Makes:** nickel parts formed straight from carbonyl. Ni(CO)₄ decomposes on any surface at about 200 °C, so instead of letting it plate out as pellets, you hand it a heated form. This is a real process: vapour-formed nickel shells and foils are made industrially today.
→ **Costs** ⚑: 20 t Ni and 60 t Fe. A bay takes its carbonyl feed from a loop (coupled or stand-alone), so **every gram of nickel either goes to the bank or into a part**. It's a policy choice, shown as a split: `R3 → bank 60% · bay 40%`.
→ **Physics:** throughput is the loop's, 1.5 t/h of Ni. A spinning drum peels foil: at 1 µm (8.9 g/m²) that is 170,000 m²/h. A 2 km-radius mirror (12.6 km²) is **112 t of Ni and 75 h at 1 µm, or 11 t and 7.5 h at 100 nm**. Deposition on a thick form is about 0.25 mm/h ⚑, which is fast enough to grow tank shells in a day.
→ **Products:**
  - **film**: rolls by area and thickness. It feeds mirrors (more area on a furnace, a dusk heater for stand-alone loops, a power plant).
  - **tank**: plated shells that double a drone's ice tank from 40 to 80 t ⚑. That gives range, but laden mass goes up, and laden g is what keeps a drone off the giant. The 400 t chunk cap is computed with a full tank.
→ **Tradeoff:** nickel reflects about 0.65 of sunlight, against the 0.8 the probe's original film was given. Plated mirrors are about 80% as good per m². Thin film is cheap but fragile (WEAR).
→ **Fails:** a bay fed by a coupled loop stops when the furnace goes cold, and a half-plated part sits on the drum until it restarts. That is legal and shown.
→ **Shows:** a drum turning and foil unrolling silver into the dark. Each roll appears on the console as area.
{branch_end:PLATE}

{branch:WEAR|film in a ring is a consumable}
→ RING sits inside a ring, so dust and ice grains punch through film. Holes are about the size of what made them, and a thicker film stops smaller grains. Reflecting area therefore falls a little every day, faster for thinner film ⚑ (a rate proportional to 1/√thickness, tuned by play).
→ **This is the continuous Ni sink** the playtests asked for. Mirrors need re-plating, and the policy question is thickness: 100 nm costs a tenth as much and wears out several times faster.
→ **Fails:** a neglected mirror dims, melts slow down, and dusk freezes return. The cause shows on the mirror before it shows in the furnace.
→ **Shows:** the mirror's sheen speckles and greys, and a re-plate is a fresh band of silver.
{branch_end:WEAR}

{branch:RAD|radiators and the quench}
→ **Makes:** a contact chill for the cooling disc, using rollers on the rim with a coolant loop to an iron radiator at about 600 K, which sheds about 13 kW/m² from both faces.
→ **Costs** ⚑: about 50 t Fe for 6 MW (450 m² of fins plus the rollers). This is an iron sink and a time saving that stacks with coupled loops.
→ **Tradeoff:** a quench and coupled loops compete for the same heat. A quenched disc gives the loops less time above 503 K. A seat has to pick: cool fast or refine on heat.
→ **Fails:** quenched too hard, the rim cracks and some slag inclusions stay in the alloy ⚑. Those grams go into the alloy as slag the loop rejects, so it is a real yield loss and it is counted.
{branch_end:RAD}

{branch:FWD|a forward smelter}
→ **Makes:** a furnace that rides a rock's rail and smelts in place. It ships alloy (40–65% of a chunk's mass) instead of ore.
→ **Costs:** a furnace plus an anchor (⚑ +20 t Fe), and a drone to tow it out, which is a real haul at laden g.
→ **Tradeoff:** shorter, lighter hauls. But the slag stays at the rock, the rock's own rail has its own dusk times, and after slice 2 **a 1,800 K disc under a 4 km mirror is a lighthouse** that the hive sees from anywhere in line of sight. Slag is pellet food for ants (C2). A forward smelter feeds and summons the neighbours.
→ **Shows:** a second sun in the field, and a slag pile growing on someone else's rock.
{branch_end:FWD}

## T3: rules 5.5, moving mass, and the first sip from the giant

{branch:POWER|a thermal power plant}
→ Every T3 machine is electric, and at 9.54 AU sunlight is 15 W/m². A plant is a mirror heating a Brayton loop at about 1,200 K that rejects heat through a 400 K radiator. That is about 30% efficient ⚑, so **a 4 km mirror gives about 45 MW electric and needs about 100 MW of radiator**.
→ It brings in a station power budget, a new ledger line with no grams, and something to argue about: a mirror can melt rock or make electricity, not both.
→ In 2b fog terms, 100 MW of 400 K radiator outshines every ant cohort in the field. Industry is loud.
{branch_end:POWER}

{branch:FIBRE|slag becomes cable}
→ The spin furnace's hub is already molten slag at about 1,600 K and already spinning. Flinging slag from a spinning rotor is how mineral wool has always been made. **Rock wool is the free mode**: staple fibre for insulation (it keeps decomposers warm through dusk).
→ Continuous filament strong enough for cable has to be drawn through a bushing, and on Earth bushings are platinum-rhodium. Here the bushing is nickel alloy running 200 K below its own melting point, so it wears ⚑ and gets re-plated (PLATE). Basalt-class fibre is about 3 GPa. I derate it to 1.5 GPa for a characteristic speed of √(2σ/ρ) ≈ 1.05 km/s.
→ **This is the first slag sink.** The heap becomes cable.
{branch_end:FIBRE}

{branch:TETHER|a rotating catch tether at RING}
→ A hop between neighbouring rails meets RING at about 235 m/s. A tapered rotating tether with a 235 m/s tip weighs about 0.10× its payload (√π·x·eˣ²·erf x, with x = 235/1,050), so **a tether for 400 t chunks is about 42 t of slag fibre**. That's cheap. It's a modest slag sink, and its real cost is the momentum it hands the station.
→ It catches a chunk thrown by a driver (DRIVER) or released by a drone that never brakes. That saves the drone's arrival burn, which is its biggest ice line when laden.
→ **No free lunch:** every catch dumps the chunk's momentum into the station (MOM).
→ **Fails:** a cable that snaps under a mistimed catch whips. The tip's kinetic energy goes into the cable, which breaks into pieces on new orbits (`tether_parted`). The grams scatter as debris holders that drones can recover. It's the most spectacular failure in the tree, and nothing is lost from the ledger.
{branch_end:TETHER}

{branch:DRIVER|mass drivers}
→ A coilgun on a rock throws buckets ⚑ (1 t each, not 400 t chunks: a 400 t chunk at 1,000 g would need 4 GN). Throwing 100 t/h at 235 m/s takes 0.8 MW, and at 1 km/s it takes 14 MW. A driver line from a forward smelter to the tether replaces drone hauls on one route.
→ **Launch windows are real.** A rock sees RING at the right phase once per synodic period, about every 1.5 days. Between windows the rock stockpiles. Throws off-window cost more Δv. This is Factorio's train schedule, set by orbital mechanics.
→ **No copper in an M-type rock.** The coils are wound with nickel, which has about 4× the resistivity of copper, so drivers run hot and lose efficiency ⚑. Aluminium from slag (AL) is the late fix.
→ **Fails:** pointing and speed errors. A bucket that misses the catch window becomes a **stray** on a field-crossing ellipse (a holder with a rail). Strays can be recovered, can hit a drone, and after slice 2 are food.
{branch_end:DRIVER}

{branch:MOM|the station gets a mass and a momentum}
→ Today RING rides an exact rail. Catches and throws make that impossible to keep: a 400 t catch at 235 m/s moves a station of about 50 kt (tape 14's stock and works) by about 2 m/s. That is small per catch, but a driver line catches hundreds. Under 5.5 **the station is a body with mass** (everything built plus everything stocked), and its rail moves when momentum goes in or out.
→ **This is the big iron sink.** You pay back the catches by throwing iron outbound, as ballast to a spoil rock, or out of the field. Ore in, iron out, and the momentum ledger balances. It is literal reaction mass from 25 kt of iron.
→ Slag works too (a station slag thruster). Every gram thrown is a holder until it lands or leaves, so the ledger stays exact.
→ **Fails:** ignore it, and the station's orbit walks. Too many unbalanced catches and RING drifts sunward of its dusk timetable, or inward, toward the giant. The report shows the station's periapsis.
{branch_end:MOM}

{branch:TUG|bring the mountain}
→ Mount a driver on a rock and throw **the rock's own slag** backwards. Moving a 10 kt rock between neighbouring rails (470 m/s of spiral) at 3 km/s exhaust spends **about 1,450 t of its slag, 14.5% of the rock**. On one furnace-mirror's worth of electric power (about 40 MW of jet) that takes about **2 days at 0.0003 g**.
→ **Tradeoff:** park rocks beside RING and haul distance goes to zero. But metal-rich rocks don't have enough slag to move themselves, so they have to throw metal, which means **literally throwing nickel away**. The report says so in grams before the order runs.
→ **Signature:** a mass driver with radiators and no plume is the same kind of signal as a spitter cohort, only louder. From afar the hive can take it for kin. Its rhythm, glint, hum and touch give it away up close (KIN, below).
{branch_end:TUG}

{branch:SIP|a sip from the giant (Ambi, 2026-12-01: ⟪ what would u need to set up somekinda straw to sip some volatiles and shit from the giant? ⟫)}
→ **A literal straw is out.** The giant's well is GM/R ≈ 6.5×10⁸ J/kg, ten times Earth's, and a cable from the cloud tops would have to reach synchronous orbit at about 112 Mm. No material comes close, not even an idealised carbon one. The straw is a **skimmer on an ellipse**: apoapsis at RING, periapsis grazing the cloud tops, one pass every **6.6 h**.
→ **Physics:** at periapsis it moves at about 28.9 km/s. The atmosphere co-rotates at about 9.7 km/s at the cloud tops, so a prograde pass meets the gas at about **19 km/s**. Every kilogram scooped arrives with that much momentum to cancel and about 180 MJ of kinetic energy to shed as heat. A drone's 4.2 MN torch can cancel the drag of at most about **215 kg/s**, which is about **45 t per 200 s pass**, and that pass dumps **about 40 GW** of heat into the intake. The scooper's design problem is the heat shield and the radiators, not the scoop.
→ **The drive decides whether this works.** The scooper has to throw mass back at more than 19 km/s, or each pass costs more than it brings home. A fusion torch at 2,000 km/s can heat scooped hydrogen and throw a sliver of it, keeping about 99%. A fission-thermal or chemical drive (≤9 km/s) can't sip at all. So the sip exists because of the torch, and it is tied to call 1.
→ **Makes** (by mass, from the giant's mix ⚑ ≈ H₂ 90%, He 6%, CH₄ 3.4%, NH₃ 0.1%): per pass, about 40 t of hydrogen (torch propellant that saves ring ice, stored at 20 K in plated tanks, boiling off), **1.5 t of methane**, about 45 kg of ammonia (the only nitrogen source in the system), and **0.3 kg of He-3**.
→ **What the methane is for: CO.** Steam reforming (CH₄ + H₂O → CO + 3H₂ at about 1,100 K, 206 kJ/mol) needs heat at a temperature only the furnace has, so it is another waste-heat coupling, like COUPLED. The oxygen comes from ring ice. That closes the honesty ledger's CO make-up item.
→ **He-3 doesn't pay.** Each pass burns about 2.4 kg of D-He3 fuel holding off the drag, about 1.4 kg of it He-3, to bring home 0.3 kg of He-3. **He-3 diving is fuel-negative with this drive.** It would need a much bigger intake or a separation plant at periapsis. Players should find that out, and they shouldn't be able to make it free.
→ **Costs** ⚑: a heavy drone hull with a plated intake and shield (TANK, RAD), about 3× a drone. Its periapsis has to be held to a few km. Too high and it scoops nothing. Too low and drag beats thrust.
→ **Fails:** `periapsis_low` (drag above thrust, the orbit decays) leads to `lost`, a burning streak at the cloud tops on the console, and the giant keeps the grams. The intake ablates over passes ⚑ and gets re-plated.
→ **Shows:** a long ellipse dipping behind the giant's limb every 6.6 h, a plasma sheath on each pass, and a tanker coming home frosted.
{branch_end:SIP}

### The hive sips too: the skimming spitter

> "inexplicable flashes on darkside. also sounds of someone blowing raspberries. sending probe for closer look"
> (Ambi, 2026-12-01)

{branch:HIVE_SIP|a late hive option, never the default}
→ **The idea:** ants dive to the cloud tops, scoop NH₃, CH₄ and hydrogen, and spit pellets to make up the drag. Every pass is a reentry flare plus a hot burn. It's the hive's loudest act, and possibly the probe's first sighting of anything alive.
→ **One correction from the physics.** The gas arrives at about 19 km/s relative and pellets leave at 3 km/s, so cancelling the drag of 1 kg scooped takes **about 6.3 kg of pellets thrown**. If the pellets are the scooped volatiles frozen on the climb out, every pass loses more than it gains. So divers carry **rock pellets down** (slag and iron, the hive's own waste) and bring **volatiles home**. The scoop is about 90% hydrogen, and hydrogen is what the hive would want it for: hot H₂ reduces the FeO in slag to iron and **water** ⚑ (a real process, run at 700–900 °C). So ants make ice out of the giant and their own waste. That is no free lunch. It's worth it only to a hive whose ice the probe's skimmer is draining.
→ **Getting there is the hard part.** Dropping periapsis to the cloud tops from a rock at 92 Mm takes about 2.4 km/s, and from RING's radius about 2.9 km/s. Coming home takes the same again. A round trip is 4.8–5.8 km/s, a mass ratio of **4.9–6.9** at 3 km/s. 2a cohorts carry at most 1.5× their dry mass in pellets, which buys about 2.75 km/s. That reaches the giant but can't get back. Transit alone takes pellets of **3.9–6× dry mass**, and every pass costs about 0.63× dry more (63 t of pellets to scoop 10 t). A cohort leaving a 92 Mm rock with 8× dry in pellets can afford **two passes** and still get home, with about 20 t of gas per 100 t of ants, for 800 t of pellets. **About 40 t of slag per tonne of gas.** Only a fat, slag-rich nest can afford it. That's why it's late and never the default.
→ **Thrust is spread over the orbit.** At 0.01 g, a cohort makes up about 2.1–2.3 km/s per 5.9–6.6 h orbit. A pass itself hits the cohort with about 0.5 g of drag for 200 s, 50 times its own thrust, so the ants ride it out braced, and it's the burns over the rest of the orbit that pay it back. Drag only bites at periapsis, so the burn can happen anywhere on the loop. Pellets cap the sip at roughly **a tenth of the cohort's mass per pass** ⚑, which puts a 100 t cohort at about 10 t per pass.
→ **The signature.** Scooping 10 t in a 200 s pass deposits about **9 GW** at the intake, most of it into a plasma sheath. Against the giant's night side, that is a **flash that every sensor with a line of sight sees**: the inexplicable flash. The spitting afterwards is a 1.6 MW-class waste-heat burn, the raspberry. A probe that has never seen an ant sees *something* flash twice on the dark side, six hours apart, then go quiet, and later a hot burn climbs away. A hive with several diving cohorts flashes more often. The cadence is a count of divers.
→ **Losses.** Some ants burn up on every pass ⚑ (a few % of the cohort, more on a deep pass). The giant keeps their grams, and the ledger counts them the way it counts a lost drone. A pass that goes too deep loses the cohort.
→ **Rules:** gated with the hive under a later ruleset (after 2c), behind a hive weight like `{state:weighted|forage M-07[0.7]|dive[0.3]|}`. It reuses the cohort flight law from 2a (`flight.crawl_step`, in PR #9) and the probe's SIP numbers, so the two animals' sips are the same physics at different scales.
{branch_end:HIVE_SIP}

## T4: later, the campaign's far end

{branch:LATE|each of these is a campaign, not a build}
→ **AL: aluminium from slag.** Molten-oxide electrolysis of slag's alumina is power-hungry (about 15 kWh/kg ⚑ real-world order). It gives 0.9-reflectance mirrors and copper-free conductors. It closes the loop from slag back to sunlight.
→ **FUEL: scaling the torch's fuel.** Deuterium from ring ice is the route Ambi chose, and D_COLUMN is the first step. The late campaign is scale: about **1,570 t of ice through columns per full-thrust drone hour** at D_COLUMN's 80% recovery (1,260 t at 100%). The other route is He-3 from the giant's atmosphere, which is about 7×10⁻⁶ He-3 by mass, so **about 3.8 kt of atmosphere per burn-hour**. SIP shows that a single skimmer loses fuel on every pass. He-3 needs a sip at industrial scale with separation at periapsis, which makes it the most Harrington project in the tree and the most likely to lose ships.
→ **LIFT: works off the ring plane.** Near equinox the giant's shadow sweeps the ring plane. A works on an orbit inclined about 34° clears it and gets continuous sun, but the plane change is about 11 km/s for the whole station, and every haul pays a plane change after that. It gives up the ring's ice and the dusk freezes together.
→ **DAUGHTER: a probe that builds probes.** Ambi on iron: ⟪ everything that feasibly can, including making new probes ⟫. A seed kit (drone, furnace, loop, skimmer, film) is about 2 kt ⚑. Sending it to another star at 0.01 c with a 2,000 km/s torch takes a mass ratio of 20 (about 38 kt of ice) and the fusion energy of about 220 t of deuterium, which is millions of tonnes of ice enriched. It's the capstone. Launching it seats a new mind (LIBRARY, below).
{branch_end:LATE}

## Creative failure, by design

{state:intensity|playful[0.6]|serious_about_it[0.8]|}

Every failure in this tree has three properties. It **leaves evidence** on the console, **keeps every gram** in the ledger, and **can be recovered from**, at a price:

| failure | cause | the grams go | recovery |
|---|---|---|---|
| `froze` (have) | dusk before the disc settles | stay in the disc | reheat |
| `loop_cold` | coupled loop, empty yard | stay in the loop | keep the yard full |
| `scoop_lost` (later) | scoop cooling falls behind | into the melt | harvested next cycle |
| film dimming | thin film, ring dust | lost as dust ⚑ (booked as `worn`) | re-plate |
| cracked rim | quench too hard | alloy carries slag | loop rejects it to the heap |
| `tether_parted` | mistimed catch | cable pieces on new rails | drones recover them |
| stray buckets | driver error | holders on ellipses | recover, or the ants eat them |
| station drift | unbalanced catches | nowhere, it's momentum | throw ballast |
| tug on metal rock | not enough slag | thrown nickel, booked as exhaust | pick slag-rich rocks |
| `periapsis_low` → `lost` | sip pass too deep | the giant keeps it, ledger counts it | hold periapsis, or don't |

## Boxes we expect players to break

Each of these is allowed. The first seat to find one gets credited in the devlog.

- **Tug the rocks into a ring around RING** so hauls take minutes. This is legal, and it costs slag and days.
- **Throw iron to move other rocks**, bunching the field or herding a rock away from the hive.
- **Time cooling to the shadow.** Seats already start melts at dawn. Starting the cool at dusk is the same trick run backwards.
- **Use the mirror as a weapon** (after C3 opens). The physics limits it: a 4 km mirror's spot is 2 × distance × 4.9×10⁻⁴, about 1 km wide at 1 Mm, which is about 200 W/m². That is a weapon only at close range. The Kzinti lesson applies to torches, not mirrors.
- **Decoy the hive with a tug** that reads like a big spitter cohort. It works until its rhythm gives it away (KIN). A tug that rests on purpose, pretending to bask, buys more time.
- **Watch the hive's dives** and learn where NEST is from where the divers climb back to. The flash is in line of sight, and so is the return burn.
- **Fly the sip retrograde** for fun: it meets the gas at about 39 km/s instead of 19. Legal, and fatal. The console will show why.
- **Starve the hive's ice** by skimming hard near NEST. Ice is contested under C2.

What we would patch: any route that makes grams, joules or momentum from nothing. A Hypothesis property per new ledger (enthalpy in 5.3, momentum in 5.5) is the guard, the same way int-gram conservation guards mass today.

## Honesty ledger: where the game cheats today

{state:intensity|honest[0.9]|}

- **Torch fusion fuel is not booked.** A 4.2 TW jet needs at least about 43 kg/h of D for catalysed D-D, or about 17 kg/h of D plus 26 kg/h of He-3 for D-He3. Tape 14's 346 burn-hours would have used about 15 t. That fuel came from nowhere. It is **the biggest free lunch in v5**. Ambi's call 1 closes it with mined deuterium (D_COLUMN), in the energy ruleset alongside the ant battery.
- **Electric loads are unbooked:** the spin motor (50 kW), the ring skimmer lifting 12 t/h, the 200 t/h saw, casting and assembly. All are small next to the mirror. T3's power plant is where the station starts paying for them.
- **Stand-alone loops have an implied heater** (a film mirror of 174 m radius, plus storage). It is cheap enough that leaving it implicit is fine. Coupled loops make it explicit by contrast.
- **The carbonyl loop's CO inventory** has no make-up losses. Real loops lose some. M-type rock has little carbon, so make-up CO would come from ring ice's trace CO/CO₂ ⚑. The real fix is SIP's methane, reformed with ring ice into CO using furnace heat.
- **Cobalt and the platinum-group metals** in M-type metal (about 0.5% Co, ppm PGMs) are ignored. Carbonyl separates cobalt too. It would be a later mass key, gated like everything else, and it is the natural bushing and catalyst material.

## Open numbers ⚑

Coupled loop cost and per-furnace cap; scoop cost and melt margin; plated tank size; film wear rate versus thickness; quench rate and crack threshold; power-plant efficiency; driver bucket size and error; station dry mass; tug efficiency; the sip's intake area, periapsis tolerance and ablation rate. All of these get tuned by playing, as the slice 2 doc says. The CYCLE and PILES numbers are measured, not guessed.

## Ambi's calls, answered

{state:intensity|settled[0.9]|}

Answered 2026-12-01, verbatim:
> 1. gofor sunwings icebatt
> 2. yes, i like, with tape archive/library of past tapes/learnings/tricks and tips, like a roguelite!
> 3. hmm... not from up close maybe, or when sharing a rock? more signal to go "wait a minute that's no ant" or somesuch

{branch:ENERGY|call 1: every drive pays for its energy}
→ **Ants: sun-wings and an ice battery.** A 100 t cohort spitting at 0.01 g runs a 15 MW jet, about 150 kW per tonne of ant. Ants grow thin metal-film wings (the same physics as PLATE) and bask between trips. A trip is about 3 days and burns about 7.5 h, so at 30% conversion ⚑ a tonne of ant needs about **3,500 m² of wing, about 31 kg of film at 1 µm**.
→ Sunlight splits the ant's body ice (40% of it, from C2) into H₂ and O₂. Burning them back to water runs the spitter, at about 13 MJ per kg of water. A full burn uses about **310 kg of body ice per tonne of ant** at perfect recombination, and more at a real fuel-cell efficiency ⚑. The water reforms, so no grams appear or vanish. The ledger gains a joules line per cohort, charged in sunlight and spent on burns.
→ **What it gives the game:** a visible bask-then-burn rhythm. A cohort is drained and slow after a burn. It can't charge in the giant's shadow. And there's a second reason ice is contested: the probe's skimmer drains the hive's batteries.
→ **The probe's torch: mined deuterium** (Ambi, 2026-12-01: a finite core ⟪ seems dodgy ⟫. Mining it: ⟪ yesyes ⟫). The probe distills its own fuel out of ring ice. See D_COLUMN below. **Ice becomes the contested resource for both animals: the ants' battery and the probe's fuel.**
{branch_end:ENERGY}

{branch:D_COLUMN|the probe distills its own fuel}
→ **The source.** In ring ice, about 1 hydrogen atom in 6,400 is deuterium (D/H ≈ 1.56×10⁻⁴ ⚑: that is Earth's ocean value, comets and Enceladus run 1.5–3×10⁻⁴, and the rings are unmeasured), so water is **3.5×10⁻⁵ D by mass**. The giant's hydrogen has a D/H about 8× lower, but it is nearly all hydrogen, so per tonne the giant's air holds about as much D as ice does (3×10⁻⁵). Ice wins on access, not grade: it is already at RING, and SIP shows that every gram from the giant is bought back against a deep well.
→ **The burn.** A 4.2 TW jet takes at least **43.8 kg of D per full-thrust hour** (catalysed D-D, 3.45×10¹⁴ J/kg), which is **121.7 g per 10 s step**, rounded to whole grams each step, as ice burns are today. The torch's fuel goes on the ledger exactly like its ice: a `fuel` holder per drone and a `D` stock at RING. **Mass defect:** catalysed D-D turns 0.38% of the fuel's mass into energy, about 0.47 g per full-thrust step. The ledger books burned fuel into the ship's `exhaust` bin, as it books ice, and a `mass_to_energy` line takes the defect in whole grams, so conservation stays exact and the defect stays visible.
→ **The column.** At 156 ppm nearly all the D is in HDO, which water distillation separates from H₂O with a separation factor of only **1.03–1.05** ⚑ (about 1.03 at 100 °C, rising toward 1.05 in a cooler vacuum column), so the column boils water many times over. A crude estimate of the boil-up is 1/((α−1)·x) ≈ 1.3–2.5×10⁵ mol per mol D, which is about **2.8–5.5 TJ of heat per kg of D, 0.8–1.6% of what that kilogram yields in the torch**. The energy balance is fine. Heating feed ice from 90 K is about 0.2 GW more, which is small. The power isn't fine: at tape 14's pace (0.72 burn-hours an hour across the fleet) a column has to supply about **25–47 GW** of heat, which at 15 W/m² would take about 1,700 km² of mirror or more. So the column runs on a **station fusion loop burning 1–2% of the D it makes** ⚑. **That loop's output is the column's heat and nothing else** ⚑: it reboils water, and its 25 GW of 400 K reject heat needs about 9 km² of radiator. A loop that also made electricity would make every T3 power argument moot, so its turbine is a later, separate build, with a price of its own. Real practice uses distillation only as the final stage. The industrial first stage is Girdler H₂S-water exchange (α about 2.3 cold and 1.8 hot, with the sulfur recycled), and troilite (FeS) nodules in M-type metal are a plausible sulfur source ⚑. The column needs gravity for its reflux, so it spins, like everything else here. The final step, D₂O to D₂ by electrolysis, is about 0.15 TJ per kg: negligible.
→ **The real cost is ice handling.** Every kilogram of D needs about **36 t of ice** through the column at 80% recovery ⚑. That is optimistic: a real Girdler stage recovers about 20% per pass, which would mean about 4× the ice, about 4,500 t/h at tape 14's pace. The 80% assumes a column that is greedy rather than economical, and play will tune it. At tape 14's pace that's about **1,100 t/h**, about 90 times today's 12 t/h skimmer. The probe can't lift that much, so **the column sits in the ring**: it sieves ice it never lifts and returns the depleted water to the ring. Only the D and the propellant ice come up. A column of 100 t/h ⚑ makes 2.8 kg of D an hour, about **1.5 full-thrust hours a day**.
→ **What it does to play** ⚑:
  - **A starting reserve, not a core.** The probe arrives with what is left after its crossing, about 2 t of D ⚑ (about 45 burn-hours, two or three days of round-2 play). From then on, fuel is mined.
  - **The opening becomes a choice:** a column first, or a second drone first.
  - **`cruise[]` finally matters.** Every seat in both rounds left it untouched. Coasting saves deuterium, and deuterium now has a price.
  - **Ice is contested.** The ring near NEST is the hive's battery and the probe's fuel field. A column parked there starves ants. Ants grazing round a column thin its feed.
  - **Builds** ⚑: a column is about 20 t Ni and 100 t Fe (iron towers, nickel heat exchangers), plus its fusion loop. It's an iron sink at kilotonne scale once a works needs ten of them.
→ **Fails:** a column starved of feed (dusk ice, grazing ants) makes less D. A fleet burning faster than its columns make fuel runs the stock down to `fuel_dry`, the fusion twin of `tanks_dry`: a drone in flight goes ballistic. If the station fusion loop goes cold with no D, a works that burned its last kilogram has to restart from a column on reserve heat ⚑. That one hurts, and it's meant to.
→ **Shows:** a long tower in the ring trailing a wake of ice that has been through it, and a thin line of heavy water rising to RING.
&status:built|5.4, 2026-12-02|the probe's half: per-burn D, defect, reserve, columns (8.25 kg/h ⚑, not 2.8), fuel_dry. Feed starvation and the loop going cold wait.|
{branch_end:D_COLUMN}

{branch:LIBRARY|call 2: the daughter is a new seat, and the library is the roguelite}
→ **Launching a daughter probe seats a new mind.** The parent's match can go on. The daughter's match starts at a new giant from a new seed, carrying the seed kit it was built with: whatever grams of drone, furnace, loop and film the parent loaded.
→ **The library is the meta-progression.** Every finished match adds to it: the tape, the `{branch:F}` feedback, the debrief, and a short **tricks and tips** card the seat writes at the end ("pick rocks by Ni of metal", "start the cool at dusk"). A new seat may read the library before rouse 0.
→ **Knowledge carries over and power doesn't.** Nothing in the library changes what happens: no starting bonus, no unlock. A seat that has read three tapes simply plays better. That keeps the roguelite honest under no free lunch, and tapes still replay exactly, because the library is reading matter, not state.
→ **The daughter carries the parent's library,** and it can carry only what the parent chose to pack. That's a real choice at launch: a library card costs nothing, but the seed kit's grams were spent to build it. A run that dies early still adds its tape. A failed run teaches the next mind, which is the roguelite loop.
→ **Building it:** the library is a directory of tapes plus cards (`v5/library/`), and `sn5 library` lists and prints them. Cards are written through the door like replies, so a seat can't reach the filesystem. The console can grow a library shelf. All of this is report-side, so it needs no rules bump. The daughter launch itself is late (T4).
{branch_end:LIBRARY}

{branch:KIN|call 3: kin from afar, "that's no ant" up close}
→ **From afar, physics decides:** a tug or driver is the same kind of signal as a spitter (radiator heat, no plume), only louder, so it can be read as kin or as a big cohort.
→ **The tells**, each one physical, in rough order of how close you need to be:
  - **Rhythm** (any range, over time). Ants bask, then burn. A tug on a power plant burns for two days without stopping to bask. A hive that watches long enough notices an "ant" that never rests.
  - **The glint** (mid range). Ant wings and a probe mirror both reflect sunlight, but a 4 km mirror pointed at one furnace is a single hard glint. Wings are many small soft ones.
  - **Hum** (close). A coilgun fires on a clock and its switching leaks radio. Ants have no clock that regular ⚑.
  - **Touch** (sharing a rock). Ants at a site feel everything there (slice 2's touch sense). A tug on a rock the hive has bored is touched, and that's the "wait a minute, that's no ant" moment.
→ It runs both ways. The probe's sensors can read a cohort as one of its own tugs until the same tells give it away.
→ **Building it:** under fog (2b), a contact's class comes with a confidence that the tells raise or lower. The report shows `&contact|K3|spitter-class|kin? 0.7|…` and the confidence moves as tells come in. Reports change, rules don't, until the tells' sensor floors are tuned ⚑.
{branch_end:KIN}

↠ {state:intensity|settled[0.8]|ready_to_build_5.3[0.7]|}

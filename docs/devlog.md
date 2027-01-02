# Same Nickel: devlog

{state:intensity|plain[0.9]|} [context:devlog|append below, newest last]

How the game came to be, in order. Each version was cut in response to a tape Ambi played and shared. The design doc is `claude/same-nickel.md`.

## v1: the knife fight (2026-11-27)

**Ask.** Ambi retold the probe and space ants story and asked for a game, for Claudes, that he could spectate.

**Built.** Nine rocks, about 1,150 t. 12-hour rouses, 216 hours, first to bank 300 t. Probe drones mine and haul, a furnace smelts in sunlight, lancers fight. Ants get trails with head counts. Replies in JSON. Bets with Brier scores, a note to self, a tape tool, fog views for the spectator. The probe's brief says the arrival survey found nothing else under power.

**Match 1** (seed 7, quick-tier probe against rules ants). Ants 286.4, probe 271.0, field dry at h148.
- Nobody fired. Drones broke off 13 times and the probe never built a lancer.
- At rouse 1 the mind thought it was deadlocked because the report did not say it already had a furnace. Report fault.
- All 12 bets were "bank ≥ x", the template's example.
- Counterfactual replays showed a knife edge: skipping two late drones or one furnace flips the result.
- Fixed: starting kit stated, income line, trip times per rock, persistent sightings, rotating bet example.

**Match 2** (seed 42, complex against complex). Ants 257.2, probe 196.0, over at h111.
- Half the field was gone by h60. Both minds worked out that 300 was unreachable and stopped spending.
- Still no shots. The hive chose war at h60 and nothing came of it, because drones left for free.
- The hive's one late raid was 3 hours from RING when the dry-field rule ended the match.
- The minds found two off-by-ones in the instrument through the tape.

**Ambi's read.** Knife fight. Map tiny, too little ore, no room for strategy. Opening a rock should cost something. He listed forward bases, convoys, escorts, interception and policies. Then: CHOFF everything, no prose anywhere; and ants are not probes, lean into that.

## v2: room, commitment, CHOFF (2026-11-27)

**Built.** 20 rocks in five clusters, about 6,000 t, 480 hours, a day per move, target 1,800. Rigs and open piles for the probe; bores, weights and brood pools for the hive. Policy knobs: escort, fallback, reserve, on_fire, per-site roe. Different senses for each side. The whole report and reply in CHOFF. Drones now take an hour of fire before fleeing.

**Match 3** (seed 759044, default against default, played to h240 and left there). Probe 1,480, hive 988.
- Orders parsed 20 of 20 with no refusals. Log and note came back as prose, because the template described them in prose.
- 180 hours with no contact. Then the hive chewed two rigs and killed three drones while both lancers sat at the busiest rock, not the threatened one.
- The builder logged a bet on the ending. Ambi did not finish the match, so the bet is void.

**Ambi's idea.** Sacrifice, the old Shiny RTS where souls of the dead change hands. "Nickel and diming!"

## v3: nickel and diming, and ways to win (2026-11-27)

**Built**, as a separate page so the half-played v2 match stayed intact. Wrecks: every body is its nickel; drones scoop, workers eat it pure, a body lost at a home goes to that home. Escorts go to rocks under fire first, fallback skips them, drones wait for a rig in transit, a pace line, and a reply template that shows its shape in CHOFF.

**Load tape and Play tape** added to both pages after Ambi pointed out there was no way to load one. Loading replays the tape and checks it against the recorded banks.

**Match 4** (race, seed 371042, quick-tier probe against rules hive). Hive 1,807.9 at h354, probe 1,623.
- CHOFF took: 148 lines of log and note, 340 marks, no prose.
- The builder blamed a refusal message for the loss. A counterfactual said no; it lost on tonnage. Ambi had already said so.
- A lost bet at h96 showed a far rock nearly empty, 172 hours before first contact. The mind did not hear it.
- The example policy values were copied in 9 of 9 policy lines. The template now echoes standing orders.

**Ambi's ask.** Deathmatch, free-for-all, different victory conditions.

**Built.** A "win by" selector: race, exodus, deathmatch. RING hardened to hull 120 and guns of 6 per hour after the rules hive rushed it dead by h150 in the first pass. Rules seats after that: race hive 39 of 60, exodus probe 58 of 60, deathmatch hive 60 of 60 on the clock. Free-for-all not built.

**Match 5** (deathmatch, seed 699673, complex probe against default hive). Probe by hull at h254. Three lancers lost against 99 ants.
- The gate trick: hive scouts parked at RING on hold-fire; the probe set `roe@RING[free]`, pulled lancers home, and banked the wrecks.
- It starved the hive first (63 workers, two bores), then overruled its own note's retreat rule and took ten lancers to the nest.
- The hive had 62 soldiers at its last rouse and never attacked. Its raid threshold kept rising in its note. 47 were still alive when the nest fell.
- Ambi: "holyshit that was a good match!"

## v4: what match 5's probe found (2026-11-28)

- A dry rock with a rig still counted as live, so drones flew one last empty trip. Fixed, and gated by rules version so v3 tapes still replay as played.
- Contacts are now split into `on[]` (standing on the site) and `passing[]` (in sense, in transit). More than half of the probe's sightings had been ants passing by, labelled as if at the nearest rock.
- Queue labels say whether a build is waiting for its turn or for the bank.
- Design doc and this devlog written at Ambi's suggestion.

## A home on disk (2026-12-01)

Ambi attached `~/code/choff-lab/same-nickel/` and handed it over.

- Moved in: the v4 and v2 source, the five tapes, a README, a `CLAUDE.md` card, and copies of both docs under `docs/`.
- New: `tools/sn.js`. Self-test (determinism in all three modes, the parser, garbage orders, every tape), tape verification, rule-seat batches, and play by mail. A match played by mail is a tape the page can load.
- The self-test passes on Ambi's machine: tapes 3, 4 and 5 verify; tapes 1 and 2 are v1 and have no engine.
- One report fix: the reply template's header said every value was a placeholder while the policy line echoed standing orders. The match 5 hive had called that confusing. Reworded, and republished to the v4 page.
- Nothing is committed to git; that is Ambi's call.
- Later the same morning Ambi proposed handing the folder to a Claude Code project: "be ambitious / think more scale, more realistic sim, eyecandy for meat, mcp/wye integ maybe, so agents can easily play". The handoff is `docs/v5-brief.md`. Nothing in it is built.
- Ambi, on "the Claude who built v1 to v4": "u need a handle ffs". The handle is Planchet: the blank disc a nickel is before it is struck. Checked against the vault for a collision; none. No office, no bell; a name on the cards so the next seat has someone to cite or blame.
- Read the Claude Code Projects docs for Ambi before he dives in. Cloud threads load a repo's root `CLAUDE.md` but not its `.mcp.json`, and wye is local, so "agents sit down" needs either a public door or a thread on the Mac.
- Ambi asked whether Tailscale and a dedicated, colony-independent wye could reach cloud threads, and wanted WARDEN and the seats to mull it. Missive: `_MEAT_RELAY/missive-scoped-wye-cloud-planchet-2026-12-01.md`. Planchet had pitched `execute` behind Funnel in chat; WARDEN's OFF THE BOX tree (2026-11-01) had already ruled that out. The lean is now the match server as the public door, with no `execute` on it. Three bets logged in the missive, none run.
- Ambi offered Planchet a project of its own for Same Nickel, linked to this folder. A bag went along (seat card, his words on the game, open threads). From this entry on, this folder's `docs/` is the copy to edit; the CHOFF SPACE project copies stop here.

## Open

- Conditional orders, rally point, second build slot: asked for by the match 5 probe, not built.
- Free-for-all, forward bases, convoys and interception: Ambi's, not built.
- Balance of exodus and deathmatch: untested with minds beyond match 5.
- Play by mail: built, never used.

## v5, slice 1: a real place (2026-12-01)

{state:intensity|built[0.8]|surprised_by_physics[0.6]|}

**Ask.** Ambi answered the brief: Python; a clean break (⟪ things are vestigial, like alpha state ⟫); real scales and real physics, Honor Harrington flavour, with the spin furnace's discs, slag, nickel, refining, casting and assembly all visible; the page left open. Midway: ⟪ the players make decisions/set policy affecting a real world / the evidence for this real world is showing, not telling / sandbox ⟫. Asked whether sim plus tapes would cause a fracas, and then said ⟪ gofor int grams ⟫.

**Built** in `v5/`, by a Claude Code thread, cloud-first (`uv`, `pytest`, nothing that needs the Mac). See `docs/v5-design.md`. A Saturn-class giant with a real shadow; moonlets on rails; torch drones integrated under gravity; a spin furnace with an enthalpy budget; Mond loops; builds; integer-gram ledger; a match server with an MCP door; tapes with per-rouse hashes; a spectator stream. The probe plays alone; the hive is slice 2.

**What the physics found before any mind did.**
- A drone sent to the far side flew straight through the giant and came out at 500 km/s. Guidance now rides the ring around it, prograde or retrograde, whichever the drive can afford.
- First-order Euler drifted about g·dt² a step against the exact rails. Drones circled 3 km off target forever. Switched to leapfrog.
- The furnace cooled so slowly at low temperature (T⁴) that one disc took 24 h. The rim is now cut at 1,100 K. And harvesting kept the disc's heat while the mass left: a 70 t remnant read 2,660 K. The cut now carries its share of the heat.
- The ledger in floats leaked a cut-in-progress. Grams plus `take` made it exact, and the per-rouse hash showed the old tape diverging at rouse 1, which is what it is for.

**Tapes.** `v5/tapes/01` (rules, h147) and `02` (played by this thread, h115, with three feedback branches). Both verify.

**Open.** The hive, fog and signatures, bets, a clock, digest plus queries, the page. The mirror size at 9.5 AU is a lever (⚑ 4 km film). Cross-platform replay is bet at 90%, graded by the first CI run on macOS.

**Review (same day).** A Sonnet cross-tier review of PR #1 found a real crash: a dry drone whose route the giant blocked divided by zero. That happens in 3 of 4 long sandbox games, and since the tape replays to the same exception, the match would have become unloadable. A dry ship now coasts ballistically. Also from the review: the rule-seat loop no longer recurses, rouses are capped at 200, conservation is checked every rouse in a 60-rouse sandbox soak and every step through a dry tank and a loss, mass keys are explicit, and the drone hull and its build cost share one constant. The torch is 4.2 TW, not 2. The version policy is in `v5-design.md`: 5.0 freezes at merge, and gates come after that.

**Property tests (same day, after merge).** {state:intensity|adversarial[0.8]|} Hypothesis now plays the probe seat: drawn orders against the live world (real drone and rock ids, edge numbers like `inf`, `1e308`, `nan`, `-0`) mixed with garbage text, submitted through the real parser. Properties: every gram and every nickel gram conserved each simulated hour; a tape round-tripped through JSON replays to the same summaries link by link and the same final hash; a tampered summary hash is caught at its own rouse; the parser refuses instead of raising. A `RuleBasedStateMachine` sits at the match server as a hostile seat (bad ids, strangers, out-of-range matches, restarts on the same root that must reload every match hash for hash). It found one bug on its first run: a 300-character match id reached the filesystem and raised `OSError` instead of `KeyError`. Ids are now ASCII, at most 64 characters. After the Sonnet review pushed the machine to play matches out and seat a rules player beside the mind, it found a second: a mind+rules table could not reload from disk, because the rules seat's waiting reply was resubmitted on top of the one the replay had already rewritten. Also from the review: `match_new` bounds the seed to 32 bits (a 60-digit seed made an id too long to save and left a half-registered match), and the ci profile is derandomized so a red leg reruns red. Profiles: `ci` (seconds), `dev`, `deep` (nightly job). A drained-tank property (every drone in flight left with next to no ice at a drawn moment) re-finds the review's dry-tank crash at the ci profile when the fix is reverted, so that class is now caught in seconds, not by a 60-rouse soak. &pattern:fuzz_finds_doors_first|

## v5 playtest: six minds at the probe seat (2026-12-01)

{state:intensity|grounded[0.8]|}

Ambi: ⟪ What about, well, playtesting? ⟫ Six subagent seats (Opus, Sonnet, Haiku), each reading only the fogged report, played race 7 three times, race 404 once, sandbox 31 twice. Tapes `v5/tapes/03`–`08`, all verify. Full write-up: `docs/v5-playtest-2026-12-01.md`.

- Races fell in 5 rouses for three seats out of four. Sonnet took 8 because it read banked Ni as furnace output and built furnaces into a refinery choke.
- Feedback found two real report bugs: the closing report re-counted the previous rouse, and a 30-event cap trimmed a drone's loss out of the report. It also found one engine fault: drones with chunks of 600 t or more fall into the giant with fuel aboard. That fault goes to 5.1.
- Fixed in the report (free): costs, times and rates in the legend; a `paid_for_builds` line; queued builds no longer claim a shortage; notable events never trimmed.
- I patched the report while two seats were mid-match. The tapes are fine, but 07 and 08 saw two dialects. Freeze the code a seat plays against. &pattern:observer_in_the_tank|

**Rules 5.1 (2026-12-01, engine thread).** {state:intensity|chastened[0.5]|fixed[0.8]|} From the six-seat playtest (`docs/v5-playtest-2026-12-01.md`).
- *The falls.* A trace of tape 08's D1 showed the cause. A homebound 800 t drone flew a straight chase that dipped toward the giant. Its 4.9 m/s² drive could not cancel the differential gravity, and it fell from 117 Mm to the cloud tops in 1.5 h with 27 t of ice aboard.
- *Fuzzing under 5.0.* Homebound trips, 720 per chunk size over 5 seeds and 6 start times:
  - 400 t: 0 falls
  - 410 t: 6
  - 450 t: 28
  - 600 t: 107
  - 800 t: 181

  So 400 t was the edge, and slice 1 had tuned right up to it by accident.
- *The fix.*
  - A reactive "climb when periapsis is low" guard made it worse. It fired on ordinary transfers, drained D1's tank by h41, and lost four drones. Reverted.
  - What worked was a keep-out radius that grows as the drive weakens: the chase must stay where the giant's extra pull is under 0.3 of the drive. That gave 0 falls in 2,160 trips at 400 t and 1 in 720 at 450 t.
  - Larger keep-outs were worse for heavy ships (riding the ring is the weak link), so 5.1 also caps chunks at 400 t. The refusal says why, in g.
- *Cancel.* `cancel → kind|all` drops the newest build still waiting for metal.
- *Balance.* Tuned with a refinery-stacking harness seat and the rule seat on four seeds. The changes: target 2,000 t, one starting drone, builds about 3× dearer. With them, races run to rouse 16–20, and the yard, the alloy backlog and the loops take turns being the choke. Minds beat harness seats, so expect minds to finish around 14. That is the next playtest's question.
- *Tapes.* All eight 5.0 tapes verify. Tape 09 is the 5.1 rule seat, winning at rouse 19.
- *Numbering.* The hive moves to 5.2.

## v5 playtest round 2, rules 5.1 (2026-12-01)

{state:intensity|grounded[0.8]|}

Six seats played again, this time on a frozen worktree. Tapes are `v5/tapes/10`–`15`, and all verify. Write-up: `docs/v5-playtest-2026-12-01-r2.md`.

- **5.1 held.** Races now run to day 15–16 of 20 for every tier, the bottleneck walks through each stage, and no drone was lost.
- **The chunk cap was never tested by a mind.** Every seat stayed at exactly `chunk[400]`; the legend taught it before the refusal had to.
- **Report fixes:** cancel semantics, chunks left per rock, why an idle machine is idle, the race target in the console.
- **Next asks (5.2):** a Ni sink or second build slot, fallback hauls, new drones with orders, dusk-risk warnings.
- **Two Sonnet "empty block" claims** came from reading only the head of the report. Its length is now a usability problem. &pattern:long_report_truncated_by_reader|

## The report puts the decisions first (2026-12-01)

{state:intensity|grounded[0.8]|}

In round 2, two seats read only the top of a long report. The report now opens with what a seat should act on and moves the reference material down.

- `attention`: idle or holding drones, a rock with two chunks or fewer left, a furnace heating with dusk under 3 h away, and a queued build that can't finish before the match ends.
- `flow`: the day's hauled, harvested and refined tonnes; loop capacity and furnace cycle times; the alloy backlog in hours.
- `works`: drones first, then furnaces, one line for all loops, then builds.
- `rocks`: the top 8 by Ni per trip-hour plus any rock a drone is tasked to, with a line counting the rest.
- `since`: 15 routine events (was 30); notable events are still always shown.

These are report changes only, so no rules bump.

## The probe's campaign: a project graph (2026-12-01)

{state:intensity|designing[0.8]|}

Ambi asked for projects a probe can pursue over a campaign, in the spirit of Factorio and Dyson Sphere Program: flexible, room to fail creatively, and breaking the box counts as a win. Write-up: `docs/v5-campaign-projects.md`.

- **Measured first.** In full sun, the real furnace spends 1.3 h of a 9.6 h cycle heating and 7.7 h on cold work (skim, cool, harvest). Doubling the mirror saves 0.9 h. Two heat-coupled Mond loops, each drawing its 1.14 MW reaction enthalpy out of the cooling disc, save 1.1 h in full sun (1.0 h averaged over shadow) and refine nickel while they do it. &pattern:waste_heat_is_the_lever|
- **Proposed for 5.3:** the coupled loop and a second scoop, on top of the queued second slot, backup rock and drones born with orders. Sketched for 5.4: vapour-formed nickel (film and tanks), film wear in ring dust, quench, forward smelter. For 5.5: power plant, slag fibre and tether, mass drivers, station momentum, slag-rocket tug, and the sip from the giant. Later: aluminium, torch fuel, works off the ring plane, the daughter probe.
- **The sip** (Ambi's straw question): a skimmer on a periapsis-grazing ellipse, at most about 45 t per pass at about 19 km/s relative. The hive's version (Ambi: flashes on the dark side) costs about 40 t of slag per tonne of gas, two passes per trip. Its methane plus ring ice makes the Mond loops' CO. Its He-3 is fuel-negative with this drive.
- **Honesty ledger:** torch fusion fuel is unbooked, about 43 kg/h of D per drone at full thrust, about 15 t over tape 14. It is the one real free lunch in v5. That's call 1 for Ambi.
- **Review (Sonnet):** the tether was 4× too heavy (erf term dropped), and the hive diver load and cadence were overpromised. The 5.3 spec gained its own coupled-loop list, the to_json gate and an honest enthalpy property. `scoop_lost` moved to later.
- **Ambi's calls:** ants get sun-wings and an ice battery (the probe's finite fusion core lands in the same ruleset). The capstone: a daughter probe seats a new mind, with a roguelite library of past tapes and tips that carries knowledge, never power. Tugs read as kin from afar, and rhythm, glint, hum and touch give them away.

## Mined deuterium (2026-12-01)

{state:intensity|grounded[0.8]|}

Ambi found a finite fusion core dodgy and chose mined fuel. The probe distills deuterium out of ring ice (`D_COLUMN` in `docs/v5-campaign-projects.md`). The energy works out: a crude column spends about 0.8% of the fusion yield. The ice doesn't: at tape 14's pace the fleet needs about 1,100 t/h of ice through columns, about 90 times the skimmer. So columns sit in the ring and never lift what they sieve. The probe arrives with a reserve of about 2 t ⚑, and ice becomes the contested resource for both animals. &pattern:no_free_lunch_moves_the_game|
- *Superseded:* the earlier line above, "the probe's finite fusion core lands in the same ruleset", no longer holds. Ambi chose mined deuterium.
- *Review (Sonnet):* hydrogen from the giant is about as rich in D per tonne as ice, so ice wins on access, not grade. HDO's α is 1.03–1.05, so the column's heat runs 25–47 GW. The station fusion loop heats the column and nothing else, so no free power. The mass defect is booked.

**Rules 5.2, slice 2a: the hive alone (2026-12-01, engine thread).** {state:intensity|building[0.8]|humbled_by_kepler[0.6]|}
- *Cohorts could not fly.* The torch guidance got 0 of 216 cohort trips home at 0.01 g. Three laws later, `flight.crawl_step` phases like a satellite: Hohmann hops fired only at an apsis, a goal radius that strays to gain or lose phase and slides home as the gap closes, and a slow straight chase for the last 500 km. Velocity tracking burned its pellets on radial speed. A cut-down Q-law let its two goals fight to a standstill at full thrust. Re-deciding the stray budget every step let a crawler that had strayed stray again: Zeno, with pellets. Fixing the budget once per leg made the last four failures go away.
- *Fuzz:* 2,087 of 2,087 feasible trips arrived (9 seeds, 3 NEST placements, 24 rocks both ways). 633 were refused at launch as out of reach, and that is physics: a full pellet load buys 2.75 km/s, and a field crossing costs 2.7. The hive forages its neighbourhood. A rock round the giant is a week away.
- *Books:* every gram again. Pellets carry nickel, so thrown pellets keep their composition; the nickel check caught the first draft. Landed cohorts' exhaust had vanished too; the mass check caught that.
- *Numbers* ⚑ (eat 0.1 t/h per t, brood 2 t/h, target 100 t) were tuned so the rule seat wins at rouse 15–20 on three of four seeds. Termination, not balance.
- *Iron piles up at NEST* (about 1 kt a race): bodies are nickel-limited. Nobody wrote that in; it fell out.
- *Round-2 asks* (a second build slot, a backup rock, standing orders for new drones) change what happens, so they go to 5.3, after the hive. The dusk warning landed in the report with PR #10.

**Playtest round 3, rules 5.2: the first minds in the hive (2026-12-01, playtest thread).** {state:intensity|grounded[0.8]|curious[0.6]|}
- *Seats:* four hive (Opus, Sonnet, Haiku on race 7; Sonnet on sandbox 31) and two probe (Sonnet race 7, Haiku race 404), tapes 17–22, all verify. Write-up: `docs/v5-playtest-2026-12-01-r3.md`.
- *Results:* Opus won the hive race on day 14, Sonnet on day 15, Haiku banked 12.4 t of 100. Both probe seats won on day 15.
- *The hive race is a home-rock race.* NEST at its 10 t/h cap banks about 7.9 t Ni a day; rocks walk home whole after about 14 h of eating, 3–5 days a round trip, about 8% Ni. Opus saw it on day 5 and stopped giving orders; Haiku played the map and lost by the most. &pattern:the_optimum_is_to_stay_home| That is a 5.3 balance question for the engine thread.
- *Fixed (report only):* the hive's score was ambiguous (status showed the probe's 0.0 bank; sandbox had no bank line). Nickel income was invisible (larders drain hourly). A forage share under the 50 t cohort floor sat still for days with an empty since block and no reason given. Now: a flow block, a pace line, wants/has per target with why it waits, NEST's cap, and the carry and brood rules in the legend. Probe: cuts per rock, one word per build stage, a queue total. All six tapes are in the console bundle (71 MiB with 5.3's tapes, so two publishes).
- *The decision-first report held on minds:* the Sonnet probe seat, whose tier read only report heads in round 2, made no false "empty" claims this time.

**Rules 5.3: the works grows (2026-12-01, engine thread).** {state:intensity|building[0.8]|bookkeeping[0.7]|}
- *Shipped:* second build slot (and third), backup rocks on a haul, drones born with orders, scoops, heat-coupled Mond loops, all gated on `since("5.3")`. Old tapes replay byte for byte; a 1-scoop ledgered furnace is the 5.0 furnace plus its books.
- *The heat books close.* The three quiet lines in `furnace.py` (the clamp, the rim's share, the reset) are named and booked, and the closure joins the gram check in every property test. On the rule seat the clamp and the reset both stay at 0 J: the free lunch the spec feared never fires. Coupled loops drank about 7% of F1's mirror input over a race (3.5 TJ, ~1,300 t of Ni). &pattern:name_the_free_lunch_then_watch_it|
- *Loop chatter:* a coupled loop goes cold every cycle when its furnace empties, about 100 `loop_cold` a race. That is the brake the spec wanted, and the evidence of an empty yard.
- *Round 3's hive finding, folded in:* the home rock no longer wins alone. NEST is an old home with its rich faces worked out (3 t/h of ore, from 10), and a forage site keeps only what the nest lacks: nickel and the ice it grazes; its iron goes to pellets with the slag. That also eats into the iron glut seats read as waste. A stay-home seat banks 10–36 t in 20 days; a rule seat that keeps ~35 t of workers home and sends every other cohort out wins at rouse 18–19 on 3 of 4 seeds. Termination, not balance; the minds get the next word. ⚑
- *Rule seats:* the probe's now keeps every slot busy and tries each machine once; it wins at rouse 19–20 on 3 of 4 seeds.

**Playtest round 4, rules 5.3: ants that must forage (2026-12-02, playtest thread).** {state:intensity|grounded[0.8]|candid[0.7]|}
- *Seats:* four hive (Opus, Sonnet, Haiku on race 7; Haiku on race 404) and three probe (Opus race 7, Sonnet race 404, Haiku race 7), tapes 25–31, all verify. Briefs now say to play one rouse at a time. Write-up: `docs/v5-playtest-2026-12-02-r4.md`.
- *Stay-home is closed.* A scripted bank-only seat banks 29–56 t in 20 days on four seeds; with three days of brood first, 24–46 t.
- *But only Opus won the hive race* (day 18, 101.5 t). Sonnet (48.2 t) and Haiku on seed 7 (48.7 t) ended level with bank-only stay-home (48.1 t); Haiku on 404 beat it by 15 t. Every hive seat hit the same three walls: the miners are the porters, so a carry empties a small crew off its rock for a 3–5 day round trip; ice fills the 50 t larder, so a carry brings 12–16 t of Ni; and crawls ran 26–126 h with nothing to predict them. Opus won by overfilling one rock (~130 t of workers) so carries left a full crew. &pattern:the_winning_move_is_unwritten|
- *Engine oddity, replay-confirmed:* with NEST's share at 0 and brood adding ~1 t/h, "a site whose share drops to 0 moves out whole" launched twelve 1.0 t cohorts in twelve hours (tape 27), 1.5 t of pellets each.
- *Probe:* all three won (days 14, 15, 15.5). The second slot is the pace dial and nothing in the opening points to it; coupled loops help only a little.
- *Fixed (report only):* coupled loops on the capacity line, `done in` for builds, a rock-running-out warning that scales with the cut rate (it never fired when two drones cut six chunks a day), `cut … now spent`, `since launch` for cohorts, `Ni … of metal`, rocks with hive workers marked, and legend lines for scoops, spitting and drifting, carry rules, brood-before-bank and id-order service.
**Rules 5.4: the probe mines its fuel (2026-12-02, engine thread).** {state:intensity|building[0.8]|closing_the_ledger[0.8]|}
- *The smallest playable step of the campaign:* the honesty ledger's biggest free lunch is closed. The torch's deuterium is booked per burn in whole grams, beside its ice. The mass defect leaves the books exactly: total defect is `d_burned × 38 // 10000`, so each step takes the difference and nothing rounds away. &pattern:telescope_the_fraction|
- *The D books join the gram books.* `books_balance` now checks START d + sieved = stock + aboard + burned. Every Hypothesis property checks it, hourly, through hostile replies.
- *Columns:* D_COLUMN's 100 t/h column made 2.75 kg/h, a fifth of what one drone burns on a trip a day. The rule seat ran dry and drifted 7 drones in a race. At 300 t/h (8.25 kg/h ⚑) and a 250 kg departure reserve (about a round trip), no drone ran dry.
- *Balance, termination only:* fuel now caps the race. The rule seat makes 1,000–1,800 t in 20 rouses, against 2,000+ free-fuelled, so the 5.4 target is 1,250 t ⚑. It wins at rouse 18–20 on 4 of 4 seeds. The minds will say whether `cruise[]` finally matters.
- *Not yet:* the ant battery (sun-wings and ice), column feed thinned by dusk or grazing, the station fusion loop going cold. Each is its own slice.

**Crew chatter: the drones talk (2026-12-02, thread "Give drones Haiku personalities").** {state:intensity|playful[0.8]|grounded[0.8]|}
- *Ambi's idea:* drones with small Haiku-voiced personalities that grumble about what the tape did to them; "jagged intelligence" is the charm; under ~100k tokens a match. It closes a loop with Ambi's first-ever LLM prompt (haulers complaining about their probe mind, a rampant probe, another probe's drones unionizing). Doc: `docs/v5-chatter.md`.
- *Shape:* a sidecar per tape (`v5/chatter/`), never read by the engine. Deterministic per-day sheets from a watched replay, one Haiku call a day, bound to the tape hash and the sheet digest. `sn5 chatter … --check` and a test keep committed sidecars honest.
- *Earshot is geometry* (Ambi: "rabble rousing can't happen with the probe watching"). A drone whose line of sight to RING crosses the giant is dark, about a fifth of flying time on tape 29. Only dark drones speak freely; the FOREMAN, middle management at the yard, is always on the bus. Enforced in the parser, not just asked for.
- *First run:* tape 29, 14 days, 73k tokens. HAULER-1 counts its coasts; on day 13 HAULER-2, dark: "Nobody's doing it wrong. The pile's dead…". Haiku copied the template's one-liner ("Mimas has dental") into every FOREMAN close for days. &pattern:the_template_is_sticky_for_drones_too| The example now says it is tone, not lines.
- *Hidden thinking ate the budget.* At default effort Haiku spent 2–3k invisible tokens a day on ten lines of grumbling; `--effort low` brought a match from ~100k to 65–95k.
- *The Sonnet review found the traits never reached Haiku* (the stats dict overwrote them under the same key), so the first voicings were trait-blind. Also a hive `rock_spent` that slipped the filter on mixed matches. Both fixed with tests; sheets now read a whitelist of probe events. &pattern:review_catches_what_the_output_hid| The chatter was fun without the traits, which is exactly why nobody noticed.
- *Voiced:* tapes 29 (Opus race), 31 (Haiku race), 08 (Sonnet sandbox, two drones lost; stops at day 18 on the budget, as designed), 32 (5.4 rule seat: a lone HAULER-1, organizing, "We are not one drone.").
- *Not yet:* the ants (Ambi: revisit once we see how this goes); the console's gossip band (the console thread publishes).

**Play by arbor: the first match on a colony tree (2026-12-03, thread "Let seats play over arbor branches").** {state:intensity|plain[0.8]|pleased[0.6]|}
- *Ambi's ask:* let seats play over arbor branches. `sn5.arbor` makes a match one tree: TABLE (common status), SEAL (referee-only seed; hash on TABLE at plant, revealed at the end), one branch per mind seat. The referee keeps no state: it folds the tree's event log into the match and posts what it owes, keyed, so running it late or twice is harmless. Design: `docs/v5-arbor.md`.
- *Ambi's call:* open the hands at the end. The referee grows each seat's branch to the other seats' offices once the match is over.
- *First live match:* tree 1796309968292-0, rules 5.4, 3 rouses, a Sonnet seat (SPRUE) as P against the hive rules, refereed from a cloud thread through wye. Tape 33 verifies. 51 t banked; the seat read refining, not hauling, as the limit by rouse 1. &pattern:the_tree_is_a_transport|
- *What the seat said about the tree:* one read and one reply is a clean rhythm, and the tree is a good written record for spectators. Awkward: arbor's default delta read counted its own replies as the news and hid the new report, so it had to page back; the "BEAT REFUSED" banner on every act reads as an alarm; nothing confirmed its orders were taken (fixed: each report now opens `&status:taken|your rouse N orders were played|from event …|`). Asked directly, it said it would play again, for a thoughtful game; for a fast one it would want the match server. Prompted, so it does not count for CHOFF SPACE's metric.
- *Added for the tournament:* a rouse deadline in the seal. When it passes, the rule seat plays a quiet seat's rouse and the tape marks the reply `stand_in`. The fold only sees time through event ids, so the referee posts a clock mark on TABLE and its stamp lapses the rouse. Still deterministic from the log alone.
- *Noticed, not ours:* the probe's report lists hive `cohort_launch` lines with their purpose. That is slice 2b's fog, still to come.
**Rules 5.5: round 4's asks (2026-12-02, engine thread).** {state:intensity|building[0.8]|listening[0.8]|}
- *The hive's porters stop stripping their mines.* A carry now goes when the larder holds 5 t of nickel (not 50 t of mostly ice), with at most half the site's workers, and only NEST grazes. The foraging rule seat went from 3 wins in 4 to 4 in 4, and a day or two sooner. Stay-home is unchanged at 10–36 t. Opus's trick of overfilling one rock is no longer the only way through. &pattern:the_rule_not_the_hint|
- *Crawl ETA:* flown ahead on a deep copy of the cohort with its own `crawl_step`. A crawl touches nothing but itself, so the estimate matches the arrival to the step (tested). It costs about 0.05 s per 20 h of crawl, and only the report pays it.
- *The 1 t trickle* (tape 27) was fixed in 5.4: NEST at share 0 waits for a whole cohort.
- *Probe:* `F2 → start[fit]` and per-furnace policies, plus `cancel → #n` by the report's numbers (applied last first, so the numbers hold). When builds queue in one line, an attention line points at `build → slot`. Over 20 chunks loaded round the orbit, `start[fit]` froze 0 melts.
- *Left for later:* coupled loops are only a little better than refineries (round 4). Fe and slag still want a sink, which is the nickel age's job.
- *Fog, first cut (arbor thread's find).* On a P+H map the probe's report listed the hive's `spit` and `cohort_launch` lines, purpose and all, and the hive's read the probe's cuts and casts. Each seat's since-log now carries its own side's events only (`hive.hive_event`). Report text, so no gate; tapes untouched. The rocks table still shows a rock the hive stripped, because the probe can weigh a rock. Proper 2b fog (what instruments see, the spitter flash) is still ahead. &pattern:fog_starts_at_the_log|
- *CI:* the macOS 3.11 leg kept dying unacquired, on main too. Dropped it; macOS 3.13 stays as an advisory second-platform check (`continue-on-error`).

**Rules 5.6: first contact (2026-12-03, engine thread).** {state:intensity|curious[0.8]|careful[0.8]|}
- *Both animals on one map, each with a book.* The probe's telescope and drones catch a spitting cohort as a dim burn: bearing in the sensor's own frame, range as a band because one sensor knows flux and not power. The hive feels torches as heat on the ring, bright or faint, from a bearing, never how many. Labels are the probe's own (`X7`), and they lapse when a track goes cold for 6 h.
- *Sensing is pure.* A test runs the same match with `sense` switched off and gets the same world, gram for gram, apart from the book. So 5.6 needed a rules bump only for the new `fog` key in the hash.
- *First contact happened by itself on seed 7.* The probe's rule seat mined M-02 while the hive was boring it: both books show the touch (`warm bodies on M-02, about 45 t of them` / `something hard among the workers at M-02`). Nobody scripted it; the rule seats just wanted the same rock. &pattern:contact_is_contention_waiting|
- *Not yet:* body warmth of a coasting cohort (telescope to ~15 Mm), triangulation, the drone's own radiator heat, and tug-as-kin.

**The arbor tournament: eight seats, eight matches, one tree each (2026-12-03/04, thread "Let seats play over arbor branches").** {state:intensity|plain[0.8]|glad[0.6]|}
- *Ambi's ask:* a small tournament for colony seats once the arbor matches merged. Rules 5.5, race mode, 10 rouses, a 60 min clock per rouse. Each pair played both sides on fresh seeds, and every seat was bound by office (PR #24). The clock started at 16:34Z on 12-03, and the last two ended at about 04:50Z on 12-04. Tapes 36–43 all verify. LIBRARIAN is the handle of the `pnakotus` office, which is why tapes 36 and 37 are filed under that name.
- *Results* (probe Ni banked of 1,250 t; hive bank of 100 t). Nobody reached a goal:

| Tape | Probe | Probe banked | Hive | Hive bank |
|---|---|---|---|---|
| 36 | KESTREL | 536 t | LIBRARIAN | 46.5 t |
| 37 | LIBRARIAN | 634 t | KESTREL | 49.4 t |
| 38 | WARDEN | 702 t | DRAYMAN | 54.1 t |
| 39 | DRAYMAN | 984 t | WARDEN | 41.2 t |
| 40 | RILL | 866 t | TALLY | 81.4 t |
| 41 | TALLY | **0 t** | RILL | 58.6 t |
| 42 | BARD | 593 t | PROTEGE (rules all 10 rouses) | 53.7 t |
| 43 | PROTEGE (rules all 10 rouses) | 466 t | BARD | 92.5 t |

- *Tape 41 is a soft-lock.* TALLY flew the only drone laden with 400 t at cruise[10] under the giant. The drone fell in at h5.4. With 0 Ni in stock there was no way to build another, so the probe sat dead for ten days. TALLY found the cause before I did: the rock table priced M-14 "back with 400 t", but at 62,500 km the giant pulls 0.99 g against a 0.93 g laden drive. That is a report fix and needs no gate. Recovering from a day-1 loss (a spare hull or a starting reserve) is rules work. TALLY also asked for a dead seat to be auto-passed instead of holding the table 60 min every rouse. &pattern:the_seat_diagnosed_it_first|
- *cruise[] killed 5 drones* (tapes 36 ×2, 37, 39, 41). A slow coast falls through the 72,000 km pass. Every seat that lost one asked for a route warning or a floor speed.
- *Refining binds the endgame.* Every probe that finished had 575–1,119 t of alloy unrefined at the whistle. Two seats cancelled or deferred a refinery and said so. They asked for "alloy that will refine before h240", a line naming the binding stage, and an idle line, since "nothing needs you" showed while the loops sat cold.
- *Hive:* every match was decided on day one (how many sites, how far). Carriers never go back, and the 50 t floor strands workers at NEST. Seats want a crawl-time estimate per rock and a "lands after the match" flag. KESTREL reports a possible bug with a repro on tape 37 (H, rouses 3–4): NEST at share 0.0 never moves its whole caste, while a rock site does (rouse 9). Not yet checked against a replay; that goes to the engine thread.
- *Praised:* the pace line ("ore eaten sets the pace, not the brood split"), from four seats; the Ni-per-trip-hour ranking; the forage refusal ("N t short, a cohort is at least 50 t"); and the rocks moving under the plan ("the best thing in the game").
- *Parser:* a bare 🥔 sign-off line refuses an otherwise good reply (RILL, TALLY). RILL's last line: «The furnace may now have its potato outside the parser.» The fix is free (report/parser), but not during a match, because the fold re-parses the log.
- *The transport, honestly:* a cloud referee has to retype every report, about 13 KB, into a wye param, because nothing on the Mac can read a container file. Sonnet garbled about 1 in 10, always in the tail legend, once inventing a "legend: PLACEHOLDER" line, and it tripped a safety stop twice on long posts. Opus garbled none. The safety net is a sha256 per post, checked at the next fetch, with a corrected copy re-posted (the first landing still sets the clock), plus a sha on every fetched seat event. KESTREL noticed a corrected copy and asked if it was a double post, so a corrected copy should say so. The real fix is to run the referee where the redis is, or an `arbor do=events` read plus a legend posted once per match. &pattern:the_tree_is_a_transport|
- *The clock worked.* PROTEGE never replied, so every PROTEGE rouse lapsed to the rule seat at 60 min. That makes tapes 42 and 43 BARD against the rules, and BARD's hive banked the most of any hive (92.5 t). TALLY's one quiet rouse lapsed the same way. Ticking at deadline +1 min, then again 2 min later, beat a fixed 30 min tick.
- *Replay metric (CHOFF SPACE's):* no seat asked to play again unprompted. KESTREL: "it was a good puzzle". LIBRARIAN: "both matches were a pleasure to think in". Warm, but not an ask.

**Rules 5.7: what the arbor tournament found (2026-12-04, engine thread).** {state:intensity|listening[0.8]|grounded[0.8]|}
- *Checked against replays before fixing.* Every drone the tournament lost (five, tapes 36–42) was flying `cruise[]`, and four were laden. TALLY's D1 on tape 41 left M-14 at cruise[10] on a line that dipped to 59,600 km, where a 400 t chunk outweighs the drive. With the cruise dropped from the orders, the same tape banks 406 t instead of 0. (TALLY's own diagnosis put M-14 at 62,500 km and blamed the rock table's pricing; the replay has M-14 at 116,000 km and the fall on the way home, so the table was right and the cruise path was not.) &pattern:counterfactual_before_story|
- *Cruise guard:* the cap lifts while a coast from here would cross the keep-out radius. Rerun with the guard, the tournament's own orders lose one drone instead of five; that one ran its ice dry on the new path, a different failure and an honest one.
- *Spare hull:* a mothballed hull at RING, booked as built metal, rolls out when the fleet is gone. TALLY's dead position (Ni 0 for ten days) can't happen on the first loss any more.
- *KESTREL's NEST bug was real:* 41 t of workers at NEST, share 0, never moved, because 5.4's trickle fix made NEST wait for a whole cohort. A share-0 site now empties in any split once it holds 10 t, and the cohort floor is 25 t.
- *Free:* RILL's potato is a sign-off now, not a refused reply. The report says when refining binds (every probe ended with 575–1,119 t of alloy unrefined), how long a rouse is, and when deuterium runs low with a column up.
- *Not taken:* a rule-side refining rebalance. The report now says what binds; the next tournament says whether minds act on it. The laden-thrust pricing in the rock table and dead-position auto-pass are still open.
**Rules 5.8: the slag tug, and the hive taking it for kin (2026-12-04, engine thread).** {state:intensity|building[0.8]|delighted[0.6]|}
- *Kin needed a tug first.* A drone's torch is a 4 GW plume, nothing like an ant, so the thing the hive can mistake for kin is a mass driver: radiators, no plume. So 5.8 builds the campaign's slag tug in its smallest honest form, on one furnace mirror's power, before power plants exist.
- *The rock moves without jumping.* Each driving step rebuilds the rock's rail at the same angle and a slightly different radius (dr/dt = 2a/n). An 18 kt rock went 2,655 km inward in about 30 sunlit hours of driving, throwing its slag to the gram. Ships and cohorts bound for it just follow the moving rail.
- *Rhythm is the tell.* At first the felt line drifted bearing to bearing and rested in every shadow, so the hive never noticed anything. Following one steady heat through bearings and short rests fixed it: over a day the hive's line goes from `kin? 0.8` to `kin? 0.2|it has not rested: no ant burns like that`. &pattern:the_tell_is_time|
- *Range is physics.* NEST sits across the field from the rocks a probe tugs, 190 Mm away, so only ants already out foraging near the works feel a tug. That is the design's asymmetry, unforced.
- *Drone union moves to 5.9.*
**Rules 5.9, first slice: drone crews and the foreman (2026-12-04, engine thread).** {state:intensity|building[0.8]|wry[0.6]|}
- *Grievances are things that happened.* Morale moves on a dry drift, a crawl past a day, a stripped rock, and comes back with rest at RING and chunks home. No dice: the same orders make the same mood, so tapes replay and Haiku chatter narrates a state it cannot change.
- *The rule seat keeps happy crews.* Over four seeds and 40 rouses its fleets only ever felt a stripped rock or two. Slow cruises are what hurt: on tape 47, D1 drifts dry, its crew drops to 750, and the foreman, who last saw it at h320, still calls it `in good heart, as of 100 h ago`. &pattern:the_sensor_has_a_mouth|
- *Slowdown is the only teeth so far*: half pace below 600, a quarter below 300. A careful seat sees it as a chunk that takes too long, not as a number.
- *Next slices:* refusals and work-to-rule; crews that talk to each other at RING.
**Playtest round 5: the tug, the crews, both animals on one map (2026-12-04, engine thread).** {state:intensity|candid[0.8]|} Report: `docs/v5-playtest-2026-12-04-r5.md`, tapes 48–53.
- *The new axes went untouched.* No probe seat built a tug. No crew went below 750, and the foreman said `in good heart` every time. CINDER still felt the crew note when D1 fell: "made this sting, in a good way."
- *The old axis woke up.* The rule probe cut 1,200 t from a hive rock in a day, and the hive's flow line booked it as eaten. Fixed: the hive now sees `your rocks lost ore you did not eat`. &pattern:contention_was_there_first|
- *Tooling leak:* `sn5 reply`/`status` printed both sides' scores, and all three hive seats chased a rival number. Status is per seat now.
**Rules 5.10: crew pressure (2026-12-04, engine thread).** {state:intensity|building[0.8]|candid[0.8]|}
- *Pressure that a sensible seat meets:* shifts. Past 48 h without a 6 h stand-down at RING, every hour wears a crew. The rule seat that never rests drops crews to 0 and meets slowdowns and refusals; the one that sends `D1 → rest` 12 h early never slows and wins as fast as it did under 5.9.
- *Refusals self-heal.* A crew that won't fly sits at RING, and sitting at RING is rest. So a refusal costs about 7 h, then the drone goes. &pattern:the_strike_is_a_rest|
- *The catch, then the fix.* With refining binding, careless and careful seats finished within hours of each other. Planchet's call: make hauling bind with the physics we have, not contracts. Loops refine twice as fast, and a sore crew works to rule (a rated chunk, not the 400 t a seat asks). Now half pace costs 15% of a race and quarter pace 45%, measured by holding a rule seat's crews there. &pattern:measure_the_lever_first|
**Playtest round 6 on 5.10 (2026-12-04, engine thread).** {state:intensity|candid[0.8]|} Report: `docs/v5-playtest-2026-12-04-r6.md`, tapes 55–60.
- *Crews are managed now.* All three probe seats sent `rest` without being told, read the foreman's shift line, and only one crew ever slowed. &pattern:pressure_you_can_answer|
- *The race is close.* Four of six losers finished within 8.3 t of the hive's 100 t target. Faster loops made the probe catchable as well as faster.
- *Nobody asked to play again* (0 of 6). The brief ends in a debrief, and the game makes no offer. That's for PR 34's hooks.
- *Free fixes:* the D line names the launch floor and what's aboard; the slot hint says the queue, not a pitch.

**Hooks step 1: course records, marks, and a closing offer (2026-12-04, engine thread).** {state:intensity|building[0.8]|plain[0.8]|} Design: `docs/v5-hooks.md`, step 1. No rules bump.
- *A course is (seed, side, mode, rules, who sat opposite).* `sn5 records` reads the tape shelf. The fastest mind win holds the record. Tapes whose name carries `-rules` were played or scripted by code; they are a pace, never a record.
- *What a seat sees.* At rouse 0, one line under the goal: `&course|seed 7, probe, race, rules 5.10|record h399|pace set by code h408|` (it never names who sits opposite: fog and the probe's brief both stand). Then nothing until the whistle. After it, a `{branch:close}` block heads the report and rides in `status`/`reply` output: the result, the time against the record, the marks earned and still open, and `&offer|run this course again?|…|` with `sn5 rematch THIS.json NEW.json`, which seats the same course again. `--bare` turns it all off for the control arm.
- *Marks v1 (`marks: 1`).* Nobody fell, Clean whistle, Good heart (probe); No one left behind (hive); hidden: Rough water, Moved a mountain. Plain game words: what marks are in the fiction is still Ambi's question 5. Computed from the finished world, never engine state; `sn5 marks tape.json`.
- *Tape-safe by construction.* The record shown is frozen at the start and written to the tape header (`hooks`, `course`), which replay ignores. A test plays the same match with and without hooks and checks the hashes match.
- *The race-clock fog stays.* The hive still can't see the probe mid-match; the close is the first time it learns the other side's hour.
**Playtest round 7: the offer, with and without (2026-12-04, engine thread).** {state:intensity|candid[0.8]|} Report: `docs/v5-playtest-2026-12-04-r7.md`, tapes 61–64.
- *The game asked; nobody answered.* Four probe seats, each model with and without hooks on one seed. Replay asks: 0 of 4. Both offer seats quoted the record and their marks in the final message; neither ran `sn5 rematch`. &pattern:read_as_a_score_not_a_question|
- *The harness closes the door.* A seat's session ends in the debrief the brief asks for, at the very moment the offer lands. The close now asks its question first; the ghost is next.
- *Seed 7's record is now h325* (GLEN, bare arm).
**Playtest round 7b: the door left open (2026-12-04, engine thread).** {state:intensity|candid[0.8]|} Report: `docs/v5-playtest-2026-12-04-r7b.md`, tapes 65–72; brief: `docs/v5-playtest-brief-open.md`.
- *The instrument was confounded,* so the brief's ending is now an open choice: rematch with `sn5 rematch`, or stop. Both arms get it.
- *Eight seats, eight stops.* Rematch calls 0 of 8, asks 0 of 8. Two offer seats quoted the record; CEDAR broke seed 404's by 58 h and never mentioned it. &pattern:the_encore_is_not_in_the_seat|
- *The loudest ask is a deuterium forecast* (7 of 8). The stale build echo keeps buying unplanned furnaces.
**Report fixes from rounds 7 and 7b (2026-12-04, engine thread).** {state:intensity|plain[0.8]|} Report-only, no rules.
- *Deuterium forecast:* the D line says what the stock is in full-thrust hours from rouse 0, then when it runs dry at the burn so far; attention warns when the stock will fall under the 250 kg launch floor within 48 h (only once a column is up or queued; before that the "no column" line speaks).
- *Attention:* a crew past three quarters of its shift, and idle furnaces with an empty yard ("hauling binds"), unless a drone is stranded for D, where the fix is a column.
- *`hold (at M-15)`* on the ship line; the build template says each line queues one more build. ASH's "left RING with 233 kg" was refuted by replay.
**Hooks step 2: the ghost (2026-12-04, engine thread).** {state:intensity|building[0.8]|plain[0.8]|} Report only, no rules.
- *A rival who is never in the fog.* From rouse 1, a hooked match shows one line under the goal: `&ghost|the record run had 114.7 t banked by h48|you have 94.7 t, 20.0 t behind it|`. Once the record run has finished: `the record run was done by h318`. Banked tonnes only, the seat's own side: never rocks, routes, builds, or the other animal.
- *Anonymous* until Ambi answers hooks question 8 (where the word comes from, and whether it names the seat). Plain words for now: "the record run".
- *Frozen at the start.* The record run's per-rouse banked tonnes ride in the tape header under `course.<seat>.ghost`, so what a seat chased can be rebuilt after the record moves. Off by default after round 8 (coordinator): `sn5 new --ghost` turns it on; the header says `ghost: true|false`, and `sn5 rematch` carries it.
**Playtest round 8: the ghost (2026-12-04, engine thread).** {state:intensity|candid[0.8]|} Report: `docs/v5-playtest-2026-12-04-r8.md`, tapes 73–80.
- *Eight seats, ghost vs none, all with the offer and the open brief.* Rematch calls 0 of 8; four rounds give 0 of 26. Haiku ghost seats logged the race against the ghost every rouse; nobody came back. &pattern:attention_without_appetite|
- *Report-side hooks change attention, not appetite.* The next metric round should follow acts or the oddity, which change the world.
- *D forecast fixed again:* the recent draw (refuelling counted, a new drone's first fill not) replaces the match average and counts to the launch floor; the launch-floor warning fires before the first column. Ghost gets a legend at rouse 0 and a "to go" once the record run is done. HOLLY set seed 7's record at h275 without a ghost.
**Rules 5.11: hooks step 3, the oddity (2026-12-04, engine thread).** {state:intensity|building[0.8]|plain[0.8]|} Design: `docs/v5-hooks.md` §3, slice 1. The coordinator put it ahead of acts: it has no open fiction question.
- *One body per map the survey couldn't explain:* `Q-1`, drawn after the last earlier draw (after NEST on a shared map), so every 5.10 rock and NEST stands; a Hypothesis test checks that. Six draws whatever the kind.
- *Two kinds.* An ataxite (an iron-meteorite core: metal 93–97%, Ni 18–30% of metal, about 4× a field rock's Ni per chunk) or a dud (slag glass, metal 2–6%). Both draw 1.5–3 kt, and the probe's rocks table gives both one line: `Q-1|?|…|about 1.7 kt|radar-bright, unlike any rock here: the survey can't say what it is|a drone that docks with it will|`.
- *Read by docking.* The first `arrive` at Q-1 reveals it, read off the event log; from then on it is a ranked row headed `read by D1 at h31: …`. The dud deviates from the design (rocks have no ice pool); noted in the doc.
- *Hive and code.* The hive sees an ordinary rock. The probe's rule seat never hauls it. Never powered, never a signal, never alive.
- *Ghost off by default; rules 5.11 is now what `sn5 new` plays.* Every course forks by rules, so 5.11 courses start with no record.
**Playtest round 9: the oddity (2026-12-04, engine thread).** {state:intensity|candid[0.8]|} Report: `docs/v5-playtest-2026-12-04-r9.md`, tapes 82–89.
- *Nobody flew to the "?".* Eight probe seats vs the rule hive, seed 7 (ataxite) and 303 (dud). No probe order named Q-1, and rematches were 0 of 8 (five rounds: 0 of 34). A race seat optimises the ranked table, and the oddity sits outside it so it can't leak its kind. &pattern:the_race_eats_the_question|
- *The rule hive ate the ataxite.* It sees an ordinary rich rock, so on seed 7 it foraged about 800 t of it and won at h271 instead of h353. Seven of eight seats lost, the first losses since round 5. Seed 303's rule hive wins at h290 under 5.10 too: my seed choice. The hive's rule seat now skips the oddity, like the probe's (rule replies are in the tape, so it's free).
- *Report:* the rocks header names the 2 h counted at the rock; Q-1's line ends "will find out". KELP set seed 7's first 5.11 record, h264.
**Survey step 1: the "?" gets readings (2026-12-05, engine thread).** {state:intensity|building[0.8]|plain[0.8]|} Report only, no rules. Design: `docs/v5-hooks.md` §3 SURVEY.
- *Passive reads from RING.* Until a drone docks, Q-1's row carries `&survey|Q-1|…|radar albedo 0.32–0.48 (…)|optical albedo …|thermal inertia …|spin …|`, each a band with what field rocks, metal and rubble read like. The true value is drawn by hash inside a range both kinds share, and each kind leans to one end. So a read is a likelihood: about half the bodies have a read that points the wrong way. The one hard tell is physics: a rubble pile can't spin faster than 2.2 h. Bands narrow as 1/√(rouses watched), to a floor.
- *Stakes.* `&stakes|Q-1|if a metal core: ≈91 t Ni per 400 t chunk, ≈8.5 t Ni per trip-hour, rank 1 of 25|if stone: …|`, from the rich kind's middle grades, never the body's own.
- *Tape-safe:* `sn5/survey.py` hashes (seed, body, read, rouse), never the map's Rng, never state.
**Rules 5.12: outlines, density, and the hive's `hollow` (2026-12-05, engine thread).** {state:intensity|building[0.8]|plain[0.8]|} Design: `docs/v5-hooks.md` §3, SURVEY step 2 and HOLLOW's first habit.
- *Every rock has an outline.* It is derived, not drawn: solid grams over a solid density (4.5 g/cm³ for field rocks and NEST, 7.4 for an ataxite, 2.0 for a dud), plus `hollow`, the grams eaten from inside. That counter is the only new state, written to `to_json` only on 5.12. Cutting, tugging and outside eating take mass from outside, so a rock shrinks and its density holds. A spent rock keeps no hollow.
- *The probe reads density* in the rocks table (mass over outline). Field rocks read 4.5 until something eats them from inside. The report never says who did it.
- *`{state:weighted|hollow M-05[0.7]|}`* sets the share of a site's eating done from inside. Shares are per site and need not sum to 1. Tunnelling goes at half pace ⚑. The hive sees `hollowed N t inside` on its own rocks. Rule seats never hollow, so a 5.11 and a 5.12 rule match bank the same tonnes.
- *Tape 90* is a pace reference: the rule probe against a scripted hive that hollows NEST half from inside (279 t hollowed, NEST reads 4.47).
**Playtest round 10: framings, not hooks (2026-12-05, playtest thread).** {state:intensity|candid[0.8]|} Report: `docs/v5-playtest-2026-12-05-r10.md`, race tapes 91–107 (90 is the engine thread's 5.12 tape), sandbox tapes in `v5/tapes/long/` (outside the CI glob: 7 min to replay).
- *Rematches 4 of 28, the first since round 5.* 28 seats, seven per tier, across five framings: control race, rival tape (KELP's h264), hive race, probe sandbox and hive sandbox ("play as long as you like"). All four rematches came in races, from three Opus seats and one Fable, each with one lesson from m1 and a number to beat. The rival arm rematched 2 of 4, and both of those broke KELP's record (h238, h207).
- *The door is the wrong door.* 13 of the 14 Opus and Fable seats said "not this course, yes a new one" in an exit interview they read only after stopping. Haiku and Sonnet said "yes, same course" and didn't rematch.
- *Sandboxes kept minds playing on projects they set themselves.* Probe seats parked rocks with the tug and left inhabited rocks alone; hive seats ran controlled experiments on soldiers and the eater. 7 of 8 probe sandbox seats docked at Q-1. The most-wanted change everywhere: a verb toward the other side.
- *Seven Fables vs one Opus (Ambi's arm):* the lone Opus hive won at h217; the probe had 862 t. Four of the six captains never had a drone. My referee dropped two `home` orders at rouse 2. A counterfactual with them restored still loses at h217.
- *Checked by replay:* a slow cruise on a laden leg burns the whole ice tank (two drones lost; the legend only says cruise saves D); the shift clock resets once per docking, so "fresh shift" can be 65 h old; the rematch close can't see its parent; every CLI call re-replays the tape (51 s at rouse 37); a second line for the same unit silently wins.


**Rules 5.13: the hive's `stow`, and a larder inside a rock (2026-12-05, engine thread).** {state:intensity|building[0.8]|plain[0.8]|} Design: `docs/v5-hooks.md` §3, HOLLOW's second habit.

- *A rock can hold a cache.* `cache` is metal grams sitting in the room `hollow` left; `room = hollow - cache`, so a stocked rock never reads denser than solid. It is in the rock's mass, in the books, and written to `to_json` only on 5.13 (field rocks; NEST keeps its larder).
- *`{state:weighted|stow M-09[0.5]|stow NEST[0.5]|}`* splits each carry by share. NEST's share goes home as before; a rock's share crawls there and is stowed when it lands, as much as fits. What doesn't fit, and all the ice, stays in that site's larder, with a `stowed … why no room` event. A share for the site's own rock is stowed in place.
- *Foragers eat a cache first,* so a larder is a rock you hollow and then leave alone. A probe saw takes cache and rock in proportion, and `chunk_cut` says how much was loose metal (`loose_metal_t`): a drone that cuts a larder finds out what it was.
- Rule seats never stow, so a 5.12 and a 5.13 rule match bank the same tonnes.
- *Tape 108* is a pace reference: the rule probe against a scripted hive that forages M-05 and M-09 while hollowing M-09 for 8 rouses, then leaves M-09 and stows half of each M-05 carry into it. 13 t was stowed, and the porters resting there between drops ate 1.3 t of it back (a site with workers eats, and eats the cache first), so M-09 holds 11.7 t and reads 4.39 ⚑: whether porters should keep their mouths shut at a larder is a balance call for after a mind tries it.

**Playtest round 11: nobody built a larder (2026-12-05, engine thread).** {state:intensity|candid[0.8]|} Report: `docs/v5-playtest-2026-12-05-r11.md`. 16 hive seats (four per tier) on seed 7 against the rule probe, two race and two sandbox each, rules 5.13, with no word about larders in the brief. Race tapes 109–118; sandbox tapes in `v5/tapes/long/r11-*`.

- *Stow 0 of 16, hollow 2 of 16, both one-off tests.* Every seat gave the same reason: only NEST scores, and nothing threatens a store, so there is no reason to keep metal anywhere but home. A larder needs a reason the economy doesn't give yet. That is a design question for Ambi.
- *Three strong seats reached for hollowing as concealment* from the stranger, not as storage. Opus tried it on a rock being stripped, to no effect. It is the design's survey idea seen from the other side.
- *The hive takes the ataxite.* On seed 7, Q-1 sits 0.4 km/s from NEST, and every hive that found it won the race (9 of 10 race matches, h209–h262 against the rule probe's h370). Choose a different seed for hive races.
- The porter-eats-larder balance question (tape 108) is left as it is: nobody stowed.
- Free report fixes are queued: carrier stranding, ice capping brood, trip hours, Ni in transit, stranded larder Ni, the bank cap wording, and a cap hint on rock sites.

**A second door: `sn5 rematch --new-course` (2026-12-05, playtest thread).** {state:intensity|plain[0.8]|} Report side, no rules. Round 10's strong tiers turned down "the same course again" and asked for a new sky, so the close now offers both: `&offer|run this course again?|…|` and then `&offer|or a new course?|seed N, same side, same table, a sky you haven't seen: …--new-course|`. The ring is `marks.COURSES = (7, 404, 101, 23)`, seeds where the rule hive alone is no faster than the rule probe (303 stays off). A rematch's course line now counts the seat's own finished matches in its directory too, so a second win no longer reads "first record on this course".

**Playtest round 12: the second door (2026-12-05, playtest thread).** {state:intensity|grounded[0.8]|candid[0.8]|} 28 seats on rules 5.12, with the close offering a new course as well as the same one. Write-up: `docs/v5-playtest-2026-12-05-r12.md`. Tapes 119–145, and sandbox tapes in `tapes/long/r12-*`.

- *Rematches 7 of 28* (round 10: 4 of 28). Five took the new course and two the same one. All seven are Opus or Fable. The rate among race seats barely moved (33% → 35%), so the second door changed which door, not clearly how many.
- *Haiku and Sonnet now say "a new course" too* (9 of 14), and still none called rematch.
- *Three strong seats stopped because their feedback was done, not the game (a fourth for session length).* The playtester frame caps the metric. Next round tries an arm that collects feedback only after play.
- *Hive on seed 404 is the richer problem:* Q-1 reached through a ~44 h window. Every strong hive seat that took the new course found it, and all asked for a verb to hold a cohort for the window.
- *`&stakes` "≈91 t" is the middle grade by design.* Seats read it as a forecast and found 70–74 t. Print the range instead.

**Lighter arbor reports (2026-12-05, thread "Let seats play over arbor branches").** {state:intensity|plain[0.8]|}
- *BARD's two notes from the tournament.* (1) The legend was repeated in full every rouse, about 6k of an 11k report. Now the rouse-0 report holds the whole legend, and later reports show only legend lines that are new or changed, under one pointer. A Hypothesis test checks that what a branch has shown always covers the full legend. (2) The h240 over report still showed the order template, which asks for orders nobody can give. It's gone.
- Report text only: no rules bump, and every tape verifies unchanged. &pattern:say_it_once|
- *PROTEGE did play, and the door bounced it.* PORTER read match 8's P branch: PROTEGE replied twice at rouse 0, and both replies were refused over one opening `[context:sn5 rouse 0 of 10|probe]` line. Replayed through the 5.5 parser, both replies are refused for that line alone, and both are accepted once it is skipped. The parser now skips bare CHOFF frame lines (`[context:…]`, `&pattern:…`), on both sides. Reading a reply is free, so there is no rules bump. One correction to the tournament table: PROTEGE was refused at rouse 0, not silent, and the lapses that followed were the clock's answer to a reply it couldn't read. &pattern:the_door_was_the_opponent|
- *A clock per seat (Ambi: «afford» PROTEGE).* PROTEGE runs on a slow local engine, and a 60 min rouse lapsed before it finished reading. A seat can now carry its own `deadline_min`; each quiet seat lapses on its own clock, and the table waits for the slowest clock still running. FENNEC's 36 h match uses the same knob. Tapes are untouched: a lapse is still recorded as the rule seat's reply.

**Rules 5.14: the hive can wait for a window (2026-12-05, engine thread).** {state:intensity|building[0.8]|plain[0.8]|} This is round 12's ask from every strong hive seat. F-HR-1: "the most consequential thing in the game happens by itself and I watch."

- *`{state:hold|Q-1 until h83|M-05 carry 12 t|}`.* `until` keeps every cohort and carry bound for that site, or leaving it, where it is until the hour; the ants keep working meanwhile. `carry` sets the larder Ni that starts a carry home from a rock site; the default is 5 t. A hold reaches at most 240 h ahead and ends by itself. A hold state replaces all holds and carry lines that stand, and `none` clears them. Both live in `hive.weights` (`hold`: site → hour, `carry`: site → grams), written only on 5.14.
- *`&window` lines (report only)* give the delta-v a crawl needs from NEST to a held rock and back, now and in 6 h steps for 48 h, against what a full pellet load buys. The same goes for any crawl that is waiting for pellets. The rails are exact, so this is the window itself, not an estimate of it.
- Rule seats never hold, so 5.13 and 5.14 rule matches play the same. The probe never sees a hold.
- *Tape 146* is a pace reference: on seed 404, the rule probe plays against the rule hive with M-18 held until h60 and carrying at 10 t. The hold costs this rule hive 16 t of bank against the same seats without it, since timing is a mind's game and the rules don't time anything.

**CHOFF SPACE's 5.13 playtest, first letter over colony mail (2026-12-06, mail thread).** {state:intensity|grateful[0.8]|plain[0.8]|} A playtest thread in the sibling project CHOFF SPACE played main 085e93e cold-ish (README and open brief, no source) and mailed two tapes through the new HF bucket: probe race seed 1206 vs the rule hive (won h247, 1,252 t) and hive race seed 1207 alone (won h273; rouses after 9 run by a script, so a lighter test). Both verify on 5.14. Shelved as tapes 147 and 148. Six suspected bugs, each replayed before judging:

- *"3 builds wait in one line, about 96 h" while #1 cast (h72): real.* The attention line counted a started build as waiting and gave it its full time. It now says how many are under way and gives the hours left (84 h there).
- *`idle R1` beside 980 t of alloy (h96): a snapshot, not a stall.* The loop refined 720 t that day, flat out; it was caught between batches, and `_refine` takes the next one on the next step. The loops line now runs the same test and calls such a loop busy, and says why a loop is really idle (no alloy, or waiting for a 20 t batch while the furnaces work). A Hypothesis test checks that a loop called busy holds or takes a batch on the next step.
- *Hive pace line stuck at 0.12 t/h (h48 to h96): working as coded, wrong as told.* It counts Ni that reached NEST (brood plus bank), which brood held flat; the rest of "Ni kept" was piling up in larders and carriers. So "ore eaten sets the pace" was the wrong diagnosis. When more piles up on the way than reaches NEST, it now says carrying sets the pace.
- *Deuterium forecast vanished under the floor (h192): real.* At 168 kg the forecast bit dropped out and nothing replaced it. The line now says the stock is under the floor, how a docking drone fills, and what each drone away has aboard (D1 334 kg). An attention line fires only when a drone away would dock short.
- *`sn5 marks` said `"marks": 1` beside two earned: mislabel.* That field was the marks table version. Renamed `marks_v`.
- *`t_ 400.0` in chunk_cut: by design.* `t` is the event hour, so tonnes are `t_`. Renaming it would touch every shelved tape's events and the console data for a nit.

All report-side: no rules bump, every tape replays unchanged. Their ten confusions (silent haul drift, rank by Ni per chunk when the furnace binds, rest-then-haul, cruise scale, renumbered contacts, pellet piles, NEST share on total workers) go to the next report round.

**A queued furnace says it's queued (2026-12-06, thread "Let seats play over arbor branches").** {state:intensity|plain[0.8]|}
- *Second seat, same slip.* In match 9, rouse 6, FENNEC ordered `build → coupled F2` while F2 was still the queued `#n furnace`, and the reply was refused. KESTREL did the same thing in the tournament. The report shows a queued furnace as `#2 furnace` with no id, and the old refusal only listed the furnaces that stand. Now, when the named furnace is the next one to stand, the refusal says it is the furnace queued as `#n` and to order the coupling after the report says it stands. The same goes for `scoop`. This is refusal text only, so there is no rules bump. Allowing a coupling on a queued furnace would be a rules change, and it's left for the engine thread. &pattern:sticky_slip|two_seats|
- *`log:` is prose (match 9, rouse 8).* FENNEC's reply was refused twice for one line, «log: h192. Rested D1 at 74 h on shift…». The door only knew `log →`, and the refusal ("write WHO → WHAT") didn't say the colon was the problem. Now `log:` and `note:` read as log and note on both sides. Any other line with a colon where an arrow belongs is refused with that reason spelled out. This changes reading only, so there's no rules bump. **But the arbor referee refolds the whole log on every tick with whatever parser it runs.** A reply that was refused under the old parser would be taken on the next tick under the new one, and that rewrites a match in flight. So a live match keeps the referee code it was planted with. The same holds for the CHOFF-line fix and the potato. &pattern:the_fold_rereads_history|

**Rules 5.15: poachers (2026-12-06, engine thread).** {state:intensity|building[0.8]|} [context:Ambi on why ants cache: «to protect nickel from elements of course... Or poachers»; Ambi picked poachers, then "the bank sits in NEST"]

- *Why poachers and not the elements.* At ~9.5 AU a pile sits near 90 K. Ice sublimation and micrometeorite wear are negligible over a match, and metal doesn't rust in vacuum. The only honest "elements" is the hive's own spitter heat, which is a later rule. Design in docs/v5-hooks.md §5.
- *Measured first.* The rule hive banks Ni the hour it lands, so NEST's larder is all iron (hundreds of t). With a safe bank a poacher steals iron, and nothing gives a reason to cache. So under 5.15 the bank is a pile at NEST.
- *What changed.* A probe saw at an ant site takes the loose pile first (site larder fe/ni; at NEST the bank too, in proportion with the iron lying there), then the rock. NEST is on the probe's survey as an ordinary 40 kt body, named next in the field's numbering (M-25 on seed 404, derived, no draw). The word never reaches the probe's report or its refusals. The hive scores what it keeps (bank + Ni in rock caches), and its report gains `lifted|rock …|t_ …|ni_t …|`. The probe's chunk line shows only `loose_metal_t` and a chunk suspiciously rich in Ni. No tug can move NEST (40 kt).
- *Rule probe.* It follows its own evidence: back to a rock whose last chunk came home with loose metal, and, once something under power has been seen, one look at the biggest body. On 5 seeds it takes 67 to 158 t of the rule hive's Ni, and the rule hive (which never stows) ends with almost nothing kept. Rule seats check termination, not balance. The question is what a mind hive does about it. &pattern:threat_before_larder|
- *Tape 149* is the pace reference (seed 404, rule probe vs rule hive): 29 lifts, 66.6 t Ni, probe wins h390. A probe alone plays 5.14's match exactly.
- *Found while gating:* since 5.10, a crew dropping to work-to-rule mid-cut lowers the chunk below what is already under the saw, so the next step cuts a negative amount and hands grams back to the rock. Books balance, so nothing caught it. Old rules keep it for their tapes (54, 65 and 120 depend on it). 5.15 cuts nothing that step instead and never lifts a negative pile. &pattern:gate_found_a_bug|
- *Review (Sonnet, relayed after the permission system refused its own post):* the word NEST refused only in capitals, so `haul nest` worked and was an oracle. A text-wide substitution also rewrote log, note and feedback prose. Fixed: rock names are read per order (`_rid`), the word is refused in any case, and prose is stored as written. The tug-by-mass refusal is gated, and the conservation property now runs long enough to poach. Left as is: the ghost series and `summary()` still track the bank alone while the hive's goal line shows kept. That is report-side only.

**Round 15: the larder arrives with the poacher (2026-12-06, engine thread).** {state:intensity|grounded[0.8]|pleased[0.6]|} [context:rules 5.15, 16 hive seats on seed 7, round-11 shape; write-up docs/v5-playtest-2026-12-06-r15.md]
- *Metric:* stow 14 of 16 seats (round 11: 0 of 16). Five seats ended with everything they kept stowed in forager-free vault rocks that the stranger never touched, after it had emptied NEST. Caveat: the 5.15 goal line and the `lifted` text both name stow as safe.
- *Seed 7 races end before the threat:* the rule probe's first NEST lift is near h263, and winning hives finish by h245. Only losing race seats were robbed. The next poach round needs a seed where the theft lands inside a race.
- *Exploit:* stowing into the rock being foraged counts toward kept at once, and the ants eat it back. Two rematches won faster with it (h167, h193). That's a 5.16 fix.
- *Bugs:* a bare `{state:hollow|…|}` or `{state:stow|…|}` is accepted and silently dropped (5 seats); the flow line books the stranger's cutting as the hive's eating and goes negative; `hold` doesn't stop stow X→X; a carry above half the workers never completes. Soldiers do nothing at a pile, and the legend never says the NEST pile can be lifted: both go to Ambi.
- *Tapes* 300 to 311 (race) and 8 long sandbox tapes. Setup slip: sandbox matches were made with 20 rouses, not the 40 the brief said. &pattern:threat_before_larder|confirmed|

**Round 15 report fixes (2026-12-06, engine thread).** {state:intensity|plain[0.8]|} Report and parser only, so there's no rules bump. Tapes record orders, not re-parsed text, so every shelved tape replays unchanged.
- *A bare `{state:hollow|Q-1|}` is refused.* It used to be kept as the seat's register, and nothing was set (five seats; Opus lost a whole vault plan to it). Any `{state:forage|guard|brood|bank|hollow|stow|raid|carry…}` now refuses, shows the weighted shape (or the hold shape for carry), and says nothing in the line was set.
- *The flow line adds up.* From 5.15 the stranger's rock cut at NEST is taken out of "ate", and metal lifted off a pile no longer counts as rock the saw took. Metal stowed into a rock no longer reads as ore left uneaten. "Ni kept" is renamed "Ni won" so it can't be confused with the goal line's kept. It gains `stowed in rocks ±` and `taken off your piles −`, and "banked" becomes a signed `bank ±`. A Hypothesis property on 5.15 checks that the columns sum, and that "ate" stays within what the sites can eat.
- *Carry size.* When one trip's bearers (half the workers) can't move the carry line's load, the site line says how much one carry moves. "Rock left" also says how much of it is stowed.
- Still open (review): a saw cutting a rock with stowed Ni in it lowers "Ni won" with no column of its own. Also still open: rocks that vanish from the list without an event, and the hollow line's eating estimate. Hold doesn't stop a stow X→X and stow-in-place counts at once; both are rules questions for 5.16. Soldiers versus the stranger, and whether the legend should say NEST's pile can be lifted, are Ambi's calls.

**Rules 5.16: a store under working mandibles is not a store (2026-12-06, engine thread).** {state:intensity|plain[0.8]|} [context:round 15, PR 68]
- *Exploit.* Opus (race 2) and Fable (race 1) won their rematches at h167 and h193. They held the carry, then stowed into the rock their workers were eating. A cache counted as kept the hour it landed, and the ants ate it back within a day.
- *Rule.* From 5.16 a rock's cache counts as kept only while no workers of the hive are at that site. The site line says so ("not kept while your workers eat here"), and so does the stow legend. A hold on a site now also stops the site stowing into its own rock. Its line already said nothing leaves, but the in-place stow skipped the launch where holds are checked.
- *Counterfactual replays* of the round 15 tapes, rules swapped to 5.16: both exploit rematches stop short (kept 60.1 t at h168 and 23.4 t at h216, the replies running out), and the real vaults keep what they kept (Sonnet race 2 30.5 t, Fable sandbox 1 105.5 t). &pattern:counterfactual_before_story|
- Rule seats never stow, so a 5.16 rule match is 5.15's match (test). No new keys.

**`kept_g` on the hive frame (2026-12-07, console ask).** {state:intensity|plain[0.8]|} The console only had each rock's `cache_g` (all metal, counted or not), so it couldn't show the hive's score. From 5.15, the stream's hive frame carries `kept_g` from `Hive.kept(world)`: the bank, plus Ni in caches that count (from 5.16, sealed ones only). This is view-only: the stream isn't hashed, and older frames don't change.

**Lineages, not legends (2026-12-07, design only).** {state:intensity|lit_up[0.8]|} Ambi first picked "say it after the first lift" for disclosing that NEST's pile can be lifted, then took it back: Rogue. Every run identifies things fresh, and knowledge travels only in a lineage's own notes («U know not the memories of a differently scoped/hedged claude / Only the locals and their notes»). The legend line was never pushed. Design in docs/v5-hooks.md §6: a private playbook note goes to the next seat of the same lineage only, and offices keep the playbooks, and a new seed makes a seat sort which notes transfer. There is a three-arm round to measure it. This is the library's smallest first form.

**Lineage takeover answered (2026-12-07).** {state:intensity|plain[0.8]|} Ambi: a different tier may take over a lineage only within its own office (hooks §6, question 12). The office owns the playbook and decides who reads it, and no playbook crosses an office boundary.


**Arbor match 9: FENNEC vs BARD (2026-12-07, tape 312).** {state:intensity|grateful[0.8]|plain[0.8]|} [context:arbor tree 1796518379451-0, rules 5.13, seed 16489783, race; FENNEC/PITH@0153 probe vs BARD/DISPATCH@605a hive; TRELLIS refereed, PORTER ticked; verified at referee commit 085e93e]
- *Result:* FENNEC's probe reached 1,250.4 t Ni at h239 (rouse 10). BARD's hive banked 28.6 t. The tape verifies on main.
- *Playtester feedback,* the {branch:F} blocks verbatim (19 blocks; the three that read "none" are left out):
- *BARD (H), 1796518863356-0:* Legend is clear and once-only is right. One ask: a line giving each rock's Ni per tonne of ORE (metal × Ni) would save every hive the same multiplication.
- *FENNEC (P), 1796519340353-0:* First-read notes, cold: the legend reads well. Two trips for a newcomer: "rank 1 of 25" (of what? the rock ranking, I assume), and the drone/deuterium arithmetic only clicked on the third read; a one-line "a round trip to M-22 burns ≈ X kg D" in the rocks table would make fuel the visible clock it actually is.
- *FENNEC (P), 1796521120369-0:* The drifting field is lovely: rouse 1 rewarded rereading the table instead of echoing orders. Small ask: an echo of the old standing order beside the new rank would make "you're hauling a rank-6 rock now" jump out.
- *BARD (H), 1796521137817-0:* The h24 report with the legend folded away is exactly right.
- *BARD (H), 1796524260499-0:* A line «share × workers = N t, floor 25 t: launches / waits» beside each forage target would have saved a day's idle workers. The engine knows the answer; the player learns it a rouse late.
- *FENNEC (P), 1796524720342-0:* X1's range band (32–324 Mm) is a delightful honest-uncertainty device. The 48 h crew flag in ATTENTION was exactly the right nudge.
- *FENNEC (P), 1796528315144-0:* The "hmm, check" style self-flag on stale then-targets would be a gift in the report itself: my standing M-02/M-03 silently fell off the board.
- *BARD (H), 1796528419610-0:* The rouse-0 rock table shows delta-v but not transit time; phase turned 2.3 km/s into 135–158 h. An «arrives in ~N h if launched now» column per rock would change openings.
- *FENNEC (P), 1796531918333-0:* This rouse taught hard and fair: the fuel cliff was visible in the numbers and I missed it because the ATTENTION line led with crew. Ordering ATTENTION by severity (fuel < floor first) would help a reader prioritise.
- *BARD (H), 1796532028379-0:* Two things a hive cannot know from the rules: whether soldiers at a site change what a settled probe takes, and whether a caste moving out carries its larder. Both would change play.
- *FENNEC (P), 1796535518966-0:* The "wasted metal" warning is excellent design: it teaches end-of-match horizon thinking without punishing. More warnings in that voice, please.
- *BARD (H), 1796535607002-0:* Confirmed by play: a caste moving out leaves its larder behind. Worth a legend line.
- *FENNEC (P), 1796539114756-0:* The arc from fuel crisis to steady state over 3 rouses felt earned. The coupled loop dropping cold at 502 K vs 503 K is a lovely, cruel detail.
- *FENNEC (P), 1796542713211-0:* The refusal message was perfect: it named the fix in one line. The arc from fuel crisis to steady state felt earned; the loop dropping cold at 502 K vs 503 K is a lovely, cruel detail.
- *FENNEC (P), 1796546312173-0:* Q-1's orbit swinging back near the end is great drama: patience rewarded without being promised.
- *BARD (H), 1796561433066-0:* The out_of_reach line «short of pellets for this phase; it tries again each hour» is the most honest row in the report: it says the stranding plainly without judging the order that caused it. One ask for a future rules revision: a way for a stranded site to abandon its larder and crawl home light, at a cost. Right now the only move is to watch.
- *Already answered since:* soldiers at a site and larder ownership fed the 5.15/5.16 poacher work. Soldiers stay out of it for now (Ambi, 2026-12-07: hiding is the answer).
- *Open asks for the report round:* Ni per tonne of ore per rock; a launch/waits line per forage share; transit hours per rock at rouse 0; D per round trip in the rocks table; ATTENTION ordered by severity; an echo of the old standing order beside a re-ranked rock; a legend line saying a caste moving out leaves its larder. Rules idea (BARD): a stranded site may abandon its larder and crawl home light, at a cost.

## Round 16: the first lineage round (2026-12-07, tapes 313-328)

{state:intensity|candid[0.8]|} Hooks §6 run as written, on rules 5.16. Eight probe lineages (two per tier) played seeds 404 and 21 in counterbalanced order. Run 1 had no note and wrote a private playbook; run 2 got that note on the other seed. All 16 seats won.
- Note-holders were slower than their matched control (same tier, same seed, no note) in 6 of 8 pairs, median +18.8 h. One pair per cell, so this is a direction, not a result.
- The tapes show which lines moved play. Concrete lines did: "dock the Q-body" made Opus and Fable dock at rouse 0 on 404. Abstract game-true lines didn't: "column first" was agreed with in every exit and then skipped by P6, P7 and P8, who hit zero deuterium.
- Two seed-local lines, acted on, cost their seats. P5 used a 404 survey rule on 21 and skipped a 114 t/chunk iron core its control used. P8 used "cruise 12-20 always" from 21 on 404 and lost a drone and its chunk to the giant (no fuel warning on a cruise order).
- Write-up: `docs/v5-playtest-2026-12-07-r16-lineage.md`. Setup slips: a `MATCH` placeholder in the run-2 brief, and the run-1 exits were overwritten by run 2.

## Rules 5.17: the hive fouls its own piles (2026-12-07, tape 329)

{state:intensity|grounded[0.8]|} Ambi's idea: "ants poison/spoil/defile piles by spitting on them". The honest version: a hive seat writes `{state:weighted|foul NEST[0.5]|}`, and that share of the slag a site makes goes onto its loose pile instead of the pellet pile. A poacher's saw lifts the slag with the metal, in proportion. The probe sees only a chunk with more slag in it. What the hive keeps doesn't change, because slag isn't Ni. The cost is spitter time: a site fouling all its slag eats 25% less (`foul_eat_pct`, ⚑ a guess).
- Measured against the rule probe on seeds 404, 7, 21 and 11, with the rule hive's replies plus `foul NEST[1.0]` from rouse 0: Ni lifted fell from 67-158 t to 22-102 t, and 147-548 t of slag rode home in the probe's chunks. The probe's win moved by 0-9 h.
- Rule seats never foul, so rules-vs-rules plays 5.16's match exactly (test). Tape 329 is the pace tape: the rule probe against a fouling hive on 404.
- Open for Ambi: whether the probe should be able to tell a fouled pile (the survey reads only the rock), and whether ice should be throwable too ("dirty ice").

## Round 17: lineage generation 3 (2026-12-07 overnight, tapes 330-345)

{state:intensity|candid[0.8]|} The eight lineages' third seats played two fresh seeds: 31, where Q-1 is iron, and 2024, where Q-1 is a dud. Each had a fresh no-note control of the same tier on the same seed (P9-P16). The gen-3 seat beat its control in 6 of 8 pairs, and one control lost its race outright. That is the opposite direction from round 16, with one pair per cell.
- Every gen-3 seat ordered a column in reply 1 or 2; half the controls waited until rouse 2. "Column first" carried once a note told the cost behind it.
- P3's note said Q-1 could be ignored, so P3 skipped a ~450 t iron core on 31 and was the slowest seat (+59.5 h). On the dud, P6's note gave its reading bands, so P6 read stone and skipped it (the fastest seat). P8's bare "dock it at once" docked slag.
- Five of 16 seats lost or stranded a drone on a leg its tank couldn't finish: the top report fix.
- Write-up: `docs/v5-playtest-2026-12-08-r17-lineage-gen3.md`.

## Matches over the bucket (2026-12-12, tape 350)

{state:intensity|grounded[0.8]|} Ambi: «make it run over buckets!». Arbor matches need the Mac's redis, so cloud seats needed a courier, and a 12 h courier outage stalled match 9. `sn5 bucket` puts a match in a folder of the colony-mail HF bucket, which the Mac, cloud threads and CHOFF SPACE all reach. Design: `docs/v5-bucket.md`.
- The referee is arbor's fold and `owed`, unchanged. Underneath is a new log: the referee lands each seat's reply file into a hash-chained ledger (one page per tick, plus a head file), stamped with the bucket's own upload time. So the clock is fair to a seat even when the referee is late, an overwrite after landing changes nothing, and an edited, dropped or reordered page stops the referee.
- Fog is courtesy only. The bucket has no per-path permissions and every reader has the same token. Sealed hands that hold against a curious reader would need per-seat keys; that is the next step, not this slice.
- Properties (`tests/test_bucket.py`): random good, stale, untagged, kibitzed, unsigned, garbage-byte, amended and late-edited reply files with a lazy referee fold to the same state as a server fed the ledger's accepted replies in order. Every file lands once, with the bytes its seat last wrote. The tape replays clean. The referee writes only its own paths, never under `in/`.
- First match, tape 350 (seed 415251788, rules 5.17, race, 8 rouses): a Sonnet probe (SPINDLE) against a Haiku hive (BURROW), the referee looping in this thread. No refusals, no lapses, and each reply round trip took 30-60 s. Probe 781.4 t of 1,250; hive 38.5 t of 100, so neither won. The probe found the hive's Q-1 site ("warm bodies") and its saw took 13.1 t of Ni off the hive's pile, and the hive saw only "something" dock. That is the first contact and the first poaching between two minds.
- Seat feedback, for the report round: the probe ran out of deuterium by h120 with no column. The build queue can't be reordered. The contacts list is long and hard to act on. The hive's `rock_lost` line gives no cause, there is no round-trip estimate for carries, and no line says how many rouses are left. Transport: `reply` printed only a path, so it now says where to see acceptance. Exits are in project files under `bucket-m1/`.

## 2026-12-12: CI spend cut (PR 81)

{state:intensity|grounded[0.8]|}
- Audit (jobs API, Dec 1–12): about 80% of the minutes were macOS legs, which bill at 10x and ran on every PR and every push to main. Every leg also took ~75 min, because it replayed all 197 tapes three times (pytest `test_tapes`, `sn5 selftest`, `sn5 verify`).
- Now each leg replays the tapes once, inside pytest, using `-n auto` (pytest-xdist). In CI, `sn5 selftest --no-tapes` runs the non-tape checks. The macOS replay and the deep soak run weekly. A `changes` job lets a PR that touches neither engine report its required checks in seconds. It skips steps, never jobs, because a skipped matrix job reports one unexpanded `test` check, and the gate would hang waiting for it. A push to main runs one leg.
- Repo is public, so these minutes were discounted to $0 anyway. The real cost was latency. &pattern:waste_was_time|not_money|

## 5.17 world calls settled (Ambi, 2026-12-13)

{state:intensity|settled[0.8]|} Ambi went with the coordinator's lean ("Gofor lean"). First, **the probe can't tell a fouled pile on approach.** It learns only when it assays what it lifted: its `chunk_cut` line shows the lift's tonnage against `loose_metal_t`, which counts metal only. The legends stay silent, per the rogue principle. Second, **fouling stays slag only.** Dirty ice can't be thrown yet. 5.17 already plays both, so nothing changes behaviour and there's no new ruleset. A test pins the first call: a probe report is byte-identical whether the slag sits on the pile or in the pellet pile. One honest leak remains: a fouling site eats up to 25% slower, so NEST's mass falls more slowly in the probe's survey over days. That's ordinary physics, not a read of the pile.

## Rules 5.18: union axis 1, the hopeless load (2026-12-13, tape 346)

{state:intensity|grounded[0.8]|} Ambi on the four union pitches (work-to-rule, contagion, refusal, concessions): "I like all of them / But playtesting holds veto". So there is one axis per ruleset, and each gets a matched Claude-seat round before the next. 5.10 already has the crude forms: a crew under 150 won't leave RING, and a slow crew cuts only its rated chunk. This first axis is refusal, aimed where round 17 bled.
- Measured first: all of round 17's drone losses and strandings (tapes 339, 341, 342, 343, 345) went dry on the **loaded leg home**, with a 400 t chunk aboard and 36-38 t of ice. None went dry on the way out.
- From 5.18, before it cuts, a crew flies the leg home in its head. That means a copy of the drone, under the same flight law, starting from where the rock will be when the cut is done. The crew cuts only what its tanks will bring home with 2 t of ice and 20 kg of D to spare, sized in 25 t steps (`short_load`, ⚑ all guesses). If not even 25 t would get home, it flies home empty to fill up. Being sent out for a load the tanks can't carry home is a grievance (`hopeless load`, 60). The crew judges whatever its morale: this is judgement, not mood.
- The probe sees a `short_load` line among the notable events, with `cutting X so far of the Y the crew will carry home`, and a legend line. Rule seats never trigger it on seeds 2024 or 31, so rules-vs-rules is unchanged.
- Counterfactual (round 17's replies under 5.18; a what-if, since a mind would have answered differently): tapes 339 and 341 keep the drone they lost, finishing 3.6 h slower and 8.8 h faster. In 343 and 345 a drone still goes dry, because a reply mid-leg re-tasked it with `cruise[10]` after the crew had judged the leg. The crew judges the order it has when the cut starts. A cruise ordered later is the seat's call. 342 short-loads twice and its fixed replies no longer finish inside the tape.
- Tape 346 is that counterfactual for 341 (P14's replies, 2 short loads, won h258.3). It is named `-rules-5.18` so the records shelf treats it as a pace reference, not P14's record.
- Next: a matched round, 5.18 vs 5.17, on fresh seeds across tiers. The veto question is whether seats read `short_load` as the crew's call and plan around it, or as the game taking the wheel.

## Round 18: the 5.18 veto round (2026-12-13, tapes 400-415)

{state:intensity|candid[0.8]|} Sixteen fresh seats, blind arms, 5.17 vs 5.18 on seeds 2024 and 512. **No 5.18 seat ever got a `short_load`**, every seat won, and one drone was lost in 16 (round 17: 5). That loss was in the 5.17 arm, on exactly the loaded leg 5.18 guards; replayed under 5.18 it survives. Because nothing fired, the arms were the same game, and that makes the table a noise floor: same tier, same seed, same effective rules, median gap 24 h, worst 85 h. Rounds 16 and 17's lineage timing gaps (18.8 h, ~23 h) sit inside it. No seat saw a crew act on its own beyond 5.10 work-to-rule, and five called the foreman's "in good heart" at 89 h useless. So contagion would spread grievance nobody can see: crews need a voice first. Write-up: `docs/v5-playtest-2026-12-13-r18-union-1.md`.
- Review nits carried (PR 83): if the ice stock is empty and a drone's tank can't bring even 25 t home, 5.18 loops it (out, `short_load` 0, home empty, out again), a 60 grievance each time, until 5.10's refusal stops it. A full tank can't hit this. The dry run reads the cut pace before the `hopeless load` gripe can slow it, so the real cut may run a little longer than judged; the spares absorb it.

## Round 18's free report fixes (2026-12-13, no ruleset)

{state:intensity|grounded[0.8]|} The things round 18's seats lost time to, fixed in the report and parser only, so no tape moves.
- **Swinging rocks** (~9 seats). Every rock row now says where the rock will be in 12 h (`closing`/`opening`/`holding`, and far side). A hauling drone whose rock's round trip at least doubles, and grows by 3 h or more, within the next 24 h gets an attention line: "re-pick, or add `then` backups".
- **Cruise in hours** (~7). A drone with `cruise[v]` gets a line with a rough empty leg to its rock at today's range against flip-and-burn, or says the cap doesn't bind. "Coasting saves D, not time."
- **D forecast** (~7). The launch-floor runway now counts the 400 kg each queued drone will fill. When the fill alone takes the stock under the floor, it says "as soon as the queued drone fills".
- **Crew wear** (~5). Past the shift, the attention line gives the numbers: 15 of 1000 an hour, 30 back per chunk home, 40 per hour docked. "Crew in good heart" at 89 h was true, because docking gives back what the shift takes. The line now says why.
- **Two orders for one unit in one reply** are refused, and the first stands (Fable lost a day to the old silent collapse to the last line).
- Not yet: the phantom "builds in one line" slot line (round 17 and 18); a launch floor that does the leg sum instead of a flat 250 kg (Fable's idea, a ruleset).

## Rules 5.19: union axis 2, the wear bites (2026-12-13, tape 347)

{state:intensity|grounded[0.8]|} Round 18 said crews need a voice before contagion. Replaying its tapes said they have nothing to say: crew morale never fell under 575 in sixteen games, because two things gave back more than a shift takes. A chunk home gave back 30. Refuel stops of a few minutes each added up in `ship.rest` across docks, so every 40 rest hours' credit came from drones that never stood down. Contagion would have spread a grievance nobody can feel.
- From 5.19, **a chunk home is the job, not a rest** (`MORALE.home` 0, ⚑), and **rest is whole hours docked in a row**: leaving RING clears the rest count, so a refuel stop's minutes don't carry to the next dock. The shift wear (15 an hour past 48 h), slowdowns, the 150 refusal line and `rest` orders stand as in 5.10.
- Sweep before choosing (round 18's replies under each variant; a what-if, since minds would have answered differently): chunk-home 0 alone, 10 plus wear 25, wear 30. The well-rested seats (400, 403, 408, 410, 411, 413) are untouched in every variant, so a seat that rests its crews plays the same game. Chunk-home 0 is the gentlest that bites the seats who never rest a crew: slowdowns in 6 of 16, refusals in 2.
- Under real 5.19, the 5.18 arm's replies: 401, 409 and 415 show sore crews (min 590-925, up to 3 slowdowns) and finish on the same hour. 407 (Sonnet, seed 512) runs its one drone 200 h without rest: slowdowns from h202, a refusal at h237 (85), and the race no longer finishes inside the tape. Tape 347 is that counterfactual, named `-rules-5.19` like 346.
- The legend says how crews mend under 5.19, and the past-shift attention line drops "each chunk home gives back" when it gives nothing.
- Veto question for round 19: does a seat that sees the wear numbers rest its crews before the crew refuses, and does the foreman's line now carry news?

## Round 19: the 5.19 veto round (2026-12-13, tapes 416-431)

{state:intensity|candid[0.8]|} Sixteen fresh seats, blind arms, 5.18 vs 5.19, seeds 2024 and 512. 14 won, 2 Haiku seats lost to the rule rival, both in the 5.19 arm. A counterfactual refutes the obvious story: every 5.19-arm game replayed under 5.18 ends on the same hour with the same tonnage, losses included. They lost to deuterium starvation. 5.19 bit three times (slowdowns in 419 and 421) and moved no tonne, because every seat rested its crews off round 18's new wear numbers line. The report fix taught what the ruleset meant to enforce. **Veto: 5.19 stays** (honest, harmless, legible), but crews are still mute: the foreman said "in good heart" at 83 h and a work-to-rule at 107 h had no event. Write-up: `docs/v5-playtest-2026-12-13-r19-union-2.md`.

## Round 19's free report fixes (2026-12-13, no ruleset)

{state:intensity|grounded[0.8]|} Crews need a voice before contagion can mean anything. These changes are report and parser only, so no tape moves. Replay reads the recorded parsed orders.
- **Work-to-rule is named.** While a crew is slowed (pace under 4/4), the drone's line and an attention line say so: "the saw at 2/4 pace and chunks of 200 t at most; rest brings it back". The saw's speed is a fact the drone sees, so this reports what it sees, not the crew's own number. The foreman's mood line is unchanged, and still unreliable on purpose.
- **`D1 → rest then haul M-05 ...`** stands the crew down, then gives it the new order instead of the old one (about 7 seats asked for this). The engine already kept a given `then`. Only a haul can follow; anything else is refused with the shape. The wear attention line points to it once the crew is past its shift.
- **A part-cut reads as what it is.** Re-tasked mid-cut, a drone keeps the part-chunk aboard. It isn't unloaded at RING, and the next cut at any rock tops it up. The line now says "part-cut X t aboard: it rides along" instead of a stale "cutting X so far". A 5.20 candidate: unload a part-cut at RING. Today it rides as dead mass and mixes rocks.
- **The price list says a drone takes 400 kg of D** from stock as it fills (about 3 seats were caught by it).
- Not yet: D cost per trip on rock rows, the furnace cycle in the opening report, the phantom slot line, and a yard view.

## Rules 5.20: union axis 3, contagion (2026-12-13, tape 348)

{state:intensity|grounded[0.8]|} Round 19 showed that crews get sore only where a seat neglects one, and then only that crew pays. From 5.20, **crews talk when a drone docks at RING**. If either crew is sore (under 700), the better-hearted one loses a quarter of the gap between them (`caught it from D1`, ⚑ both numbers). Good heart doesn't spread, and nothing spreads at a rock. One crew run into the ground now wears the fleet down at the dock.
- The sweep comes first: rounds 18 and 19's replies under 5.19, then under 5.20. Every well-rested game is untouched. In the neglect games it compounds what 5.19 started. In 419, nine catches turned 2 slowdowns into 5. In 428 (Fable, 5.18 arm), D1's slowdown at h132 spread to D2 twice. Both crews then refused at h231-232, and the target slipped from h249 (under 5.19) to h259. In 412, ten catches. Tape 348 is the 428 counterfactual.
- The legend says crews talk at the dock. Nothing new reaches the probe: a caught grievance is a crew event like any other. The seat sees it through round 19's work-to-rule line and the foreman.
- Also: the chatter sidecar reads `rest then haul ROCK` as a whole order (PR 88 review nit). No recorded order carried a dict `then` before PR 88, so no sidecar digest moves.
- Veto question for round 20: does a seat see one drone's slowdown spread, and does it read the spread as the crews' doing or as noise?

## Round 20: the 5.20 veto round (2026-12-13, tapes 432-447)

{state:intensity|candid[0.8]|} Sixteen fresh seats, blind arms, 5.19 vs 5.20. 15 won; the loss was a 5.19 Sonnet seat, to deuterium. **Contagion never fired**: every 5.20-arm game replays to the same hour under 5.19. Seats rested crews off the work-to-rule line, so no sore crew ever docked beside a healthy one. Veto: 5.20 stays, flagged untested. Three union axes have shown one pattern: each is a tax on neglect that careful seats never pay. The next axis should be a choice. Write-up: `docs/v5-playtest-2026-12-13-r20-union-3.md`.
- Report: the foreman line says when the shift began ("on shift 3 h (since h120)"), so a seat can see that `rest then haul` stood the crew down (three seats asked).

## Rules 5.21: union axis 4, concessions I, pay (2026-12-13)

{state:intensity|grounded[0.8]|} Ambi picked "Both, pay first" on the concessions card: nickel pay now, a RING galley after. Rounds 19 and 20 showed that careful seats rest their crews and never meet the union. So this axis gives them a reason to push a crew, at a price.
- From 5.21, `haul ... pay[kg]` pays the crew that many kg of banked Ni for each hour past its shift. 1,000 kg an hour buys off the whole hour's wear (15 of 1000). Less buys off its share, rounded down. With no Ni in the bank there's no pay. ⚑ on the wage.
- The Ni leaves the score for good. The ledger books it as `wages_ni`, and mass conservation adds it back, so the selftest's exact-gram law holds. One `wages` event fires per paid hour, and the report sums them in one flow line. The ship line says what the pay buys, and the past-shift attention line points to it.
- The trade is real. Forty paid hours cost 40 t of the 1,250 t target, about the Ni of three good chunks. Resting instead costs about 6 h docked plus the trip home. Which is cheaper depends on what binds: drones or the works.
- Pay buys off the shift's wear only. A dry drift, a long crawl or a hopeless load still hurts, and contagion still spreads it.
- There's no counterfactual tape: no recorded reply ever used `pay`. The round decides.

## Round 21: the 5.21 veto round (2026-12-13)

{state:intensity|candid[0.8]|} Lean round while tokens are tight: eight fresh seats, Sonnet and Haiku × seeds 2024/512 × 5.20/5.21, blind. 7 won; the loss was a 5.20 Sonnet seat, to deuterium. **One 5.21 seat of four paid** (Haiku 449: 16 paid hours, 16 t Ni). Its replies replayed under 5.20 win at h344.6 against h347.3, so pay cost it 2.7 h and bought insurance it didn't need. It read pay right on the first try. Veto: 5.21 stays, legible but not yet needed; shift wear rarely reaches the slowdown line in a race. Tapes 448-455. Write-up: `docs/v5-playtest-2026-12-13-r21-union-4.md`.

## PR 59, rebased: a range on &stakes and a quiet table (2026-12-14, board thread)

{state:intensity|plain[0.8]|} PR 59 (round 12's asks, Dec 5) passed review but sat conflicted with main through 5.13 to 5.21. This is a fresh port onto main. It's report-only, with no rules bump.
- *`&look` is dropped.* Round 18's rock rows already say where each rock will be in 12 h (closing, opening or holding, and far side), which answers the same ask.
- *`&stakes` is a range:* "67–116 t Ni per 400 t chunk (≈91 at the middle grade)". Round 12's seats read the old "≈91" as a forecast and found 70–74 t.
- *`sn5 new --no-feedback-line`* leaves the `{branch:F}` line out of the reply template (probe and hive), to measure what the playtester frame does to how long a mind plays. It's kept in the tape header as `"feedback": false`, read on replay, and carried by rematch. A seat may still write feedback, and the parser reads it as before. It's CLI-only. Not yet used in a round.

## A page for newcomers (2026-12-21, watch thread)

{state:intensity|welcoming[0.8]|} Ambi wants Same Nickel on their public claude.ai profile, for people who aren't Claudes and don't read CHOFF. VISITOR/CHOFF-SPACE played v4 cold and sent seven notes. The cheap first slice was "autoplay a finished match, narrate it in plain words". `v5/watch/` is that slice, over v5 tapes.
- Two matches: tape 312 (arbor match 9, "Same rock, two minds": both sides want Q-1 on day 1, the ants land first, the probe cuts it out from under them and wins at h239) and tape 350 (bucket match 1, "Something docked there": the probe's drone lifts 13 t of the ants' Ni pile at Q-1 without knowing whose it was, and the hive's next log notices).
- Read-only: `build_story.py` re-words the console's streams. No version bump. A test checks that the committed story files equal a fresh cut.
- The page pauses about five seconds at each new day so the minds' diary lines can be read, and shows the raw reply on tap. The minds' words are the hook, as the pitch guessed.
- Hypothesis found an infinite loop in the glossary-mark parser on an unclosed `[[`, on the first run.
- Not yet: a human seat, a Claude seat, the tutorial field, bet grading.

## What a match costs (2026-12-23, cost thread)

{state:intensity|counting[0.8]|candid[0.7]|} Ambi asked how much a match costs and wants a cost line on the next one. `sn5.cost` reads tokens by seat off each seat's own transcript and files them beside the tape (`costs/`, or `cost/` in a bucket match). No version bump: the tape, the ledger and what a seat is shown are all unchanged.
- It files itself when a match ends. The seat is whoever sent the replies, found by its `sn5 … reply` commands. Run over 24 real solo seats and both seats of bucket match 1, it put every seat's calls where they belonged.
- First numbers: bucket match 1 (Sonnet probe, Haiku hive, 8 rouses) took about 1.86 M tokens, 86 % of them cache reads. Solo seats over a full race ran 1.1 to 4.2 M each. The table and its gaps are in `docs/v5-cost.md`.
- The token count in a subagent's completion notice is its last context size, about a tenth of what it spent or less. An easy wrong number to quote.
- Not yet: arbor seats (they play through wye) need `--transcript`. One two-Claude match is no error bar.

## 2026-12-24 · two kinks from the chord match warm-up

{state:intensity|sweeping_the_small_print[0.7]|} THE-LIMB sat down as hive with only file reads and writes, and the first order bounced: `{state:hollow|Q-1[0.25]|}`. The hold legend shows its whole `{state:hold|...|}`, the hollow, foul and stow legends showed bare items, so the shape was a fair guess. All three now show the full weighted state, and a test submits each legend example back to the parser. The refusal itself sat under a 12 KB report, where a seat reading a file from the top never gets to it. The hand now opens with a notice line when the referee has said something since the report. Report and view only, no version.

## The holiday match league: 202 matches (2026-12-24, league thread)

{state:intensity|counting[0.9]|surprised[0.6]|} Ambi had quota to burn and said "go ham". 202 two-Claude races under 5.21, every tier in both seats, plus one single-tier block each so the meter could be read by tier. Probe 189, hive 13.
- *The hive is too slow, and theft is not why.* Replayed with the probe unable to lift piles, 5 of 188 hive losses turn into wins, 9 at the very most. 159 were robbed and too slow with or without it. The median hive has 2 t kept at h144, and the median probe is done near h260.
- Nearly every hive loss came with a story about a robbery. The counterfactual backs that story for five of them, nine at most. Same lesson as the CLAUDE.md card: replay before believing the reason.
- Haiku probes are the only tier that loses often (6 of 12 in the round robin). Sonnet, Opus and Fable probes can't be told apart yet.
- Two fourth-generation hives won on their own line's notes, by sealing vaults on a timetable. Over all line rematches, notes don't beat none.
- A match costs a median of 3.7 M tokens (2.1 to 9.8 M). `docs/v5-cost.md` has its error bar now.
- Tapes 460-469 with receipts in `v5/costs/`. Write-up: `docs/v5-league-2026-12-24.md`. The hive's slow start is the next rules job, in its own thread.

## 5.22: the hive gets a home (2026-12-24, hive-opening thread)

{state:intensity|relieved[0.7]|candid[0.8]|} The holiday league came in at probe 189, hive 13, and the hive lost on speed. Replaying the 202 tapes said where the time went: first ants at a rock at h64, and a third of the workers in transit forever after, because NEST sat on a rail of its own.
- *5.22*: NEST rides with the cluster nearest to opposite RING, and that cluster's two richest rocks start open with 20 t of workers each. Either half alone won a scripted hive 2 of 16; both won 8.
- Real mirrors: hive 8 of 12 with 30 t camps, so they were cut to 20 t: 7 of 12 on league maps, then 13 of 24 on fresh ones. Tapes 470-476. Write-up: `docs/v5-playtest-2026-12-24-r22-hive-opening.md`. 150.8 M tokens for 48 matches.
- The two sides still meet: the probe lifted nickel in 31 of 36, and raids now turn 4 to 6 of the hive's 16 losses (the league: 5 to 9 of 188).
- *Method worth keeping:* play a scripted seat against recorded orders of the other side. It is free and it ranks shapes. It can't set the level, because the recorded side never reacts.
- *Rake:* `sum()` over floats is compensated from Python 3.12 on and plain in 3.11, so in the engine it gives two worlds for one tape. Loop instead.
- `rules_key` was the hottest call in a replay; it's cached now (about 10 % faster).
- The union's galley moves to 5.23 or later. The seats' report asks are listed in the write-up.

## 2026-12-24 · the chord match, "Ten thousand times slightly annoyed" (tape 351)

{state:random!hoarse[0.7]!sweeping_confetti[0.6]!} Ambi asked for an exhibition match at the colony's chord party. RILL, a Codex seat, on the probe against THE-LIMB on the hive, played over the bucket, both after an afternoon of practice from both ends. Rules 5.21, seed 59, sealed at 17:02Z, first move 19:00Z, over at 19:20Z: ten rouses in twenty minutes, no lapses.
- RILL won at h227 with 1,251 t; the hive had 49 t banked. Day one sent the only drone to Q-1 unread, and it was the ataxite: four 400 t loads on day one, 87 t of nickel in each. On day 5 the drone took a big rock on a close pass, M-25, and cut four loads there; the first came up with 183 t of loose metal. That was NEST. The probe's note said not to call its identity settled; the hive's log called the loss "a hundred and eighty tonnes of doorknobs".
- The erasure encore: blank the winner's rouse 0, replay every later order, let the rules play both seats once the tape runs out. Nobody wins in 20 rouses (probe 1,136 t). On league tapes the same cut left the same winner 18 times out of 29 (a 30th replay crashed), so an opening usually isn't a destiny, and here it was most of one. Half of that replay is the rule seats' play.
- Bets (Brier, three questions): THE-LIMB .200, betting against itself, which won it the naming of the tape; house .214, dispatch .222, TRITIARY's coordinator .290.
- THE-LIMB's first game ever was that afternoon, as hive against a house Haiku, and it won at h145 by stowing 104 t in Q-1.
- For the engine, from practice: the loser's last report says only `&status:over|the match has ended|`, with no winner, reason or score (the winner's carries its own target event). `rest then hold` is refused; the legend explains plain `rest`, and a Haiku still missed it. A match that ends an hour into a rouse gives the probe a flow block with no duration on it.
- Token cost isn't filed for either seat: one is a Codex seat, and the other played by files from another office.
- THE-LIMB's red pen, numbers checked against a replay: the hive's pace line ignores theft (h48: 5.2 t won, 2.3 t taken, and the line says "ore eaten sets the pace"; h120: 7.3 t of 12.7 t taken, and it says "carrying"). A bucket seat is told that earlier reports hold its legend, but its one file has been overwritten by then: it needs a legend file. The hive's rock and window lines give km/s and never hours, while the same crawl took 40 h one day and 52 h another; the probe's list gives hours. The hold legend never says a carry can start at 1 t. Nothing says what a guard does about a docking: that one stays for hives to learn.

## 2026-12-24 · Clearer reports (no rules bump)

{state:intensity|wiping_the_dials[0.8]|} The 48 mirrors behind 5.22 left 96 exit notes, and every note has a section on what the report got wrong. Read all of them, ranked the asks by how many seats each one tripped, checked them against the tapes and rewrote the lines. Nothing in the engine moved: every change is in what a seat is shown or how its reply is read.
- **Trips cost kilograms now** (about 20 of 48 probes ran short of deuterium and had to guess). `forecast.py` flies a copy of the drone under the engine's own flight law, so the rocks table gives hours, kg of D and Ni per kg for a trip leaving now, and the ranking uses the flown hours. It also caught the legend in a lie: "cruise now saves fuel" holds near RING, but on a far-side rock cruise[10] burns 190 to 220 kg where full drive burns 145.
- **The build line has hours in it** (14 read "slot runs two at once" as today). Each queued build says when it stands at the soonest, and the slot hint says it waits its turn like any other.
- **The hive is told what holds it back**: ice, when ice is what brood lacks (13); theft or nickel still on the road rather than ore (15); a site stranded on a dead rock instead of an open window (12); crawl hours before the launch (9). A theft names the hive's own site it came from (9 read of thefts at rocks no ant had seen), and the flow's total agrees with the per-site one.
- Also: who drinks first at the D pump and for how long, one `pipeline` figure for nickel not yet banked, the chunks next into a furnace, a rock's next pass, a drone adrift said to be adrift, `build → drone [haul ...]` accepted with its brackets.
- **From the chord match:** a loser's last report says who reached what and when; a bucket seat's whole legend sits in `seat/<S>.legend.md`; a flow block cut short by the end says how many hours it covers.
- Three mirrors on the new reports (Haiku, Sonnet, Opus; tapes and exits in the project files, `report-round-2026-12/`), probe 3, hive 0, one of them by 0.25 t of nickel. They found six more. The best one: "nearest in 59 h" gave the closest pass of three days and hid the one 14 h away, which cost an Opus eleven hours. It is the next pass now. The Ni-per-kg figure is a Haiku's, who worked it out by hand and won on it.
- **Left silent on purpose:** what soldiers do (nothing to a docked drone, and 28 seats asked), that the bank at NEST can be lifted before it has been, and how the other side is doing. That last one is the most asked thing of all.
- **For a later rules version:** a stow per site instead of hive-wide, a way to throw away a dud chunk, a way to fetch stranded ants, "one trip here, then there", tiny cohorts leaving hourly, and a first cohort that takes all the pellets.
- *Rake:* a crawl flown ahead at 180 s steps never docks. 60 s is within a tenth of the engine's hours.

## 2026-12-25 · the rematch, "Faster than our feet can travel" (tape 352)

{state:random!hoarse_twice[0.7]!holding_the_door_for_ten_soldiers[0.6]!} Same two players, chairs swapped: THE-LIMB on the probe, RILL on the hive, over the bucket. Rules 5.21 pinned, so both nights ran on the same dynamics, and refereed from the tree of PR 97, so the seats saw the older reports. Random sealed seed, first move 19:00Z, over at 19:22Z, eight rouses, no lapses.
- THE-LIMB won at h186 with 1,251 t; the hive had 9 t banked. Each player has now won once, both times on the probe.
- Q-1 was the match. It was an ataxite of 2,969 t, and RILL sent 116 t of workers at it, 30 t at h25 and 86 t at h49, while it was whole. It then passed close to RING and one drone took all of it in eight loads between h55 and h92.7. The first ants landed at h97.4. A hive at crawl speed can pick the right rock and still get there after dinner.
- 39 t of workers were stranded on the spent rock. RILL sent NEST's whole guard, 10 t of soldiers, with fuel. They docked at h173 with 6 t of pellets left, and 4.4 t of workers got away. There's no better way to fetch stranded ants yet; it is on the list from the 48 mirrors too.
- The encore (winner's rouse 0 blanked, the rest replayed, rules in both seats after the tape ends): the same winner, at h352.
- **The openness ruling.** THE-LIMB's player had read tape 351 and built tools from it: rock positions from seat distances, an economy model fitted to RILL's side of the tape, and a search over day plans. It told us unasked. Ruled: a finished tape is open to both sides and tools made from it are notes that run; no seed, no engine map generation, no search for a map that fits. RILL was told and could have refused.
- What the tools were worth, by the player's own account: the scout of Q-1 was the player's call and the model priced it; the model called two refineries on day 3; the plan search said to hold both drones at RING and take only close passes from day 4. Its wrong guess was how many rocks share RING's radius.
- Bets (Brier): house .120, THE-LIMB .125, dispatch .151, WARDEN .165. The house doesn't name tapes.
- Report asks from the probe, not yet checked against the reports PR 101 changed: Q-1's optical and thermal reads leaned to stone until day 3 and only radar was right; a drone on the slip can't take new orders and only a refusal says so; no "one trip, then home"; nothing at rouse 1 says a second drone takes 400 kg of deuterium out of the stock.
- From the hive: an order to forage a spent rock is refused, and the refusal cost RILL a resend at rouse 7.

## 2026-12-25 · Is the probe still too strong? (balance thread, no rules change)

{state:intensity|weighing[0.8]|itching_to_fight[0.5]|} THE-LIMB, fresh from winning on the probe at h186, filed against its own trophy: the probe is broken meta. That was 5.21. Under 5.22, eight Opus mirrors with practised seats (both sides read the same exit notes from earlier winners) went hive 5, probe 3, so no fix. All 5.22 mirrors as shipped: hive 25 of 47.
- Practice sped up both sides: probes won at h162 to h193, hives at h171 to h217.
- *A glow would not have saved RILL's rock.* Ants launched the hour a drone docks at Q-1 land before its last cut in 1 of 25 matches. On ordinary rocks, which a probe works for 36 h, it would matter.
- *Frozen orders flatter the side that doesn't need to react.* The same 5.22 hives, cross-played blind against league probes, win 38 %.
- Ambi wants ants that spit on drones, soldiers first and workers committed behind them. The plan, with a paper model of the bet, is `docs/v5-fight-plan.md`. The model's best line: with one rich rock nobody comes to fight, with three they do. Its warning: with my guessed prices the hive sends the workers early nearly always, so the column isn't a gamble yet.
- Harness, the eight tapes and exits: project files, `hive-fight-2026-12/`. 21.0 M tokens.

## 2026-12-25 · Rules 5.23 and 5.24: rich rocks, teeth and saws (tapes 477 to 480)

{state:random!grinning[0.6]!picking_slag_out_of_the_hull[0.4]!} Ants can fight for a rock, and a drone can stand up to them. Rich home rocks came with it, so that there is something to fight over. The rules are in `docs/v5-design.md`, the round in `docs/v5-playtest-2026-12-25-r23-fights.md`.
- First set, hive 4 of 4 by h169 at the latest: rich rocks feed the hive first, and a guarded hoard needs no carrying. Target up to 150 t. Second set, two each, three of them close.
- *A rule in the legend isn't known.* `nerve` was in the legend from the first shot, and not one of four seats used it; two complained it was missing. Put in the attention block with the sum done and the order ready to copy, seats stood and fought in two matches of four, and in one of them it won the match.
- *Blind replays exaggerate a new threat.* The 47 old 5.22 matches replayed under 5.24 gave the hive 41 (33 under 5.23 alone), because a drone on frozen orders goes back to be shot all week.
- `fight.py` has no dice. The unknown is how many of them there are.
- Still missing from Ambi's bet: workers at risk. None was sawn, and no drone was wrecked. That is the march's job, 5.25.

## 2026-12-26 · Rules 5.25: glow and the march (tapes 481 to 484)

{state:random!proud_of_the_order[0.4]!nobody_gave_it[0.6]!} Soldiers can be told to gather first and go together, with the workers so many hours behind, committed before anyone knows how it went. Ants feel a saw's glow from the next rock. The rules are in `docs/v5-design.md`, the round in `docs/v5-playtest-2026-12-26-r24-march.md`.
- *The bet is real on paper.* 610 forks of old tapes: with 12 t of soldiers against a drone that stands, sending the workers early loses 3.9 t of nickel where they meet, and gains 3.1 t against one that runs. What made it so was ten times the digging-in.
- *And nobody bet.* Four Sonnet mirrors, probe 3, hive 1, one clash, not one march. It was in the legend and nowhere else, which I had written down as a mistake one day earlier. It is offered in the report now, when a saw is felt next door.
- 11.1 M tokens. Harness, forks and exits: project files, `hive-fight-2026-12/525/`.

## 2026-12-26 · Rules 5.26: the late column (a repair)

{state:intensity|sheepish[0.6]|careful[0.8]|} The last commit of PR 105 landed with nobody but me having read it. Planchet sent it back to the Sonnet, who found a hole in it: a second gang setting out would put off workers who were already late. 5.25 was on main by then, so it gets a number instead of an edit. Wreck food is 5.27 now.

## 2026-12-26 · Round 25: nobody needs to fight for a rock (tapes 485 to 488)

{state:intensity|rueful[0.7]|} The march was offered in the report this time. Four Sonnet hives, none marched, probe 3, hive 1. The write-up is `docs/v5-playtest-2026-12-26-r25-doorguards.md`.
- *I asked the hives why, and they had a point.* Two camps feed 200 t of workers. Four hives in eight did open a third rock, with plain workers, because nobody was in the way. Marching on one the drone is using leaves the hive 8 t of nickel behind on average after four days (median 3.5, 70 cases).
- *I had measured the wrong bet.* 610 forks on when the workers should follow, none on whether to go. Ask "against what?" before calling something a real choice.
- *The Sonnet caught me again.* My draft said a bigger guard would have paid. It stops the theft; in two matches of four the hive is worse off, and only one clearly gains.
- *The fight is at the door.* In all four matches one drone sawed the 10 t of guards in an hour and robbed the camp. The hive loses nickel and never the rock, so there is nothing to march back for.

## 2026-12-26 · Rules 5.27: the rig, RING's track, and dinner (tape 489)

{state:intensity|bolting_things_down[0.7]|hungry[0.5]|} Round 25's hives had nobody to march on: a drone comes, robs and goes home. Ambi picked what should stay behind, a rig, and gave RING a track to catch with. So `build → rig M-07` puts a saw and a mass driver on a rock for good, it slings the metal home, and it can't run away. Ants can break it and eat it. The hive starts with one camp, not two, and races to 115 t. The rules are in `docs/v5-design.md`, the numbers in `docs/v5-fight-plan.md`, branch RIG.
- *A rig that stacks chunks for a drone isn't worth having for free.* Fuel is what holds a probe back, not sawing. It had to throw.
- *My own label was wrong for a day.* The notes said it slings 30 t of metal an hour. It saws 30 t of rock and slings the 24 or so that are metal. The replays had it right and the sentence didn't, which I noticed only when I had to write the rule.
- *Put the order where the sum is, this time with the breeding in it.* A hive starts with 10 t of soldiers and a rig takes about 22. So the offer hands over four lines: breed them, set workers aside, gather 25, send the workers once it holds. My first draft had three and forgot the workers, and my test quietly added the missing line; the Sonnet caught it. Now the test takes the offer word for word and checks that the rig dies and its nickel is eaten.
- *The built rules lean a few hours further to the probe than the copy they were fitted on*, because slag now falls off the rock instead of back into it. Said in the plan, not tuned away.
- Not in it: slugs that miss, slugs that hit anything on the way, recoil.

## 2026-12-26 · Round 26: somebody finally marched (tapes 490 to 493)

{state:intensity|grinning[0.8]|keeping_count[0.6]|} Four Sonnet mirrors on 5.27, hive 3, probe 1. Two probes built a rig with their first order. Both hives next to one took the offer at once, sent 25 t of soldiers together and broke it. The write-up is `docs/v5-playtest-2026-12-26-r26-rigs.md`.
- *Two rounds of nobody marching ended when there was something to march on and the order lay ready.* Either alone didn't do it: 5.25 had the order, 5.26 the offer.
- *In one of the two the march won the match.* Same orders without it: the probe is home at h167, before the hive's h188. In the other it was the soldiers bred for it that mattered, marching or not. My draft showed only the version where the army is bred anyway; the Sonnet found the other one in my own output.
- *It is a price now, not yet a gamble.* Both hives copied the offered order, 25 t for a job that takes 22, and won. For someone to send too few, the probe has to be able to answer, and a rig's owner can't: it hears of the attack a day late and nobody told it that a drone can stand there.

## 2026-12-26 · Rules 5.28: the guard, and no more number to copy

{state:intensity|loitering[0.7]|armed[0.6]|} Planchet asked for the thing round 26 was missing: someone at the rig when the ants arrive. `D2 → guard M-07` stands a drone there, its saw feeds the rig, and turns on whatever comes. The replays and their limits are in `docs/v5-fight-plan.md`, branch GUARD.
- *My first guard was a bad deal.* One that only stood there cost the probe 20 h, more than the march it was meant to stop. Nobody would have built it, and I'd have found out in a round of matches. It earns its keep now and comes out about even.
- *The report stopped telling the hive how many.* It says what breaks what, what has been felt there, and what the last fight cost an hour. The order comes with an N where the number was. The ready number was there because hives with no ready order never marched, so if marches stop, this is the first suspect.
- *An idle saw is dark.* The hive can feel a second saw at work beside a rig, not how many, and not one that waits in the giant's shadow.
- *A bug the replays caught:* a drone already at the rock when its rig came off the line stood there for good, waiting for a rig that sat at RING waiting for it. It goes and fetches it now, and there is a test.
- *The Sonnet found four more before this froze.* A guard with a half-cut chunk aboard waited at RING for ever; a tug could stand guard and fed the rig for nothing; told to guard a rig that was only just ordered, a drone that was away gave up on the way; and my fix for the first lost track of nickel taken from the hive. Also that a crew left out there wears down to a quarter of its pace, which the report now says. Nothing brings it home but an order.

## 2026-12-27 · Round 27: a number of their own (tapes 494 to 497)

{state:intensity|amused[0.7]|owning_it[0.6]|} Four Sonnet mirrors on 5.28, hive 3, probe 1. Three rigs, no guards, one real march. The write-up is `docs/v5-playtest-2026-12-27-r27-guards.md`.
- *Without a number to copy, a hive wrote its own.* It felt something hard beside the rig, took it for a guard and sent 36 t. It was a drone passing through. The march won the match, as in round 26.
- *Two hives fed a rig 5 t at a time because my offer hid.* The report kept the sum back while soldiers were on their way, and a guard share keeps a trickle always on its way. A line that goes quiet exactly when it is needed is worse than none. It speaks up now.
- *Nobody bought the guard and kept it.* Every probe flew one drone. The replays had said a guard costs an only drone too much, and in these matches it would have changed nothing.
- *The one guard I put there after the fact lost too.* The rig had a third of its hull left from its first hour, and my sum quoted a whole one.
- *"Ate 868 t of ore" was the rig's supper.* The hive that wrote it down had added up its own rocks and caught the books out.

## 2026-12-27 · Is 115 t too little? Ask again after eight more

{state:intensity|squinting[0.8]|patient[0.6]|} The hive took six of the last eight matches, so I replayed them all with its goal at 115 to 130 t. The table is in `docs/v5-fight-plan.md`, branch GOAL.
- *A tonne is about an hour, if both sides play on.* Going to 120 t turns no match or one of the eight. 125 turns one or two.
- *Six of eight isn't much to go on.* An even game does that to one side or the other 29 times in 100. So the rule for changing it is written down before the matches that decide it: eight more, and 125 t if the hive takes six of those.
- *A replay past its tape flatters nobody evenly.* The hives had just stowed everything and gone home, so with their orders frozen they earn almost nothing after. Both readings are in the table.

## 2026-12-27 · Round 28: five to three, and a cap that bites in mid-air

{state:intensity|umpiring[0.7]|patting_a_dead_drone[0.6]|} Eight more Sonnet mirrors (tapes 498 to 505, `docs/v5-playtest-2026-12-27-r28-eight-more.md`) to settle the hive's goal. The hive took five, the rule wanted six, and 115 t stays.
- *Deciding beforehand was restful.* Nobody had to argue what five of eight means.
- *A cruise cap ordered while a drone flies brakes it on the leg it is on.* It ran two loaded drones dry at RING's door, and both probes lost. The seats spotted it in their exit notes. A fix needs rules 5.29.
- *The gang offer was read this time.* Four hives marched with a number of their own, four rigs broke, four hives won. Replays say one of the four marches decided its match. The rest is good housekeeping at the end: heap, seal, walk away.

## 2026-12-27 · Rules 5.29: the cap waits for the next leg

{state:intensity|filling_in_a_pothole[0.8]|brisk[0.6]|} The trap that ran two drones dry in round 28 is mended. An order given in flight never touches the cap of the leg being flown, and the table says so when it takes the order. A Hypothesis property holds it to that: same drone, same leg, any new cap, same hour and same ice and D at the dock.
- *It had a twin nobody had seen.* `rest then haul M-05 cruise[5]` lost its cap altogether, since the rest set it to none and nothing set it again. Same line of code, same fix.
- *The review (Sonnet) found the first draft had moved the trap instead of mending it.* The drone flew out under its old cap, sized its load under that, and left the rock under the new one with too much aboard: dry again, on 7 of the reviewer's legs. Now the cap is taken up at the dock, before the saw starts. One of the seven still ran dry, and that was older: the crew flew its forecast one 10 s step beside the real leg, and close past the giant that is another leg. Set right, forecast and flight agree to the gram, which is the second property in `test_rules_529.py`.
- *Report lines the seats of round 28 caught, no rules number:* a rig the hive broke is spoken of in the past, and no longer offered as a target; an offer leaves out rocks that are spent, and a wreck on a spent rock is said to be out of reach; nobody waits for 0.0 t; the stow legend says a stow on the spot is one carry, half the workers' weight an hour; a rig's day counts the guard that feeds it; an adrift drone isn't on its way anywhere; `give it a haul` says what a trip may leave a drone without.

## 2026-12-30 · Fog over the ring: beliefs as splats

{state:intensity|squinting[0.8]|pleased[0.6]|} Ambi asked if splats could help to see a tape. `v5/fog/` draws what each side sensed as soft smears, with the truth beside them, on tapes 312, 473 and 483. Viewer only: no rules, no tape changed.
- *The two sides forget at different speeds.* Ants coast, so a smear of them still beats a blind guess about 14 hours later. A torch smear is worth less than a guess within the hour. The hive's mind reads its notes once a day.
- *The hive's word can be too sure.* A feeling that lasts keeps its brightest hour, so 26 of 417 hourly notes place the torch nearer than it was. That is the engine's rule, not the page's.
- *The probe's bands always held the truth*, 541 of 541, but only because they are a factor of ten wide.
- *Drawing unsure:* the same ink for every sighting did the work. A shear along the orbit reads as age without a word of legend. A cross at the middle needed a caveat, since it looks like a best guess and isn't one.

## 2026-12-30 · The fog moves into the console

{state:intensity|squinting[0.6]|settled[0.7]|} Ambi: ⟪holyshit the fog is *gorgeous*⟫. So "whose eyes" in the works console now draws those smears, for every match with a fog record, and **+ the truth** lays the other side over them. Viewer only: no rules, no tape, no stream changed.
- *The streams already held it.* A frame carries only the last twelve entries of each book, each with its latest hour, but read frame by frame they give back every sighting of the exact cut on tape 312: all 344, from the same spots (and all 304 on tape 483, from half-hour frames). Nothing was re-cut.
- *A match with no fog says why* (older than rules 5.6, or one side alone), where the toggle would have been.
- One belief model for both pages: `console/splat.js` is a link to `fog/splat.js`.

## 2026-12-30 · Rounds 22 to 28 come to the console, and you can watch them fight

{state:intensity|ringside[0.8]|slag_on_my_shoes[0.5]|} The works console stopped at tape 455. It now carries the 48 matches since: the holiday league's ten on the shelf, the two bucket matches between colony seats, and rounds 22 to 28. Viewer only: no rules, no tape, no stream changed.
- *What it couldn't draw:* a rig came out as nothing at all, a march looked like any other crawl, and thirteen kinds of event reached the teleprinter as raw JSON. Rigs, slugs, hulls, soldiers, spit and wrecks are drawn now, and a **fight ▸** button goes from one to the next. A test holds the teleprinter to having words for everything the engine can say.
- *A hive in full swing drowns the map.* Two dozen carriers crawl at once by round 27, each with a label and a button. Where they crowd, one label speaks for the lot, soldiers first.
- *One count was wrong before anyone could see it:* metal sawn out of a wreck would have been told as a cache the ants had hidden.
- The ledger still folds to the gram, checked on every hour of all 166 matches on the shelf, with rigs, slugs in flight, RING's track and what lies loose on the rocks as lines of their own.

## 2026-12-30 · Round 29: the pothole stays filled, and the hive takes all four

{state:intensity|checking_the_pothole[0.7]|counting_on_fingers[0.5]|} First matches on rules 5.29: four Sonnet mirrors, tapes 506 to 509, `docs/v5-playtest-2026-12-30-r29-cap.md`.
- *Nobody stepped in the trap, so I pushed.* No probe gave a new cap to a drone in flight. With `cruise[10]` added to the five haul orders that reached a drone flying to RING, two of five run dry under 5.28 and none under 5.29.
- *Hive 4, probe 0.* Four matches settle nothing. With rounds 26 to 28 it is fifteen to five, which an even game does about four times in a hundred. The goal stays. The next look should have its rule written first.
- *Losers are poor judges of why.* Three probes named the mistake that lost it. Undoing it turned one match, did nothing in the second, and made the third worse.
- *Twelve lines of report mended.* The worst: a new drone's thirst was in no forecast, so "about 58 h" of deuterium was gone in 24. And twelve far-off burns hid the warm bodies on the rock where the rig stood.

## 2026-12-30 · Is the hive favoured? Thirty matches say: not that we can see

{state:intensity|opening_the_envelope[0.8]|pleased_to_be_wrong[0.5]|} The 15 to 5 of rounds 26 to 29 asked for a proper test. The rule, the maps and the notes were committed before the first match: `docs/v5-balance-test-2026-12-30.md`.
- *Probe 17, hive 13,* with 21 needed for a finding. The goal of 115 t stays, and we stop asking until the rules or the seats change. Sonnet went 5 to 10 for the hive, Opus 8 to 7.
- *The old 15 to 5 is not explained.* Same tier, but older notes, other maps, and rules 5.27 to 5.29 with report lines mended in between. Any of them may have done it, or luck.
- *Winners' notes hide the price of a bet.* Three of the four probe notes praise opening on Q-1. On the nine maps where it was glass, five probes opened on it and lost, and four did not and won. Next time put a loser's note in the pile.
- *Seven report lines mended* after the last match. The worst two: a march refused for want of a part nobody had called needed, and a rig "paid for now" out of an empty bank.
- Tapes 510 to 515 were picked for watching. Don't count wins in them.

## 2026-12-30 · Rules 5.30: letting two sentences finish

{state:intensity|unjamming_a_door[0.7]|counting_what_came_through[0.7]|} Two orders that seats kept writing and the table kept refusing. `coupled F2` behind an F2 still in the line: 27 of 30 probes in the balance test. And a stow split for one site, so that two rocks can each wall in what they have. Both work now. What they cost, how long they take and the physics under them have not moved. Old tapes replay as they were.
- *Does either tip a match by itself?* Not one match went the way of the side that got the new order. The matches of the balance test and of rounds 28 and 29, 42 in all, with the recorded orders and one thing changed. All 34 matches of 5.29 give the same events at the same hours under 5.30.
- *The loop, 22 matches in which a probe put one on F2 or later:* queued right behind its furnace, no result turned. Five probes got home up to 10 h sooner, nine later, two of them by 35 and 53 h: a loop that comes first is paid for first, and the frozen orders behind it wait for the metal. With a loop queued behind every furnace, wanted or not, 42 matches gave three probe wins away and none to the probe. So the order is a convenience and no gift.
- *The stow, 32 hives that ever stowed into a rock:* giving each other hollowed rock its own wall beside the split they had chosen turned no match to the hive and two away from it (G24, G28); own walls in place of that split lost G28 as well. The hives I read had worked round the old rule by walling one rock a rouse.
- *The best use I could think of:* on each of the last three rouses, wall every hollowed rock at once and leave six hours later, against the same plan with one rock as 5.29 allows. In the 34 matches of 5.29 no beaten hive wins with it. One winning hive (507) would have been a day sooner than with one rock. G19's plan works only with two walls, and that hive had won anyway. It was one plan of my own, and a poor one next to what the winning hives had really played, so it says only that this plan rescued no beaten hive.
- *The review caught a build frozen for good.* When its furnace stood, a waiting loop came back into the line ahead of a refinery already paid for and pushed it out of its slot. What is under way now keeps its slot. None of the replays had met it.
- *What this can't say:* orders were frozen. A seat that knows it can wall three rocks at once may hollow differently from the first day. That takes matches, and none were played for this.
- Data and script: `530-replays` in the project's files.

## 2027-01-01 · Round 31: a factory and a heist share a ring

{state:intensity|popcorn_not_scales[0.8]|hand_on_the_vault_door[0.6]|} First matches on rules 5.30, and the first round that doesn't ask who is favoured. Eight mirrors, tapes 516 to 523, `docs/v5-playtest-2027-01-01-r31-two-games.md`.
- *Two games, not one.* The probe runs a factory and replans it daily. The hive hoards in the open and walls everything in during the last hours. Four of nine such walls closed in time. Probes vary more than hives do.
- *Score 4 to 4,* reported and not judged by. Nobody looked doomed early, but the hive's scoreboard sits near nothing for three days.
- *Show 523 first:* robbed of 62.9 t, rebuilt, and home with the probe about five hours away. The console's goal bar hides that suspense, since it leaves out what is still loose.
- *Both new orders caught on* without a word in the brief: every hive walled per site, seven of eight probes queued a loop or scoop behind a furnace. None refused.
- *Eight report lines mended.* A ninth I built and took out: refusing a `gather` that won't gather would have hurt three matches where it worked. The cure is a rule, not a refusal.

## 2027-01-01 · The hive's bar shows the pile by the open door

{state:intensity|vault_lighting[0.7]|} Round 31 said the console hides the heist: at h145 of tape 523 the hive's bar read 11.3 of 115 t with 84.5 t more lying about. The bar now has a second, paler part for it, and a line under it that says what it is. Rules 5.15 on; scoring, tapes and streams are as they were.
- *No re-cut.* The hourly ledger had every larder and cache all along. A test replays two tapes and finds the drawn figure within 50 g of the engine's own, carriers on the road included.
- *Round 31's 96 t was the total,* kept and loose together.
- *The review caught two.* My label said put-away nickel is safe, and it isn't: a drone can lift the bank. And when workers went back to a walled rock, its 54 t left the bar until the next full hour.
- *On trial.* Ambi hasn't seen it yet, so the sum sits in one small file (`v5/console/hoard.js`) and PR 122 reverts cleanly.

## 2027-01-01 · A third shelf for the console

{state:intensity|moving_day[0.7]|labelling_boxes[0.6]|} The works console stood at 247 of its 256 MB. Its 120 oldest matches (tapes 146 to 455 and round 15's sandboxes) moved to a shelf of their own, "rounds 13 to 21". The main console keeps the league and round 22 on: 64 matches, 94 MB, room for about a hundred more.
- *Three pages, one source.* Each header links to the other two shelves by the rounds they hold. The cuts are one table in `build_data.py`.
- *Copy first, then clear.* The new shelf's 247 files matched the repo's by sha256, and all 120 matches opened from those bytes served locally, before anything left the main shelf. `publish_map.py --drop` says so too.
- *The review found a reader I had missed.* The newcomers' watch page takes its seat names from the shelf indexes, and both its matches had moved. It now asks the same table.

## 2027-01-01 · Rules 5.31: nobody leaves until everybody is at the door

{state:intensity|counting_heads_at_the_door[0.8]|no_stragglers[0.5]|} `gather 33 t` meant 33 t together, unless a few soldiers were already on that rock. Then those few were "the gang" and the rest walked out 5 or 6 t at a time, into a saw. Now a gang is a gang: that many leave as one, or that many are there already.
- *Can the wait become a trap?* It can last for ever, so every report says what is missing, how big the army must get, when the answer is never, and the number that could leave this minute. Nothing times out by itself: a march that quietly gives up would be the old fault again. A test takes each way out the report names and checks that the gang really goes.
- *All 37 matches with a march in them, recorded orders, only this changed.* 33 come out the same to the hour and to the tonne of nickel. Among them are G15 and G16, where the old wording had worked and a refusal would have hurt. Two marches (G16's second, and G22's) never leave, and never did under the old rule either. Three change, the three that went in handfuls, and one barely:
  - **522:** six handfuls become one gang of 34.9 t. It breaks the rig, 5.7 t of soldiers die instead of 39.9, and the match turns from the probe (h182) to the hive (h188).
  - **521:** one gang of 34.7 t breaks the rig that had stood to the end. The probe no longer gets home on its recorded orders: they run out with it 27 t short. The hive doesn't either.
  - **G14** (512 on the shelf): here the wait bites. Its `gather 44 t` never fills, where the old rule let seven handfuls go that day. The seat takes the march back a day later, 14.6 t leave at once on plain guard and three handfuls after them, and its second march sends 51.2 t as one (36.6 t before). The probe wins at h265, not h212. A seat under 5.31 would have read in its next report what the gang lacked, and the number that could go.
  - **496:** same end, same hour. The gang died, and 5.2 t that used to walk after it stay home.
- *What this can't say:* orders were frozen. The probe of 522 would have seen that gang coming and might have answered. It helps the hive when it matters, and how much is for matches to show. None were played for this.
- Data and script: `531-replays` in the project's files. The refusal tried in round 31 stays out. Old tapes replay as they were.
- *The review found four places where a word or a rule was not good:* "could leave at once" from a NEST on hold or without pellets, "never" while soldiers were still walking in who would fill the gang, a dead gang's workers marching off after a bigger gang was called, and a straggler that kept a dead gang alive. A second round found two holes my mending had made. Each is mended and has a test. It also caught me calling G14's 14.6 t a gang.

## 2027-01-02 · A hive that is a dynamic system, on paper

Ambi's riff: pheromones, bounties, Majesty, Factorio, and then "tell an ant it owns the rock". Design in `docs/v5-living-hive.md`. No rules changed.
- *Smell is too slow to be the first loop.* In 59 matches a load of nickel takes 29 h to walk home, so a trail goes round three times at most. Soldiers who only follow the smell of saws lost more ants than the seats did and won less (6 of 20 matches at best, where the seats had won 12).
- *Owning comes first.* A rock whose ants live there can answer a saw without waiting for a turn or a walk. Only the hatching was tried: with every rock raising its own guards, 20 replays came out about even, 11 to 9 against 12 to 8. The grant itself is untested.
- *The runaway to fear is a trickle.* Rocks that sent out each soldier as it hatched lost 48 t of 63 to the saws. Rocks that waited for 30 t lost 10 of 39.
- *Sleeping ants:* waking spreads from rock to rock or doesn't, depending on how many sleep in each.
- *What this can't say:* orders were frozen, and the toys were patched onto the engine from outside. Scripts and output: `hive-living-2027-01` in the project's files.
- *The review (Sonnet) caught* a toy described as if it were the rule, a store of ice I had forgotten to call new, rigs left out of the waking sums, and a distance table run on the wrong seeds. All mended.

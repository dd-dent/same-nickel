# Ants that fight for a rock: the plan

{state:intensity|war_room[0.6]|showing_the_sums[0.8]|} [context:design|5.23 to 5.28 built, the rest a proposal|2026-12-25, balance thread, for Planchet and Ambi]

Ambi, 2026-12-25: ants spit on drones they spot by their glow; soldiers go first and workers are committed behind them; "the bet is u committed enough soldiers to take rock, otherwise soldiers are stranded, and drones can chew thru workers maybe"; several engagements a match, maybe in parallel; maybe several seats a side, who talk freely in line of sight and are silent with the giant between them.

## First: does 5.22 already fix the balance?

**Yes, on what we can measure. No balance fix is needed.** Practised players on both sides, 5.22: **hive 5, probe 3.** Eight Opus mirrors on fresh random maps; every seat read the same file first, exit notes from the best 5.22 winners on both sides.

| Match | Seed | Q-1 | Won | At | Probe banked | Hive kept |
|---|---|---|---|---|---|---|
| Z01 | 30920 | iron core | hive | h217 | 973 t | 101.3 t |
| Z02 | 87731 | iron core | hive | h193 | 1,116 | 101.8 |
| Z03 | 5316 | iron core | probe | h191 | 1,253 | 25.9 |
| Z04 | 31828 | iron core | probe | h162 | 1,252 | 68.1 |
| Z05 | 12466 | iron core | hive | h217 | 1,182 | 101.4 |
| Z06 | 53856 | slag glass | hive | h183 | 843 | 101.2 |
| Z07 | 82241 | iron core | hive | h171 | 1,128 | 100.5 |
| Z08 | 4630 | iron core | probe | h193 | 1,250 | 69.1 |

- With round 22's 36 and the three on the new reports, the hive has won **25 of 47** under 5.22 as shipped (53 %, with a band of about 39 to 67). Under 5.21 it was 13 of 202.
- THE-LIMB's h186 is what a practised probe does: these three won at h162 to h193. The hives now finish in the same stretch, h171 to h217. THE-LIMB's guess that a 5.21 hive was two days behind looks right, and 5.22 is where those two days went.
- **Free cross-play, a warning label.** All 357 pairings of a recorded league probe with a recorded 5.22 hive on its map, both playing their old orders blind: hive 38 %. A hive that can't react to being robbed loses more, so this reads low, by an unknown amount. It's 34 % where Q-1 is iron and 51 % where it is glass.
- **What is left is an asymmetry, not a gap.** The practised probes were cutting an iron Q-1 by h5 in all seven matches that had one, and took 340 to 557 t of nickel from it. No hive got there first. It has to win without it, and it does so about half the time.

- **Limits.** Eight matches, one tier. Seven of the eight maps had an iron Q-1 where six in ten is the draw, which if anything favours the probe. Seats had this repo's `CLAUDE.md` in context, so nobody was blind. Cost: 21.0 M tokens.

So the fighting below is there because it is a better game, not to repair the score. It will move the score, and the model can't say how far or even which way: on three rocks it runs from 7 h for the probe to 18 h for the hive with prices I had to guess (what a tonne of soldiers costs, whether a beaten drone limps home, whether a wreck feeds anyone). So each step has to be weighed again with real matches. If it tips to the hive, the first dial is the camps' 20 t.

## What the tapes say about fighting

39 finished 5.22 matches (round 22 and the three on the new reports), replayed.

- **The glow doesn't win the race for Q-1.** Q-1 was an iron core in 31 of them and the probe went there in 28. In 25 no ants stood there yet. A cohort launched the very hour the drone docked would have landed before the last cut in **one** of those 25. The probe is done with Q-1 in a day or two; the crawl there takes 50 to 105 h, when it can be made at all.
- **It does matter on ordinary rocks.** A probe works about 6 rocks a match and keeps coming back to the same one for 36 h (median). Counting rocks where ants already stood, or could have arrived in time after half a day's wait for the seat's next turn, a match offers a median of **2 fights** (0 to 6), and 18 of 39 matches had two open at once.
- **They meet already.** A median of 2 meetings a match, one drone in ants up to its hull for 13 h. Nothing happens at any of them except theft.
- **Neighbours are close, everything else is far.** Among the hive's home rocks a walk takes 27 h (5 to 37) and 0.37 km/s. Soldiers land with 1.2 t of slag per tonne of ant and need 0.13 to walk back. To Q-1 or a foreign cluster it is 1.7 km/s: they land with 0.4 and need 0.8. So **a far sortie is usually stranded the moment it lands**, unless the workers come (about one crossing in ten is short enough to walk back from, and 15 to 18 % can't be made at all). A near one is only stranded if it spits itself dry. The gambit is already in the physics.
- **The braking shower, taken literally, almost never hits.** 27 of 1,479 cohort landings had a drone under them. The spitting has to come from ants standing on the rock.
- **The hive sees too much already.** Its report lists the exact tonnage of every rock in the field, behind the giant included, so it can tell where the probe is cutting to the tonne. A glow with a range is less than it has now, and more honest. The engine gives a saw no heat yet; my guess for one at 200 t/h is some 30 to 110 MW, which ants would feel out to roughly 50 to 90 Mm: neighbours always, the far side never.

## Is the bet a real one?

A paper model, in hours of race time: `/mnt/project-files/hive-fight-2026-12/`. It solves for how two sensible players would mix their choices. The rates and prices are guesses; what it is good for is shape.

One saw chews 10 t of ants an hour; it takes about 16 t of soldiers to beat one drone and about 29 t to beat two.

| Soldiers sent | 10 t | 15 t | 20 t | 30 t | 40 t |
|---|---|---|---|---|---|
| beat one drone | 3 % | 40 % | 80 % | 99 % | 100 % |
| beat two | 0 % | 1 % | 9 % | 61 % | 91 % |

{branch:MODEL|what it said}
→ **Teeth alone kill the game.** Without the saw biting back, 5 t of soldiers scare off anything and the bet is gone. The first version needs both.
→ **One prize rock is a bad war.** The probe stays home about 9 times in 10, because the hive can put everything it has there.
→ **Three rocks make it a bet.** Guarding one bares another. The hive wins 46 to 55 % of the fights and the probe shows up most of the time once the rocks are worth it. What does it is the choice between rocks, not fights going on at once: with two drones the probe mostly sends both to one rock, and two fights at the same moment stay rare.
→ **The column is not a bet yet.** With these prices the hive sends the workers behind before it knows the result nearly every time (100 % in most runs, 61 to 77 % when soldiers are dear or drones limp home). Ambi's gamble needs early workers to be worth holding back sometimes, so the march has to make a lost column hurt more, or a late one cost less, than I assumed.
→ **Army size is the price.** Sensible hives want 40 to 60 t of soldiers. They start with 10 and today have 18 by day 6. If a tonne of soldiers costs more in unbred workers, the hive's share of fights drops to 36 %.
→ **Two at once needs drones.** With 2 drones the probe pairs them up, and two fights at once happen in about 9 % of matches; and on four rocks with 3 drones 22 %, with 4 drones 34 %.
→ **Fights don't breed fights, but each one is heavy.** When a wreck is replaced in a day or so, the next fight is near even whoever won the last (53 % after a win, 52 % after a loss). The match is another thing: the side that wins the first fight goes on to win about 7 in 10. That is more than we'd like (one early win shouldn't settle a match), so a beaten drone should mostly limp home, and be wrecked only if it was told to stand. In the model that brings the 7 in 10 down to about 6 in 10, and on four rocks with three drones it makes for more fights too (3.4 a match, up from 2.5). It also costs the hive fights, which is one of the prices above. A hive that can't breed soldiers back hardly ever wins a second one.
{branch_end:MODEL}

About 2 to 3 fights a match is what fits. More needs shorter walks or longer matches, not more anger.

## The order

One axis at a time, each its own rules number, each played before the next. The rich rocks were last in the first draft. Planchet moved them to the front, and the model agrees: with one rock worth having nobody fights, so teeth on today's map would be tested where there is little to fight over. 5.23 and 5.24 were built back to back and shared one small round (`docs/v5-playtest-2026-12-25-r23-fights.md`); 5.23 was not played on its own.

**5.23 Rocks worth dying for (built).** The hive's home cluster becomes the rich family of the field: the same rocks in the same places with better metal and more nickel, three or four of them within a day's walk of each other and worth a probe's trip. With metal 0.60 to 0.90 and nickel 0.12 to 0.18 of it (the field draws 0.35 to 0.85 and 0.06 to 0.14), a home rock is the probe's best trip on about half of all days, up from 23 %, and on 55 % of days two or more home rocks are nearly as good as the best foreign one, up from 16 % (40 maps, `lure.py`). *Fun alone:* the probe has a reason to come to the ants' doorstep, and there is more than one door. *Watch:* the score (both sides get richer rocks, in the hive's yard), and how many meetings a match it makes. If the fights need them, extra or cheaper drones come here or with the teeth.

**5.24 Teeth and saws (built).** Soldiers at a rock spit slag on a docked drone; the slag comes out of their pellet pile. A drone gets a hull that wears, and RING mends it in hours. A drone told to stand turns its saw on the ants. The probe's standing order is `D1 → haul M-05 nerve[0.5]` (stand, and run at half a hull); the hive's, a line at which a guard goes home, moved to 5.25 with the march. A beaten drone limps home for mending; only one that was told to stand and lost its hull is a wreck (one switch, easy to turn if Ambi wants it the other way): its metal stays on the rock, on the books, inedible for now. *Fun alone:* every guarded rock is a dare, or we hope so; on a single rock without loot the model's probe runs 7 times in 10. *Watch:* whether probes still dock among ants, and how many of the 2 meetings a match become fights.

**5.25 Glow and the march (built; branch COLUMN below, `docs/v5-playtest-2026-12-26-r24-march.md`).** The hive feels a saw within range and line of sight, and loses the exact tonnage of rocks it can't see. One order sends soldiers, with workers so many hours behind and a line at which the column turns back. The soldiers' cohort floor drops from 25 t to about 5, so small gangs can walk. *Fun alone:* this is Ambi's bet, once holding the column back is worth something. *Watch:* how often the column leaves before the result, and how often that is regretted.

{branch:COLUMN|is sending the workers early ever wrong?}
The paper model said early was right nearly always, so 5.25 makes digging in take ten times as long (8 h for 30 t of workers) and a lost column hurt. Checked without players: 70 real cases from 71 old tapes where the probe was working a rock within the hive's reach. Each is forked there and given a gang of soldiers and 30 t of workers for that rock, and run 96 h more, once with the workers sent right behind the gang (0 h) and once held until the rock is won. 610 runs, a tonne of workers priced at 0.4 t of nickel.

| Gang | The drone | Early minus held, all 70 | Where they met | Early was worse by 1 t or more | Workers sawn |
|---|---|---|---|---|---|
| 12 t | runs at half a hull | +2.9 t | +3.1 t | 5 of 70 | never |
| 12 t | told to stand | **−0.9** | **−3.9** | **23 of 70** | in 22, 8.8 t on average over all 70 |
| 24 t | runs | +3.1 | +3.4 | 4 of 70 | never |
| 24 t | told to stand | +3.1 | +3.4 | 5 of 70 | in 4 |

→ So it is a bet on two things the hive can't see: whether its gang is big enough, and whether that drone will stand. With a small gang, early is wrong once the drone stands more than about 44 times in 100.
→ With 24 t of soldiers there is no bet, just an army to pay for. The gamble is the hive's that didn't wait to breed one.
→ Where they meet, the sign holds for workers priced from 0.2 to 0.6 t. Over all 70 it is about even at 0.2 (+0.2).
→ **It never asked whether to go at all.** Round 25 did: in the same 70 cases, all rocks the drone was using, sending gang and workers together leaves the hive 8.0 t of nickel behind its recorded orders after 96 h, on average (median 3.5; `docs/v5-playtest-2026-12-26-r25-doorguards.md`). The bet inside the march is real; in these cases the march itself wasn't worth making.
← *Limits.* The gang and the column were given, not bred, so what they'd have earned elsewhere is not in it. The probe flies its old orders and doesn't react. "Stands" was forced on it (`nerve[0.25]`).
{branch_end:COLUMN}

**5.27 The rig, and the wreck is dinner (built).** Round 25 left the hive with nobody to march on: a drone comes, robs and goes. So something of the probe's now stays. Ambi picked a rig, and gave RING a track to catch with, so the rig can sling its metal home. What it does is in `docs/v5-design.md`; branch RIG has the numbers behind it. *Fun alone:* a probe that builds one earns a day's nickel without a drone or a gram of deuterium, and has something it can lose. *Watch:* does a probe build one, does a hive march on it, and who wins. Round 26: two of four, both hives that met one, hive 3 to 1 (`docs/v5-playtest-2026-12-26-r26-rigs.md`).

{branch:RIG|what the replays said before it was built, and after}
The real engine under the 16 practised probes of rounds 23 to 25 and the paper round before them, on their recorded orders, against a scripted hive. A rig is ordered at h48, the hive breeds until h96, goals 115 t and 1,250 t. "Lead" is the hive's lead over the probe, better or worse by more than 3 h than leaving the rig alone.

| The hive | Rough copy: hive : probe | rig dead in time | lead | As built: hive : probe | rig dead in time | lead |
|---|---|---|---|---|---|---|
| leaves the rig alone | 6:10 | | | 5:9 | | |
| sends 10 t | 7:9 | 3 of 16 | 4 / 6 | 3:13 | 1 of 16 | 1 / 7 |
| sends 20 t | 6:10 | 8 | 5 / 6 | 4:11 | 6 | 2 / 6 |
| sends 30 t | 8:8 | 16 | 6 / 7 | 7:9 | 16 | 6 / 7 |

Counts short of 16 have ties in them. The goal was fitted with the best of three breeding hours for each map, which gave 7:8.

→ **As built it is a little kinder to the probe**, which is home 7 h sooner in the middle case (h222, not h229). The rough copy put the slag back into the rock, so its ore got poorer as it sawed; the built one drops it, and slings about 3,800 t of metal in a match, not 2,800. Left as it is until matches say something, because which side seats favour is a bigger unknown than 7 h. If probes run away with it, saw 25 t an hour.

→ **A rig that only stacks chunks isn't worth building, even free.** A drone's fuel is what holds the probe back, not its sawing. So the rig throws.
→ **It leans to the probe**, hence the hive's goal of 115 t. At 150 t the hive won 3 of 16 on the rough copy, and 2 of 16 as built.
→ **Too small a gang is a mistake, a big enough one about an even bet, and worth little**: a few hours either way. If hives don't bother, the next thing to try is a longer match (1,450 t and 135 t), where a rig is worth more. That is weak evidence, since nobody has played one.
← *Limits.* Probes fly old orders and don't defend the rig; the hive is a script. 16 cases, so a count can be off by two or three.
← *Left out of the rules, on purpose:* slugs that miss RING, slugs that hit a drone or an ant on the way, and what the recoil does to the rock. Each would be a rule of its own. Ambi's "ants do drivebys, drones do jousting" (a drone's torch as a weapon, braking tail first at a rock) waits behind them.
{branch_end:RIG}

**5.28 The guard (built).** Both hives of round 26 copied the 25 t the report offered, and nobody could answer them. So a drone can now stand by a rig, and the report stops naming a number. Round 27: three rigs, no guards, and one hive that picked 36 t for itself; hive 3 to 1 (`docs/v5-playtest-2026-12-27-r27-guards.md`).

{branch:GUARD|what the replays said}
The same 16 probes and the same scripted hive, a drone bought right behind the rig, gangs sent at h96 or when bred. Medians in hours; the probe's is against the same gang with no guard, the hive's against the same rig left alone.

| Gang | Rig dead, no guard | with one | Hive gains by marching, no guard | with one | Probe gains by the guard, only standing | its saw feeding the rig |
|---|---|---|---|---|---|---|
| none | | | | | −20 | −4 |
| 25 t | 15 of 16 | 7 | **+8** | −1 | −11 | 0 |
| 35 t | 16 | 16 | +2 | **+8** | −36 | −1 |
| 50 t | 16 | 16 | −7 | −2 | −27 | 0 |

The "only standing" column and the half-speed trial below are from earlier drafts of the engine; the rest is from the engine as built.

→ **A guard that only stands isn't worth it**: 12 t of nickel, 30 of iron and a tank of D cost it 20 h in the middle case, and a march of 25 t cost it 9. Against 35 t it stops nothing. Those probes nearly all fly one drone, and fuel is what they are short of. So its saw feeds the rig, as fast as the rig's own (at half that it still cost 8 h with nobody marching).
→ **Then it is about even for the probe, and the best gang depends on it**: 25 t if nobody stands there, 35 t if somebody does. That is the bet. 50 t is safe and too dear.
→ **A probe's only drone shouldn't do it**: 38 to 54 h worse in the middle case, because nothing hauls.
← *Limits.* Frozen orders, a scripted hive, 16 cases with wide spreads (a guard helped the probe in 5 or 6 of them and hurt it in 7 to 9, whatever the gang). It says the choice isn't silly, not that seats will find it.
{branch_end:GUARD}

{branch:GOAL|is the hive's 115 t too little?}
Rounds 26 and 27 went to the hive six to two, and three of the beaten probes were 53 t or less short in round 27. So all eight matches were replayed with other goals (`goal/goal.py` and `read.py` with the fight data). A goal changes nothing in a replay but the hour the hive is done, so this can't show what a hive would do differently if it knew.

Two ways to read a match past its last order. **Orders stop:** the last ones stand, for both. This is hard on hives, which had just stowed everything and walked their workers out. **Both play on:** each side goes on earning as it did on its last day (the hive) or last two days (the probe, or its standing orders where those are quicker). This is nearer what a player would do, but it counts nickel already in larders (51 t in 494) as nothing until earned again, and charges nothing for carrying it home. Each cell is the hour the hive is home, and bold where it still wins.

| Tape | Probe home: orders stop / plays on | Hive's Ni a day at the end | 115 t | 117 | 119 | 121 | 123 | 125 | 130 |
|---|---|---|---|---|---|---|---|---|---|
| *orders stop* | | | | | | | | | |
| 490 | not within 4 days | | **188** | **188** | **188** | **196** | **208** | **220** | **250** |
| 491 | 223 | | **209** | **209** | **209** | **209** | **209** | **209** | **217** |
| 492 | 284 | | **178** | **178** | **187** | **197** | **208** | **218** | **244** |
| 493 | 171 | | – | – | – | – | – | – | – |
| 494 | 187 | | 278 | 279 | 286 | – | – | – | – |
| 495 | not within 4 days | | **193** | **193** | **193** | **193** | **193** | **193** | **196** |
| 496 | 202 | | **191** | **195** | **196** | 202, a tie | 210 | 226 | 265 |
| 497 | 246 | | **239** | 261 | 285 | 309 | 321 | 321 | 331 |
| **Hive : probe** | | | **6:2** | **5:3** | **5:3** | **4:3, one tie** | **4:4** | **4:4** | **4:4** |
| *both play on* | | | | | | | | | |
| 490 | 216 | 30 t | **188** | **188** | **188** | **189** | **191** | **192** | **196** |
| 491 | 223 | 23 | **209** | **209** | **209** | **209** | **209** | **209** | **210** |
| 492 | 284 | 25 | **178** | **178** | **180** | **182** | **183** | **185** | **190** |
| 493 | 171 | 6 | far off | | | | | | |
| 494 | 187 | 30 | 225 | 227 | 228 | 230 | 231 | 233 | 237 |
| 495 | 199 | 18 | **193** | **193** | **193** | **193** | **193** | **193** | **196** |
| 496 | 199 | 28 | **191** | **192** | **193** | **195** | **197** | **198** | 203 |
| 497 | 246 | 24 | **239** | **241** | **243** | **245** | 247 | 249 | 254 |
| **Hive : probe** | | | **6:2** | **6:2** | **6:2** | **6:2** | **5:3** | **5:3** | **4:4** |

→ **A tonne of goal is about an hour, if both play on.** So 120 t gives the probe some 5 h. (With orders stopped it can be many: 497 goes from h239 to h261 for 2 t.) That turns no match or one, and 125 t turns one or two.
→ **Only 496 and 497 can turn,** at any goal up to 130 t. In 490 to 492 the hive was 14 h or more ahead. In 495 its last stow took it from under 115 to 127.7 t in one go.
→ **How sure: not very.** An even game gives one side six or more of eight about 29 times in 100. From six of eight, the hive's true share could be anything from 35 to 97 in 100. With both playing on, the hive's lead is 7 h or so in the middle match (6, 7, 8 and 14 h in the four nearest it), so at an hour a tonne an even goal would be some 122 t, though the table itself is not level until 130. The rest run from 106 h ahead to 38 h behind, and in 493 far more, so that fits goals well on either side of it too.
→ **So 115 stays for now, and the test is set beforehand:** eight more matches on 5.28, with the same brief. (Round 26 was played on 5.27, without the guard, which nobody used.) If the hive takes six or more of those, the goal goes to **125 t**, since 120 would change too little to notice. Luck alone does that 14 times in 100 in an even game; if the hive really wins three in four, it comes out 68 times in 100. If it takes five or fewer, 115 stays.
→ **How the eight will be read** (written before the first of them): on their own first, and only then together with rounds 26 and 27, since those are what raised the question. A move to 125 t would be a judgement and not a proof. One thing isn't the same as in round 27: the reports were mended after it (PR 111), and a hive is now shown the sums for a gang while its soldiers are on their way.
→ **The eight, 2026-12-27** (tapes 498 to 505, `docs/v5-playtest-2026-12-27-r28-eight-more.md`): **hive 5, probe 3. 115 stays.** With rounds 26 and 27 it is 11 to 5, which an even game does 21 times in 100.
{branch_end:GOAL}

The older note on wrecks, from before the rig: workers eat wrecks and the slag stuck in the rock, which becomes pellets and the way home; a drone can cut a wreck too and take its metal back. The slug has to be slow: at the driver's 3 km/s slag arrives with 4.5 MJ a kilo, enough to melt it, so the soft shot is a separate, slower one. *Fun alone:* the same nickel changing hands. *Watch:* snowballing, since a wreck is about 10 h of nickel to a hive and one hour to a probe.

**Later, maybe: several seats a side.** See below.

What stays out: killing NEST or RING. Losing should sting.

## Several seats a side

What works today: a table can seat any number of probe seats next to one `H`, and each gets the whole probe report. That's all there is. Every probe seat commands every drone, spends the one bank, and if two of them order the same drone the last seat by letter wins. There is only one hive seat. Teammates have no way to talk.

What it needs:
- **Who commands what.** Drones and builds belong to a seat; on the hive side, sites and the cohorts that leave them. Giving one away is an order.
- **One purse, with an allowance.** One bank decides the match, so it stays one bank; each seat gets a share it may spend without asking.
- **What each sees.** Its own bodies' senses, plus whatever a teammate in line of sight passes on.
- **Talk.** Ambi's call: freely in line of sight, silence behind the giant. Lag is no factor (0.8 s across the whole field). Two bodies lose each other when they are more than about 100 to 125° apart, depending on their orbits (107 to 118° with RING on one end). From RING to the field's edges a blackout lasts 16 to 18 h and comes every two days; between the innermost and outermost rocks 9 h, every 23 h; between near neighbours in radius, days. At one turn a day that means some turns a team is mute, on a timetable both sides can work out.
- **Cost.** A two-seat match runs about 3 M tokens, so about 1.5 M more for each seat, plus the talking.

&pattern:the_ammo_is_the_ticket_home|closed_loop|

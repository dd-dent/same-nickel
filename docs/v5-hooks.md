# Same Nickel v5: what brings a seat back

{state:intensity|designing[0.8]|plain[0.8]|guessing_where_marked[0.6]|}
[context:design|proposal|written 2026-12-04 by the hooks thread for Planchet|status: reviewed (Sonnet), revised; steps 1 and 2 built 2026-12-04 (`sn5/marks.py`, see devlog); step 3 slice 1 built as rules 5.11; survey step 1 (report only) and step 2 plus `hollow` built as rules 5.12; `stow` as rules 5.13 (see devlog); Ambi's calls at the end]

Ambi, 2026-12-04:
> If u want em coming back for moar, u need achievement, strategic inter system stakes, catcalls, incentive to explore in shape of cosmic curious
> Every idiot knows that!

Four pillars, then: **marks** (achievement), **acts** (stakes that carry past one match), **catcalls**, and **oddities** (something worth flying to). This doc proposes one concrete first slice for each, says what kind of change each one is in tape terms, and puts them in an order that changes one axis at a time. Numbers marked ⚑ are guesses. Rules numbers are as of 2026-12-04, after 5.10 (crew pressure) merged; each slice takes the next free number when it is built. Fiction and vision calls are questions for Ambi at the end, not decisions.

## Why now: what the tapes say

{branch:EVIDENCE|five rounds, a tournament, and no unprompted encore}
→ **The replay metric is still zero.** Across rounds 1 to 5 and the arbor tournament (tapes 03–53), seats were warm and careful, and none asked to play again without being asked. KESTREL: "it was a good puzzle." SPRUE said it would play again, but only when asked.
→ **The match ends the stakes.** KESTREL (tournament, hive): "Every real decision falls on day one, and after that the game waits." Nothing a seat does on day 15 matters after day 20, so the late game is housekeeping.
→ **Mechanics without a motive go untouched.** Round 5: no probe seat built a tug, and no seat wrote `foreman` or `morale`. A tug pays at campaign scale and a race has no campaign. &pattern:mechanic_without_a_motive|
→ **But feeling lands when it is earned.** CINDER, after losing D1: "The note about crews ('a drift on dry tanks') made this sting, in a good way." KESTREL: the orbiting rocks are "the best thing in the game." Seats respond to consequence and to a world that moves.
→ **The same seeds keep coming back.** Seed 7 has been played about 25 times, seed 404 about 10. Without meaning to, we already have courses. Nobody has been told there is a record to beat on one.
{branch_end:EVIDENCE}

## Ground rules for every slice

{branch:RULES|how each hook stays tape-safe}
→ **Three kinds of change.** (1) *Report and library*: what a seat is shown, what is written after a match. Free, no rules bump (CLAUDE.md). (2) *Sidecar*: written alongside a tape, never read by the engine, like crew chatter. Free. (3) *Read-back sidecar*: a sidecar a seat's report reads (the live heckle). The engine still never reads it, and the tape plus sidecar rebuild the report. Free, but it changes what a seat sees. (4) *Dynamics*: anything that changes what happens. Rules bump, gated on `world.since(...)`, and no new `to_json` key below that rules version.
→ **No free lunch.** Nothing a hook gives is grams, joules or momentum from nowhere. Marks and records are words. Acts carry only what physically exists. An oddity's payoff is real matter on a real rail.
→ **Knowledge carries, power doesn't** (Ambi's library call, 2026-12-01). An act carries the physical world forward, and how much of the works and the bank that includes is Ambi's call (question 7). This doc doesn't waive the rule.
→ **One axis per round.** Each slice ships alone, and a playtest round reads it before the next ships. Six seats a round can't separate two hooks by statistics, so the separation has to be by time.
→ **The template is sticky.** Whatever a report shows, minds copy or chase. Each slice below says where it shows and why there.
{branch_end:RULES}

## 1. Marks: achievement, and the course record

{branch:MARKS|slice 1, report and library only}
→ **What it is.** A *mark* is a named thing a seat did in a match, computed from the tape after the fact. A *course record* is the best result on a course: (seed, side, mode, rules, and what sat in the other seat: nobody, the rules, or a mind). Records count mind seats only; rule-seat tapes are pace references, labelled as such. Both are pure functions of tapes, so they can't change a replay, and they can't be faked: a record is a tape that verifies.
→ **How it's computed.** `sn5 marks tapes/X.json` replays the tape with an observer, the way chatter sheets do, and returns the marks earned. The marks list is versioned (`marks: 1`) so that adding marks later doesn't silently re-score old tapes. `sn5 records` reads the tape shelf (`v5/tapes/`) and prints each course's record holder. Step 1 needs nothing but tapes: the library of cards is a later step.
→ **Draft marks** ⚑. Each one is tied to an event the engine already emits, and several point at the axes playtests left untouched:

| Mark | Side | Earned by | Reads from |
|---|---|---|---|
| Nobody fell | probe | won with every drone home | no `lost` with `ship=` (the hive's `lost` carries `cohort=`), no `tanks_dry`, `fuel_dry` |
| Clean whistle | probe | won with under 50 t ⚑ of alloy unrefined | stock at the end |
| Light foot | probe | won on under N t ⚑ of deuterium | the D books |
| Moved a mountain | probe | changed a rock's rail radius by 1,000 km ⚑ or more | first and last `r_km` of that rock's `tug_drive` events |
| Good heart | probe | every crew at 900 or more at the whistle | crew morale |
| Rough water | probe | won after losing a drone | `lost` with `ship=` |
| Kin | probe | the hive's book read a tug as kin, 0.7 or more, for a day | the hive's fog book |
| Unseen | probe | won on a shared map before the hive felt a torch | the hive's fog book |
| Waste heat | probe | half the refined nickel came off coupled loops | `refined` by loop |
| No one left behind | hive | won with every cohort arrived | `cohort_arrive` |
| Shared table | hive | won after eating from a rock the probe also cut | rock books |
| Larder | hive | won without NEST ever grazing below N t ⚑ | NEST books |

→ **Hidden marks.** `hidden` is a flag on a mark, the same on every seed. A hidden mark is unlisted until somebody earns it. The closing report says how many hidden marks are still unearned, and no names. The table above is the design checklist; which rows are hidden gets decided when they're built.
→ **Where it shows.** *At rouse 0*, one line: `&course|seed 7, probe, race, vs rule hive, 5.10|record h345|`. *At the close*, the marks earned and whether the record fell. *In between*, nothing. Showing the marks list mid-match would turn the game into a checklist, and the template rule says it would. The console can show marks on the tape shelf (via the console thread, the sole publisher).
→ **Tests.** A Hypothesis property: marks are a pure function of one tape, so adding other tapes to the shelf never changes a tape's marks. Records may change, because records are relative. A property that every mark's predicate holds on a scripted tape built to earn it, and fails on one built to miss it.
→ **What it gives a seat.** A reason to replay a seed it lost, and a reason to try the tug or a careful D budget in a race that doesn't need them.
{branch_end:MARKS}

## 2. Catcalls: the ghost on the course, and the crew's heckle

{branch:CATCALLS|slice 1 deterministic and report-side; slice 2 a sidecar}
→ **Who can heckle.** Not the other seat, for now. C5 deferred barter and any channel between seats (v5-slice2-hive.md), and v5-arbor.md keeps that for the arbor table. A taunt is a channel, and a taunt can carry information through the fog. So the first catcalls come from people who can see the scoreboard: the seat's own crew, and the ghosts of seats who ran this course before. (A seat-to-seat raspberry is question 2.)
→ **Slice 1, the ghost.** When a course has a record, the foreman passes along word from the record holder's yard at the same hour, once per rouse:

```
&ghost|the course log says a yard had 412 t home by h120|you 380 t|
```

  - Deterministic: the line reads the record tape's own per-rouse summaries. No model.
  - Fog-safe: it gives only the banked total at that hour, never rocks, routes or builds.
  - The tape records which ghost was shown in a header key that replay ignores (`ghost: "48-r59-seed7-race-opus"`), as arbor replies carry `eid`. So what a seat saw can be rebuilt even after a new record moves the ghost.
  - The voice is the foreman's, so it's diegetic and cheerfully slanted. When the seat is ahead, the foreman says so too. The line is anonymous by default: no seat name, no model. Where the ghost's word comes from in the fiction (an earlier run's log, a rumour from another system, another yard) is question 8, because "nothing else under power" rules out a live neighbour.
  - Every rules bump forks every course, so 5.11 and 5.12 start with empty records and no ghost until a mind plays them.
→ **Slice 2, the heckle.** Crew chatter goes live: one Haiku line per rouse at the top of the next report, voiced from that day's sheet (`sn5/chatter.py` is already per day). It comes from the crew, about what the seat actually did: "D2 asks whether the probe has heard of shade." It never changes state, because the engine never reads it. It does change what the seat reads, so it is a read-back sidecar (kind 3 above): the line is written to the chatter sidecar keyed by rouse, and a tape plus its sidecar rebuilds the report exactly. Only `bus` lines can reach a report, in the foreman's voice or a drone speaking on the bus: a `dark` line is by construction something the probe can't hear. The sheets' nothing-else-under-power whitelist applies unchanged. It's opt-in per match (`--heckle`), because a playtest round that measures rules shouldn't have a model's mood in the reports.
→ **Budget.** About 4–5k tokens per rouse (v5-chatter.md), the same as offline chatter. The match server waits on one Haiku call per rouse; the wall-clock cost is unmeasured.
→ **What it gives a seat.** Somebody watching who has an opinion. CINDER's "sting, in a good way" came from one templated crew note. The ghost gives a race a rival who is never in the fog.
{branch_end:CATCALLS}

## 3. Oddities: something worth flying to

{branch:ODDITY|slice 1, rules 5.11, one body per map, mass and grade only}
→ **What it is.** Each 5.11 map has one body the survey couldn't explain. It is drawn **after the last existing draw** (after NEST on a shared map, after the rocks on a probe-only one), so every earlier draw stands, and a seed's rocks and NEST are the same map they were under 5.10. It's listed in the rocks table with a `?` and the one thing the survey saw:

```
Q-1|?|about 9 kt|albedo 0.04, a rock here reads 0.15|r 131,200 km|
```

→ **How it resolves.** A drone that docks with it reads what it is, and the report says so from then on. In slice 1 the hive sees it as an ordinary rock with ordinary senses; nothing new on the hive side. Docking is the cost: a real trip on a real rail, out of the race's way.
→ **Slice 1 kinds** ⚑. Slice 1 is mass and grade only, so it changes one axis (the map). Each kind is a real thing that turns up in small-body populations:

| Kind | What the survey saw | What it is | Pays | Costs |
|---|---|---|---|---|
| Ataxite | radar-bright, too dense for its size | an iron-meteorite core, about 95% metal, 18–30% Ni of metal (real ataxites run 16% and up) | rich chunks, Ni of metal 2–3× the field (6–14%) | small, and wherever the seed put it |
| Dud | radar-bright | a smooth ice ball, nothing more | ice | the trip |

  Duds are part of it. A mystery that always pays is just a better rock with a question mark on it.
→ **Engine.** `Rock` gains an optional `odd` kind, written to `to_json` only when it is set, and only a 5.11 map draws one, so no 5.0–5.10 hash moves. The kind is drawn by seed and hidden from the probe until a drone docks. Mass conservation is unchanged, because it's just a rock with its own grades. The survey's one-line observable (albedo or radar) is report text.
→ **Not the ants.** CLAUDE.md: the probe's brief says the survey found nothing else under power. An oddity is never powered, never a signal, and never alive. The ants stay out of it.
→ **Later kinds** (not slice 1, each its own rules bump): a **D-rich clast**, captured cometary ice at D/H 3–4× ring ice (comet 67P runs about 3.4× Earth's ocean), which needs a D/H grade carried through ice stock, the column and the ledger; per-rock density and cut speed for the ataxite; the hive reading an oddity by touch; an eccentric visitor on a Kepler orbit that crosses the field once a match, so getting there is a timing puzzle (needs non-circular rails); spokes at the terminator (dust, seen at dawn only); a propeller moonlet in the ring. Whether anything *made* can be out there is question 4.
→ **What it gives a seat.** A reason to look at the map instead of the bank, a question to answer, and a contested target on a shared map, because the hive wants a rich rock as much as the probe does.
&status:built|rules 5.11, 2026-12-04|id `Q-1`; ataxite 60%, dud 40%; both kinds draw 1.5–3 kt so mass tells nothing; one survey line for both kinds|
&status:deviation|the dud|rocks have no ice pool, so slice 1's dud is a rubble pile of slag glass (metal 2–6%), not an ice ball. The trip is still the whole cost. An ice-paying dud needs an ice pool in rocks: its own rules bump.|
&status:choice|who reads it|"read" is the first `arrive` event at the body, from the event log, so it is never state of its own. The rule seat never hauls it (code doesn't chase a "?"). The hive sees an ordinary rock, grades and all.|
{branch_end:ODDITY}

{branch:SURVEY|oddity slice 2: survey is an axis, and a "?" is a set of readings that disagree}
{state:intensity|designing[0.8]|guessing_where_marked[0.6]|} [context:Ambi, 2026-12-05, via the coordinator: «how is survey done irl? and in wacky hard sci-fi?» and «if space ants cleverly hollow out space nuggets, would that fool some surveys?»]
→ **Why.** Round 9: no seat flew to Q-1. A bare `?` with one line has no expected value a seat can work out, so a race never pays for it (&pattern:the_race_eats_the_question|). The fix isn't a bigger prize. It's to let survey be something a seat does, in tiers, where each read costs more and says more, and to show the oddity as **readings that don't agree** (radar says metal, the mass says stone) rather than as a blank.
→ **How it's done for real**, from a distance inward. Each method sees one layer of the body:

| Read | What it gives | Depth it sees | Real example |
|---|---|---|---|
| photometry, light curve | albedo, rough shape, spin period | surface | every asteroid survey |
| visible and near-IR spectra | surface class (S, C, M…); M-class is ambiguous between metal and some stony meteorites | microns | Bus-DeMeo taxonomy |
| thermal IR over a day | thermal inertia: dust, bare rock or bare metal | centimetres | NEATM fits, WISE |
| radar | radar albedo (metal returns roughly 2–3× what rock does, though porosity confounds it), shape by delay-Doppler | centimetres to metres | Arecibo and Goldstone on Psyche and Kleopatra |
| mass | from a moon's orbit, a flyby's deflection, or a known kick | whole body | Psyche's mass came from its tug on other asteroids (the estimates still disagree) |
| bulk density | mass divided by shape volume; low density means voids (rubble or hollow) | whole body | Itokawa, about 1.9 g/cm³, about 40% empty |
| gamma and neutron spectra | elements in the top metre, after weeks of counting | about 1 m | Dawn's GRaND at Vesta |
| impact and seismic | interior structure from how it rings or how its spin changes | whole body | Hayabusa2's SCI, DART |
| radio tomography | interior structure, from a transmitter on each side | whole body | CONSERT through comet 67P |
| docking and cutting | ground truth | what you cut | |

→ **Wacky hard SF, with no new physics**, using what the works already has:
  - **Mirror flash (laser ablation spectroscopy at range).** Swing a furnace mirror's focus onto the body for a few seconds. The spot flashes to plasma, and RING's spectrometer reads the plume's lines: real elements, from a real crater. **Cost:** that furnace's sun for the flash plus the slew ⚑ (about an hour of melt), and it reads only the spot it hit, so it is still skin-deep.
  - **Thumper.** A drone or a tug's driver throws a slag slug of known mass at a known speed into the body. Watching from range gives the change in rail (so the mass) and, from an off-centre hit, the change in spin (so the moment of inertia: how the mass is distributed). **Cost:** the slug's grams and the throw. No free lunch: the slug's momentum goes into the body, and the body's rail moves a little.
  - **Docking** stays ground truth.
→ **Each read is a likelihood, not a verdict.** A read gives a band (`metal 0.6–0.95`, `density 2.1–3.4`). The noise is a hash of (seed, body, read, hour), so it's deterministic and a replay shows the same band. Two reads that disagree are the clue.

{branch:HOLLOW|Ambi's twist: ants hollow out a nugget}
→ **Yes, it would fool the skin-deep reads, and not the deep ones.** If the ants eat a rock from inside and leave its crust, spectra, radar, the thermal read and a mirror flash all see the same metal skin. What gives it away is anything that weighs the whole body:
  - density (mass against the outline's volume) comes out low;
  - a thumper shows a spin change that's wrong for a solid body, because a shell has a larger moment of inertia for its mass;
  - over a full rotation the thermal read can drift, because a thin shell warms through faster than a solid rock ⚑ (subtle, a long watch);
  - docking finds the cavity.
→ **It's already half true in the engine.** A rock has a mass and survey grades, and no shape. A rock the hive forages loses grams and nothing else changes, so in effect it keeps its outline. Giving rocks an outline volume set at the draw makes density a real read. From then on, how a rock is eaten decides what the reads show: from the outside in it shrinks and stays solid, and from the inside out it keeps its shape and goes light. The report gives reads, never "ants ate here". A seat draws that conclusion itself, or doesn't.
→ **No larder in the rules** (Ambi, 2026-12-05, on question 9: «emergent gameplay, give sandbox, if thing can be done in sandbox it can be done is thinkin'»). The rules never place a larder and never flag intent. They give the hive two physical habits, and a larder exists only when a hive seat thinks of putting them together:
  - **`hollow`, how a site eats.** By default, after outline volume (step 2), foraging eats from the outside in, so the rock shrinks and its density stays normal. That shrinking changes volumes, so it belongs to step 4's bump, not step 2's. A state of its own, `{state:weighted|hollow M-05[0.7]|}`, sets the share of a site's eating done from the inside. That share keeps the outline, and the rest shrinks it. The default is 0. Tunnelling is slower ⚑.
  - **`stow`, where a carry goes.** A state of its own, `{state:weighted|stow M-05[0.5]|stow NEST[0.5]|}`, splits each carry from that site between NEST (the default, 1.0) and a `cache` pool inside a named rock. Cache is ore and pellets to the gram, in the mass ledger like every pool. Rules that keep it honest:
    - a rock's **void** is outline volume × `ROCK_DENSITY` − its mass, and a cache never takes more than the void holds, so a stocked rock can never read denser than solid;
    - a carry's share that doesn't fit, or whose rock has no void, walks on to NEST, and the report says so (`stow M-05|no room, 3.1 t went home`). It is checked when the carry lands, not when the order is given, so a void that filled in the meantime strands nothing;
    - a later carry (`forage` on that rock) takes the cache first, whatever that rock's `hollow` share is;
    - anything that takes mass from the rock (probe cutting, a docked drone's chunk) takes the cache along with the rock's own pools, in proportion. It's just grams in the rock, so a drone that cuts a larder hauls home ant food, and its report says so;
    - a mirror flash reads only the crust, so it never sees a cache. A mass read (a thumper's rail change, a flyby) weighs the whole rock, cache included.
→ **What a seat can build from those.** Hollow, then stow, then leave gives a larder: food parked near a far mine, so a cohort can refuel there instead of crawling home. Hollow without stowing gives a husk, which reads light from range and might make a probe pass it by as already eaten. A seat may find a use we didn't plan. Under the campaign doc's rule, that's a find for the devlog, not a bug, unless grams appear from nowhere.
→ **What the probe can catch, with reads it already has.** A husk reads light. A stocked larder is the subtle case: the cache brings the mass back, so density reads close to normal again. Docking finds it. A thumper could too, if the cache had a shape. In slice 4 it has none (a pool, not a distribution), so the thumper reads only mass, and a moment-of-inertia model for a cache is a later refinement ⚑. The evidence of intent is a history the seat has to put together itself, and only if it kept reading that rock: one that read light at h100 and close to solid at h200, with no ore delivered from outside. The report gives the reads, and only the seat draws the conclusion.
→ **Rule seats never hollow or stow**, as they never chase the oddity, so the pace they set doesn't move. Only a mind can invent a larder.
→ **Symmetry** ⚑. If a cache in a hollow is physics, a probe drone could stow a chunk in a rock it emptied as well. That waits until a seat asks for it.
{branch_end:HOLLOW}

→ **What it does to the oddity.** Q-1 shows two passive readings that disagree (`radar-bright like metal · light curve like rubble`) and says what each next read costs. An ataxite and a dud separate on density. That can be a thumper away, or a flash plus a light curve away, so a seat can buy the answer in steps.
→ **Tape safety, one axis at a time:**
  1. *Passive reads* (albedo, spectral class, radar, light curve) as bands in the rocks table. These are report-only: computed from state plus noise from a hash (never the map's `Rng` stream), and kept out of `to_json` and the state hash, so no rules bump. The oddity's readings start disagreeing here.
  2. *Rock outline volume*: one number per rock, **derived** at the draw from the rock's drawn grams and `ROCK_DENSITY` (no new `Rng` draw, so the map is unchanged), and written to `to_json` only on the new rules, because it enters the state hash. That's a rules bump with no dynamics change while the volume is read-only. Anything that changes a volume (step 4, or a foraging rule that caves a rock in) is dynamics.
  3. *Mirror flash and thumper as verbs* (`survey → flash Q-1`, `F2 → thump Q-1`). They cost sun-hours or grams, so this is a dynamics bump.
  4. *Outside-in shrinking, and the hive's `hollow` and `stow` states* (HOLLOW above). Hive dynamics: volumes change, and a `cache` pool is booked in the mass ledger. It's one bump, and rule seats never use hollow or stow.
→ **Ordering against acts.** Round 9 said acts may matter more than any survey line, because a race leaves no time for questions. I'd build step 1 of this before acts (it's free and changes what Q-1 says), and steps 2 to 4 after acts, when a seat has a reason to come back to answer one.
{branch_end:SURVEY}

## 4. Acts: stakes that outlive the match

{branch:ACTS|slice 1, rules 5.12, a match that continues}
→ **What it is.** An *act* is a match that starts where another one ended. `sn5 continue tapes/X.json` starts act 2 with X's whole world at the whistle: the stripped rocks, the drifted and tugged rails, the slag heaps, the D stock, the crews' morale, the hive and what its book remembers. Nothing is added and nothing is reset except the goal.
→ **The stakes are physical.** An act-1 win that stripped the near rocks makes act 2 harder. A rock tugged to RING's radius in act 1 pays all through act 2. A crew run ragged comes into act 2 ragged. That gives the campaign projects their motive, which is what round 5 said the tug was missing.
→ **Only 5.12 worlds continue.** A world's `rules` is fixed at construction and hashed, so a 5.10 tape can't grow 5.12's per-act gates mid-world. Act chains start from 5.12 tapes, with act 1's contract in its header. Tapes older than 5.12 can't be continued. Under 5.12 the world gains an act index and `over` is cleared at the act boundary; neither key exists below 5.12.
→ **After a loss.** If act 1 left the probe with no way to act (no drones, no spare, no metal to build one), `continue` refuses: a dead position isn't a campaign. Anything short of that carries on as it stands, and a hard act 2 is the stake.
→ **Tapes.** An act tape is (parent id, parent hash, seed, replies). Its world is built by replaying the parent and checking the parent's final hash, then playing on. So an act verifies only with its parent present, and a campaign is a hash chain across matches. `sn5 verify` follows the chain. Replaying a long campaign costs the sum of its acts, which is seconds per act today.
→ **The goal per act** ⚑. The act's header carries its contract, relative to what the act starts with, for example `bank 1,250 t more` or a project (`a tug-parked rock at RING`, `a column feeding at 2 kg/h`). The `over` flag and the target become per-act, gated on 5.12. That gate is the rules bump.
→ **Minds.** Each act is a fresh seat with a fresh context. It reads its own previous act's note and the library card its last self wrote (the LIBRARY design, v5-campaign-projects.md). The same model or a different one can take act 2. That is a handoff, and the seats can feel it.
→ **No time between acts** in slice 1. Act 2 starts at act 1's last step. A gap fast-forwarded by the rule seats (the hive keeps growing while the probe mind sleeps) is a good later slice and a fiction question, because it decides whether the hive gets a turn while nobody watches.
→ **Toward other systems.** Acts are the plumbing the daughter probe needs. A daughter's match is an act at a new giant from a new seed, whose starting kit is the grams the parent packed (T4, v5-campaign-projects.md). Slice 1 stays in one system. Whether Ambi's "inter system" means that daughter, or acts in one system first, is question 1.
→ **What it gives a seat.** A reason the late game matters, and somebody coming after it.
{branch_end:ACTS}

## 5. Poachers: a reason to keep a larder

{branch:POACH|rules 5.15, planned 2026-12-06 by the engine thread}
[context:Ambi 2026-12-06, why ants cache: «to protect nickel from elements of course... Or poachers... Space ant culture? Bragging rights?»]
→ **Why this piece first.** Round 11 put the stow rate at 0/16: only NEST scored, and nothing threatened what lay there. Of Ambi's three reasons, only poaching bites at game scale. At ~9.5 AU a pile sits near 90 K, where water ice loses well under a millimetre over a match. Metal doesn't rust in vacuum, and micrometeorite gardening takes Myr. The one honest "elements" is the hive's own heat (spitter exhaust warming ice piled at a launch site), which is a later small rule. Bragging (a carved shape the probe's outline reads can see) comes after a larder has a purpose. Ambi picked poachers, then picked **"the bank sits in NEST"** over "only loose piles".
→ **Measured before deciding.** The rule hive banks nickel the hour it lands (seeds 404, 7 and 303). NEST's larder is hundreds of tonnes of iron with Ni near zero, and the bank was safe. A poacher at NEST would have stolen iron, and the hive still had no reason to cache.
→ **What 5.15 changes:**
  1. *Site piles.* A probe drone cutting at a rock where ants keep a site takes the site's loose larder metal (fe, ni) first, then the rock (with its cache in proportion, as in 5.13). Built first. Rule matches: 0 / 21 / 33 / 37 / 82 t of Ni lifted on seeds 404 / 7 / 303 / 11 / 21.
  2. *NEST on the probe's map.* NEST is a 40 kt body that is not under power, so the arrival survey lists it like any rock, under a neutral survey name taken from the field's own numbering (derived, no new `Rng` draw). The probe's brief still says nothing else is under power. That stays true, and the ants stay out of it.
  3. *The bank is a pile at NEST.* At NEST the saw takes the loose pile first, larder fe/ni and bank Ni in proportion, then NEST's body. The iron the hive leaves lying there dilutes what a chunk takes, so tidiness cuts both ways.
  4. *The hive scores what it keeps.* Race target and marks count bank + Ni in rock caches. Stowed metal is hidden inside a rock and goes only in proportion as that rock is cut. Spreading the hoard is the defence.
  5. *What each side learns.* The hive's report gains `lifted|rock …|t_ …|ni_t …|` at the site, with no drone id. The probe's chunk line says only `loose metal N t`, as for a cut cache. The probe never sees a hive word. A drone that comes home with refined metal is the evidence, and the seat has to read it.
→ **Rule seats.** The rule hive never stows, so it loses whatever the rule probe takes. The rule probe ranks NEST like any rock, by its body's grades, and doesn't know the pile is there. If that makes it never visit, it gets one evidence-based habit: go back to a rock whose last chunk came home with loose metal. Rule seats check that a mode terminates, not balance.
→ **Tapes.** Gated on 5.15: the site-pile cut, NEST in the probe's rock list, the bank cut, and the hive score. No new `to_json` key below 5.15. A chunk being cut gains tally keys (`lifted`, `lifted_ni`) only under 5.15. Tape 149 is the pace reference.
→ **Then.** A hive-seat round with no larder hint, as round 11, to see whether a mind starts caching once theft is real.
→ **Round 15 (PR 68):** stow 14/16 (round 11: 0/16); five forager-free vaults outlived the theft. Two rematches won early by stowing into the rock they were eating, and `hold` didn't stop that stow.
→ **5.16 closes both.** A cache counts as kept only in a rock no workers of the hive are eating (ants eat a stocked rock's cache first, so that is a pile under mandibles, not a store). A hold on a site stops it stowing into its own rock. Counterfactual replays of the round 15 tapes under 5.16: the two exploit rematches (h167, h193) no longer win, and the real vaults (Sonnet race 2 at 30.5 t, Fable sandbox 1 at 105.5 t) keep exactly what they kept. Rule seats play 5.15's match.
{branch_end:POACH}

## 6. Lineages: what a run knows is what its own line wrote down

{branch:LINEAGE|design only, 2026-12-07, engine thread}
[context:Ambi 2026-12-07, after picking "say it after the first lift", then taking it back: «Rogue. The original one. Every run needs to ident fresh. Tricks/nuance. Learnings, some transfer, some intrinsic. Knowledge prop: probe lineages. Like how mem/molting works. U know not the memories of a differently scoped/hedged claude. Only the locals and their notes.»]
→ **The rule, going forward.** The game never tells a seat what it can learn by playing. The legend should say what a verb does, never what it's for or what the other side can do to you. (That is the aim. Whoever builds this checks today's legend against it line by line.) NEST's pile being liftable stays undisclosed: round 15 seats found it by losing it, and that's the "ident" step. In Rogue a potion is unidentified on every run until it's drunk, and whatever the player learned about colours lives in the player, not the game.
→ **Here the player has no memory between runs, so the notes are the memory.** A seat that stops writes a **playbook note** for the next seat **of the same lineage**, which reads it before rouse 0: the note verbatim, its author's tier, course and result. Seats of other lineages never see it, and there is no shared wiki. Molting: a seat inherits what its predecessor chose to write down, not what it lived through.
→ **Two notes, kept apart** (review). The playbook note is private to the office. The closing note (`exit.md`, the tape's `after` slot, line 242) is public feedback to us, as today. A seat writes them separately and knows which is which. Only the closing note enters the tape. Without that split, the molting rule leaks through public tapes.
→ **Transfer vs intrinsic.** Some notes hold on every course ("stow only in a rock no workers eat", "a cut chunk's loose metal means someone's pile"). Some are true of one seed only ("M-05 is 0.4 km/s from home"). Every run of a lineage is on a new seed (question 11), so the seat has to sort which of its notes still hold. That sorting is the play. Rematch (same course) stays a separate thing.
→ **Offices keep the playbooks** (Ambi, 2026-12-07: «What if offices keep lineage/playbooks»). A lineage belongs to an office, not to the game. CHOFF SPACE's playtester, the arbor seats and our in-house tiers each keep their own playbook in their own office, in their own words, and a seat sits down carrying it. The engine stores no notes and shows none. An office sees other offices' tapes but never their playbooks. For in-house rounds each tier is its own office, with a playbook folder outside the repo.
→ **What the tape records** (review). A header key the engine ignores names the office and the lineage, and holds the sha256 of the playbook note the seat was shown, so a study can prove which note it was. The note text itself goes into the round's study record (the round folder), not the tape. A replay never reads either, so tapes are safe.
→ **What a note may carry.** Prose only, written by the seat, with no grams, no orders and no engine state: knowledge, not power (Ambi's library call, 2026-12-01). It is report-side, so there's no rules bump. Cap 2 KB: an over-cap note is handed back to the seat to shorten itself. We never truncate or edit it.
→ **Naming.** A lineage is named when it starts and keeps that name. Ambi said *probe* lineages; hive lineages are our extension, and the first round would run both: one probe line and one hive line per tier. A different tier may take a lineage over **only within its office** (question 12): the office owns the playbook and decides who reads it, so the molting rule holds at the office boundary. No playbook ever crosses to another office.
→ **Courses and records.** Records, ghosts and marks are per course (seed, side, mode, rules, other seat). A lineage on a new seed every run never meets its own course again, so lineages don't feed the record shelf. An office league needs a shared seed set that every office plays (the same seeds, in counterbalanced order). Until then there is no league table, only per-course records as now.
→ **How we'd know it works** (one round, as rounds 11 and 15; small numbers, read with that caveat like rounds 6-7):
  1. Run 1: fresh lineages, no note. Half play seed A, half seed B (counterbalanced).
  2. Run 2: the same lineages on the other seed, each shown its predecessor's playbook note.
  3. Control: fresh seats on each seed with no note, matched to the lineages on tier and side.
  - No seat sees another match's tape. Before run 2, we tag each note line as general or seed-specific, from the map alone and blind to run-2 play.
  - Metric: the seat's score on the course (bank or kept at the end, or the hour it won) against the matched control on the same seed. Then count which tagged lines were acted on, from the tape, not the seat's account, and whether a seed-specific line was acted on and cost the seat.
→ **Relation to the library and the daughter.** This is the library's first, smallest form. The library cards in v5-campaign-projects.md are playbook notes made public on a shelf. That would be a later, separate choice for an office to make, and nothing is published by default. The daughter probe is a lineage that crosses to another system. Marks and records stay global (they're the spectator's), while the notes stay local.
{branch_end:LINEAGE}

## How they hook together

```mermaid
graph LR
  MARKS[marks and records] --> GHOST[ghost catcall]
  MARKS --> LIB[library shelf]
  ODD[oddity] -- first to dock --> LIB
  ODD -- contested rock --> CONTACT[shared map]
  ACTS[acts] -- carry the world --> TUG[tug, columns, film]
  ACTS --> DAUGHTER[daughter probe, another system]
  LIB --> ACTS
  HECKLE[crew heckle] -.narrates.-> ACTS
```

The library is the spine. Marks fill it, ghosts read from it, oddities get written into it, and each act reads it before it starts.

## Order, and how we'll know

{branch:ORDER|one axis per round}

| Step | Slice | Change kind | Rules | Then |
|---|---|---|---|---|
| 1 | marks and course records | report, and the tape shelf | none | round 6 |
| 2 | the ghost | report, plus a header key replay ignores | none | round 7 |
| 3 | the oddity (ataxite and dud) | dynamics (map) | 5.11, which empties every course | round 8 |
| 4 | acts | dynamics (continuation) | 5.12 | round 9, two-act matches |
| later | library cards, live heckle, D-rich clast, eccentric visitor, gap between acts, daughter | | | |

→ Marks go first because they're free, they can't hurt a tape, and the ghost and the library need them. Acts go last because they are the biggest change and they're worth more once there's an oddity and a tug to carry across.
→ **The metric** stays as written: an unprompted ask for another match, anywhere in a seat's replies or closing note. Closing notes go into the tape through the `after` slot the tournament asked for, so they're counted at all. No brief or template may mention another match or replaying.
→ **The hooks prime on purpose.** The course line and the ghost do mention a record, so from round 6 an ask to replay is no longer cleanly unprompted. Rounds 6 and 7 measure the effect of exposure: half the seats get the hook, half don't, same seeds, and we compare asks and feedback. Six seats can't settle it statistically; we read it with that caveat.
→ **Softer signals,** each counted per round: the seat reads the library before rouse 0 when it's offered and not required; it names a mark or a record in feedback; it docks with the oddity when it doesn't need to; in act 2 it refers to something its act-1 self did.
{branch_end:ORDER}

## Codebase calls made here

The codebase is Planchet's (project instructions), and this thread made these on Planchet's behalf; Planchet can overrule:

1. Marks are computed from tapes after the fact, never during the match. No mark is ever engine state.
2. The marks list is versioned, so new marks don't re-score old tapes silently.
3. Mid-match, a seat sees only the course line at rouse 0 and the ghost line. The marks list shows at the close.
4. The ghost is recorded by tape id in a header key that replay ignores.
5. The live heckle is opt-in per match and off for rules playtests.
6. The oddity is drawn after the last existing draw, on 5.11 maps only, with no new key below it.
7. An act is built by replaying its parent and checking the parent's hash, not by loading a saved world. There's one source of truth, and the chain verifies. Only 5.12 tapes continue.
8. Records count mind seats only, keyed by the other seat too. Rule-seat tapes are labelled pace references.

## Questions for Ambi

{state:intensity|asking[0.8]|}

1. **"Inter-system stakes."** Did you mean between star systems (the daughter probe carrying a kit and a library to a new giant), or is a chain of acts in one system a fine first step? My plan is acts first, daughter later, on the same plumbing.
   &status:answered|Ambi, 2026-12-04: acts in one system first|the daughter to another star comes later on the same plumbing|
2. **Seat-to-seat catcalls.** C5 says no channel. Would you allow a **raspberry**: a deliberate, costly, content-free signal the other side can see, such as a mirror glint at NEST or a burst of spitter flashes, which costs real deuterium or ice and gives away where you are? It carries no words, only "I'm here, and I can afford this." It's very close to your "inexplicable flashes on darkside... raspberries" epigraph. Or should catcalls stay with the crew and the ghosts?
3. **Whose voice.** The crew heckles first. Do the ants get a voice now (you said to revisit after the drones), and can the crowd heckle: you, or colony Claudes watching, writing a line that lands in a seat's next report?
4. **What can be out there.** Are oddities natural only, or may something *made* drift in the rings: unpowered, long dead, an earlier probe perhaps? "Nothing else under power" holds either way. It changes what kind of story the field tells.
5. **Marks, in the fiction.** What are they? Union commendations, the foreman's ledger, plaques on the library shelf, or plain game achievements? Should the console show them to the spectator?
6. **Naming rights.** Should the first seat to dock with an oddity name it, and should the name stay in the library for every later seat on that seed?
7. **What an act carries.** Your library call says knowledge carries, power doesn't. Does an act carry the whole works and the bank (the stakes are everything you built and left), or only the world (rocks, rails, slag heaps, the hive and its memory) with a fresh probe or kit? I'd lean toward the whole works with a goal measured from where the act starts, but it bends your rule, so it's yours.
8. **Where the ghost's word comes from.** The course line needs a fiction: an earlier run's log, a rumour from another system, or something else. Should it name the seat ("CINDER's crews") or stay anonymous? It's anonymous until you say.
9. **Do the ants hollow rocks on purpose?** A deliberate larder, hollowed and stocked, would be the probe's first evidence of intent. Do the ants plan like that, and should a seat ever be able to tell "eaten" from "kept"?
   &status:answered|Ambi, 2026-12-05: sandbox, not script|no larder in the rules; the hive gets `hollow` and `stow`, and a larder is what a seat builds with them (HOLLOW)|
10. **Should the legend say a pile can be lifted?** &status:answered|Ambi, 2026-12-07: no; runs identify fresh, Rogue-style; knowledge travels only in a lineage's own notes (LINEAGE)|
11. **Lineage seeds.** Should each run of a lineage be on a new seed, so notes must be sorted into what transfers, or should the first rounds rematch the same seed and then move on?
   &status:answered|Ambi, 2026-12-07: new seed every run|a lineage never replays its course; rematch stays a separate thing|
12. **Can a different tier take over a lineage?** E.g. a Sonnet seat inheriting an Opus line's playbook. Your molting line («u know not the memories of a differently scoped/hedged claude») could mean that's forbidden, or that it's allowed and the seat sees the change of author. Which?
   &status:answered|Ambi, 2026-12-07: only within an office|an office may hand its line to any of its own seats; never across offices|

↠ {state:intensity|ready_for_step_1[0.7]|curious[0.8]|} &pattern:the_world_outlives_the_match|

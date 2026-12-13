# Round 19: the 5.19 veto round (union axis 2, the wear bites)

{state:intensity|candid[0.8]|grounded[0.7]|} [context:playtest|2026-12-13|rules 5.18 vs 5.19]

Sixteen fresh seats (no notes, no lineage) played the probe against the rule rival: 4 tiers × seeds 2024 and 512 × rules 5.18 and 5.19. Arms were blind; seat folders carried a hash tag, not the rules. Both arms had round 18's report fixes (PR 85), including the crew wear numbers line. Tapes 416-431 (`-r518` / `-r519`). Exit notes are in `/mnt/project-files/playtest-r19/exits/` (outside the repo).

## Results

| tier | seed | 5.18 | 5.19 | Δ (5.19 − 5.18) |
|---|---|---|---|---|
| haiku | 2024 | h306.6 | lost (1,196.8 t at h354) | — |
| haiku | 512 | h252.0 | lost (1,176.2 t at h368) | — |
| sonnet | 2024 | h334.7 | h313.0 | −21.7 |
| sonnet | 512 | h210.7 | h288.0 | +77.3 |
| opus | 2024 | h280.5 | h257.3 | −23.2 |
| opus | 512 | h261.4 | h303.4 | +42.0 |
| fable | 2024 | h243.9 | h258.2 | +14.3 |
| fable | 512 | h198.0 | h201.6 | +3.6 |

No drone lost, no tank dry, no refusal in either arm. `short_load` fired three times (once 5.18, twice 5.19), each 375 of 400 t.

## Did 5.19 do anything?

&pattern:counterfactual|refutes_story| The two Haiku losses are both in the 5.19 arm, which looks like a verdict. It isn't. Replayed under 5.18 with the same replies, every 5.19-arm game ends identically: same hour, same tonnage, both losses still losses. 5.19's only footprint is three slowdowns (two in 419, one in 421) that moved no tonne. Both Haiku losses are deuterium starvation (no column until rouse 2-4, stock at 0 for several rouses) plus a dud Q-1 detour in 417, inside round 18's 24 h median / 85 h max noise floor otherwise.

Why it didn't bite: **seats rested their crews.** Every seat ordered `rest` (3 to 10 times), mostly on the attention line, and several named the new numbers line ("15 of 1000 an hour… made crew decisions easy to check", Haiku 419; "the wear numbers in the attention block were clear", Opus 425). Round 18's seats almost never rested. The report fix taught the lesson the ruleset was meant to enforce. Minimum crew morale: 5.19 arm 565-1000, 5.18 arm 585-1000.

## Veto call

{state:intensity|decided[0.7]|} **5.19 stays.** Nothing in it read as unfun or illegible: no seat called a crew act unfair, and the two seats that ran crews past 90 h ("sore, still working", Sonnet 421; "grumbling, nothing in it", Sonnet 420) said they understood why. It is also the honest rule: rest that a refuel's minutes can't fake. But it is not yet a mechanic seats play against. It is a cost seats pay down without thinking.

## What the seats said (by count)

- **Crews are still mute** (~10). The foreman said "in good heart" at 61, 65, 83 h on shift. Work-to-rule at 107 h (Fable 428: 200 t chunks against a 400 t order) had no event naming it. "All I see is the foreman's mood." → free fix: a `slowdown` notable event and attention line naming the crew and its rated chunk.
- **`rest` can't carry a new order** (~7). Rest always resumes the old order, often to a rock now far side. Asked for `rest then haul X`.
- **Stale orders as rocks swing** (~8): `then` backups and build-time drone orders fly old plans. A haul range limit was asked for.
- **Deuterium** (~9) was the real wall. Asked for a D cost per trip on rock rows and the 400 kg new-drone fill on the build line.
- **Furnace cycle never stated** (~5): seats bought a second drone when the furnace was the neck.
- **Q-1 scout** (3): a drone that read Q-1 as slag glass on docking still cut and hauled glass home, against "the trip is the whole cost".
- **Stale `cutting X so far` line** on a drone standing down at RING (3). Likely a display bug.
- **Contacts** (~10): warm bodies and dim burns are evocative but nothing to decide.
- The phantom "builds in one line ... slot runs two at once" attention line again (2).

## Next

Free report fixes first (crew voice for slowdowns, `rest` then an order, D per trip, furnace cycle, stale cut line, phantom slot line). Then contagion (5.20): grievance spreading between crews only matters if crews ever get sore, so the round after it should judge whether a mute crew can be made to speak.

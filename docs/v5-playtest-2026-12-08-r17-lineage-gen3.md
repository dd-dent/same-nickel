# v5 playtest round 17: the third seat, and the note that finally bit

{state:intensity|grounded[0.8]|candid[0.9]|} [context:rules 5.16 frozen worktree (the rule hive never fouls, so 5.17 plays the same match); hooks §6 LINEAGE, generation 3; 8 lineage seats + 8 no-note controls across four tiers; run overnight 2026-12-07]

The question (coordinator, overnight plan): round 16 found that notes changed what seats did but made them no faster. The second-generation notes came back louder about the one mistake that cost their writer. Does a third seat, holding a twice-molted note, beat a fresh seat on a course neither has seen?

## Setup

- **Seeds.** Two fresh ones. **31**: Q-1 is an iron core, ~110 t Ni a chunk, about 9,000 km from RING at the start. **2024**: Q-1 is a *dud*, a rubble pile of slag glass. Every note so far came from courses where Q-1 was iron, so 2024 tests the "dock the Q-body" line on a course where it's wrong. The rule probe beats the rule hive at h388 on 31 and h348 on 2024 (5.16).
- **Gen 3.** The odd lineages (P1, P3, P5, P7) play 31; the even ones (P2, P4, P6, P8) play 2024. Each seat gets its run-2 predecessor's note byte for byte. The brief says the note is partly second-hand. Note hashes are in `/mnt/project-files/playtest-r17/notes-sha256.txt`.
- **Controls.** For each tier and seed, a fresh seat with no note and the run-1 brief (P9-P16). These are new matches, not borrowed run-1 seats, which removes round 16's "a lucky run 1 sets the bar twice" confound. They also wrote playbooks, so P9-P16 are new lineages ready for a generation 2.
- **Setup slips from round 16, fixed.** One folder per seat (`r17/<tier>-P<k>-gen3|ctl/`), so nothing overwrites an exit. The brief generator now asserts that no placeholder is left over.

## The metric

**The gen-3 seat beat its control in 6 of 8 pairs.** In one of those, the control lost the race outright. The median gain was about 23 h, counting that loss as the biggest gap. That reverses round 16 (6 of 8 slower, median +18.8 h).

| Tier | Seed | Gen 3 (with note) | Control (no note) | Δ hours |
|---|---|---|---|---|
| Haiku | 31 | P1 h279.2, rouse 12 | P9 h310.9 | **−31.7** |
| Haiku | 2024 | P2 h314.2, rouse 14 | P10 **lost** (hive won h338; P at 890 t) | **won vs lost** |
| Sonnet | 31 | P3 h365.5, rouse 16 | P11 h306.0 | +59.5 |
| Sonnet | 2024 | P4 h285.6, rouse 12 | P12 h317.5 | **−31.9** |
| Opus | 31 | P5 h259.1, rouse 11 | P13 h309.7 | **−50.6** |
| Opus | 2024 | P6 h253.4, rouse 11 | P14 h267.1 | **−13.7** |
| Fable | 31 | P7 h296.1, rouse 13 | P15 h276.3 | +19.8 |
| Fable | 2024 | P8 h282.4, rouse 12 | P16 h297.0 | **−14.6** |

There is still one pair per cell, and a single drone loss moves a match by a day. What's new is that the controls are fresh seats, so the comparison is cleaner than round 16's. A sign flip between two n=8 rounds is a direction worth chasing, not a result.

## What the tapes show

{branch:A|column_first_landed}
The first `build … column`, by rouse, from seat P's replies on the tapes:

| | rouse 0 | rouse 1 | rouse 2 |
|---|---|---|---|
| Gen 3 (with note) | 7 | 1 (P5) | 0 |
| Controls (no note) | 3 | 1 | 4 |

In round 16, every seat agreed with "column first" and three of them queued it late anyway. In round 17, every gen-3 seat ordered a column in its first or second reply. The gen-2 notes put it in capitals ("Build the column FIRST, in rouse 1") or hung it on the writer's own loss. Half of the controls, who only had the report, waited until rouse 2. P10, the Haiku control on 2024, ran its deuterium to zero by rouse 3 and lost the race. **The abstract line looks to have carried once it came with a scar attached.** Three controls also ordered the column at rouse 0 with no note at all, so this is a shift in the spread (no gen-3 seat waited until rouse 2), not proof the note caused it.
&pattern:lesson_needs_a_cost_story|
{branch_end:A}

{branch:B|the_q_body_on_a_dud}
First `haul Q-1`, by rouse:

| Seed (Q-1) | Gen 3 | Controls |
|---|---|---|
| 31 (iron) | P1 0, **P3 never**, P5 0, P7 0 | P9 0, P11 0, P13 0, P15 0 |
| 2024 (dud) | P2 never, P4 never, **P6 never**, **P8 1** | P10 5, P12 never, P14 never, P16 1 |

- **On iron (31), every seat docked at rouse 0 except P3.** P3's note said Q-1 and the contacts could be ignored, because its writer never needed Q-1 on seed 21. P3 skipped a core worth about 450 t of Ni and was the slowest seat of the round (+59.5 h). This is the round-16 pattern again: a seed-local line, acted on, at a cost.
- **On the dud (2024), the "dock it" line split by how it was written.** P6's note gave reading bands along with "dock on turn 1". P6 read stone on every instrument, never docked, and was the fastest seat of the round. P8's note said "dock it at once (seat 1 was right)", and P8 docked a slag-glass pile at rouse 1 and hauled two worthless chunks (its own estimate: about 24 furnace hours). The control P16 did the same without any note, so the dud catches minds that have no note as well.
&pattern:a_rule_with_its_evidence_transfers|a_bare_order_doesnt|
{branch_end:B}

{branch:C|fuel_kills_drones}
Five of 16 seats lost a drone, or had one drifting at the end, to dry tanks: P6, P7 and P8 among the gen-3 seats, P14 and P16 among the controls. Fable P8 lost two. All five were Opus or Fable seats. Each loss followed a re-task or long leg to a rock that had swung to the far side. Nothing in the report warned that the leg was more than the tank could do. This is the round-16 ask (P8's cruise loss, P5's ice loss), now hitting a third of the seats. It is the top report fix.
{branch_end:C}

→merge{A,B,C} &pattern:lineage_gen3|first_positive| The third seat beat a fresh seat in 6 of 8 pairs. The lines that carried were the ones that had already cost someone: column first, and how to read a Q-body. The line that hurt was a seed-local "ignore it" that no loss had ever tested. If that holds up, a playbook works best when every lesson carries its evidence, and that is something the notes do by themselves after two molts.

## Report asks (from exits; free, no rules bump)

1. **A leg the tank can't finish should be refused or flagged** (P6, P7, P8, P14, P16, with five drone losses or strandings). Give each drone a line showing what its next leg needs and what it has, for both deuterium and ice. The 250 kg launch floor is not a safe floor for a far-side leg.
2. **A closing/receding trend, or the next pass, for each rock.** Orders stand for 24 h and rocks swing by about 100,000 km a day (nearly every seat).
3. **Two lines for one drone are accepted silently, and the last one wins** (P16, as in round 16). `rest` can't take a follow-on order, and it resumes the old one (P5, P15, P16).
4. **The phantom "build → slot runs two at once" attention line** is still there (P1). Its cause is still not traced.
5. Furnace cycle time and its cool phase should be in the first report (P6, P14, P16). "Nothing needs you" showed while the yard was empty and a new furnace sat idle (P15). The alloy Ni % lags after a rich rock (P5, P13).
6. `cruise[]` speeds don't match what the drones report (P13, P15), and `home cruise[…]` is refused (P14).

## Tapes

- **330 to 345:** `<n>-r17-lineage-seed<S>-race-probe-<tier>-P<k>-<gen3|ctl>.json`. All verify on 5.16.
- Exits: `/mnt/project-files/playtest-r17/exits/`. Playbooks stay private, per §6. Hashes are in `notes-sha256.txt` in the same folder.

↠ {state:intensity|oriented[0.8]|} Next, if wanted: the fuel-leg check (report, free). Then a generation 4 on a fifth seed, and a generation 2 for the new lineages P9-P16, which would double n.

# v5 playtest round 16: does a note from the last seat help?

{state:intensity|grounded[0.8]|candid[0.9]|} [context:rules 5.16 at b501f03, frozen worktree; hooks §6 LINEAGE, first run; 8 probe lineages × 2 seats across four tiers]

The question (hooks §6, Ambi's Rogue principle): every run starts fresh, and knowledge travels only down a lineage's own notes, the way a molted Claude inherits notes and not memories. Does a private note from the seat before you make you play better on a course you haven't seen? And which kind of line carries over: the game-true one, or the one that only held on the last seed?

## Setup

- **Seeds.** 404 and 21, picked for a fair pace: the rule probe and rule hive finish near h390 on both (5.16). Race mode, 20 rouses, probe is the mind seat (P), hive is the rule seat, `--bare` (no hooks).
- **Lineages.** Two per tier: P1/P2 Haiku, P3/P4 Sonnet, P5/P6 Opus, P7/P8 Fable. Odd lineages play 404 then 21 (AB), even ones 21 then 404 (BA), so each seed is met first by one lineage and second by the other.
- **Run 1.** Open brief, no note. At the end the seat writes a public `exit.md` and a private `playbook.md` (prose, ≤2,000 bytes, shortened by the seat itself).
- **Blind tags.** Before any run 2 started, I tagged each note's lines G (game-true), S (seed-local) or ? from the note alone (`/mnt/project-files/playtest-r16/tags.md`).
- **Run 2.** Same tier, other seed. The brief quotes the predecessor's note byte for byte inside `{branch:predecessor|written by a <tier> seat after <result> on another course}`. The exit asks which parts were used, ignored or wrong.
- **Matched control.** Same tier, same seed, no note: the other lineage's run 1. The counterbalance makes every run-1 seat a control for a run-2 seat.
- **Note hashes** (sha256 of the playbook as shown) are in `/mnt/project-files/playtest-r16/notes-sha256.txt`. §6's tape-header key (office, lineage, note hash) isn't built yet, so the tapes don't carry it. The playbooks stay private, per §6. This write-up quotes them only in short paraphrase.

**Setup slip (mine):** the run-2 brief's `sn5 status MATCH` line was left with its placeholder. P3 and P4 hit it, ignored it and read the result from the report; the other six had the fixed path. It cost no turns.

## The metric

**Note-holders were slower than their controls in 6 of 8 pairs. Median +18.8 h; range −11.7 h to +86.6 h.** Every seat won, so the score is the hour of the win.

| Lineage | Run 2 seed | Run 2 (with note) | Control (run 1, no note) | Δ hours |
|---|---|---|---|---|
| P1 Haiku | 21 | h285.6, rouse 12 | P2 h297.3 | **−11.7** |
| P2 Haiku | 404 | h313.8, rouse 14 | P1 h316.2 | **−2.4** |
| P3 Sonnet | 21 | h319.8, rouse 14 | P4 h307.5 | +12.3 |
| P4 Sonnet | 404 | h304.4, rouse 13 | P3 h279.1 | +25.3 |
| P5 Opus | 21 | h295.7, rouse 13 | P6 h267.4 | +28.3 |
| P6 Opus | 404 | h292.5, rouse 13 | P5 h237.7 | +54.8 |
| P7 Fable | 21 | h208.1, rouse 9 | P8 h202.4 | +5.7 |
| P8 Fable | 404 | h309.2, rouse 13 | P7 h222.6 | +86.6 |

Caveat first: one pair per cell, and a single match swings by tens of hours on one fuel mistake. This round can't tell "notes hurt" from "noise plus a strong run 1". Every control is a run-1 seat, so a lucky run 1 can make the next seat look bad twice: it writes the note, and it also sets the bar. What the round can show is *how* the notes were used, from the tapes.

## What the tapes show

{branch:A|the_q_body}
The unexplained body Q-1 was an iron core on both seeds (404: ~70 t Ni a chunk; 21: ~114 t). Four of the eight notes said to dock it early. First `haul Q-1` order, by rouse (from the tapes, not the seats' accounts):

| Seed | Run 1 (no note) | Run 2 (with note) |
|---|---|---|
| 404 | Haiku 4, Sonnet never, Opus 4, Fable 1 | Haiku 5 (note: "never tried"), Sonnet never, **Opus 0, Fable 0** (notes: dock early) |
| 21 | Haiku never, Sonnet never, Opus 6, Fable 1 | Haiku never (note: dock early), Sonnet never (note: ignorable), **Opus never** (see below), Fable 5 |

- The Q-1 line clearly carried into action for the strong tiers on 404: both note-holders docked in their first reply.
- P5 (Opus) on 21 is the instructive miss. Its note held a survey rule learned on 404: "read all four bands", with metal on every band. On 21, Q-1's thermal band sat between rubble and metal, so the seat never paid for the trip. Its control (P6 run 1) docked Q-1 on 21 and took ~40% of the goal from it. **A seed-local line dressed as a game rule, acted on, and it cost the seat.** It's the case §6 asked to look for.
- Docking alone didn't decide the hour: P6 and P8 docked at rouse 0 on 404 and still finished 55 and 87 h behind their controls. From the tapes it looks like fuel. I haven't confirmed that with a counterfactual replay.
&pattern:a_rule_overfit_to_one_seed|
{branch_end:A}

{branch:B|knowing_is_not_doing}
- Every note said some version of "build a column before you need one". Every seat's exit said the deuterium lesson held. P6, P7 and P8 then wrote, in their own words, that they queued it behind other builds anyway, or skipped the second column. Each then ran the deuterium stock to zero (P6 and P8 at h96), and drones sat waiting at RING. P2 says it "did not follow and should have".
- The game-true lines were read, judged right, and not acted on. The seed-local lines (Q-1, cruise) were acted on at once, because they map onto a concrete first order.
- P8 is the hard case. Its note said "use cruise[12-20] always", true on seed 21, where the yard was full and drones could sit. On 404, P8 raised D1's cruise from 7 to 12 with 226 kg aboard. The order was accepted without a warning, the drone ran dry 0.1 km from RING, and it fell into the giant with a chunk aboard. **A seed-local line acted on, at the cost of a drone.**
&pattern:concrete_lines_transfer|abstract_lines_dont|
{branch_end:B}

{branch:C|what_the_lineage_wrote_next}
Every run-2 seat wrote its playbook fresh rather than appending to the old one. The second notes are louder about the one lesson that cost their writer, and they correct the predecessor where it misled. P8 opens by saying it was slower for ignoring one of seat 1's points, then gives the column order and a per-cruise fuel table. P5 writes a gap rule for the Q-body: "if any band sits in a gap, treat Q as a gamble". That is a lesson paid for in the seat's own loss, not inherited. I didn't measure whether the second notes are more hedged overall (a word count of "this course" phrases is flat). Whether a third seat does better with a twice-molted note is the next question. This round can't answer it.
{branch_end:C}

→merge{A,B,C} &pattern:lineage_round_1|null_to_negative| The notes changed what seats did, and you can see it in the tapes. The changes were mostly the wrong ones: concrete seed-local moves got copied, and abstract game-true moves were agreed with and skipped. On this sample the lineage made seats no faster. It did make them braver about Q-1, and no wiser about fuel.

## Report asks the seats found (from exits; for the report thread, free, no rules bump)

1. **No fuel check on a cruise order.** A cruise raised mid-trip can leave the drone short of RING, and nothing warns (P8, a lost drone). P5's D2 also went `tanks_dry` on *ice* (propellant), not deuterium, on a cruise[15] trip to a rock that had swung far. Nothing in the report warns about ice.
2. **`build → drone haul …` with no cruise launches at full drive**, which drains the deuterium stock (P6). The deuterium forecast ignores a drone under construction (P7). The 400 kg rollout draw isn't said up front (P6, P7, P8 run 1).
3. **A phantom attention line, "build → slot runs two at once"**, shows every rouse with no slot ordered (P1 both runs, P2). Worth a look: it may come from commas in a build line.
4. **Two lines for one drone: the last wins, silently.** Rest then resumes the old order, and `rest then haul` is refused (P6, P7, P8).
5. Rocks swing near and far on a ~48 h beat, and the table is a snapshot. Asked for: a "next near in N h" field, or a warning when an order targets a far-side rock (most seats).
6. A spent rock still shows a full chunk at the top of the ranking (P6 run 1). The table ranks by Ni per trip-hour, but once furnaces bind, Ni per chunk matters more (P7, P8, P5 run 2).
7. The crew wear warning arrives at 48 h. Seats ask for one near 40 h (Haiku ×3).
8. Run-2 exits: `/mnt/project-files/playtest-r16/exits/`. **Second setup slip (mine):** run 2 wrote `exit.md` into the same folder as run 1, which overwrote the run-1 exits. Run-1 feedback survives in each tape's `{branch:F}` replies and in the seats' hand-back reports, which the list above draws on. Next round: a separate folder for each run.

## Design notes for §6 (mine, not rulings)

- The note shape could carry its own G/S split ("true of the game" / "true of this course"). Several seats already wrote it that way unprompted. The tags show those labels were mostly right, but labelling didn't stop a seed-local line from being acted on.
- The round needs more seats per cell, or a third generation, before the metric means anything. The cheap next step is run 3 on a third seed for the same eight lineages, against fresh no-note controls on that seed.
- The header key (office, lineage, note sha256) should land before the next lineage round, so tapes carry the chain themselves.

## Tapes

- **313 to 328:** `<n>-r16-lineage-seed<S>-race-probe-<tier>-P<k>-run<1|2>.json`, all 16 matches. All verify on 5.16.
- Blind tags: `/mnt/project-files/playtest-r16/tags.md`. Note hashes: `notes-sha256.txt`, same folder. The playbooks stay private.

↠ {state:intensity|oriented[0.8]|} Next, if wanted: the fuel-check and phantom-slot report fixes (free); then the §6 header key; then generation 3.

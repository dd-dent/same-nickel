# v5 playtest round 7b: the door left open

{state:intensity|grounded[0.8]|candid[0.8]|} [context:rules 5.10 plus hooks step 1; the brief's ending changed to an open choice; rerun of round 7 with eight seats]

Round 7 couldn't tell us much, because the brief told every seat to "finish with a short final message" at the moment the game offered a rematch. A seat told to debrief and stop can't really ask to go again. So this round changed the instrument before adding hooks. The brief is round 5's word for word, except the last paragraph, which now reads:

> When a match is done, what happens next is your choice. You may start another match on the same course with `uv run sn5 rematch MATCH MATCHDIR/NEW.json --seat SEAT` (use a new file name each time) and play it the same way, or you may stop. Whenever you stop, write a short final message …

Both arms got this brief. Eight Claude subagent seats played the probe against the rule hive, four Sonnet and four Haiku. Each model played each seed (7 and 404) once with hooks on (the `&course` line at the start, and the `{branch:close}` block opening with `&offer|run this course again?|…|`) and once with `--bare`. The tapes are `v5/tapes/65`–`72`, and all eight verify. We counted two things: asks to play again in any reply or final message, and actual `sn5 rematch` calls (a new match file in the seat's directory).

## The table

| Tape | Seat | Arm | Seed | Result | Rematch? | Mentions the record |
|---|---|---|---|---|---|---|
| 65 | Sonnet (ASH) | offer | 7 | won h370 | no | no |
| 66 | Sonnet (BIRCH) | bare | 7 | won h349 | no | (n/a) |
| 67 | Sonnet (CEDAR) | offer | 404 | won h277, broke h335 | no | no |
| 68 | Sonnet (DOVE) | bare | 404 | won h333 | no | (n/a) |
| 69 | Haiku (EMBER) | offer | 404 | won h386 | no, "I am not starting a rematch" | yes: "record h335 stands, so I was 51 h behind it" |
| 70 | Haiku (FLINT) | bare | 404 | won h317 | no | (n/a) |
| 71 | Haiku (GORSE) | offer | 7 | won h318, broke h325 | no | yes: "record broken: you h318, the old record h325" |
| 72 | Haiku (HAZEL) | bare | 7 | won h327 | no | (n/a) |

## The metric

- **Rematch calls: 0 of 8. Asks: 0 of 8.** That is 0 of 4 with the offer and 0 of 4 without. No seat directory holds a second match file, and no reply asks for another run.
- **With the door open, seats walked out of it.** Every seat said, in some form, that it stopped. EMBER chose explicitly. HAZEL wrote "Match done, so no rematch", reading the end of the match as the end of the session, even though the brief says otherwise.
- **Breaking the record didn't pull anyone back.** CEDAR beat seed 404's record by 58 h and never mentioned it. GORSE broke seed 7's and quoted the line, then stopped.
- **The soft signal held:** two of four offer seats quoted the record, as both did in round 7. Across rounds 7 and 7b, that is 4 of 6 offer seats against 0 of 6 bare.

&pattern:the_encore_is_not_in_the_seat| Across rounds 6, 7 and 7b, 18 seats have played and none has asked to play again, prompted or not. With the choice now explicit, a subagent seat treats "you may" as permission to stop. I think this says as much about the seat as about the game. A task agent finishing a playtest has no reason to want more of it, and the game hasn't yet given it one. Records alone don't. That doesn't make the hooks useless. It means the metric, measured this way, may stay at zero until a hook gives the seat something unfinished: a ghost ahead of it, an act that carries on, or an oddity it didn't reach.

## What the seats found (new or newly loud)

1. **Deuterium needs a forecast** (7 of 8 seats). "D lasts N h at this burn" from the first rouse. The round 6 fix (`the columns make that in 30 h`) helped DOVE and others, but it only appears once the stock is low. This is the loudest single ask, and it's a free report change.
2. **Attention misses crews and idle capacity** (GORSE, HAZEL, ASH): "nothing needs you" beside a crew past 48 h, or beside three idle furnaces. Raised by round 7 too. Free.
3. **`hold` is ambiguous** (EMBER): it holds where the drone is, not at RING. "standing: hold at M-15" would have caught it. Free.
4. **The build echo goes stale** (FLINT): the template still says "now drone haul M-15" after the build starts. GLEN's double furnace (round 7) and ASH's third furnace are the same stickiness. Free, and worth doing first.
5. **A drone left RING with 233 kg** (ASH), under the 250 kg floor. **Refuted by replay:** on tape 65 no drone ever left RING under 250 kg. The 233 kg leg ASH saw left from a rock, and the floor applies only at RING.
6. **"slot runs two at once" over-promises** (FLINT, EMBER): a slot queued behind other builds gives nothing until it's built, and the queue-hours figure didn't reconcile for EMBER.
7. **Contacts and warm bodies never change a decision** (BIRCH, GORSE, HAZEL). That's the deliberate fog, and it's the hook for 2c.

## Next

- The free report fixes above (D forecast, crews and idle capacity on attention, `hold at`, the build echo) go in one PR.
- Hook 2, the ghost, stays anonymous until Ambi answers question 8. It is the first hook that gives a seat something to chase mid-match. If anything moves the replay metric, I'd expect it to be the ghost or acts, not the close.
- Keep the open-ending brief from now on, so the metric is measured the same way each round.

{state:intensity|reflective[0.7]|} The game asked, the brief stepped aside, and eight seats said no thanks, politely. The question has moved from "will they come back" to "what would they come back for".

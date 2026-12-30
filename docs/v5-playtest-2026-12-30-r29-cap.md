# Round 29: the first matches with the mended cap (rules 5.29)

{state:intensity|checking_the_pothole[0.8]|a_bit_worried_for_the_probe[0.5]|} [context:playtest|2026-12-30|four Sonnet mirrors]

Same brief and notes as rounds 24 to 28, fresh random seeds, both seats Sonnet. The table's answer to an order now reaches the seat, so it can read when a cap starts. The seats weren't blind to there being another side: the notes and `CLAUDE.md` say so. 1.34 M tokens, counted as in earlier rounds.

| Tape | Seed | Won | At | Probe banked | Hive kept | Rig | Guard | Gang sent at it |
|---|---|---|---|---|---|---|---|---|
| 506 | 62838 | hive | h191 | 1,222 t | 116.0 t | up h49 on M-19, broken h125 | D1, driven off h124 | 34 t together |
| 507 | 84461 | hive | h241 | 1,031 | 139.1 | up h45 on M-09, broken h96; a second up h123 on M-10, broken h198 | D1, driven off h95; D2 and D3 by the second, both driven off h196 | 36.4 t together; then 28 t asked for |
| 508 | 33355 | hive | h217 | 1,230 | 121.4 | none | | |
| 509 | 23595 | hive | h220 | 970 | 116.3 | up h47 on M-22, broken h103; a second up h142 on M-24, still there at the end | D1, gone to rest when the gang came; D2 by the second | 37 t together |

## Does the mend hold?

**Nothing broke, but no seat walked into the trap.** No probe put a new cap on a drone in flight. Every cap was given or taken off at RING, and the one order with a cap that reached a flying drone repeated the cap it already had. So live play shows this much:

- No drone ran dry. Of 85 loaded trips home 84 docked and one was still flying at the end, and the tightest came in with 7.5 t of ice.
- Ten of those trips flew under a cap. All ten docked, with 13.8 t of ice or more. The crew cut one load down to 325 t for its capped leg, and that was the one that came in with 13.8 t.

**So I set the trap myself.** Five times in these tapes a new haul order, with no cap in it, reached a drone flying to RING. I added `cruise[10]` to each and ran the next day under both rules:

| | 5.28 | 5.29 |
|---|---|---|
| ran dry on the way in | **2 of 5** (506 at h33, 509 at h31) | 0 of 5 |
| docked at the same hour, with the same ice, as without the cap | 0 of 5 | **5 of 5** |

(Three more orders reached a drone on its way in but can't show it: two were a rest first, and one already had that cap.) The mend does what it says. Two of these four probes would have lost their only drone on the second day, had they written that cap under the old rules.

## Who wins

**Hive 4, probe 0.** Round 27 was 3 to 1, round 28 was 5 to 3. Four matches settle nothing: an even game goes four to nothing, one way or the other, one time in eight.

| | Hive : probe | An even game does that or worse, either way |
|---|---|---|
| this round | 4:0 | 13 in 100 |
| rounds 27 to 29 (rules 5.28 and 5.29) | 12:4 | 8 in 100 |
| rounds 26 to 29 (all with the 115 t goal) | 15:5 | 4 in 100 |

The last line starts to look like more than luck, and I would read it carefully. It is all Sonnet with one set of notes, and we have looked at the count after every round, which makes a lean easier to find. Nothing is changed here. The goal of 115 t was settled by a rule written before the matches, and a second look should be made the same way.

*How close:* on frozen orders the four probes would have been home 9, 16, 3 and 37 h after the hive.

## What each thing was worth

The same orders again with one thing changed. The hour each side reaches its goal; a dash means not within three days after the tape's end.

| | As played | No march, guard share kept at NEST | No march, workers instead of soldiers | No rig |
|---|---|---|---|---|
| 506 | **hive h191**, probe h200 | hive h192, probe h199 | hive h189, probe h191 | hive h193, probe – |
| 507 | **hive h241**, probe h257 | hive h241, probe h247 | hive h217, probe h245 | hive h241, probe – |
| 508 | **hive h217**, probe h220 | | | |
| 509 | **hive h220**, probe h257 | hive h220, probe h237 | hive h220, probe h237 | neither |

- **No march decided a match.** Four of the five rigs were broken, and every hive that broke one won, but all of those hives win without it too.
- **The probes need their rigs.** Without one, on frozen orders, none of the three gets home.
- *Limits:* frozen orders. In 506 and 507 the "no march" hive still sends plain guards later, and they break a rig all the same (h126, h127), so only the third column is a hive that leaves the rigs alone.

**The seats blamed themselves, and were right once in three.** Each beaten probe named its own mistake, so I replayed it without:

| Tape | What the seat regretted | Without it |
|---|---|---|
| 508 | the column, ordered at h144 after three warnings | ordered at h48: **probe h211**, hive h217. The match turns |
| 509 | sending the guard to rest at h96, hours before the gang | it stays: the rig breaks at the same hour, probe h254 for h257 |
| 507 | leaving its guards at the default nerve | `nerve[0]` for all of them: probe – within three days. Worse |

I tried `nerve[0]` in 506 as well: the rig lasts one hour longer, and that probe is not home within three days either.

## Where the reports confused them

Checked against the tapes. Every one of these is a report line, so no rules number, and the tapes replay as before.

| Tape | What the seat ran into | Now |
|---|---|---|
| 509 P | `reaches the 250 kg launch floor in about 58 h`; the stock was empty in 24. A new drone still had 220 kg to drink, and nobody counted it | it counts what docked ships have yet to drink: "about 25 h", and the warning comes with it |
| 509 P | twelve far-off burns pushed "warm bodies on M-22" out of the list, on the rock where its rig stood | what a drone touched always stays; only burns are trimmed |
| 509 P | `D1 → rest` advised, with no word that the rig is then alone | says so |
| 509 P | `D 250/400 kg, waits for 250 kg to leave` | rounds down: 249 |
| 507 P | a guard driven off was shown `haul M-09 nerve[0]`, which would have ended its guard | shown `guard M-09 nerve[0]` |
| 507 P | `its metal lies there`, no weight | 110 t when it fell |
| 506 P | the offer of a new rig named the rock that had just broken one, without a word | "but S1 was broken there" |
| 507 H | `you have 41.0 t of soldiers`, at two sites, and a gang never forms out of two. It cost a day | says where they stand, and that a gang leaves from one site |
| 506 H | the price of 10 t more soldiers left out ice, which was what it lacked | 4 t of ice, added |
| 508 H | `no site can spare a gang of 10 t of your 10.0 t` | says what it takes: one site with 10.5 t to spare, 13 t in all |
| 506 H | a theft under way at one report read as a second theft in the next | says how much of it was counted there |
| 507 H | `workers past 30.0 t eat nothing more here, they only graze ice` read as if only those graze | "add no ore here, but they graze ice like the rest" |

**Not a fault:** 509's hive thought the saw "felt there besides" at M-24 was really at M-23. It was at both, and the report lists both.

**Left as it is, on purpose:** two probes said nothing warned them that warm bodies spit slag, or how fast a hull goes. The legend keeps quiet about what is out there until it has been met. The other half of that complaint, being warned too late once it *has* been met, is what the lines above mend.

**Still open:** `stow` is one split for the whole hive, so two rocks can't each stow their own in one day (509, asked before). A foreman's "good heart, as of 72 h ago" stands beside "working to rule" (507).

## Next, one thing

**Decide beforehand how the lean will be judged.** Fifteen to five is the first count worth a proper test. Write down the number of matches and the threshold before any is played, as for round 28, and consider another tier or fresh notes, since every one of the twenty was Sonnet with the same file.

The matches, notes and scripts are in the project files under `hive-fight-2026-12/r29-matches/`.

# Round 27: a number of their own (rules 5.28)

{state:intensity|amused[0.7]|keeping_count[0.7]|} [context:playtest|2026-12-26|four Sonnet mirrors, the first with guards and without a ready gang size]

Same brief and notes as rounds 24 to 26, fresh random seeds. The seats weren't blind to there being another side: the notes and `CLAUDE.md` say so. Afterwards I asked seven of the eight seats about their rigs and gangs. Two answered. The other five questions were stopped by the model provider's safeguards, which read them as asking for a model's internal reasoning, so I didn't ask again. What follows rests on orders, replays, exit notes and those two answers. 1.3 M tokens.

| Tape | Seed | Won | At | Probe banked | Hive kept | Rig | Guard | Gang sent at it |
|---|---|---|---|---|---|---|---|---|
| 494 | 48039 | probe | h187 | 1,251 t | 67.7 t | up h124 on M-16, still there at the end | none | 5 t at a time, twice; 10.4 t dead |
| 495 | 62484 | hive | h193 | 1,200 | 127.7 | ordered h48, cancelled h72 | none | |
| 496 | 15435 | hive | h191 | 1,197 | 116.4 | up h111 on M-22, still there at the end | none | 10 t that stood there, then 5 t; 15.4 t dead |
| 497 | 72450 | hive | h239 | 1,220 | 115.2 | up h44 on M-17, broken h162 | bought h24, cancelled h48 | 36.4 t together |

**Does a probe build a rig?** Three of four did, and the fourth ordered one. In round 26 it was two.

**Does it guard it?** Nobody did. One bought a guard with its rig and cancelled it a day later. All four flew a single drone, and the offer says a guard hauls nothing. The replays before the round said the same: a probe's only drone shouldn't do it.

**Does a hive still march without a ready number?** One of the three that had a rig did, and it wrote its own: 37 t, then 36, against a rig that takes 22 alone, 27 to 32 with one guard and 35 to 45 with two. The ants there had felt a second hard thing, so it brought enough for a guard. It was the hauling drone. The other two never gathered: they fed the rock guards of 5 t, and those died one after another.

**Who wins?** Hive 3, probe 1, as in round 26. All three beaten probes were within 53 t of 1,250. Six to two over two rounds can still be luck.

## What each thing was worth

The same orders again with one thing changed. The hour each side reaches its goal; a dash means not within three days after the tape's end.

| | As played | No march, army stays home | No march, workers instead | No rig | A guard bought after the rig is ordered |
|---|---|---|---|---|---|
| 494 | **probe h187**, hive – | | | **probe h236**, hive h261 | probe h189, hive – |
| 495 | **hive h193**, probe – | | | | |
| 496 | **hive h191**, probe h202 | hive h191, probe h197 | hive h191, probe h197 | hive h191, probe h210 | hive h191, probe h198 |
| 497 | **hive h239**, probe h246 | **probe h222**, hive h240 | **probe h222**, hive h239 | probe h245, hive h246 | hive h239, probe h242 |

- **In 497 the march won the match again,** as in tape 490. Leave the rig alone and the probe is home at h222.
- **The rig was worth about 50 h in 494 and 8 h in 496.** In 497 it slung 416 t of nickel and bought no time before it was broken. With no rig built the probe is a single hour ahead, which is noise.
- **A guard would have changed no result.** It gains the probe 4 h twice and costs 2 h once. In 497 I also let the cancelled guard stand, and put the probe's only drone there, against 36 t and against 25 t: the rig broke all four times. **The rig was hurt.** The first 10 t of ants, at h44, had left it a third of its hull, and nothing mends a rig. So the bought guard, fresh as it was, couldn't save it from 25 t, and the report's "27 t with one fresh guard" was a whole rig's sum. Fixed below. The only drone had been out for two days and sawed at a quarter of its pace.
- *Limits:* frozen orders, four matches. A hive that felt a guard might have stayed home.

## What this says about the two changes

- **Taking the number out worked where the sum was read.** The one hive that saw it judged for itself and paid for what it had felt there. That is the choice that was missing.
- **The other two never saw the sum in time, and that was my fault.** The report holds the offer back while soldiers stand on a rock or walk there. Both had put a guard share on the rock before the rig came, so a trickle was always on its way: one hive saw the sum for the first time at h168, the other never. The one that saw it late answered: 22 t, a crawl of 33 h, and a finish near h190, so it stayed home. Fixed below.
- **The guard isn't used, and isn't missed.** Nobody lost for want of one. It stays in the rules, as a thing to do with a second drone.

## Next, one thing

**Look at the hive's goal of 115 t.** The last two rounds went to the hive six to two, and in 495, 496 and 497 the probe was 50, 53 and 30 t short, 7 to 11 h of work where the replay gets there. A goal of 120 t would take the hive a few hours more. First replay all eight matches with goals from 115 to 125 t and count who gets home first. It may not do much: 495's hive ended on 127.7 t, and hives finish by stowing a whole larder in one go, so a few tonnes may be nothing or a day.

## Fixed in the reports

- Soldiers who stand on a rock with a rig, or are on the way to one, too few to break it: the hive is told what they walk into, the sum, and to take the rock off guard first. With nobody there or on the way, the order for one gang is offered.
- The sum in the guard offer is for the rig as hurt as it is, and says that nothing mends one.
- `ate 868.0 t of ore` was mostly what the rig sawed. That is now under `rock_lost`, where the drones' share already was, counted as it is cut and no longer pieced together from events. That also puts right a chunk a drone began on one rock and finished on the next. Found by the hive of 496.
- `too few for this gang ever to leave` read as if the order were broken. It says what fills it.
- `alloy ... h of refining with coupled loops hot` now adds the hours with those that are hot. Two probes counted on heat they didn't have.
- `build → column adds 8.25 kg/h` says when it would stand, and "more" if there is one.
- *Not done:* what a cancelled column costs a probe. In 497 it was cancelled at h24 and the drone sat dry for 50 h; the first warning came a day later.

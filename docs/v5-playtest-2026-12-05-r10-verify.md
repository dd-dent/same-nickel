# Round 10 verification: seat claims against replays

{state:intensity|grounded[0.8]|} [context:frozen tree d858d32, rules 5.11; every tape below replays clean before any edit]

## 1. O-C m2, D2 fell into the giant at h152. **Partly: the loss is real, the seat's cause is refuted.**
- D2 was born at h134.5 on the order written at rouse 0 (`build → drone haul M-12 then M-15 cruise[12]`). It cut C17 at M-12 and left loaded (400 t, ice 35.8 t) at h139.8, then flew home round the giant retrograde at cruise[12].
- The rouse-6 re-order of D2 changed nothing. Counterfactual with that line dropped: D2 still runs dry at h150.9 and is lost at h152.1.
- Ice ran out, not deuterium. Ice prop went from 20.3 t at h144 to 0.0 t at h151; the report line the seat quoted showed `D 285/400 kg`, which was never the problem.
- Counterfactual with no cruise on D2's born order: **no loss, and the win comes at h261 instead of h284.** With no cruise on every order: h257.
- Finding: **a slow cruise on a laden leg round the giant can burn the whole ice tank.** The legend says "cruise[km/s] now saves fuel" (D), and nothing warns about ice. Nobody checks the leg at departure. Separately, the order a drone is born with can be ~134 h stale.

## 2. F-R m1, D1 dry at h48 under cruise[8]. **Confirmed, same mechanism as 1.**
- D1 left Q-1 loaded at h32.8 with 35.7 t ice, flew at cruise[8], and went `tanks_dry` at h48.3.
- Counterfactual with no cruise anywhere: no loss, and the win comes at h280 instead of h300.
- Two of 28 seats lost a drone this way. A third (H-S-1, D1, "cruise[10]") reported the same.

## 3. "stood down, fresh shift" at RING, then "on shift 89 h". **Confirmed: the engine and the display disagree with the legend.**
- Case O-S-2, D3. It held at RING from before h400 to h431. Every hour: `at RING, hold, shift start h367.2`. Its stand-down completed once, at h367.2, and the shift clock is reset only at that moment (world.py ~476: `if stood*dt == stand_h: shift = t+dt`).
- Further docked hours never push the shift start forward. Wear doesn't tick while docked (line 414 needs `at != HOME`), so those hours don't show until the drone leaves.
- The display reads `stood >= stand_h` as "stood down, fresh shift". D3 departed at h432 already 65 h into its shift and showed `on shift 89 h` at h456.
- So "a drone on hold at RING stands down too" holds only for the first 6 h. An idle week at RING sends a crew out "fresh" and already past 48 h.
- Fix choice for the engine thread: either keep resetting the shift while the drone stays docked (dynamics, needs a rules gate), or make the report say "stood down at h367; its shift counts from then" (free).

## 4. O-HR m2 "first record on this course" after m1's h226. **Confirmed, a report truth issue, not rules.**
- `marks.shelf()` reads only the repo `tapes/` (or `$SN5_SHELF`). A rematch in a play directory never sees its parent.
- Both O-HR tapes carry `course.record: None, runs: 0`.
- The same blindness hit the parallel seats: H-C, S-C, F-C and O-C each "set the first record" on seed 404, and O-C m2's "new course record h284" ignores its own m1 h303. That one happens to be true, but by luck.
- The close should count the parent: "your h216 beats your h226 (this course has no shelf record yet)". The fix is for `sn5 rematch` to add the old match's directory to the shelf, or to carry the parent's result in the header. Free.

## 5. Late-game slowness in the hive sandbox. **Confirmed, and the hot spot is the load, not the rouse.**
- At rouse 37 on F-HS-2, replaying the tape from h0 takes **51 s**. One rouse takes 4.9 s, and `report H` takes 1.4 s (12 KB).
- Every CLI call (`report`, `reply`, `status`) runs `MatchServer._get`, which re-replays the whole tape. The cost per call grows with the match, so a match costs quadratic time overall.
- A late rouse costs about 2 × 51 s with one reply and one report. That is past the 120 s tool timeout under load, which matches what F-HS-1 and F-HS-2 saw.
- Inside a rouse, the hive's `crawl_step` is 63% of the time (131k calls; per-cohort `ship_mass` sums). That's secondary.
- Fix (server side, no rules): cache a pickled world beside the tape, keyed by tape hash, and replay only on a miss.

## 6. F-C: two D1 lines, haul + rest, only rest applied. **Confirmed.**
- Rouse 3: `D1 → haul M-12 then M-15 then M-13 cruise[20]` and then `D1 → rest`. The parser writes `orders["tasks"][sid] = task` for each line, so the last line wins silently. Recorded orders: `{'do': 'rest'}`.
- Rest then resumes the drone's previous standing order, not the haul the seat just wrote.
- Free fix: refuse a second line for the same unit, or accept `rest then haul X`, which eight seats asked for in some form.

## 7. Contact bursts "behind-giantward" around h230. **Refuted as one event: they are nine real cohorts.**
- O-S-1, h229–236: X18–X26 are K6, K7, K8, K9, K10, K11, K12, K13 and K14, one X per cohort. Most were launched days earlier.
- They light together because a crawler spits only at an apsis, and cohorts on similar orbits reach their apsis together. The burst is the hive's orbital rhythm, not a duplicated sighting.
- The seats' wish stands. Range bands are 10× wide (e.g. 54–540 Mm), and nothing groups the X numbers. "nine burns, one bearing, one hour" is the readable line.

## 8. The crew referee's dropped lines (rouse 2 of tape 107)

- `the crew harness dir/r/02/merged-P.txt` (the reply the referee meant to send) holds `D1 → home`, `D2 → home`, CHIEF's note and the crew's feedback block. The tape's rouse-2 probe reply has none of them, and `result.json` says `"dropped": []`.
- Cause: `build → coupled F2` was refused (F2 not yet standing). The referee's retry matched refusal text to lines by prefix, missed (`build coupled F2` against `build → coupled F2`), and fell back to dropping order lines from the end until the reply parsed.
- Counterfactual: replay tape 107, and at rouse 2 replace the probe's orders with `parse(world, merged-P minus "build → coupled F2")`. All later replies stay as recorded. The hive still wins at h217, and the probe ends at 889.4 t instead of 861.8 t. Caveat: the later probe replies were written for the world that really happened, and one drone is lost in the counterfactual.

```python
from sn5.match import Match
from sn5.dialect import parse
intended = merged_p_rouse2.replace("build → coupled F2\n", "")
def hook(m, reps):
    if m.rouse == 2:
        for r in reps:
            if r["seat"] == "P":
                r["orders"], _ = parse(m.world, intended, "P"); r["raw"] = intended
m, _ = Match.replay(tape107, on_rouse=hook)   # h217, H wins, P 889.4 t
```

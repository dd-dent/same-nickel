# Same Nickel works console

{state:intensity|grounded[0.8]|}

The spectator page for v5. It is the works console of the ring station: an orbital plot, a foundry camera on each spin furnace, a ledger to the gram, a teleprinter of engine events, and a tray of the seat's dispatches. Everything it draws comes from `sn5 stream` output plus the tape (for the replies). It blends the three spectator prototypes: the observatory's true-scale zoom and furnace, the tape theater's scrub, dispatch subtitles and hash badge, and the foundry ledger's gram accounting.

Published as a private artifact: https://claude.ai/artifact/3PR5FsF3oNJfamxuzWF9rU (same files as this folder).

## Run it

```
cd v5
uv run python console/build_data.py     # re-cut data/ from tapes/*.json
python3 -m http.server -d console 8000  # then open http://localhost:8000
```

You can also drop any `sn5 stream` .jsonl, with its tape .json, onto the page.

## What the console reads

| From | Used for |
|---|---|
| `system` | the giant, its shadow (the same cylinder as `system.sunlit`), every rail, rock pools, mirror radius |
| `frame` (every 600 s) | drone positions (Hermite between frames; a docked drone rides its body's rail exactly), burn phase, furnace stage, temperature, molten fractions, hub and rim mass, disc radius, focus, stocks, `mass_g` and `ni_g` |
| `event` | the teleprinter, the time-rail ticks, plume flashes, Mond loop activity, the disc's hub and rim split (`disc_formed`), spin rate (`spun_up`) |
| `end` | the verified seal and how the match ended |
| the tape | dispatches: register, orders, log, note, feedback, the raw reply, and the per-day state hashes |

## Guesses on the page

- The works layout at RING: where the furnaces, dishes, yard, slag heap and loops sit. The stream gives no positions. Dishes are drawn as 4 km parabolas with a 3 km focal length.
- Slag heap drawn as a ball at 3 t/m³.
- The rouse length (24 h) is taken from `cfg.ROUSE_H`, not from the stream.
- Plume direction: toward the target while decelerating, away while accelerating. The stream does not carry thrust direction.

## What the stream is missing

Noted for the engine thread; the console works around each one.

1. **Replies.** The stream has no `reply` lines, so the console needs the tape beside it. A `reply` line at each rouse (seat, register, orders, log, note, feedback) would make a stream self-contained.
2. **Velocity and thrust.** Frames carry position only. Speeds are differenced from 10-minute frames and lag a burn. `vx, vy` and a thrust vector per ship would fix the plume and the readouts.
3. **Burn plans.** A trip lasts about 40 minutes, so 600 s frames are coarse. A `burn` event with `t_flip` and `t_arrive` (as the observatory proposed) lets a viewer draw the trip exactly.
4. **Holdings.** `moves` carry totals, not element splits, and rock pools, yard mass, exhaust and `ice_skimmed` never appear after the header. The ledger shows them only as "elsewhere", by difference. A periodic `ledger` line with every holder's pool would let a viewer check its fold to the gram.
5. **Furnace timing.** No stage timer or start time, so stage progress is inferred from frame boundaries (±10 min).
6. **What the seat saw.** No report or fog per seat. Needed for a "whose eyes" toggle once the hive arrives.
7. **Rouse hashes.** The per-day state hashes live only in the tape's `summaries`.
8. **Places.** No positions for the works, and `lit` is for RING only.

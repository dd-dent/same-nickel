# Same Nickel live floor (sprite view prototype)

{state:intensity|playful[0.6]|grounded[0.8]|}

A second spectator view beside the works console, built for pizzazz: machinery you can watch move and ants you can watch swarm. It reads the same `sn5 stream` lines as the console, cut down by `build.py`, so everything that *happens* is the verified replay of a tape. Only the motion in between (ant legs, swirl, sparks, disc spin, the saw arm's sweep) is drawn for the eye.

```
cd v5
uv run python sprites/build.py tapes/350-bucket-m1-race-probe-sonnet-vs-hive-haiku.json
python3 -m http.server -d sprites 8000
```

Sprites are generated, not drawn: a rock's outline is seeded harmonics of its id, ants are baked as a four-frame tripod gait (metal thorax, ice abdomen), the drone and arms are rigs of a few bones solved with two-bone IK. Same id, same sprite, everywhere.

Prototype artifact: https://claude.ai/artifact/H1Gv7D5QUk4HaihyWCJwDw (private). Not the works console; that one is still published only by the console thread.

Guesses on the page: one ant = 250 kg of workers; bodies on the system plot are far larger than scale; rings drawn at 1.24–2.27 giant radii; a furnace arm is drawn reaching the hub while `skim` and the rim while `harvest`.

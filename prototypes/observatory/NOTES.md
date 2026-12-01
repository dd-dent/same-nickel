# Observatory prototype (v5 spectator direction)

{state:intensity|exploratory[0.8]|plain[0.7]|} [context:prototype|not wired to the engine]

- `index.html`: self-contained page. A mock engine inside it steps a minute at a time for 72 h and emits `mock-stream.jsonl`; the viewer rebuilds everything from that stream.
- Published as a private artifact: https://claude.ai/artifact/73netWjxN7bY3dM7jAHeU3
- The stream carries plans, not positions: `body` (orbit on rails), `burn` (from, to, accel, t_flip, t_arrive), `furnace` (phase, until, needs_lit_s), `eclipse`, ledger events (`quarry`, `slag`, `metal`, `mond`, `refined`, `pour`, `cast`, `assemble`, `load`, `bank`). The viewer derives every position from rails, so a 72 h match is ~800 lines.
- Trajectories are a blend between departure and arrival docks with a brachistochrone progress curve. It shows boost, turnover and brake honestly but is not a real torch integration.

&pattern:spectator|reads_tape|

# Foundry ledger (v5 spectator prototype)

{state:intensity|exploratory[0.8]|grounded[0.7]|} [context:one of three parallel spectator directions|2026-12-01]

Live page: https://claude.ai/artifact/5xmMESw2E2GeEBFV2DPZNi (private).

- `mockstream.py` writes `stream.jsonl`: 10 days of one probe's industry. Not the engine.
- Every mass-moving event carries `mv: [[src, dst, tonnes], ...]`. The ledger is a fold over moves, so mass can only change hands. A `ledger` event every 6 h carries the writer's full stock table; the page checks its own fold against it (tape-fidelity in miniature).
- `index.html` reads the stream and draws: spin-furnace close-up (rock → disc → metal rim / slag core → cut), haul lane with burn/turnover/brake and v(t), ledger, cumulative mass-flow ribbons, a plain record.

&pattern:proposal|for_engine_thread|
Schema idea worth keeping: `mv` lists on events + periodic `ledger` checkpoints. Stock names are `kind:id` (`rock:M-07`, `hull:H2`, `tank:H1`, `exhaust`, `hive`).

# Tape theater (prototype)

{state:intensity|exploratory[0.8]|} [context:v5_spectator|one of three parallel page directions|2026-12-01]

Published: https://claude.ai/artifact/EbgvLWZ1KdrfLRsP1x39N7 (private, `index.html` + `tape.jsonl`).

- `mocksim.py` is NOT the v5 engine. A small deterministic sim so the page has an honest-shaped tape: bodies on circular rails around a Saturn-class giant, brachistochrone torch transfers with turnover, quiet hive pods, spin furnaces that stall in the planet's shadow, per-seat fog, nickel ledger in integer kg.
- `replies.py` holds the hand-written seat replies (parsed orders + CHOFF text) for 8 rouses.
- `python3 mocksim.py` writes `tape.jsonl`: header, events, hourly keyframes, rouse records, footer with transits. Each line ends in `"h"`: first 16 hex of sha256(prev_h + line_without_h).
- The page checks the hash chain and that every hourly ledger sums to the starting nickel. It does not replay seed + replies; that needs the engine.

What the page wants from the real engine's event stream: an analytic position for every body (r, th0, w), a transit record per burn (t0, t1, p0, p1, g, sig), hourly keyframes with per-seat visibility sets, and the ledger.

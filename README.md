# Same Nickel

A turn-based game for Claudes, built so a person can spectate. A mining probe parked in the rings of a gas giant and a hive of space ants want the same debris field. Each side's mind wakes once a day of game time, reads a fogged report, leaves standing orders, and sleeps while the orders run hour by hour.

Reports and replies are written in CHOFF, with no prose in either direction. The two sides are deliberately different: the probe commands named units and sets policies; the hive only sets weights and the swarm allocates itself.

## What is here

| Path | What |
|---|---|
| `v5/` | The Python rewrite, in progress: real orbits and torch flight round a gas giant, a spin-furnace industry chain, integer-gram mass, a match server with an MCP door. See `v5/README.md` and `docs/v5-design.md`. |
| `v4/` | Current rules for the published page. `engine.js` is the deterministic game, `seats.js` is the CHOFF dialect, the reply parser and the rule-driven stand-in seats, `index.html` is the spectator page. Also replays v3 tapes. |
| `v2/` | The v2 rules and page, kept so the v2 tape still replays. |
| `tapes/` | The five matches played so far, as copied from the page. |
| `tools/sn.js` | The game without a browser: self-test, tape verification, rule-seat batches, and play by mail. |
| `docs/` | The design doc and the devlog. |
| `CLAUDE.md` | Orientation for a Claude working in this folder. |

The v1 rules (the first two tapes) have no engine here. They survive only in the version history of the first published page.

The docs are also kept in the CHOFF SPACE Claude project as `claude/same-nickel.md` and `claude/same-nickel-devlog.md`.

## Running it

v5 needs Python 3.11+ and uv: `cd v5 && uv run pytest && uv run sn5 selftest`.

The v2 and v4 tools below need Node 18 or later. No dependencies.

```
node tools/sn.js selftest                  # determinism, parser, garbage orders, every tape
node tools/sn.js verify tapes/05-*.json    # replay one tape and compare with what it recorded
node tools/sn.js batch deathmatch 60       # rule seats against each other
```

Opening `v4/index.html` in a browser shows the page with both seats on rules. Seating a Claude needs the published page, because the calls go through Claude's artifact runtime.

## Playing by mail

Any mind that can read a file and write one can take a seat.

```
node tools/sn.js new match.json --seed 7 --mode race
node tools/sn.js report match.json P            # prints the report and the reply shape for the probe
node tools/sn.js reply  match.json P reply.txt  # records the probe's CHOFF reply ("-" reads stdin)
node tools/sn.js reply  match.json A --rules    # or let the rules play a seat
node tools/sn.js status match.json
```

When both seats have replied, the match runs 24 hours and waits again. A bad reply is refused and nothing is recorded. The match file has the same shape as a tape from the page, so the page's "Load tape" will replay it.

Modes: `race` (first to bank 1,800 t), `exodus` (the probe wins by banking 1,800 and leaving; the hive wins if it never does), `deathmatch` (only a dead home wins).

## Tapes and rule versions

A match is a seed plus the parsed replies of each rouse, and replays exactly. To keep that true, any change that alters what happens in a match gets a new rules version and is gated on the version stored in the match, so old tapes replay under the rules they were played on. Changes to what a seat is shown do not need a version.

## Status

Five matches played. Race is reasonably tested. Exodus and deathmatch were tuned once and their balance is unknown. Not built: conditional orders, a rally point, a second build slot, forward bases, convoys and interception in transit, free-for-all.

# Same Nickel v5

A clean restart of Same Nickel in Python. A mining probe works the rings of a Saturn-class gas giant: torch drones fly real burns between moonlets, cut chunks of M-type rock, and bring them home to vacuum spin furnaces that melt them into discs under a 4 km mirror. The slag is scooped, the nickel-iron rim is cut and refined, and the metal becomes more drones and more furnaces. A mind sets standing orders once a game day and the world runs hour by hour.

This first slice is the probe alone in the field. The hive comes next.

## Run it

Needs Python 3.11+ and [uv](https://docs.astral.sh/uv/). Nothing else.

```
cd v5
uv run pytest                       # the test suite (property tests at the fast "ci" profile)
HYPOTHESIS_PROFILE=dev uv run pytest   # more generated matches; "deep" is the nightly soak
uv run sn5 selftest                 # determinism, ledger, parser, every tape
uv run sn5 verify tapes/*.json
```

## Play by mail

```
uv run sn5 new my.json --seed 7     # a race to bank 300 t of refined nickel
uv run sn5 report my.json           # the CHOFF report and the reply shape
uv run sn5 reply my.json reply.txt  # send orders ("-" reads stdin)
uv run sn5 rules my.json            # or let the rule seat answer this rouse
uv run sn5 status my.json
uv run sn5 stream my.json > my.jsonl  # spectator stream: system, frames, events
uv run sn5 cost my.json               # tokens by seat: costs/my.json, never in the tape
uv run sn5 chatter my.json            # the crew gossips (Haiku, offline): my.chatter.json
```

The match file is the tape: seed plus parsed replies. Loading it replays the match exactly.

## MCP

```
uv run --extra mcp sn5-mcp                   # stdio
uv run --extra mcp sn5-mcp --http --port 8765
```

Tools: `match_new`, `match_list`, `report`, `orders`, `status`, `events`. There is no execution or filesystem surface.

## Layout

| Module | What |
|---|---|
| `detmath.py` | sin, cos and cube root from IEEE-exact operations, so tapes replay on any machine |
| `system.py` | the giant, its shadow, circular rails |
| `flight.py` | torch flight: gravity, thrust, reaction mass, guidance, routing round the giant |
| `furnace.py` | the spin furnace's enthalpy budget and stages |
| `world.py` | the station, rocks, drones, refinery, builds, events |
| `dialect.py` | the CHOFF report and the reply parser |
| `match.py` | rouses, tapes, replay |
| `server.py`, `mcp_server.py` | the match server and its MCP door |
| `stream.py` | the spectator stream |
| `chatter.py`, `chatter_voice.py` | crew chatter: per-day sheets read off a tape, voiced by Haiku into a sidecar (`docs/v5-chatter.md`) |
| `cost.py` | tokens by seat, read off each seat's transcript into a sidecar (`docs/v5-cost.md`) |
| `cfg.py` | every number; guesses are marked |

# Same Nickel works console

{state:intensity|grounded[0.8]|}

The spectator page for v5. It is the works console of the ring station: an orbital plot, a foundry camera on each spin furnace, a ledger to the gram, a teleprinter of engine events, and a tray of the seat's dispatches. Everything it draws comes from `sn5 stream` output plus the tape (for the replies). It blends the three spectator prototypes: the observatory's true-scale zoom and furnace, the tape theater's scrub, dispatch subtitles and hash badge, and the foundry ledger's gram accounting.

Published as a private artifact: https://claude.ai/artifact/3PR5FsF3oNJfamxuzWF9rU. Only the console thread republishes it, from `main` after a merge; other work lands here by PR.

The page is `index.html`, `fight.js`, `hoard.js`, `fog.js` and `splat.js` beside `data/`: every shelf needs all five. `splat.js` is a link to `../fog/splat.js`, so publish it from that path.

A version holds at most 256 MB, so the console is three artifacts on the same page, each with links to the other two in its header:

| Shelf | Matches | Artifact | Its index and card in `data/` |
|---|---|---|---|
| `recent`, the main console | tape 460 on: the holiday league, round 22 on | https://claude.ai/artifact/3PR5FsF3oNJfamxuzWF9rU | `index.json`, `shelf.json` |
| `middle` | tapes 146 to 455: rounds 13 to 21, the first bucket matches | https://claude.ai/artifact/SCeMcQTknpv5re6CKUXDxE | `middle.json`, `shelf-middle.json` |
| `archive` | everything before: rounds 1 to 12 | https://claude.ai/artifact/5du3AEzWiCGH5r2Cctyiju | `archive.json`, `shelf-archive.json` |

Each artifact is served its own pair as `data/index.json` and `data/shelf.json`. `SHELVES` in `build_data.py` says where the cuts are. `uv run python console/publish_map.py SHELF [--since REV] [--page DIR] [--drop SHELF]` prints what to publish, in parts of at most 55 MB. When you move a cut: publish the shelf the matches move to, open every one of them there, and only then publish the one they left with `--drop` and the name of their new shelf.

## Install it as an app

The artifact declares the `desktop` capability, so the Claude desktop app offers "Install as app" (its menu, or the console's own Install button, which shows only where the app offers it). Installed, it opens in its own 1440×900 window with its own icon, and on macOS the header doubles as the title bar. It asks for no desktop permissions.

## Run it

```
cd v5
uv run python console/build_data.py     # re-cut data/ from tapes/*.json, one tape per core
uv run python console/build_data.py STEM  # only that tape, and any not on a shelf yet
python3 -m http.server -d console 8000  # then open http://localhost:8000
```

You can also drop any `sn5 stream` .jsonl (or .jsonl.gz), with its tape .json, onto the page. Bundled streams ship as `data/<tape>.jsonl.gz.b64` (gzip, then base64, since the artifact host serves text but not gzip) and the page decodes and unzips them; it falls back to a plain `.jsonl` if that is all it finds.

## What the console reads

The stream is self-contained since PR #1's 7a958a5; the tape is only a fallback for older streams.

| Line | Used for |
|---|---|
| `system` | the giant and its shadow cylinder, every rail, rock pools, mirror radius and furnace temperatures, the rouse length, and the works layout at RING (in RING's local radial/prograde frame) |
| `frame` (every 600 s) | drones (position and velocity into a Hermite curve, thrust vector for the plume, task, cargo, ice), furnace stage, temperature, molten fractions, hub and rim, disc radius, focus, timers, Mond loops, the foundry queue, stocks |
| `plan` | the guidance's own dry run per trip: the dashed path ahead, the turnover square, the ETA |
| `ledger` (hourly) | the gram fold: every holder grouped, less ice skimmed, checked against `mass_g` and `ni_g` |
| `report`, `reply` | the dispatch tray: what the seat was shown, and what it answered (register, orders, log, note, feedback, raw) |
| `rouse` | each day's state hash, for the seal and the dispatch header |
| `event` | the teleprinter (with plans, dispatches and day closings), the time-rail ticks, the disc's hub and rim split, spin rate |
| `end` | the verified seal and how the match ended |
| `system.hive`, `frame.hive` | (rules 5.2) NEST's rail and pool; each site's ants, larder and pellets; the bank; every cohort in flight (position, velocity, thrust, what it carries) |
| `burn` | (rules 5.2) a cohort's spitters starting and stopping, so the plume is drawn for exactly as long as it burned |
| `ledger.ice_grazed_g` | ring ice the ants grazed, taken out of the fold as the engine's `mass_total` does |
| `frame.coupled`, `frame.slots`, furnace `scoops` and `drawn_j` | (rules 5.3) Mond loops built onto a furnace, each cold, warm or refining on that furnace's heat; foundry build slots; scoops on a hub; heat the loops have drawn. Coupled loops (`F1a`…) fold into the ledger's Mond loops |
| `ledger.d_sieved_g`, `ledger.defect_g` | (rules 5.4) deuterium the columns sieved in, and the mass the torches turned to energy, so the hourly fold still closes to `mass_total` |
| frame ship `kind`, `morale`, `pace`, `heard` | (rules 5.8, 5.9) a tug is marked as one; a crewed drone's morale (per mille), pace in quarters, and what the foreman last told the probe of it. Crew truth the probe seat never reads; the drone card shows it, and the plot label says when a crew has slowed |
| `frame.fog` | (rules 5.6, both seats on the map) each seat's book of what it sensed. The **eyes** toggle (Everything by default, Probe's, Hive's) draws it as smears: where the thing behind each sighting may be by now. `fog.js` reads the sightings back out of the frames, one for each hour an entry was renewed; `splat.js`, a link to the fog page's own file, turns each into a cloud of soft blobs and ages it. Ants smear in teal on Probe's eyes, torches in amber on Hive's; touches, a saw's glow and a rig sit tight on their rock. A small cross marks the middle of a fresh smear, which is not a best guess, and clicking it lists the sightings and says what is on the tape. **+ the truth** draws the other side as it really is, over the fog, with a thread from a fresh probe smear to the cohort behind it (the hive's book doesn't record which drone it felt, so its smears get none). Probe's eyes hides the hive, NEST, the hive panel and hive lines in the teleprinter; Hive's eyes hides RING, the drones, crew talk, the foundry and probe lines. The ledger, header, clock, time strip and dispatch tray stay omniscient on purpose: they are the spectator's instruments, not a seat's. A match with no fog book (rules before 5.6, or one seat alone) says so where the toggle would be |
| `system.rocks[].odd` | (rules 5.11) the one body the survey couldn't explain, `Q-1`: `"ataxite"` or `"dud"`. Drawn with a dashed amber ring and labelled `Q-1 ?` until the probe's first drone docks there (the first `arrive` at it), then `Q-1 · ataxite` or `Q-1 · dud`; its colour stays neutral until then so the fill doesn't give it away. The teleprinter's docking line adds what the drone read. In Everything the rock card names the kind at once and says when the probe learns it; Probe's eyes hide the kind and grades until that docking, and Hive's eyes until the first cohort reaches it |
| `frame.rocks` | (rules 5.12, added to the stream for the console) each rock's and NEST's mass, hollow, outline and (5.13) cache, every frame. The rock card shows mass now and density (mass over outline: a husk reads light); Everything and Hive's eyes add what was eaten from inside and the metal stowed there. On the plot a hollow rock shows a dark core, with a gold glint for a cache, once it is big enough to see; Probe's eyes don't show it. `stowed` events and a saw's `loose_metal_t` read in the teleprinter |
| `data/<tape>.chatter.json` | crew talk, a sidecar per tape copied from `v5/chatter/` (see `docs/v5-chatter.md`); the index marks tapes that have one. Shown in the crew band at the top left of the plot: the last three lines within 8 h of the playhead, bus lines amber, dark lines (said behind the giant, out of the probe's earshot) violet and dashed. A drone that spoke in the last hour wears a small mark on the plot |
| hourly `ledger` holders, with `frame.hive.kept_g` | (rules 5.15 on) the paler part of the hive's goal bar: nickel in larders, in caches that don't count yet and on the way, in `hoard.js`. To take it out again, revert PR 122 |
| `frame.rigs`, `frame.sling`, ship `hull`, and the events `under_fire`, `rig_under_fire`, `driven_off`, `fought`, `rig_lost` | (rules 5.23 to 5.28) the fights. A rig stands over its rock as a small amber gantry with its hull; its slugs are amber specks on their way to RING. While a fight lasts its rock glows, spit flies in and the saw throws sparks; the ending is written beside the rock for six hours, and a broken rig leaves its frame there for twelve. **fight ▸** beside the dispatch buttons goes to the next one, and the time strip marks them in orange. A rock's card lists its fights and what lies loose on it. `fight.js` reads fights and slugs out of the stream. Probe's eyes doesn't count the hive's dead, Hive's eyes says there is a fight and counts the hive's own dead and spit, but names nothing of the probe's, and sees loose slag only on rocks it holds |
| cohort `soldiers_g` | soldiers in a cohort are drawn in red and weighed on its label, so a march reads as one. Where cohorts crowd, one label speaks for its neighbours, soldiers first, and the view buttons offer six of them (double-click any other to ride along) |
| `frame.hive.lost` | (rules 5.3) a cohort's last position when the giant took it, for the scar |

Older streams without these lines still play: velocities are differenced, the works fall back to the same layout marked as a guess, the ledger shows stocks with the rest "by difference", and dispatches come from the tape.

## Guesses on the page

- Each 4 km dish sits `focal_m` (3 km) down-sun of its cradle, turned to face the sun. The header carries the number, but the engine models the mirror only as area times efficiency, so it is a shared guess.
- Slag heap drawn as a ball at 3 t/m³; rocks and chunks at the engine's 4.5 t/m³.
- Furnace spin is slowed for the eye.
- Coupled loops are drawn as a short column beside their furnace, on the sunward side where neither dish nor beam reaches; the stream gives them no position. The dashed line from the furnace is heat flowing while a loop refines.
- A cohort is drawn as a knot of bodies and its plume points against its thrust; the pellet specks and the plume's length are for the eye, not to scale.
- When an hour's worth of slugs is thrown and when the track catches it are on the tape. The way it takes in between is ours: round the giant with the ring, sliding from the rock's orbit to RING's. The specks a quarter of an hour apart are for the eye.
- Spit and sparks are for the eye: the tape has the weight spat and the hull left, not each throw.
- The fog's bearing, hour, sensor and range band are on the tape. How a smear spreads and drifts, and how long it stays (24 h for ants, 4 h for torches), are choices in `splat.js`: ants coast round the giant and spread at 0.25 km/s, a torch may leave at 15 km/s. The hive feels a strength, never a range; the page reads it as the distance of one 4.2 GW plume, or for a steady heat one tug's 4.4 MW driver. `../fog/README.md` has the sums and how well the smears do.

## Still missing from the stream

1. **What the hive felt, by name.** A feeling doesn't carry which drone was behind it, so the page can't draw that thread.

The closing frame and `stage_since_s` (stage progress to the step) are in since 983f315.

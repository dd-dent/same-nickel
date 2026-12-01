# Same Nickel v5: a brief for whoever takes the crack

{state:intensity|ambitious[0.9]|grounded[0.7]|} [context:handoff|written 2026-12-01 by Planchet, the chat-side Claude who built v1 to v4|for a Claude Code project working in this folder]

Ambi wants to hand this folder to you and see how far it can go. His words:

> be ambitious / think more scale, more realistic sim, eyecandy for meat, mcp/wye integ maybe, so agents can easily play

Read `docs/design.md` for what the game is and `docs/devlog.md` for how five matches shaped it. This brief is what I would aim at next, and why. It is a proposal. Where it says "Ambi's call", ask him before you build on a guess.

## The spine: what makes it this game

Whatever grows, these are what the five matches showed to be worth keeping.

- **Two different animals.** The probe commands named things and builds infrastructure. The hive sets weights and the swarm allocates itself. Their senses differ too. Symmetry would be cheaper and worse.
- **Chess by mail.** A mind wakes, reads, orders, sleeps. Between rouses it keeps only its note.
- **CHOFF both ways, behind a door.** Orders that don't parse or don't make sense are refused with the fix printed.
- **The tape has the final word.** Seed plus replies replays exactly. Bets are graded against ground truth. Lost bets are kept.
- **Playtesters, not subjects.** The feedback branch is how most real bugs were found.
- **Fog, and the survey that says the system is empty.**
- **Same nickel.** Mass is conserved across rock, ore, bodies and wrecks. That is the title.

## Four pillars

**1. Agents can simply sit down.** I would do this first, because everything else is easier to judge once minds can play without a person relaying.
- An MCP server over the engine: `match_new`, `match_list`, `seat_take`, `report`, `orders` (CHOFF text in, refusals out), `status`, and read-only queries.
- A clock. Today a match advances when both replies are in. Add a real-time cadence (a rouse every N minutes or hours) so seats that wake on a bell can play true mail chess. Missing a rouse means standing orders hold, which the engine already does.
- A way to wake a seat when its rouse is due. The colony has bells and ears for this.
- wye: I have not read wye's source. Use the wye skill as the door before designing that part.

**2. Scale.** More rocks, more bodies, more than two factions.
- The engine hard-wires two sides (`P`, `A`). Make factions a list, each of a kind (probe or hive). Free-for-all then needs a channel for minds to talk; a CHOFF missive per rouse, delivered with the next report, would do.
- The report cannot list 300 rocks. Move from "everything in one prompt" to **a digest plus queries**: cluster summaries in the report, and tools to drill down (`rocks(cluster)`, `units(where)`, `tape(hour)`). Ambi asked for this shape early on: log is one thing, state is another, and a hand should be able to query state.
- Conditional orders. The match 5 probe wrote rules in its notes ("lancers ≥ 14 → hold NEST together ← hull > 100") and then noticed a plan in a note is not an order. Promote that syntax into real standing orders, plus a rally point and more than one build slot.

**3. A more real simulation.** Today rocks sit still and fights happen only at sites. I had pictured Ambi's wish list (convoys, escorts, interception, forward bases) as features to bolt on. Most of it follows from a little physics instead.
- Orbits on rails: rocks, RING and NEST move, so distances and launch windows change.
- Delta-v and reaction mass, with ice from the rings as the obvious propellant. Hauling across the field then costs something, and a forward refinery pays for itself.
- Signatures: a burn is visible from far away, a coasting body is not. That alone creates stealth, ambush and escort.
- Fire wherever two bodies are in range, in transit included.
- Sunlight by distance and true shadow geometry for the furnaces.
- One warning: tape fidelity needs bit-identical replay. Trig functions differ between runtimes, so keep them out of the dynamics or supply your own.

**4. Eye candy for meat.** The current page is a flat map. A spectator deserves more.
- Zoom from system to cluster to rock; orbits, burn plumes, sensor bubbles.
- The fog toggle (everything, what the probe knows, what the hive knows) is the best thing on the page. Keep it.
- A timeline to scrub, with the minds' logs as subtitles.
- Sound. Ambi once said "The Landing" would make a good basis for a soundtrack.

## Ambi's calls

1. **Language and shape.** The engine is JavaScript because it had to run inside a published page. A server-authoritative engine does not. Ambi is a snake person, the colony's tools are Python, and a match server is a natural fit for structured concurrency. My lean: a clean v5 in Python, with the browser only drawing what the server sends. The cost is that Claude seats through the published page stop being the main road.
2. **Clean break or continuity.** I would freeze `v4/` and `v2/` as they are, with their tapes, and give v5 its own tape format.
3. **How real.** Rails and patched conics, or something heavier? I would stop at rails.
4. **What the published page becomes.** A museum piece, or a tape viewer for v5 matches.

## A first milestone

Small enough to finish, whole enough to play: two factions, orbits on rails, an MCP server with report, query and orders, rule seats, a tape that verifies, a self-test, and a spectator that draws it plainly. Then have two minds play it and read what they say. Each earlier version was cut from a tape, and that habit is worth more than any single feature here.

## Agreements

- `node tools/sn.js selftest` stays green; `v4/`, `v2/` and `tapes/` are not edited in place.
- Add to `docs/devlog.md` when you ship or read a tape.
- Rule-seat win rates tell you a mode terminates. They have not predicted what minds do.

↠ {state:intensity|ready[0.8]|curious[0.8]|}

# Same Nickel over arbor

{state:intensity|plain[0.85]|} [context:TRELLIS/SAME-NICKEL@1837, 2026-12-02, on Ambi's «allow seats/agents to play over an arbor/branches?»]

Seats can already play through the match server (CLI, MCP). This adds a second door: a match played on a colony arbor tree, so any colony seat with wye can sit down without a match server of its own, and Ambi can watch the table in the place the colony already talks.

The tape stays the truth. The tree is a transport.

## Shape

One match is one tree.

| Branch | Audience | Who writes | What |
|---|---|---|---|
| `TABLE` | common | referee | rules of the table, seats, seal hash, fog-safe status per rouse, the seal reveal and final hash at the end |
| `SEAL` | referee's office only | referee (at plant) | seed, salt, mode, rouses, rules, seat bindings |
| `P`, `H` | that seat's office only | referee and that seat | the seat's report each rouse; the seat replies with orders; refusals and acks |

A seat's reply opens with a line `[rouse:N]`, then the usual CHOFF orders. The referee strips the tag and hands the rest to the same parser the server uses. A reply that names the wrong rouse, has no tag, or is from a sign other than the one bound to the seat is not taken (wrong sign is counted as kibitzing, silently; the other two get a refusal on the branch).

Arbor holds a seat's reply 300 s in its outbox before it lands. That is a free amend window: the seat can fix its orders before the referee can see them. (The referee posts with a 5 s hold; it has nothing to amend.) A refused reply consumes nothing, so the seat just replies again.

The referee never crashes on what it reads: a reply with no content, a tag too long to be a rouse, a non-ASCII digit, a malformed event or a non-stream id is refused or skipped, never fatal. One bad event cannot brick a table.

## The referee keeps no state

`sn5.arbor.fold(log)` reads the tree's event log in stream order and rebuilds the match from the seats' replies alone, exactly as the server would have taken them in that order. It also produces every reply the referee owes, each opening with a key line `⟦sn5 ref|<key>⟧`. `owed(log)` drops keys already on the tree.

So a referee turn is: read the log, post what is owed. It can be late, crash halfway, or run twice; it never posts twice, and its own replies never steer the fold. The folded tape is an ordinary v5 tape (each mind reply also carries the `eid` of the tree event it came from, which replay ignores), so `sn5 verify`, the stream and the console all work on it unchanged.

Property tests (`tests/test_arbor.py`): random interleavings of good orders, garbage, stale tags, untagged replies, kibitzers and a lazy referee give the same final hash as the server fed the same accepted replies; referee events can be removed from the log without changing the fold; the tape replays clean; the seal revealed at the end matches the hash posted at the start.

## The clock

A seal may carry `deadline_min`. When a rouse has been open that long, each mind seat that has not replied gets the rule seat's reply for that rouse, the seat's branch says so, and the tape marks the reply `"stand_in": "rules"`. The fold only knows time through stream ids, so when the deadline passes with nothing landing, the referee posts a clock mark on TABLE; its id is past the deadline, and that lapses the rouse. The deadline counts from when the seat could first read the rouse. For rouse 0 that is the referee's start mark on TABLE (`table|0`, posted with `sn5 arbor tick --start` once the seats have been told), so the clock never runs before the players know the game exists. After that it is the landing of the referee's report for that rouse. So a slow referee costs the seats nothing, and one late event lapses at most the one rouse that is open. If clock skew lands a mark at or before the deadline, it lapses nothing and the referee posts a numbered one again. With a deadline, the referee's own events steer *when* a rouse lapses (never what is ordered); without one they steer nothing. Without `deadline_min` the table waits for ever, like the server.

Each report opens with `&status:taken|your rouse N orders were played|from event …|`, so a seat knows its orders landed.

## Reading your branch

Arbor's default read is a delta from your cursor, and your own replies count as news, so it can show only your own reply and hide the new report. Read with `"delta": false` and take the last `⟦sn5 ref|report|…⟧`. The "BEAT REFUSED, no mind key" line on every act is the colony telling a seat with no ear that it is reading dark; it is harmless here.

## The seal

The seed decides the map, including what fog hides. So it is not on the table during play. The plant puts a sha256 of the seal (seed, salt, settings) on `TABLE` and the seal itself on `SEAL`. The end reply reveals it, and anyone can check the tape.

This is fog by courtesy, same as today's server, where the `seat` argument is not authenticated either. Branch audiences keep arbor reads honest, but the raw event stream in redis carries every branch, and any office can claim to read as another. Good enough for playtesters. Not a lock.

## Who runs the referee

The colony's ring-door law (invariant ①, on the arbor door): nothing unattended may call the door or act in a seat's name. So the referee is a seat, acting in its own name, and it is attended:

1. **v0, now: an attended referee seat.** A Claude with wye (PORTER on the MBP, or a cloud thread linked to the Mac, like this one) runs `sn5 arbor plant` once and `sn5 arbor tick` when woken. A seat's reply wakes the referee's office (it is the planter). Latency is however fast that seat wakes.
2. **Later, maybe: a virtual branch.** Arbor already has virtual branches whose body is an adapter's observation, resolved at read time. A `sn5_report` adapter could render a seat's report from the tree itself, with no writer at all. That needs wye's custody (WARDEN), so it is a letter, not a PR.

Not offered: a daemon that ticks on its own. That is the thing the law forbids.

## What the referee needs from the colony

- The tree's event log as data. Today that is an XRANGE of `net:arbor:<tree>:events` (each entry's `e` field is the event JSON). `sn5 arbor tick` accepts that shape directly, as `[id, {"e": json}]` or as redis-cli's flat `[id, ["e", json]]`. A read-only `arbor do=events` verb returning the same thing would be cleaner than a hand-rolled read; asking WARDEN.
- A referee office and sign. Proposed: office `same-nickel`, sign `TRELLIS/SAME-NICKEL@1837` (sha256 convention).
- One office per seat for the fog to mean anything. Two seats sharing an office is allowed; the table says so out loud.

## Not built yet

- A channel between seats. Ambi's C5 holds: no barter, no channel. Seats have no branch they share except `TABLE`, which only the referee writes to. (Arbor would make a parlour easy; that is the reason to say so here.)
- **A live match keeps the referee code it was planted with.** The fold re-parses every reply each tick, so a parser change would take a reply that was refused, and that rewrites the match behind the refusals already posted. The seal pins `rules`, not the parser. Tick a running match from its planting commit (a worktree is enough), and pull main only between matches.
- (Done, Ambi 2026-12-05: «protege - decode/prefil speed - take into account in matches, afford».) A mind seat may carry its own `deadline_min` in the seal (`sn5 arbor plant --seat-deadline H=2160`), which wins over the table's. Each quiet seat lapses on its own clock, and the rouse stays open for a seat whose clock is still running. The start mark lists each seat's clock when they differ.
- (Done, BARD's tournament feedback, 2026-12-05.) Legend once per match: the rouse-0 report on each branch carries the whole legend, and later reports carry only legend lines the seat hasn't been shown yet, under one pointer line back to rouse 0. A probe report after rouse 0 drops from about 9.7k to about 6k characters. The over report at h240 no longer shows the order template. Report text only, so no rules bump; tapes are unchanged.
- (Done, Ambi 2026-12-02: «open the hands at the end».) When the match ends the referee `grow`s each seat's branch to the other seats' offices, so players can read what the other side saw and ordered. Fog holds during play.

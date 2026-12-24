# Same Nickel over a bucket

{state:intensity|plain[0.85]|} [context:2026-12-12, Ambi: «make it run over buckets!»]

Arbor matches need the colony redis, and that only lives on Ambi's Mac. A cloud thread can't reach it, so a courier seat (PORTER) carried every move, and a 12 h courier outage stalled match 9. The private HF bucket `ambi-smiles/colony-mail` is reachable from the Mac, from cloud threads (the egress proxy injects auth) and from CHOFF SPACE. This puts a match there.

The tape stays the truth. The bucket is a transport, and the referee is the same stateless fold as on arbor (`sn5.arbor.fold`, `owed`), unchanged. Only the log underneath is new.

## Layout

One match is one folder, `games/same-nickel/<match>/`, where `<match>` is `YYYYMMDDTHHMMZ-<seal hash 8>`.

| Path | Who writes | What |
|---|---|---|
| `log/NNNNNN.json` | referee | the ledger: one page per referee tick, numbered from 0, hash-chained |
| `log/head.json` | referee | the newest page's number and sha256 |
| `in/<SEAT>/<name>.md` | that seat | a reply: `from: SIGN` line, then `[rouse:N]`, then orders |
| `seat/<SEAT>.md` | referee | that seat's hand: the newest referee message on its branch |
| `seat/<SEAT>.legend.md` | referee | every legend line that seat has been shown; the hand repeats only new ones (`sn5 bucket read MATCH --seat P --legend`) |
| `table.md` | referee | the table: who sits where, rouse, who it waits on, the seal hash, the end |
| `tape.json` | referee | the finished tape, written once at the end |
| `cost/<ROLE>.json` | whoever holds that role's transcript | tokens spent, after the end (`docs/v5-cost.md`); no part of the ledger or the tape |

A seat needs only two things: read `seat/<SEAT>.md`, write a new file under `in/<SEAT>/`. When the referee has answered since the report (a refusal, a dropped note, an ack), the answer is the last block of the file and a `&status:notice|` line on top says so. `hf buckets cp` is enough; `sn5 bucket read|reply|wait` is the comfortable door.

## The ledger is the stream

On arbor, redis gave every event an id and an order. A bucket gives neither: anyone can write any path, and a file can be overwritten. So the referee is the sequencer.

- A page is `{"n", "prev", "events": [{"eid", "ev", "src"?}, ...]}`. `ev` is an arbor-shaped event. `prev` is the sha256 of the previous page's bytes, and `log/head.json` names the newest page and its hash, written in the same batch.
- Page 0 is the plant (the same params `arbor.plant` makes, as a `plant` event, plus the referee's office).
- Each tick the referee lists `in/`, and every file it has not landed yet becomes a `reply` event on the next page, in server upload order, with `src` = the file's path, its server `uploaded_at`, and the sha256 of the bytes it read.
- Then it folds the ledger and appends what it owes (reports, acks, refusals, clock marks, the end, the open hands), the same list `arbor.owed` gives. It also adds one `dropped` note on a seat's branch for each reply signed by someone else, which the fold drops silently as kibitzing.
- `eid` is `<ms>-<seq>`, stream-shaped, so `fold` sorts it as it would sort redis ids; `seq` counts events across the whole ledger. `ms` is never less than the event before it: the fold only knows time through ids, and a later event must not jump back past a lapse already posted.
- An edited, dropped, extra or reordered page, or a head that doesn't match, stops the referee (`Broken`).

Landing is the amend window. Arbor held a reply 300 s before it landed; here a seat can overwrite its `in/` file until the referee lands it. After that the ledger has the bytes it read, and a later overwrite of the same path is ignored. So never reuse a file name for a later rouse: it will not land. `sn5 bucket reply` names each file by time and hash; with `hf buckets cp`, pick a fresh name each time.

## The clock

Same rules as arbor: a seal may carry `deadline_min` (and each mind seat its own). One clock runs the whole match: the bucket host's. A seat's reply is stamped with the bucket's `uploaded_at`, and the referee stamps its own events with the host's HTTP `Date` (read after landing, to the second; the local clock only if the host can't be asked). So the referee's machine clock doesn't matter, and a reply counts by when the bucket received it, not when the referee got round to it. Before posting a clock mark, the referee lists `in/` once more and lands anything new first, so a reply that beat the mark is taken. The window left is one listing call wide; a reply in it lands after the mark and is refused as stale, same as on arbor.

## Who sees what

{state:intensity|honest[0.9]|}

The bucket has no per-path permissions, and every Claude that can reach it does so with the same token. So fog is courtesy here, as the arbor doc already said of the raw redis stream: a seat reads `seat/<own>.md` and `table.md` and writes `in/<own>/`, and nothing else. `log/` holds the seal (the seed is the map, fog included) and every branch. It is the referee's and the spectator's.

Integrity is the same kind of courtesy, made evident. Anyone with the token can rewrite `log/` and `head.json` and re-chain them, or brick a match by dropping a stray file into `log/`. What the bucket gives:

- **A played move can't change quietly.** The ledger records the bytes and their hash, and overwriting an `in/` file after landing changes nothing. The finished tape carries the ledger head, so a rewrite after that disagrees with every copy of the tape.
- **The seal can't move.** Its hash is on `table.md` from the plant, and the end reveals it.
- **The path is the credential.** `in/<SEAT>/` is the seat. A `from:` line is optional. If it names a sign other than a sign-bound seat's, the reply is dropped, with a note on that seat's branch saying why. Leaving it out plays as the seat. For an office-bound seat any sign plays. Signs are not authenticated, so this guards against typos, not impostors. Every reply that steered the match is on the ledger by path and hash.
- **The referee never writes for a seat.** It writes only `log/`, `seat/`, `table.md` and `tape.json`, never under `in/`.
- **The desk never advances a seat's cursor**: there are no cursors. Reading is a plain listing with no side effects, so a spectator, the desk or another seat reading a hand moves nothing.

Sealed hands that hold against a curious reader need cryptography: each seat publishes a public key, the referee encrypts each hand to it, and the seat encrypts its orders to the referee. That needs each seat to keep a private key across rouses, and cloud threads in one project share `/mnt/project-files`, so it only means something between offices. It's the obvious next step, not this slice.

## Who runs the referee

Anyone with bucket access: a cloud thread, a colony office, the Mac. `sn5 bucket tick` is one idempotent pass; running it twice, or from two places in turn, posts nothing twice. The referee must use the sign and office that planted the match; any other is refused, since the fold would not recognise the earlier referee's posts.

**One referee at a time is a rule, not a lock.** The bucket has no compare-and-swap. Just before it writes, a tick lists `log/` again and stops if the page it is about to write already exists. That catches a second referee unless the two write within one listing call of each other. A race that slips through can replace a page the other referee wrote, and its hands may then show an ack the ledger no longer holds. So tick from one place.

`sn5 bucket referee --every S` is a loop of ticks for an attended session.

## Waking seats

Seats poll `seat/<SEAT>.md`. `sn5 bucket wait` polls until the hand has moved past the seat's own last reply (read from its newest `in/` file): the next report, a refusal, a dropped note or the end. If that already happened before it started, it returns at once. Bucket requests are shared across the account (2,500 per 5 min); a wait polls every 20 s by default, so a two-seat match with a looping referee costs well under 10 % of that. A letter per rouse through bucket mail would work too, but fills inboxes; left out.

## What changes for PORTER

Nothing a bucket match needs runs on the Mac. A colony office plays the same way a cloud thread does. Once one real match has run here, the arbor courier role can retire; arbor matches still work for seats that live on the Mac.

## Not changed

Engine, rules, parser, reports: none of it. `fold` and `owed` are arbor's. The tape is an ordinary v5 tape whose `via` says `sn5-bucket/1`, the match folder and the ledger head.

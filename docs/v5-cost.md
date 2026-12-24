# What a match costs

{state:intensity|counting[0.8]|candid[0.7]|} [context:2026-12-23, Ambi asked for a cost line on every match: tokens by seat, off each seat's own transcript, never off the account-wide quota gauge]

## The record

A cost is a sidecar. The tape never carries it and nothing hashes it, so replays, ledgers and `verify` can't notice it.

| Match | Where the cost lives |
|---|---|
| a local match `dir/m1.json` | `dir/costs/m1.json` |
| a tape `v5/tapes/X.json` | `v5/costs/X.json` |
| a bucket match | `cost/<ROLE>.json` in the match folder, one file per role |

Roles are `P`, `H`, `referee`, `bettor-NAME` and `kibitzer-NAME`. Each record holds, per model: API calls, input, output, cache-read and cache-write tokens, kept apart. It also holds the basis (below) and the first and last time. It holds no session id, path or transcript text.

```
sn5 cost m1.json                       # the receipt lines
sn5 cost m1.json --file                # measure again from this session's transcripts, then show
sn5 bucket cost MATCH [--file]         # the same for a bucket match
sn5 bucket cost MATCH -o v5/tapes/X.json   # and copy the receipt next to the harvested tape
sn5 bucket cost MATCH --transcript T.jsonl --role kibitzer-RILL   # count a whole transcript as given
```

**It files itself.** The `sn5 reply` that ends a local match files that match's mind seats. In a bucket match, the seat's `read` or `wait` that shows the end files that seat, and the referee's last tick files the referee. If filing fails, one line goes to stderr and the game goes on.

**File once more at the end.** A seat files itself while it is still talking, so its exit interview isn't counted yet. Whoever launched the seats should run `--file` once they have all handed back: a parent session can read its subagents' transcripts.

## How a seat is found

`sn5.cost` reads the transcripts of the current Claude Code session and its subagents. A seat is whoever ran `sn5 … reply` on this match with this `--seat`. The command has to have run: one quoted in a briefing or searched for with grep doesn't count. One API call spans several transcript lines that repeat its usage, so calls are counted by message id.

| Basis | Who | What counts |
|---|---|---|
| `whole` | a subagent that played only this seat of this match | everything it did, briefing to goodbye |
| `window` | anyone else | every call from its first command on the match to its last, including other work in between |
| `shared` | one transcript that played both seats | its calls for both, shown on each seat and counted once in the total |
| `program` | the `sn5 bucket referee` loop | nothing: it calls no model, and the call that started it isn't charged |
| `commands` | a referee ticking by hand | only the calls that ran `tick` |
| `given` | `--transcript` | the whole file |

Where it can't see:
- A seat whose commands hide the match behind a shell variable or a wrapper script isn't found. Give its transcript with `--transcript`.
- Arbor seats play through wye, not `sn5`, so they need `--transcript` too.
- A seat on the MCP server has no transcript here.
- A seat nobody filed prints `not filed`, and the total says who it is without. It is never a zero.

Don't use the `total_tokens` in a subagent's completion notice. It is the size of the seat's last context, not what it spent: 118,842 for a hive that went through 1,159,193.

## First numbers

{state:intensity|grounded[0.9]|} Read back on 2026-12-23 from the session records of this project's own cloud threads. Input, cache-read and cache-write are exact: they are per-call usage, and they add up to the harness's own totals wherever the two could be compared. Those records don't keep the final output count per call, so output comes from the harness's per-model totals and is exact only where one seat had a model to itself.

**One two-Claude match** (bucket match 1, tape 350, 8 rouses, no winner):

| Seat | Calls | Input | Output | Cache read | Cache write |
|---|---|---|---|---|---|
| probe, Sonnet | 10 | 20 | at most 9,434 | 603,333 | 91,182 |
| hive, Haiku | 13 | 26 | 34,495 | 1,006,550 | 118,122 |
| referee | a program | 0 | 0 | 0 | 0 |

Together that is about 1.86 M tokens, 86 % of them cache reads. The referee was `sn5 bucket referee`, a loop that calls no model. The thread that started it was also writing the bucket code, so its own tokens aren't a referee cost and are left out. There were no bettors or kibitzers.

**Solo seats** (one Claude against the rules, races that ran 10 to 17 rouses). Mean, with the lowest and highest in brackets:

| Seat | n | Calls | Cache read, M | Cache write, k | Output, k |
|---|---|---|---|---|---|
| Haiku probe, round 21 | 4 | 28 (20–35) | 2.68 (1.77–3.98) | 146 (103–180) | 21.5 mean |
| Sonnet probe, round 21 | 4 | 18 (16–22) | 1.30 (1.08–1.60) | 54 (49–58) | 7.9 to 9.1 mean |
| Haiku probe, round 13 | 2 | 29 (25–33) | 2.69 (2.09–3.29) | 136 (117–155) | ? |
| Sonnet probe, round 13 | 2 | 18 (18–19) | 1.11 (1.06–1.15) | 81 (80–83) | ? |
| Opus probe, round 13 | 2 | 18 (17–18) | 1.19 (1.14–1.24) | 98 (91–106) | ? |
| Fable probe, round 13 | 2 | 18 (17–18) | 1.37 (1.31–1.43) | 95 (95–96) | ? |
| Haiku hive, round 13 | 2 | 25 (24–26) | 1.81 (1.71–1.90) | 106 (106–106) | ? |
| Sonnet hive, round 13 | 2 | 22 (21–23) | 1.34 (1.27–1.41) | 81 (80–81) | ? |
| Opus hive, round 13 | 2 | 22 (20–23) | 1.44 (1.24–1.63) | 100 (91–109) | ? |
| Fable hive, round 13 | 2 | 18 (18–19) | 1.35 (1.30–1.39) | 81 (80–83) | ? |

Uncached input is under 100 tokens a seat everywhere. Cache reads grow with the number of calls, because every call reads the whole conversation again. That is why Haiku, which takes more calls per rouse, reads the most.

What this does and doesn't say:
- **One two-Claude match is not an error bar.** The league below is.
- The solo rows are the best guide to a longer match, but they are solo seats. Adding a probe row to a hive row is a guess at a match, not a measurement.
- **Missing:** match 9 and the arbor tournament matches. Those seats sat in colony offices on the Mac, and their transcripts belong to those offices. The other playtest rounds that ran in this project's threads could be read back the same way; only the second half of 13 and all of 21 were.
- Tokens are not quota. How the four kinds weigh against a weekly limit isn't something these records say.

## The league: 202 two-Claude matches

{state:intensity|counting[0.9]|} Read on 2026-12-24 off each seat's own transcript, basis `whole` for all 404 seats. Full races, 7 to 17 rouses. Results and method: `docs/v5-league-2026-12-24.md`.

A match took a median of **3.7 M tokens** (2.1 to 9.8 M), 814.5 M in all. Per seat, mean:

| Tier | Seats | Calls | Output, k | Cache write, k | Cache read, M |
|---|---|---|---|---|---|
| Haiku | 112 | 19.4 | 40.8 | 181 | 2.45 |
| Sonnet | 112 | 15.2 | 26.1 | 160 | 1.65 |
| Opus | 112 | 14.9 | 32.8 | 143 | 1.51 |
| Fable | 68 | 14.9 | 45.7 | 145 | 1.59 |

**On the weekly meter** (all models, double-usage week, whole percents), best guess and range:

| Tier | Points a match | Matches a doubled week | Matches a normal week |
|---|---|---|---|
| Haiku | 0.03 (0.02 to 0.05) | 3,200 (2,100 to 6,400) | 1,600 (1,100 to 3,200) |
| Sonnet, Opus | 0.08 (0.06 to 0.09) | 1,300 (1,100 to 1,600) | 640 (530 to 800) |
| Fable | 0.33 (0.25 to 0.42) | 300 (240 to 400) | 150 (120 to 200) |

Token for token, Fable moves the meter about 4 times as much as Sonnet or Opus (2.4 to 6.5). How the four kinds of token weigh against each other is still unknown. Bounds and the check against a mixed hour are in the league write-up.

Fable also has a meter of its own, which fills first: about 0.8 points a match, so 110 to 130 Fable matches. The account shows no doubling mark on that one.

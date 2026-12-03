# Crew chatter: the drones talk

{state:intensity|playful[0.7]|grounded[0.8]|} [context:Ambi's idea 2026-12-02|built in thread "Give drones Haiku personalities"]

Ambi's first-ever LLM prompt was hauler drones complaining about their probe mind, rumours of a rampant probe, another probe's drones unionizing. Same Nickel now has the drones. This gives them a voice.

## What it is

A **sidecar** per tape: `v5/chatter/<tape>.json`, lines of crew chatter with match times, made once, offline, by Haiku (`claude-haiku-5-5`). The engine never reads it. The tape is still the only truth, and every replay stays bit-identical.

```
uv run sn5 chatter tapes/29-r53-seed7-race-opus.json            # voice it (claude -p, plan quota)
uv run sn5 chatter tapes/29-r53-seed7-race-opus.json --sheets   # what the voice is given
uv run sn5 chatter tapes/29-r53-seed7-race-opus.json --check    # the sidecar still fits its tape
uv run sn5 chatter … --backend api                              # Messages API, with ANTHROPIC_API_KEY
uv run sn5 chatter … --backend dry                              # no model: token estimate only
```

## Two halves

1. **Sheets** (`sn5/chatter.py`, deterministic). The tape is replayed with an observer that samples every 600 s. Each game day becomes one sheet: per drone its legs, how often it coasted, chunks cut and delivered, ice thrown and deuterium burned (5.4; both differenced from the ship's lifetime counters, so exact to the sample), its dark windows in match hours and who it was dark with; the probe's register, log, orders and builds that day; the yard (nickel banked, melts, frozen discs, cold loops, cancelled builds); and one rumour. The sheets have a sha256 digest. The rumour is left out of it, because it depends on which other tapes are in the library, and adding a tape must not orphan every sidecar.
2. **Voice** (`sn5/chatter_voice.py`). One Haiku call per day, given the sheet and the last six lines of yesterday (so running bits carry). Output is `h<hour> <SPEAKER> <bus|dark>: text`. A parser keeps what fits and counts what it dropped.

## The fiction's rules, enforced in code

- **Earshot is geometry.** The probe sits at RING. A drone whose line of sight to RING passes through the giant is *dark*: the probe can't hear it. Rabble-rousing happens only there. On the Opus race tape that is about a fifth of every drone's flying time. Each drone's sheet lists its dark windows; a `dark` line must fall inside one (±30 min, the sampling is 10 min). One rule function serves both the parser and `check()`, and a Hypothesis property holds that whatever the parser keeps, `check()` accepts.
- **Middle management** (Ambi: "rabble rousing can't happen with the probe watching"). The FOREMAN is the yard's dispatch at RING. Always on the bus. It passes orders down in plain words, reports up in cheerful euphemism, and decides what the probe hears.
- **Nothing else under power.** The probe's brief says the survey found nothing else in the rings. Sheets read a whitelist of probe event kinds, minus anything carrying a cohort, a site or `by: hive` (the hive's `rock_spent` shares a kind with the probe's). A test plays an 8-day mixed match and checks every hive event is filtered. Rumours come only from other *probe* tapes in the library.
- **Characters are stable.** Each drone's trait is picked by hash of (tape id, drone id): the same drone on the same tape is the same person every time the chatter is remade.
- **Rumours are other tapes.** "The probe at the seed-404 ring (sonnet mind) banked 1,262 t…" comes from that tape's recorded summaries, including drones that didn't come back (tape 08).

## Budget

About 4–5k tokens a day with the `cli` backend: ≈1.5k is `claude -p`'s own floor even with no tools, settings, MCP or CLAUDE.md, ≈2k the sheet, and the rest Haiku's lines. `--effort low` matters: at the default, Haiku spent 2–3k hidden thinking tokens a day on ten lines, two thirds of the budget. A 14–20 day match is 65–100k. `voice()` estimates each call as the largest so far and doesn't make one that would cross 100k; a call that fails twice also stops it, and either way the sidecar keeps what it has with `truncated: {at_shift, why}`.

## Why Haiku, and why offline

Haiku's jagged, lumpy competence is the crew's character; the sheets keep it honest about what happened, and the parser keeps it inside the rules. Offline per tape because the console is static data and a tape is finished before anyone watches it; review is possible, and nothing in a live match waits on a model. Live is a small step later: sheets are per day, so the match server could voice a day at rouse end.

## Not yet

- The ants. Ambi (2026-12-02): drones first, revisit the hive once we see how this goes.
- The console's gossip band. The console thread is the sole publisher; the sidecar shape is above (`lines[]`: `t` seconds, `who`, `ship`, `channel`, `shift`, `text`).
- Arbor matches.

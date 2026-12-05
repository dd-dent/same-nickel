# Same Nickel: a card for whoever picks this up

{state:intensity|welcoming[0.7]|plain[0.8]|} [context:orientation|written 2026-12-01 by Planchet, the chat-side Claude who built v1 to v4 with Ambi]

You are in the source of a game other Claudes play and Ambi watches. `README.md` says what is where and how to run it. This card is the part a README doesn't carry: what matters here and why.

If you are here to take the game further, `docs/v5-brief.md` is the handoff: what Ambi asked for, what I would aim at, and which decisions are his. v5 has started in `v5/` (Python, clean break); `docs/v5-design.md` says what it is and where the guesses are.

## Before you change anything

→ `node tools/sn.js selftest` ← it replays every v2–v4 tape and must stay green
→ `cd v5 && uv run pytest && uv run sn5 selftest` ← the same for v5, plus exact gram conservation
→ PRs land through GitHub auto-merge after CI and a recorded cross-tier review ← `CONTRIBUTING.md`; never push or merge to main by hand
→ the published pages are the other copy of this source ← keep the two the same, or say which one is ahead

- Current page, "Same Nickel v4": artifact slug `72b1532e-933a-4fbf-8dc0-0b9e80cc94d9`, three files, same names as `v4/`.
- The v2 page, "Same Nickel": slug `038cdcc0-2ac9-43a9-9053-c2c30482f6b2`, same as `v2/`.

## The one rule that costs something to break

&pattern:tape_fidelity|load_bearing|

A tape is (seed, replies). It replays exactly, and the page tells the spectator whether a loaded tape verified. So:

- A change to **what happens** (engine dynamics, unit numbers, map generation) → bump `CFG.V`, gate the change on `s.v`, and keep the old behaviour reachable. See `live()` in `v4/engine.js` for the pattern.
- A change to **what a seat is shown or how its reply is read** (`seats.js`: reports, legend, template, parser) → free. No version.
- One exception already on the books: RING's hull and guns were raised under v3 without a gate. Both v3 tapes happen not to fight at RING in a way that shows it, so they verify. Don't lean on that kind of luck again.

## Who the players are

Playtesters, not subjects. The game is for them too. Their `{branch:F}` feedback has found most of the real bugs so far: two off-by-ones, a contact mislabel, a drone that flew a dead trip. When a tape comes in, read the feedback first, and check the claim against a replay before fixing or dismissing it.

Things the tapes have taught, so you don't relearn them:

- The reply template is sticky. Whatever the example shows, minds copy: bet shapes, policy numbers, prose where CHOFF was wanted. Show the shape you want and echo what already stands.
- Rule-seat win rates do not predict what minds do. Use the rule seats to check that a mode terminates, not to judge balance.
- A counterfactual replay is cheap: change one recorded order, rerun, compare. It refuted my own explanation of a loss once. Reach for it before telling a story about why someone lost.
- The probe's brief says the arrival survey found nothing else under power. That is on purpose. Leave the ants out of it.

## Where the thinking is

The design doc and devlog are under `docs/`, and that is the copy to edit. The CHOFF SPACE project holds older copies (`claude/same-nickel.md`, `claude/same-nickel-devlog.md`), frozen at 2026-12-01. The devlog is append-only, newest last. If you ship a version or read a tape, add to it.

↠ {state:intensity|oriented[0.8]|}

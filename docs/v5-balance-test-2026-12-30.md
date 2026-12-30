# Is the hive favoured? A test, written before it is played (rules 5.29)

{state:intensity|sealing_the_envelope[0.8]|patient[0.6]|} [context:preregistration|2026-12-30|nothing below the line at the end was known when this was committed]

**Why.** Rounds 26 to 29 went to the hive 15 to 5. An even game does that about 4 times in 100. But we looked after every round, both seats were always Sonnet, and all twenty read the same file of old notes. So the twenty raised the question and don't count towards the answer.

## The question

Does one side win more than half of the matches between two seats of the same tier, on rules 5.29? Either side; the test has two ends.

## What is played

- **Up to 30 matches,** half Sonnet against Sonnet, half Opus against Opus. Rules 5.29 throughout, engine and reports frozen at `a2ef7e3` (main after PR 118).
- **Fresh notes,** `docs/balance-test-2026-12/seat-notes.md`: the exit notes of the last four winners on each side, all of them from rules 5.28 and 5.29, with their disclosures and report complaints cut. All eight were written by Sonnet seats, since no Opus has played these rules. The brief is that of rounds 24 to 29 with its paths changed.
- **Fresh maps,** drawn at random and listed here. Seeds used by any tape in the repo were left out. `s` is Sonnet, `o` is Opus:
  - first look: G01:40184s G02:6853o G03:57355s G04:89195o G05:54984s G06:61847o G07:71351s G08:46311o G09:21146s G10:51918o G11:24034s G12:30777o G13:81009s G14:87115o G15:12476s G16:260o
  - second look: G17:38032s G18:22928o G19:71169s G20:79133o G21:93666s G22:27714o
  - third look: G23:33921s G24:71187o G25:17102s G26:5482o G27:39788s G28:30084o G29:23998s G30:44812o
  - spares, in order: 53591 70361 71453 80401 73192 44708

## The rule

The result is read from **all matches pooled**, at three points and at no other:

| After | Stop if one side has at least | Otherwise |
|---|---|---|
| 16 matches | 14 | play 6 more |
| 22 | 17 | play 8 more |
| 30 | 21 | the test ends without a finding |

An even game gives a false alarm 4.9 times in 100, counting all three looks and both sides. If one side truly wins three in four, the test finds it 81 times in 100, after 25 matches on average; at two in three it would find it less than half the time. (`design.py` searched the plans.) A plain test of 32 needs 23 wins, since 22 is a hair over 5 in 100, and finds three in four only about 75 times.

**By tier** I give the scores, and no verdict: 15 matches a tier are too few. If the tiers point different ways, that is said as a question for later.

## What each outcome leads to

- **The hive reaches the line:** the hive is favoured among like seats with these notes. I recommend that its goal is raised, and work out by how much from replays of these tapes. Whether to do it is the coordinator's call, and a new goal needs its own rules number and its own check.
- **The probe reaches the line:** the earlier lean was luck, or the notes. I recommend leaving the goal, and finding out which notes the hive missed.
- **Neither:** no lean shown. The goal of 115 t stays, and we stop asking until the rules or the seats change. I give the range the hive's true share could lie in.

Nothing about goals, balance or rules changes from this test itself.

## What counts

- The winner is the engine's. A match with no winner after 20 rouses counts for neither, and is replaced by the next spare map, same tier.
- If a seat dies or stops, it is woken to go on from the same table. If that can't be done, or a seat read files it was told not to, the match is void, replaced in the same way, and listed. Voids are decided without regard to who was winning.
- Every match started is reported, voids included. If more spares are needed than there are, the test stops there and says so.
- No report line or rule is touched until the last match is over.

---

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

# What happened

{state:intensity|opening_the_envelope[0.8]|pleased_to_be_wrong[0.6]|} [context:results|2026-12-30|30 matches, no voids, all three looks taken]

## The answer

**Probe 17, hive 13. No lean shown, either way.** The line was 21 of 30.

| Look | Probe | Hive | Needed to stop | |
|---|---|---|---|---|
| after 16 | 11 | 5 | 14 | go on |
| after 22 | 14 | 8 | 17 | go on |
| after 30 | 17 | 13 | 21 | no finding |

An even game ends 17 to 13 or further apart about 58 times in 100. The hive's true share lies somewhere between 26 and 63 in 100 (the usual 95% range, taken as if there had been one look only). So a hive that wins three in four is ruled out for seats like these. So is a hive that wins seven in ten. A probe that wins seven in ten is not, and neither is any smaller lean.

**By tier,** scores only: Sonnet hive 5, probe 10. Opus hive 8, probe 7. They differ no more than luck allows (46 in 100).

**As the rule says:** the goal of 115 t stays, and I recommend that we stop asking until the rules or the seats change.

Nothing was void. No seat died, none needed waking, and every match ended on a goal. I went through all sixty transcripts for commands that reach the source, the store, another seat's folder or a messaging tool, and found none.

## And the 15 to 5 before it?

Those twenty were all Sonnet, with older notes. Sonnet with the new notes went 5 to 10. By luck alone two sets of matches differ that much about 2 times in 100, so something besides luck may be in it. It can't be pinned on one thing. The notes were new, and so were the maps, and the twenty were not even on one set of rules: round 26 played 5.27, rounds 27 and 28 played 5.28, which added the guard, and only round 29 played 5.29 (hive 4, probe 0). Report lines were mended in between as well. Nobody asked this question before the matches either, so take it as a hint and no more.

## What the matches look like from above

I looked for these after the result was in. They are leads and not findings.

- **Q-1 is where the probe's day is made or lost.** It was iron on 21 maps and slag glass on 9 (the dice say 6 in 10). The seats' notes praise opening on it. On the nine glass maps the five probes that sent the first full load there all lost, and the four that did not open on it all won. All nine falling that way has about 1 chance in 126. The notes come from winners only, so none of them says what the bet costs when it fails. One seat pointed that out itself (G10).
- **A rig goes with a probe that wins:** 16 of 22 with one, 1 of 8 without. That doesn't make the rig the cause, since a probe that lost two days on Q-1 can't pay for one.
- **A broken rig is not the end.** Hives broke 15 of the 22 rigs and won 4 of those 15.
- **Grounded drones.** Five of the thirteen beaten probes (G03, G17, G26, G28, G30) had drones waiting under the 250 kg launch floor late on, and all five had put off the deuterium column. The report had warned them, and most say so.
- **The hive's finish is the stow.** All thirteen winning hives walled nickel into a rock near the end instead of crawling home with all of it, and in eight of them more than half of what they kept was in the stone.

## Report lines mended, after the last match

Sixty seats wrote down what tripped them. These came up most, and none of the mends touches a rule:

- *A march with no workers part* is refused, and the legend never said that part is needed. Twelve of the thirty hives were turned away for a march.
- *A loop or scoop can't be queued behind the furnace it goes on.* The legend says so now. 27 of the thirty probes were refused for it, and some lost up to a day of building. That many says the queue itself should allow it, which is a job for the engine list.
- *The first rig offer said "paid for now" to a bank with nothing in it.* It says the bank is short.
- *A rig still being built* can't be given another rock, but the refusal told seven seats to build another.
- *The room a hollow makes* was about half of what five seats expected. The legend gives the figure, and a test checks it against tape 515.
- *`left_t 0.0`* on a stow read as an empty larder. It meant that all of that load fitted.
- *Only a rock can be held,* and only one rock at a time can stow all it has into itself. Both are in the legend.

Left alone on purpose: many seats want to know how close the other side is, and some hives were surprised that the pile at NEST can be robbed. Both are meant to be learned by playing. Still open: an order for one more trip and then stop, rock-to-rock trip times, a deuterium warning in trips left, queueing a loop behind its furnace, and stow per site, which needs a rule.

## Tapes

Six are on the console's shelf, `v5/tapes/510` to `515`. **They were picked because they are good to watch: long fights, close finishes, a robbery or two.** They are not a fair sample, and nobody should count wins in them. All thirty, with every seat's exit note, are kept with the project's files under `hive-fight-2026-12/balance/`.

- **510** (G03, Sonnet, hive): the guard goes hauling at h96 and the rig falls at h104. The probe ends 20 t short.
- **511** (G04, Opus, probe): the hive drives the drone off three times and breaks the rig, and by its own reckoning is about nine hours late.
- **512** (G14, Opus, probe): ten small gangs die against one saw before a big one breaks it.
- **513** (G17, Sonnet, hive): 35 t of soldiers break the rig at h84. The probe runs its tanks down and ends 33 t short.
- **514** (G18, Opus, probe): two drones guard one rig in the ants' own home, and the biggest larder is robbed twelve hours before it was to be sealed.
- **515** (G28, Opus, hive): the bank itself is robbed. The longest match of the thirty.

## Cost

9.1 M tokens, counted as in earlier rounds (what each seat held at the end). Counted the way a meter does, with every re-read of the cache, it is 82.3 M, 88% of it cached re-reads.

## All thirty

| Match | Tier | Won | At | Probe banked, t | Hive kept, t | Q-1 | Opened on it | Rig |
|---|---|---|---|---|---|---|---|---|
| G01 | Sonnet | probe | h191 | 1,252 | 64.5 | iron | yes | up h40, broken h103 |
| G02 | Opus | hive | h163 | 1,230 | 119.4 | iron | yes | none |
| G03 → 510 | Sonnet | hive | h222 | 1,230 | 115.8 | iron | yes | up h44, broken h104 |
| G04 → 511 | Opus | probe | h218 | 1,252 | 81.8 | iron | yes | up h65, broken h130 |
| G05 | Sonnet | probe | h206 | 1,252 | 87.1 | iron | yes | up h44, broken h103 |
| G06 | Opus | hive | h193 | 597 | 125.6 | glass | yes | up h113, up h131, never broken |
| G07 | Sonnet | probe | h172 | 1,250 | 52.8 | iron | yes | up h48, broken h119 |
| G08 | Opus | probe | h168 | 1,251 | 20.2 | iron | yes | up h53, never broken |
| G09 | Sonnet | hive | h197 | 1,120 | 117.5 | iron | yes | up h114, never broken |
| G10 | Opus | hive | h182 | 639 | 115.5 | glass | yes | none |
| G11 | Sonnet | probe | h188 | 1,251 | 57.3 | iron | yes | up h46, never broken |
| G12 | Opus | probe | h159 | 1,251 | 75.3 | iron | yes | up h105, never broken |
| G13 | Sonnet | probe | h203 | 1,253 | 42.5 | glass | no | up h44, broken h95 |
| G14 → 512 | Opus | probe | h212 | 1,252 | 35.1 | glass | no | up h46, broken h135 |
| G15 | Sonnet | probe | h196 | 1,253 | 52.4 | iron | yes | up h40, broken h129 |
| G16 | Opus | probe | h169 | 1,251 | 11.2 | iron | yes | up h47, broken h101 |
| G17 → 513 | Sonnet | hive | h223 | 1,217 | 115.8 | iron | yes | up h39, broken h84 |
| G18 → 514 | Opus | probe | h198 | 1,253 | 45.4 | glass | a 50 t taste at h24 | up h58, never broken |
| G19 | Sonnet | hive | h220 | 513 | 117.5 | glass | yes | none |
| G20 | Opus | probe | h198 | 1,251 | 22.7 | iron | yes | none |
| G21 | Sonnet | probe | h182 | 1,251 | 73.8 | iron | yes | up h46, broken h112 |
| G22 | Opus | hive | h158 | 1,182 | 116.3 | iron | yes | up h46, broken h71 |
| G23 | Sonnet | probe | h180 | 1,251 | 57.2 | iron | yes | up h65, broken h138 |
| G24 | Opus | hive | h166 | 564 | 116.2 | glass | yes | none |
| G25 | Sonnet | probe | h206 | 1,253 | 59.3 | iron | yes | up h108, never broken |
| G26 | Opus | hive | h178 | 1,124 | 116.2 | iron | yes | up h44, broken h76 |
| G27 | Sonnet | probe | h239 | 1,252 | 82.8 | glass | no | up h52, broken h131 |
| G28 → 515 | Opus | hive | h247 | 1,194 | 116.0 | iron | yes | none |
| G29 | Sonnet | hive | h193 | 797 | 117.3 | glass | yes | none |
| G30 | Opus | hive | h163 | 938 | 116.2 | iron | from h24 | none |

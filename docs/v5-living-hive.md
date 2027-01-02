# The hive as a living thing: tell an ant it owns the rock

Status: a design on paper, 2027-01-02. Nothing here is built. It starts from rules 5.31.

Ambi, 2027-01-02, in the order it came:

> N ants of any pedigree is same shit
>
> feedback loopy / pheromones and bounties / think majesty - how were parties handled in game?
>
> factorio also / filters, requester chests, signalling / boids is yet another angle / hive as dynamic system / make conditions for behaviors
>
> tell an ant to eat the rock it eats the rock / tell an ant it owns the rock…
>
> in majesty u don't tell a hero to protect home or run away / u don't send them to the market/blacksmith, u don't order them to gamble in the elven casino
>
> the ants are already there when the probe arrives / all over the place / but dormant / think ai war from arcen games escalation mechanics
>
> we can give both crack / another twist - flip it - probe is indigenous, ants arrive

## In short

**Build owning first, and smell later.** Trouble on a rock has to be answered on that rock. A gang that smells it from NEST walks 30 hours and finds the drone gone two times in three. Ants who live there can have a gang out in about 15. Everything later (calling, prices, sleeping ants) needs somebody living on each rock anyway.

1. **First version (would be 5.32): the grant.** The seat gives a rock to the ants on it. They stop obeying the shares. When a saw bites their rock they hatch a gang out of their own stores, all at once. While they are angry they refuse to leave.
2. **Then, one at a time:** they shut their own door, they call the neighbours, the seat puts a price on a rock, and a rock remembers.
3. **The three starts** (ants awake, ants asleep, probe was here first) become one setting of a match. All of them want the grant first, because a sleeping gang is a gang that owns its rock.

What I can't promise: that it makes the hive stronger, or that the loop turns often. Ants landing among drones happens two or three times a match. A toy in which every rock hatched its own guards came out about even. The grant itself, with a seat choosing, has not been tried.

## What the hive does today

It is pools of grams, not ants. Each hour the engine splits all workers by the `forage` shares and all soldiers by the `guard` shares, and sends the difference walking. A `gather 20 t` waits until 20 t of soldiers can leave together.

Two things follow. An ant belongs nowhere: a share changed at NEST pulls it off a rock it has eaten at for a week. And nothing new is decided between turns. Carries go and soldiers spit by themselves, but the seat speaks once a day, so a raid is answered half a day late on average, and then the gang still has to walk about 30 hours.

## How often can a loop go round?

59 recorded matches on rules 5.27 to 5.30, replayed (`loops.py`, `revisit.py`). Medians.

| What happens | In one match | How long one takes |
|---|---|---|
| The match | | 193 h |
| A load of nickel walks home | 17, from 2 rocks | 29 h |
| Workers walk out | 7 | 28 h |
| A gang of soldiers lands somewhere | 4 | 31 h |
| A fight | 2 | hours |
| A drone lands among ants | 2 to 3 | 2 h, a quarter of them 15 h or more |

- **A trail of taste is slow.** Out and home is 57 h of walking before anyone has eaten, and the first load gets home at h48. That is three laps at best, between two rocks. It can't be the first loop.
- **Soldiers who walk to an alarm come late.** When a drone first lands among ants, one is at the same rock 30 to 60 h later in 35 of 100 cases. For any one other rock the hive's workers walked to it is 15 in 100. So the smell of trouble does say something, but two times in three the gang arrives to an empty rock.
- **Boids have nothing to flock.** Four gangs a match, far apart, is no swarm. The ants drawn on a rock in the console could flock today, with no rule at all.

## Three toy hives

The real engine, 20 recorded matches, every other order as it was played, only the soldiers changed (`alarm.py`, `clutch.py`). All books balance to the gram. Averages per match. "Hatch" here means every rock with workers does it by itself. Nobody granted anything, and the workers went on obeying the seat.

| The soldiers | Hive : probe : nobody | Bred on the rocks | Lost to saws | Nickel kept |
|---|---|---|---|---|
| as the seat played them | 12 : 8 : 0 | 0 | 11 t | 94 t |
| sit at NEST | 4 : 15 : 1 | 0 | 0 | 72 |
| follow the smell of saws, gangs of 5 t | 3 : 16 : 1 | 0 | 26 | 71 |
| follow the smell, gangs of 15 t | 6 : 13 : 1 | 0 | 20 | 81 |
| as the seat, and rocks hatch a few at a time, up to 15 t | 7 : 5 : 8 | 63 t | **48** | 100 |
| as the seat, and rocks hatch 15 t at once | 11 : 6 : 3 | 33 | 20 | 99 |
| as the seat, and rocks hatch 30 t at once | 11 : 9 : 0 | 39 | **10** | 98 |

- **Smell alone is a bad general.** It loses more soldiers than the seat did, and does little better than keeping them all at home.
- **The runaway is a trickle.** A rock that sends out each soldier as it hatches feeds them to the saw: 63 t bred, 48 t dead. Waiting until 30 t can come out together loses 10 t of 39. It is the same sharp step as in the fight plan (16 t beats one drone, 29 t beats two), now run by the ants and not by the seat.
- **Hatching at home is no gift.** At 30 t the winner changed in three of the 20 matches, two of them to the probe. Of the ten hives that won both ways, five won at the same hour and five took 7 to 40 h longer.

*What this can't say:* the orders were frozen, so no probe reacted and no hive planned around its owners. 20 matches, one of them played by rule seats. The toy tried the hatching only, not the staying or the refusing. Its eggs cost nothing until they hatched, its ice was a tally and not a pile, and its rocks stayed angry on any trace, where the rule below has a line.

## 5.32, the grant

`{state:own|M-05|}`

The ants eating at M-05 now own it. Only a rock that is dug in and has 10 t of workers can be granted, and never NEST. Five things change there.

1. **They stay.** They drop out of the `forage` and `guard` shares, and so do their hatched soldiers. An order that sends ants there is refused, with the reason. Ants that carry nickel home belong to their rock while they are away, and walk back.
2. **They get angry.** Each hour something of the probe's stands on their rock adds 1,000. Each hour a 48th of the sum fades, and one more. Above 1,000 they are angry. The anger is the shaking of the rock under them, so it needs no messenger.
3. **They keep ice.** Today only NEST grazes. Owners graze too, and store up to 12 t. Forty tonnes of workers, a usual crew, fill that in 30 hours.
4. **They hatch.** While angry they lay eggs in the wall, up to 2 t an hour, from the pellet pile's iron, the larder's nickel and the ice. At 30 t the clutch comes out at once, some 15 hours after the bite if the ice was there. They lay one clutch at a time, and none while 15 t or more of their soldiers still stand. A part clutch waits for the next bite. A clutch costs 3 t of nickel, a fortieth of the hive's goal.
5. **They refuse to leave.** `{state:own|M-05 back|}` works only when they are not angry. Eggs not yet hatched go back where they came from. Once the rock is eaten up, or the last worker is gone, the grant ends by itself.

How long a visit lasts in them:

| Visit | Angry afterwards for |
|---|---|
| 1 h | not at all |
| 2 h, the usual one | about 32 h |
| 10 h | about four days |

**The loop:** a saw makes anger, anger makes soldiers, soldiers drive the saw off, the anger fades, and no more hatch. It pulls back to calm and costs nickel each time round. It turns only when the probe comes by, so on today's maps it is two or three turns a match. The sleeping start below would make it many more.

A probe can drain a rock on purpose: two hours of sawing buys a whole clutch. That is a good game for both.

**What owning costs the hive:**
- *Holding on too long.* A rock with workers eating in it can't be walled, and a wall in the last hours is how hives win now. A rock that was sawn for two hours yesterday won't let go today. The seat has to take it back early, or send its nickel home.
- *Hoarding.* The clutch comes out of nickel that would have counted.
- *Two gangs, one rock.* It can't happen yet, since only its own ants go there. Rival claims need gangs with names, which comes last.

**Engine notes.** Per owned rock: anger, ice, eggs, and the ants still on their way back. Absent before 5.32, so old tapes hash the same. Ice and eggs are new holders and have to be listed with the others, or the gram test will fail. The ice is booked as grazed when it is grazed. Order within the hour: anger, eating, grazing, laying, hatching, NEST's brood, carries, allocation. A carry leaves behind the nickel a clutch still needs. `hold`, `carry`, `stow` and `hollow` work on an owned rock as they do today. Eggs lie as deep as the workers, out of a saw's reach. The report needs a line that offers the grant with its sums, since a rule that lives only in the legend goes unused.

**How we'd know.** Eight matches, read for what happens and not for who wins. Do hives grant? Does a clutch ever decide a fight? Does anyone regret a grant? If no seat grants a rock without being told to, it goes back to paper.

## Why not smell first?

| | Smell | Owning |
|---|---|---|
| From trouble to an answer | a walk, 30 h | about 15 h, with ice in store |
| Turns in a match | 3 at most | 2 or 3, as often as a drone lands |
| New rules needed | where the smell sits, how it travels, who follows | who owns, anger, eggs |
| Needed by the sleeping start | for waking to spread | from the first minute |
| Risk | the swarm is always a day behind | the seat never grants |

Smell comes back as the third step, once there is somebody on each rock to do the smelling.

## What a scent is out there

Nothing hangs in a vacuum between moving rocks, so a trail can't lie on the ground. Three things do reach an ant:

| | What it physically is | How fast | How far |
|---|---|---|---|
| **Shaking** | the saw in their own rock | at once | that rock |
| **Hum** | spitters fired in pairs, so they push nobody anywhere and shed heat | at once | 20 t of ants are felt to 8 Mm, 100 t to 18 Mm |
| **Taste** | nickel from a rock, mouth to mouth, when carriers get home | 29 h | as far as they walk |

- The hum costs pellets, and RING's telescope sees 20 t of ants humming anywhere on its side of the giant. **Calling your sisters tells the probe where you are.**
- Home rocks start 5 to 8 Mm from NEST and are about 33 Mm away by h144. The family drifts out of earshot as the match goes on.
- The glow of a saw (to 63 Mm) is already felt, and stays what it is.

## Can the probe fake a trail?

Open, and Ambi's. What each answer does:

| Answer | What happens |
|---|---|
| **No** | It can still feint. A drone that lands, saws for two hours and leaves makes real anger and costs the rock a real clutch. This needs no new rule. |
| **Yes, by humming** | The tug throws slag with a driver, and ants already take it for one of their own from afar (rules 5.8). Park it near a rock and it calls them. It has to be there, and it gives itself away the longer it runs. |
| **Yes, with bait** | It leaves real nickel on a poor rock. Dear: of 20 t left, ants keep 13. That is 1.6% of the probe's goal and 11% of the hive's. |

A fake from far away isn't possible without magic. The furnace's 4 km mirror, aimed at a rock 50 Mm off, gives it less than a hundredth of the sunlight it already has.

My pick is the hum: a liar who has to stand there and sing.

## Which orders stop being orders

As in Majesty, nobody tells a gang to defend, flee, feed or mend. On an owned rock, once all the steps below are built:

| Today's order | Becomes | At step |
|---|---|---|
| `forage`, `guard` | theirs: they live there | 1 |
| `march`: gather, workers behind, back at | theirs: they come out when there are enough, and run when it hurts | 1, 4 |
| `hollow`, `stow`, `hold` | theirs: they dig and shut the door when frightened | 2 |
| `foul` | theirs: a robbed rock spits on its own pile | 2 |
| `carry` | a **tithe**: how much of their nickel they owe NEST | 2 |
| `brood`, `bank` | stay orders. This is the treasury. | |

**What the seat has left, and it has to be a game:**
1. **Who gets land.** Which rocks to grant, and when. Hard to take back.
2. **What to hatch** at NEST: workers, soldiers, or nickel in the bank.
3. **The tithe.** Take much and you win sooner. Take little and they can defend themselves.
4. **Prices.** Nickel on a rock, paid out of the score.
5. **When to call it all in.** One signal for the whole hive, and some won't hear it.

Ungranted rocks go on obeying as today, so a seat can play both ways, and we can see which one it prefers.

Factorio fits on the same list. A requester chest is the tithe, a filter is what a rock accepts, and a signal is the hum.

## The order, one axis at a time

Each has its own rules number and its own small round, and a round can throw it out.

1. **The grant.** As above.
2. **The door.** Owners shut themselves in when angry, and what is behind the door counts. Five of nine walls in round 31 closed too late, and a rock that feels the saw could do it that hour. The tithe comes with it.
3. **The call.** An angry rock hums. Owners who hear it may send a clutch of their own. Here Ambi's answer about the fake trail is needed.
4. **The price.** Nickel on a rock. Gangs near enough, rich enough and not too scarred go for it. This is Majesty's flag, and it replaces `march`.
5. **Memory.** A rock that lost a clutch lays a bigger one, or stays in. From here on a tonne is not just a tonne.

Taste trails for workers stay out until matches get longer.

## The start as a setting

"Who was here first, and who is asleep" can be one word in a tape's header: `start`. A tape without it starts as today. New draws come after all the old ones, so a seed still gives the same rocks. Each start needs its own goals, and scores don't compare across starts.

| | Awake | Asleep |
|---|---|---|
| **Ants were first** | today | **the tiptoe** |
| **The probe was first** | **the landing** | a mothballed factory, and ants who start to chew on it |

### The tiptoe: ants everywhere, asleep

Every rock has owners in its wall, asleep and eating nothing. What the probe does wakes them. AI War runs on a number like this, which [sets how hard the AI hits back](https://en.wikipedia.org/wiki/AI_War:_Fleet_Command) and has [few ways down and many ways up](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/AIWarFleetCommand). Ours would not be one number but one for each rock.

**What wakes them?**
- *Shaking:* a saw in their own rock. The clean one.
- *The hum* of a rock that is already awake. This is how waking spreads.
- *Not heat alone.* The probe's drive at 100 Mm warms them about as much as a saw 11 Mm away, so its first burns would wake the whole ring.
- *Missing nickel* only after waking: they find their rock lighter, and are angrier for it.

**Does it spread?** Where recorded probes really sawed (15 matches, drones and rigs, 4 or 5 rocks in most), on the engine's own orbits, with a rock waking after 4 h of saw (`wake.py`). Rocks awake at h144, out of 25:

| The hum is felt to | About this many ants a rock | Middle match | Worst |
|---|---|---|---|
| nowhere | | 3 | 5 |
| 8 Mm | 20 t | 5 to 6 | 10 to 12 |
| 18 Mm | 100 t | 6 to 9 | 12 to 17 |
| 30 Mm | nearly 300 t | 14 to 17 | 22 to 25 |

So it neither dies out nor always runs away, and how many ants sleep in a rock is the dial. Somewhere between 100 t and 300 t a rock, the four rocks a probe saws wake most of the ring. 20 to 50 t looks right to begin with. One rock is awake at h24 and about two at h48, so the first days are quiet, and the report has to make that quiet frightening. These probes didn't know anybody was asleep. One that does would saw elsewhere, or less.

**With or without a hive seat?** Ambi wants both tried.

| | Nobody plays the hive | A Claude plays it |
|---|---|---|
| What it is | one probe trying to get rich quietly | a few drowsy ants who gain more of themselves each time the probe is greedy |
| Needs | the grant, sleeping owners, a goal for the probe, and the hum if waking is to spread | all of that, and a report for a seat that holds little, and a goal for the hive |
| Cost of a match | one seat, so about half the tokens | two seats |
| Open | is a probe alone against a clockwork any fun twice? | what it does on day one |

**Try it without a seat first.** It is cheaper, and if waking is dull there, a seat won't save it. The engine already plays a hive by rule, so that hive would give no orders at all and the rocks do the rest. With a seat, I would give it no turn until the first rock wakes, so its first report begins with "something bit us". Woken rocks then belong to themselves, and the seat has to win them over with prices.

### The landing: the probe was here first

The probe is an old resident with a working yard. The ants come in from outside, hungry, with no camp.

- **Cheap first cut:** the same rules with other numbers. The probe starts with more drones, a second furnace and a rig. The hive starts with no open rock, and NEST away from the rich family.
- **Missing for the real thing:** a hive that arrives during the match (today it exists from h0), a way for it to fly in from outside (crawling works only inside the ring), and somewhere to lay eggs before it has a NEST.
- It gains least from owning, since these ants own nothing yet. Each grant would be a beachhead.

### Which start first?

The tiptoe without a seat, right after step 1. A version in which only saws wake rocks needs nothing from step 3. Then the landing's cheap cut, and then the tiptoe with a seat, which wants steps 3 and 4.

## Questions for Ambi

1. **Can the probe fake a trail?** Not by magic in any case. Feinting is free. Singing with a tug is my pick.
2. **May ants say no to their own seat?** The grant rests on it: an angry rock won't leave even when its queen calls. I have assumed yes.

Everything else here is ours to settle by playing it.

## Data

`hive-living-2027-01` in the project's files: `loops.py` and `revisit.py` (trips, visits), `geo.py` (distances, on the matches' own seeds), `alarm.py` and `clutch.py` (the toy hives), `wake.py` (sleepers), `show.py` (the table), and their output.

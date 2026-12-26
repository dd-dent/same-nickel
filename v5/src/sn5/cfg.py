"""Every number that shapes what happens. SI units unless the name says so.

{state:intensity|guessing_honestly[0.8]|} Numbers marked GUESS were picked
to make the game play at a day-per-rouse cadence while staying physically
coherent. Physics constants are real. Changing any of these changes what
happens, so it needs a rules bump (see RULES in __init__).
"""

from .mass import G_PER_T

HOUR = 3600.0
DT = 10.0  # physics step, s
STEPS_PER_H = 360


def per_step(tonnes_per_hour):
    """A rate in t/h as whole grams per step (floored; the floor is the rule)."""
    return int(tonnes_per_hour * G_PER_T) // STEPS_PER_H

# -- the system: a Saturn-class giant at 9.54 AU, set near equinox so the
#    giant's shadow sweeps the ring plane (GUESS: the season)
GM = 3.7931187e16  # m^3/s^2
R_GIANT = 58_232e3  # m, mean radius
SOLAR_FLUX = 14.95  # W/m^2 (1361 / 9.54^2); sun along +x
T_BACKGROUND = 90.0  # K, ambient for radiators and cold rock
SIGMA = 5.670374419e-8

# -- the field (GUESS: ring-embedded M-type moonlets)
STATION_R = 105_000e3
FIELD_R = (92_000e3, 122_000e3)
CLUSTERS = 6
ROCKS_PER_CLUSTER = 4
ROCK_MASS_T = (3_000.0, 18_000.0)  # drawn as whole tonnes
ROCK_METAL = (0.35, 0.85)  # metal fraction of a rock
ROCK_NI = (0.06, 0.14)  # nickel fraction of the metal

# -- drives (GUESS: Harrington-flavoured fusion torches)
# masses below are integer grams; forces and speeds stay SI floats
DRONE_FE, DRONE_NI = 14 * G_PER_T, 6 * G_PER_T  # one source: the hull and its build cost
DRONE = {
    "dry_fe": DRONE_FE, "dry_ni": DRONE_NI,
    "thrust": 4.2e6,  # N: ~0.93 g with a 400 t chunk aboard; jet power F*ve/2 = 4.2 TW
    "a_cap": 3.0 * 9.80665,  # structural limit
    "ve": 2.0e6,  # m/s exhaust velocity
    "tank": 40 * G_PER_T,  # ice
    "cut_step": per_step(200),  # cutting a chunk free
}
GUIDE_TAU = 60.0  # s, velocity-tracking time constant
GUIDE_MARGIN = 0.7  # fraction of spare accel planned for braking
GUIDE_FINAL = 180.0  # s, time constant of the final approach
SAFE_R = 72_000e3  # m, guidance routes around the giant inside this
HEAVY_SHARE = 0.3  # 5.1: share of the drive a chase may spend on the giant's extra pull (GUESS)
PHASE_HOLD = 120.0  # s a burn phase must hold before it is an event
DOCK_DIST = 2_000.0  # m
DOCK_SPEED = 20.0  # m/s
DEFAULT_CHUNK = 400 * G_PER_T
# Largest chunk a seat may order. 5.0 allowed 2,000 t, and laden drones fell
# into the giant with fuel aboard (tape 08). 5.1 caps it at the drive's rated
# load: 0 falls in 2,160 fuzzed homebound trips at 400 t with heavy-aware
# routing; 450 t still lost 1 in 720.
CHUNK_MAX = 2_000 * G_PER_T  # 5.0; 5.1's 400 t is in BY_RULES
RESERVE_PROP = 12 * G_PER_T  # what a drone wants in the tank to leave

# -- the spin furnace (GUESS: a 4 km thin-film mirror)
MIRROR_R = 2_000.0  # m
MIRROR_EFF = 0.8
ROCK_DENSITY = 4_500.0  # kg/m^3, chunk before melting
DISC_THICK = 1.0  # m, the spun melt's thickness
EMISSIVITY = 0.5
CP_SLAG, CP_METAL = 1_000.0, 600.0  # J/kg/K
T_SLAG, T_METAL = 1_500.0, 1_800.0  # K, melting points
L_SLAG, L_METAL = 400e3, 270e3  # J/kg
T_MAX = 1_950.0  # K, mirror defocuses above this
RIM_G = 9.80665  # spin target at the disc rim
SPIN_POWER = 50e3  # W
STRATIFY_S = 1_800.0  # s molten to separate metal to the rim
SKIM_T = 1_650.0  # K held while scooping slag
SKIM_STEP = per_step(60)
HARVEST_T = 1_100.0  # K, rim cool enough to cut with a hot saw (GUESS)
HARVEST_STEP = per_step(200)

# -- the station
REFINE_T_PER_H = 15.0  # alloy through one Mond loop
REFINE_BATCH = 20 * G_PER_T
ICE_STEP = per_step(12)  # the ring skimmer
ICE_CAP = 400 * G_PER_T
REFUEL_STEP = per_step(60)
BUILDS = {
    "drone": {"ni": DRONE_NI, "fe": DRONE_FE, "cast_h": 4.0, "assemble_h": 8.0},
    # a second spin cradle and its 4 km mirror (GUESS: the film is cheap)
    "furnace": {"ni": 8 * G_PER_T, "fe": 40 * G_PER_T, "cast_h": 8.0, "assemble_h": 16.0},
    # another Mond carbonyl loop (GUESS: nickel-lined reactors)
    "refinery": {"ni": 10 * G_PER_T, "fe": 30 * G_PER_T, "cast_h": 6.0, "assemble_h": 12.0},
}

# -- a match
ROUSE_H = 24
ROUSES = 20
TARGET_NI = 300 * G_PER_T  # refined nickel banked, race mode
START = {"drones": 2, "ice": 200 * G_PER_T, "ni": 0, "fe": 0}


# -- what changed in later rules. A name here overrides the module constant
#    for worlds under that ruleset (read through World.k); 5.0 reads the
#    constants above, untouched, so its tapes replay. Filled by tuning.
BY_RULES = {
    # 5.1 balance (GUESS, from the 2026-12-01 playtest: 3 of 4 race seats won
    # by rouse 5, refining the only bottleneck, builds cheap by day 6). Tuned
    # with a refinery-stacking seat and the rules seat on seeds 7, 404, 31,
    # 2026: races end at rouse 16-20 and the bottleneck walks between haul,
    # furnace and loop. Minds have beaten these seats before; expect ~14.
    "5.1": {
        "TARGET_NI": 2_000 * G_PER_T,
        "CHUNK_MAX": 400 * G_PER_T,
        "START": {"drones": 1, "ice": 200 * G_PER_T, "ni": 0, "fe": 0},
        "BUILDS": {
            "drone": {"ni": 12 * G_PER_T, "fe": 30 * G_PER_T, "cast_h": 6.0, "assemble_h": 12.0},
            "furnace": {"ni": 30 * G_PER_T, "fe": 120 * G_PER_T, "cast_h": 12.0, "assemble_h": 24.0},
            "refinery": {"ni": 40 * G_PER_T, "fe": 80 * G_PER_T, "cast_h": 8.0, "assemble_h": 16.0},
        },
    },
    # 5.3 (docs/v5-campaign-projects.md T1; costs GUESS, tune by play): the
    # round-2 seat asks plus two machines that live on a furnace.
    "5.3": {
        "BUILDS": {
            "drone": {"ni": 12 * G_PER_T, "fe": 30 * G_PER_T, "cast_h": 6.0, "assemble_h": 12.0},
            "furnace": {"ni": 30 * G_PER_T, "fe": 120 * G_PER_T, "cast_h": 12.0, "assemble_h": 24.0},
            "refinery": {"ni": 40 * G_PER_T, "fe": 80 * G_PER_T, "cast_h": 8.0, "assemble_h": 16.0},
            # a second foundry line: a nickel sink that lets two builds run at once
            "slot": {"ni": 60 * G_PER_T, "fe": 40 * G_PER_T, "cast_h": 12.0, "assemble_h": 24.0},
            # an actively cooled iron arm on a furnace's hub: skims slag faster
            "scoop": {"ni": 2 * G_PER_T, "fe": 20 * G_PER_T, "cast_h": 0.0, "assemble_h": 8.0},
            # a Mond loop whose decomposers ring a furnace's disc and drink its heat
            "coupled": {"ni": 30 * G_PER_T, "fe": 50 * G_PER_T, "cast_h": 8.0, "assemble_h": 16.0},
        },
    },
}

# -- 5.3's machines (read only under 5.3)
SLOTS_MAX = 3  # build slots a works can run
SCOOPS_MAX = 3  # scoops on one hub, the first included
COUPLED_MAX = 3  # coupled loops ringing one disc
COUPLED_T = 503.0  # K: Ni(CO)4 splits at ~230 C; below this a coupled loop stalls
MOND_J_PER_G_NI = 160.4e3 / 58.693  # decomposition enthalpy per gram of Ni (2.73 GJ/t)
THEN_MAX = 3  # backup rocks one haul order may name

# -- the hive's crawl (5.2; GUESS). A spitter at 0.01 g cannot fly the torch
#    chase: it phases like a satellite instead, dropping inside its target's
#    rail to gain on it or rising outside to let it come round.
CRAWL_OFFSET = 5_000e3  # m, the most a crawler strays from its target's rail to phase
CRAWL_FLOOR = 85_000e3  # m, never phase lower than this
CRAWL_HANDOFF = 500e3  # m, inside this the crawler chases straight
CRAWL_RESERVE = 300.0  # m/s of delta-v held back for the final chase
CRAWL_CLOSE = 1.5  # drift to close the gap in this many half-orbits of the target
CRAWL_APSIS = 5.0  # m/s of radial speed under which a crawler counts itself at an apsis
CRAWL_START = 5.0  # m/s off the wanted orbit before a crawler lights its driver
CRAWL_TOL = 1.0  # m/s off it when the driver goes quiet
CRAWL_ROUND_BAND = 2e-3  # within ~0.1% of the goal radius, just make the orbit round
CRAWL_BUDGET = 0.5  # share of the spare delta-v a crawler will spend straying to phase
CRAWL_MAX_H = 96.0  # a launch must be able to close its phase gap in this many hours
CRAWL_MARGIN = 1.3  # finite burns and corrections, over the impulsive ideal
CRAWL_CHASE = 40.0  # m/s, top closing speed of a crawler's final straight chase
CRAWL_HOP = 5_000e3  # m, the most one transfer changes a crawler's radius
CRAWL_CREEP = 300e3  # m, the stray a crawler allows itself even on its reserve

# -- the hive (5.2; GUESS throughout, tuned by play). Masses in grams, rates
#    as integer permille or percent so the books stay exact.
HIVE = {
    "nest_t": 40_000,  # NEST, the home moonlet, drawn after the 24 rocks
    "body_fe": 500, "body_ni": 100,  # permille of a body; ice is the rest (C2: metal and ice)
    "eat_permille": 100,  # ore an hour per t of workers: 0.1 t/h
    "site_eat_max": 10 * G_PER_T,  # g/h: the faces one bore offers
    "ni_keep_pct": 65,  # nickel a worker keeps (to the larder); the rest goes to pellets
    "graze_permille": 10,  # ring ice an hour per t of workers: 0.01 t/h
    "brood_g_h": 2 * G_PER_T,  # NEST turns larder into bodies (and bank) this fast
    "bore_g_h": 24 * G_PER_T,  # worker-gram-hours to bore a rock, once
    "cohort_g": 50 * G_PER_T,  # no smaller cohorts, unless a site moves out whole
    "pellet_pct": 150,  # pellets a cohort loads, as percent of its dry mass
    "thrust_g": 0.01, "a_cap_g": 0.02,  # C1: spitters, tiny thrust
    "ve": 3_000.0,  # m/s, the spitter's mass driver
    "target_bank": 100 * G_PER_T,  # race: Ni banked at NEST (the rules seat reaches it near rouse 18)
    "start": {"worker": 60 * G_PER_T, "soldier": 10 * G_PER_T,
              "larder": {"fe": 5 * G_PER_T, "ni": 1 * G_PER_T, "ice": 5 * G_PER_T},
              "pellets": 150 * G_PER_T},
    "brood0": {"worker": 600, "soldier": 100, "bank": 300},
}

# 5.3: the home rock stops paying on its own (playtest round 3: minds who
# stayed home won by day 14; the one who foraged banked 12 t). NEST is an
# old home, its rich faces worked out, so it opens fewer faces an hour; and
# a forage site keeps only what the nest lacks (nickel, and the ice it
# grazes), throwing its iron with the slag into pellets. GUESS, tune by play.
BY_RULES["5.3"]["HIVE"] = HIVE | {
    "nest_eat_max": 3 * G_PER_T,  # g/h of ore NEST's faces still give
    "forage_keeps_fe": False,  # rock sites pellet their iron instead of carrying it home
}

# -- 5.4: the probe mines its fuel (docs/v5-campaign-projects.md, D_COLUMN;
#    Ambi's call 1). The torch's deuterium goes on the books like its ice.
D_SPECIFIC = 3.45e14  # J per kg of D, catalysed D-D
D_PER_ICE_G = 0.5 * DRONE["ve"] * DRONE["ve"] / D_SPECIFIC  # g of D per g of ice thrown (~0.0058)
D_DEFECT_PER_10K = 38  # catalysed D-D turns 0.38% of its fuel's mass into energy
D_TANK = 400_000  # g of D a drone carries: ~9 full-thrust hours ⚑
D_RESERVE = 250_000  # g of D a drone wants aboard to leave RING: about one round trip at full thrust ⚑
D_REFUEL_STEP = 5_000  # g of D pumped aboard per step at RING
COLUMN_G_PER_H = 8_250  # g of D an hour from 300 t/h of ice at 80% recovery, net of its fusion loop ⚑
BY_RULES["5.4"] = {
    "BUILDS": BY_RULES["5.3"]["BUILDS"] | {
        # iron towers and nickel heat exchangers, parked in the ring; it sieves ice it never lifts
        "column": {"ni": 20 * G_PER_T, "fe": 100 * G_PER_T, "cast_h": 12.0, "assemble_h": 24.0},
    },
    # fuel has a price now, so the race is shorter: the rule seat makes ~1,400-1,500 t ⚑
    "TARGET_NI": 1_250 * G_PER_T,
    # what is left after the crossing: ~2 t of D, ~45 full-thrust hours ⚑
    "START": {"drones": 1, "ice": 200 * G_PER_T, "ni": 0, "fe": 0, "d": 2_000_000},
}

# -- 5.5: playtest round 4's asks (docs/v5-playtest-2026-12-02-r4.md, Balance).
#    A carry leaves its miners; it goes when the larder holds a load of nickel,
#    not of ice; forage sites leave the ring's ice to the nest's grazers. GUESS.
BY_RULES["5.5"] = {
    "HIVE": BY_RULES["5.3"]["HIVE"] | {
        "carry_ni": 5 * G_PER_T,  # a rock site sends nickel home once its larder holds this much
        "carry_keep_pct": 50,  # and never takes more than this share of the site's workers as bearers
        "forage_grazes": False,  # only NEST grazes ring ice; a rock's larder is nickel
    },
}
FIT_PAD = 1.3  # 5.5 start[fit]: heat time over the mirror-only ideal (radiation on the way) ⚑

# -- 5.7: the arbor tournament's findings (docs/devlog.md, 2026-12-04).
#    A smaller cohort floor so carriers home at NEST go back out to a site that
#    is short less than 50 t (KESTREL, tape 37); a site whose share is 0 moves
#    all its caste out once it holds HIVE_ZERO_MIN, NEST included (tape 37,
#    rouses 2-4: 41 t sat at NEST for a day). GUESS.
BY_RULES["5.7"] = {
    "HIVE": BY_RULES["5.5"]["HIVE"] | {"cohort_g": 25 * G_PER_T},
}
HIVE_ZERO_MIN = 10 * G_PER_T  # 5.7: a share-0 site moves out once its caste reaches this, in any split ⚑
SPARE_HULLS = 1  # 5.7: a mothballed drone hull at RING that rolls out if the fleet is lost ⚑

# -- 5.8: the slag tug (docs/v5-campaign-projects.md, TUG and KIN). A mass driver
#    mounted on a rock throws the rock's own slag to spiral it between rails, on
#    one furnace mirror's worth of power, in sunlight only. It sheds waste heat
#    and no plume, so to the hive it reads as a big spitter cohort. GUESS.
TUG = {
    "jet_w": 40e6,  # W of jet, from a film mirror the size of a furnace's ⚑
    "ve": 3_000.0,  # m/s, the same class of driver as an ant's spitter
    "eff": 0.9,  # ⚑ the share of electric power the bucket line puts into the jet
    "dry_fe": 90 * G_PER_T, "dry_ni": 20 * G_PER_T,  # hull, coils, mirror; flies on a drone's torch
}
TUG_G_PER_STEP = 88_889  # g of slag thrown per DT: 2 * jet / ve^2 = 8.889 kg/s ⚑
TUG_R_TOL = 1_000.0  # m: a tug is done when its rock's rail is this close to the order
BY_RULES["5.8"] = {
    "BUILDS": BY_RULES["5.4"]["BUILDS"] | {
        "tug": {"ni": 30 * G_PER_T, "fe": 120 * G_PER_T, "cast_h": 12.0, "assemble_h": 24.0},
    },
}


# -- 5.9: the drone crews, first slice (docs/v5-design.md, "drone union"). Each drone's crew
#    keeps a morale, per mille, moved only by things that happened to it: a drift on dry tanks,
#    a leg that crawled past a day, a rock cut down to nothing under it. Rest at RING and a
#    chunk brought home lift it. Below SLOW_AT the saw runs at half pace, below half that at a
#    quarter. The foreman at RING sees a crew only when it docks, and rounds up. All GUESS.
MORALE = {
    "max": 1000,
    "dry": 250,  # tanks or fuel ran dry in flight: a drift nobody chose ⚑
    "crawl_h": 24.0, "crawl_per_h": 10, "crawl_cap": 200,  # per hour a leg runs past a day ⚑
    "strip": 150,  # the rock under the saw is spent ⚑
    "rest_per_h": 40,  # each hour docked at RING ⚑
    "home": 30,  # a chunk delivered
    "slow_at": 600,  # half pace below this, quarter pace below half of it ⚑
    "shade": 200,  # what the foreman adds, saying how a crew is ⚑
}


# -- 5.10: crew pressure (round 5: no crew went below 750 in six matches). A crew's shift
#    runs from its last stand-down: STAND_H hours in a row docked at RING. Past SHIFT_H
#    each hour on shift wears it. Stand a crew down (`D1 → rest`) or run it into a slowdown.
BY_RULES["5.10"] = {
    # hauling binds: loops refine twice as fast, so tonnage on the clock follows the drones
    # (rule seat: 459 h → 378 h; a crew held at half pace costs 15%, at quarter pace 45%)
    "REFINE_T_PER_H": 30.0,  # ⚑
    "MORALE": MORALE | {
        "shift_h": 48,  # hours a crew works before the shift wears ⚑
        "tired_per_h": 15,  # each hour past that ⚑
        "stand_h": 6,  # hours in a row docked at RING that count as a stand-down ⚑
        "crawl_h": 18.0,  # a leg past 18 h is a long crawl now ⚑
        "refuse_below": 150,  # a crew this sore won't leave RING ⚑
        "refuse_until": 400,  # ...until rest brings it back to this ⚑
    },
}

# -- 5.11: hooks step 3, the oddity (docs/v5-hooks.md §3). One body per map the survey
#    couldn't explain, drawn after every earlier draw. Mass and grade only: a rock with
#    its own grades, so conservation is unchanged. Never powered, never a signal, never alive.
ODD_ID = "Q-1"
ODD_ATAXITE_P = 0.6  # duds are part of it: a mystery that always pays is a better rock with a "?" ⚑
ODD_MASS_T = (1_500.0, 3_000.0)  # both kinds draw the same mass, so mass never tells them apart ⚑
ODD = {
    # an iron-meteorite core: real ataxites run 16% Ni of metal and up
    "ataxite": {"metal": (0.93, 0.97), "ni": (0.18, 0.30)},
    # rocks carry no ice pool, so slice 1's dud is a rubble pile of glassy slag, not the
    # design doc's ice ball: the trip is still the whole cost (deviation noted in the doc)
    "dud": {"metal": (0.02, 0.06), "ni": ROCK_NI},
}

# -- 5.12: hooks §3 survey step 2 and the hive's `hollow` (docs/v5-hooks.md §3 HOLLOW).
#    Every rock has an outline: the solid it was drawn as plus whatever was eaten from
#    inside it. Eating from outside shrinks the outline; eating from inside keeps it, so
#    the rock reads light. Densities are solid g per litre, so outline litres stay integers.
SOLID_G_PER_L = 4_500  # field rocks and NEST, the same 4.5 g/cm3 as ROCK_DENSITY
ODD_G_PER_L = {"ataxite": 7_400, "dud": 2_000}  # an iron core; a porous rubble pile of slag glass
BY_RULES["5.12"] = {
    "HIVE": BY_RULES["5.7"]["HIVE"] | {"tunnel_pct": 50},  # eating from inside goes at half pace ⚑
}

# -- 5.17: the hive fouls its own piles (Ambi, 2026-12-07: "ants poison/spoil/defile piles by
#    spitting on them"). Spitters throw a share of the slag they make onto the site's loose
#    pile instead of the pellet pile, so a poacher's saw lifts rubbish along with the metal.
#    The hive's own count is untouched (slag is not Ni); the cost is spitter time, which is
#    taken out of eating: foul X[1.0] eats foul_eat_pct less at X. ⚑ the rate is a guess.
BY_RULES["5.17"] = {
    "HIVE": BY_RULES["5.12"]["HIVE"] | {"foul_eat_pct": 25},
}

# -- 5.18: union axis 1, the hopeless load. Round 17 lost or stranded drones in five of 16
#    seats, and every one went dry on the loaded leg home: a 400 t chunk on ~37 t of ice. From
#    5.18 a crew flies the leg home in its head before it cuts (the same flight law, from where
#    the rock will be when the cut is done) and cuts only what its tanks will bring home with a
#    little to spare, in STEP_T steps. Being sent out for a load the tanks can't carry home is
#    a grievance. A crew does this whatever its morale; it is judgement, not mood. All GUESS.
LOAD = {
    "spare_ice_t": 2,  # ice the crew wants left in the tank at RING ⚑
    "spare_d_kg": 20,  # and deuterium ⚑
    "step_t": 25,  # the crew sizes a short load in these steps ⚑
    "horizon_h": 240,  # a leg home that hasn't docked by then is one the crew won't fly loaded ⚑
}
BY_RULES["5.18"] = {
    "MORALE": BY_RULES["5.10"]["MORALE"] | {"hopeless": 60},  # sent for a load the tank can't bring home ⚑
}

# -- 5.19: union, making the wear bite (round 18: no seat ever saw a crew sore, because every chunk
#    home gave back 30 and every docked hour 40, and a drone's refuel minutes added up across docks
#    to whole hours of rest). From 5.19 a chunk home is the job, not a rest, and rest is whole hours
#    docked in a row: the minutes of a refuel stop no longer carry to the next dock. Counterfactual on
#    round 18's tapes: crews rested by ~48 h are untouched; crews run to 66-90 h now slow down and,
#    once or twice, refuse. All GUESS.
BY_RULES["5.19"] = {
    "MORALE": BY_RULES["5.18"]["MORALE"] | {"home": 0},  # ⚑
}

# -- 5.20: union axis 3, contagion (round 19: crews are sore only where a seat neglects one).
#    When a drone docks at RING, its crew and every crew already docked there talk. A sore
#    crew's grievance spreads: the better-hearted crew loses a share of the gap. Cheer doesn't
#    spread. So one neglected drone wears the fleet down at the dock.
BY_RULES["5.20"] = {
    "MORALE": BY_RULES["5.19"]["MORALE"] | {
        "catch_below": 700,  # a crew this sore talks it up at the dock ⚑
        "catch": 0.25,  # the share of the gap the other crew takes on ⚑
    },
}

# -- 5.21: union axis 4, concessions I: pay (Ambi 2026-12-13, "Both, pay first"). Rounds 19-20:
#    careful seats rest crews and never meet the union. Now a seat can push a crew past its shift
#    and pay for it: haul ... pay[kg] spends that much banked Ni an hour past the shift, and each
#    wage-worth an hour buys off the hour's wear. The Ni leaves the bank for good (the crews'
#    pockets), so pushing a crew is a trade against the score.
BY_RULES["5.21"] = {
    "MORALE": BY_RULES["5.20"]["MORALE"] | {
        "wage_kg": 1000,  # Ni an hour past the shift that buys off the whole hour's wear ⚑
    },
}

# -- 5.22: the hive's opening (the holiday league, 2026-12: 202 matches, hive 13). The median
#    hive had no ant at a rock before h64, and after that a third of its workers were always in
#    transit, because NEST was drawn on a rail of its own and every rock slid past it. A hive
#    that was in the field first lives among its rocks and already has some open. So NEST rides
#    with a cluster (the one nearest to opposite RING) on nearly its rail, a short crawl off,
#    and the two richest rocks there start bored, with a camp and its pellet pile. The numbers
#    below are the start, not a new law: the crawl, the eating and the books are 5.21's.
BY_RULES["5.22"] = {
    "HIVE": BY_RULES["5.17"]["HIVE"] | {
        "home_dr": 400e3,  # m, the most NEST's rail differs from its cluster's middle: the cluster's own spread
        "home_gap": (0.03, 0.10),  # rad, how far ahead or behind the cluster NEST starts (3-11 Mm) ⚑
        "camps": 2,  # rocks open at h0 ⚑
        "camp_worker": 20 * G_PER_T,  # at each, on top of NEST's 60 t (30 t won 8 of 12 mirrors, 20 t won 20 of 36) ⚑
        "camp_pellets": 40 * G_PER_T,  # a load and a third for the camp ⚑
    },
}

# -- 5.23: rocks worth dying for (Ambi 2026-12-25, the fight plan's first step). With one rich
#    rock on the map nobody comes to fight; with a few of them it is a choice. So the hive's home
#    cluster is the rich family: its rocks' grades, the same draws, land in a richer band. A probe
#    on 40 maps then finds its best trip at the hive's doorstep half the time (it was 23 %), and
#    two or more home rocks nearly as good as the best foreign one on 55 % of days (16 %).
BY_RULES["5.23"] = {
    "HIVE": BY_RULES["5.22"]["HIVE"] | {
        "home_metal": (0.60, 0.90),  # where a field rock draws ROCK_METAL ⚑
        "home_ni": (0.12, 0.18),  # where a field rock draws ROCK_NI ⚑
        "camp_worker": 10 * G_PER_T,  # half of 5.22's: richer rocks feed the hive too ⚑
        "target_bank": 150 * G_PER_T,  # and it digs nickel about half as fast again: 100 t fell at h140 to h169 ⚑
    },
}

# -- 5.24: teeth and saws (Ambi 2026-12-25; the sums are in docs/v5-fight-plan.md). Soldiers at a
#    rock spit slag on whatever docks there; a drone told to stand turns its saw on them. About
#    16 t of soldiers beat one drone that stands to the end, 32 t beat two. Beaten drones limp
#    home: `nerve` is the hull at which a drone runs when its order names none, and 0 here would
#    make every beaten drone a wreck.
BY_RULES["5.24"] = {
    "HIVE": BY_RULES["5.23"]["HIVE"] | {
        "soldier_cohort_g": 5 * G_PER_T,  # soldiers walk in smaller gangs than the 25 t workers need ⚑
    },
    "FIGHT": {
        "spit_permille": 250,  # t of pellets a t of soldiers spits an hour, per mille ⚑
        "hull_slag": 3_125_000,  # g of slag that use up a whole hull: with the above, 0.08 hulls an hour per t ⚑
        "saw_g_h": 10 * G_PER_T,  # ants one saw gets through in an hour ⚑
        "nerve": 500_000,  # of 1,000,000 hull points ⚑
        "mend_h": 10,  # hours at RING to make good a whole hull ⚑
    },
}

# -- 5.25: the march (Ambi 2026-12-25: "commit soldiers, commit workers behind"). Weights still say
#    how many go where; a march says how they go: a gang gathered first, the workers so many hours
#    behind it or not before it holds the rock. A new rock takes longer to dig into, so a column
#    that lands under a saw stands in the open for hours.
BY_RULES["5.25"] = {
    "HIVE": BY_RULES["5.24"]["HIVE"] | {
        "bore_g_h": 240 * G_PER_T,  # worker-gram-hours to bore a rock: 8 h for 30 t of them ⚑
    },
    "GLOW_W": 50e6,  # W a saw sheds while it cuts: ants feel it to about 63 Mm, neighbours always, the far side never ⚑
}

# -- 5.27: the rig, and wrecks as food (Ambi 2026-12-26: "rig", "okok ring can has track"; the sums
#    are in docs/v5-fight-plan.md). Something of the probe's stays at a rock and slings its metal
#    home; dead metal on a rock is dinner. The hive opens one rock instead of two, so its workers
#    have a reason to go out, and needs less nickel: 115 t came out even in 512 replays.
BY_RULES["5.27"] = {
    "BUILDS": BY_RULES["5.8"]["BUILDS"] | {
        # the tug's metal in half its time: the rest of it (10 Ni, 30 Fe) is the stand it is built on
        "rig": {"ni": 30 * G_PER_T, "fe": 120 * G_PER_T, "cast_h": 6.0, "assemble_h": 12.0},
    },
    "RIG": {
        "dry_fe": 90 * G_PER_T, "dry_ni": 20 * G_PER_T,  # saw, caster, driver, mirror
        "hulls": 2,  # drones' hulls: with its saw, 10 t of soldiers fail and 30 t win ⚑
        "saw_step": per_step(30),  # of rock; the metal in it is slung, some 24 t/h at a home rock ⚑
        "flight_h": (2.0, 18.0),  # h, a slug's way to RING from beside it and from right opposite
        "bundle_g": 200 * G_PER_T,  # what the track collects before it goes to the furnaces as one chunk
    },
    "HIVE": BY_RULES["5.25"]["HIVE"] | {
        "camps": 1,  # ⚑
        "target_bank": 115 * G_PER_T,  # ⚑
    },
}

# -- 5.28: the guard (Planchet 2026-12-26). A drone told to stand by a rig. One that only stands cost
#    the probe some 20 h in 16 replays, more than the march it stops, so its saw feeds the rig while
#    nothing else wants it. That came out even, and which gang pays for the hive then hangs on it.
BY_RULES["5.28"] = {
    "RIG": BY_RULES["5.27"]["RIG"] | {
        "feed_step": per_step(30),  # of rock: what a guard's saw adds to what the rig casts, as much as its own ⚑
    },
}

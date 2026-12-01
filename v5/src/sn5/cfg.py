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
PHASE_HOLD = 120.0  # s a burn phase must hold before it is an event
DOCK_DIST = 2_000.0  # m
DOCK_SPEED = 20.0  # m/s
DEFAULT_CHUNK = 400 * G_PER_T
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

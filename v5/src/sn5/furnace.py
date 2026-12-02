"""The vacuum spin furnace.

A chunk is spun on its axis under a focused mirror and cooked like a doner
until it melts. The spin flattens the melt into a disc. Held molten, the
dense metal settles to the rim and the slag gathers at the hub. Let it cool
between the two melting points and the rim freezes while the slag is still
liquid: scoop the slag. Cool further, cut the rim: that is the nickel-iron.

Heat is an enthalpy budget: sunlight in through the mirror, thermal
radiation out from the hot surface. In the giant's shadow the mirror is
dark and the melt radiates; stratification interrupted by a long shadow
freezes back to mush and has to be cooked again.
"""

from . import cfg
from .detmath import PI, cbrt, sqrt
from .mass import take, tonnes

IDLE, SPIN, HEAT, STRATIFY, SKIM, COOL, HARVEST = (
    "idle", "spin", "heat", "stratify", "skim", "cool", "harvest")
# 5.3's enthalpy books: in, out, and the three lines that were never booked before
HEAT_BOOKS = ("mirror", "radiated", "skimmed", "rim", "reset", "drawn", "clamp")


def heat_cap(slag, metal):
    """slag and metal in kg (floats); the furnace converts from its grams."""
    return slag * cfg.CP_SLAG + metal * cfg.CP_METAL


def enthalpy(temp, slag, metal):
    """J above T_BACKGROUND, fully crystalline at T_BACKGROUND."""
    c = heat_cap(slag, metal)
    h = c * (temp - cfg.T_BACKGROUND)
    if temp >= cfg.T_SLAG:
        h += slag * cfg.L_SLAG
    if temp >= cfg.T_METAL:
        h += metal * cfg.L_METAL
    return h


def temperature(h, slag, metal):
    """Invert enthalpy. Returns (T, slag molten fraction, metal molten fraction)."""
    c = heat_cap(slag, metal)
    h1 = c * (cfg.T_SLAG - cfg.T_BACKGROUND)
    if h < h1:
        return cfg.T_BACKGROUND + h / c, 0.0, 0.0
    ls = slag * cfg.L_SLAG
    if h < h1 + ls:
        return cfg.T_SLAG, (h - h1) / ls, 0.0
    h2 = h1 + ls + c * (cfg.T_METAL - cfg.T_SLAG)
    if h < h2:
        return cfg.T_SLAG + (h - h1 - ls) / c, 1.0, 0.0
    lm = metal * cfg.L_METAL
    if h < h2 + lm:
        return cfg.T_METAL, 1.0, (h - h2) / lm
    return cfg.T_METAL + (h - h2 - lm) / c, 1.0, 1.0


def mirror_power():
    return cfg.SOLAR_FLUX * PI * cfg.MIRROR_R * cfg.MIRROR_R * cfg.MIRROR_EFF


class Furnace:
    """One spin furnace at the station. `start` policy: 'now', 'dawn', or (5.5)
    'fit': heat only when the melt can finish before dusk (`go`, set by the world)."""

    def __init__(self, fid="F1", scoops=1, ledger=False):
        self.id = fid
        self.scoops = scoops  # 5.3: more scoops skim faster; 1 is the 5.0 furnace, byte for byte
        # 5.3: where every joule of `h` went. None below 5.3, so old states hash as before.
        self.heat = ({k: 0.0 for k in HEAT_BOOKS} if ledger else None)
        self.stage = IDLE
        self.start = "now"
        self.go = True  # 5.5, for start[fit]: the world says whether the melt fits before dusk; not state
        self.slag = self.fe = self.ni = 0  # grams
        self.h = 0.0
        self.timer = 0.0
        self.focus = 0.0
        self.chunk_id = None
        self.skimmed = self.cut_fe = self.cut_ni = 0
        self.elapsed = 0.0  # since load
        self.last_cycle = 0.0

    # -- geometry
    def kg(self):
        return self.slag / 1000.0, (self.fe + self.ni) / 1000.0

    def area(self, molten):
        m = (self.slag + self.fe + self.ni) / 1000.0
        vol = m / cfg.ROCK_DENSITY
        r = cbrt(3.0 * vol / (4.0 * PI))
        sphere = 4.0 * PI * r * r
        disc = 2.0 * vol / cfg.DISC_THICK
        return sphere + (disc - sphere) * molten

    def disc_radius(self):
        vol = (self.slag + self.fe + self.ni) / 1000.0 / cfg.ROCK_DENSITY
        return sqrt(vol / (PI * cfg.DISC_THICK))

    def state(self):
        slag, metal = self.kg()
        if slag + metal <= 0.0:
            return cfg.T_BACKGROUND, 0.0, 0.0
        return temperature(self.h, slag, metal)

    def load(self, chunk):
        self.slag, self.fe, self.ni = chunk["slag"], chunk["fe"], chunk["ni"]
        self.chunk_id = chunk["id"]
        self.h = 0.0
        self.elapsed = 0.0
        self.stage = SPIN
        r = self.disc_radius()
        m = (self.slag + self.fe + self.ni) / 1000.0
        omega2 = cfg.RIM_G / r
        energy = 0.5 * (0.5 * m * r * r) * omega2
        self.timer = energy / cfg.SPIN_POWER

    def melt_s(self):
        """5.5: a rough time from cold to a settled melt in full sun (heat, then
        stratify), padded for what the disc radiates on the way. For start[fit]."""
        slag, metal = self.kg()
        return enthalpy(cfg.T_METAL, slag, metal) / mirror_power() * cfg.FIT_PAD + cfg.STRATIFY_S

    def step(self, dt, lit, emit, out):
        """Advance dt. `emit(kind, **fields)` records events; `out` gets products."""
        if self.stage == IDLE:
            self.focus = 0.0
            return
        slag_kg, metal = self.kg()
        temp, fs, fm = self.state()
        self.elapsed += dt

        want = 0.0
        if self.stage in (HEAT, STRATIFY):
            want = 0.0 if temp > cfg.T_MAX else 1.0
        elif self.stage == SKIM:
            want = 1.0 if temp < cfg.SKIM_T else 0.0
        elif self.stage == SPIN and self.start in ("dawn", "fit"):
            want = 0.0
        self.focus = want
        power_in = mirror_power() * want if lit else 0.0
        molten = (fs * slag_kg + fm * metal) / (slag_kg + metal)
        t4 = temp * temp * temp * temp
        tb = cfg.T_BACKGROUND
        loss = cfg.EMISSIVITY * cfg.SIGMA * self.area(molten) * (t4 - tb * tb * tb * tb)
        self.h += (power_in - loss) * dt
        if self.heat is not None:
            self.heat["mirror"] += power_in * dt
            self.heat["radiated"] += loss * dt
        if self.h < 0.0:
            if self.heat is not None:
                self.heat["clamp"] -= self.h  # a small free lunch, named
            self.h = 0.0
        temp, fs, fm = self.state()

        if self.stage == SPIN:
            self.timer -= dt
            if self.timer <= 0.0 and (self.start == "now" or lit) and (self.start != "fit" or self.go):
                emit("spun_up", furnace=self.id, chunk=self.chunk_id, disc_r=self.disc_radius(),
                     rpm=60.0 * sqrt(cfg.RIM_G / self.disc_radius()) / (2.0 * PI))
                self.stage = HEAT
        elif self.stage == HEAT:
            if fm >= 1.0:
                emit("melted", furnace=self.id, chunk=self.chunk_id, T=temp)
                self.stage, self.timer = STRATIFY, cfg.STRATIFY_S
        elif self.stage == STRATIFY:
            if fs < 1.0:
                emit("froze", furnace=self.id, chunk=self.chunk_id, T=temp,
                     left_s=self.timer)
                self.stage, self.timer = HEAT, 0.0
            elif fm >= 1.0:
                self.timer -= dt
                if self.timer <= 0.0:
                    emit("disc_formed", furnace=self.id, chunk=self.chunk_id,
                         disc_r=self.disc_radius(), rim_t=tonnes(self.fe + self.ni),
                         hub_t=tonnes(self.slag))
                    self.stage = SKIM
        elif self.stage == SKIM:
            if fm < 1.0 and fs >= 1.0 and self.slag > 0:
                g = min(cfg.SKIM_STEP * self.scoops, self.slag)
                self.slag -= g
                out["slag"] += g
                # molten slag carries its own enthalpy away with it
                carried = g / 1000.0 * (cfg.CP_SLAG * (temp - cfg.T_BACKGROUND) + cfg.L_SLAG)
                self.h -= carried
                if self.heat is not None:
                    self.heat["skimmed"] += carried
                self.skimmed += g
            if self.slag <= 0:
                emit("slag_scooped", furnace=self.id, chunk=self.chunk_id,
                     slag_t=tonnes(self.skimmed), moves=[[self.id, "slag", self.skimmed]])
                self.skimmed = 0
                self.stage = COOL
        elif self.stage == COOL:
            if temp <= cfg.HARVEST_T:
                self.stage = HARVEST
        elif self.stage == HARVEST:
            rim = {"fe": self.fe, "ni": self.ni}
            m = self.fe + self.ni
            g = min(cfg.HARVEST_STEP, m)
            cut = take(rim, g, ("fe", "ni"))
            carried = self.h * (g / m)  # the cut rim carries its share of the heat
            self.h -= carried
            if self.heat is not None:
                self.heat["rim"] += carried
            self.fe, self.ni = rim["fe"], rim["ni"]
            out["alloy_fe"] += cut["fe"]
            out["alloy_ni"] += cut["ni"]
            self.cut_fe += cut["fe"]
            self.cut_ni += cut["ni"]
            if self.fe + self.ni <= 0:
                self.last_cycle = self.elapsed
                emit("nickel_harvested", furnace=self.id, chunk=self.chunk_id,
                     cycle_h=self.elapsed / cfg.HOUR,
                     ni_t=tonnes(self.cut_ni), fe_t=tonnes(self.cut_fe),
                     moves=[[self.id, "alloy", self.cut_ni + self.cut_fe]])
                self.cut_fe = self.cut_ni = 0
                if self.heat is not None:
                    self.heat["reset"] += self.h
                self.h = 0.0
                self.stage, self.chunk_id = IDLE, None

    def to_json(self):
        temp, fs, fm = self.state()
        return {"id": self.id, "stage": self.stage, "start": self.start, "chunk": self.chunk_id,
                "slag": self.slag, "fe": self.fe, "ni": self.ni, "h": self.h,
                "timer": self.timer, "focus": self.focus, "T": temp,
                "skimmed": self.skimmed, "elapsed": self.elapsed, "last_cycle": self.last_cycle, "cut_fe": self.cut_fe, "cut_ni": self.cut_ni,
                "slag_molten": fs, "metal_molten": fm} | (
                    {"scoops": self.scoops, "heat": self.heat} if self.heat is not None else {})

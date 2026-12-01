"""The giant, its shadow, and bodies on circular rails."""

from dataclasses import dataclass, field

from . import cfg
from .detmath import sincos, sqrt


def gravity(x, y):
    r2 = x * x + y * y
    r = sqrt(r2)
    k = -cfg.GM / (r2 * r)
    return k * x, k * y


def sunlit(x, y):
    """Sun along +x; the giant casts a cylindrical shadow toward -x."""
    return not (x < 0.0 and -cfg.R_GIANT < y < cfg.R_GIANT)


@dataclass
class Rail:
    """A circular prograde orbit in the ring plane."""

    radius: float
    phase0: float
    n: float = field(init=False)

    def __post_init__(self):
        r = self.radius
        self.n = sqrt(cfg.GM / (r * r * r))

    def angle(self, t):
        return self.phase0 + self.n * t

    def pos(self, t):
        s, c = sincos(self.angle(t))
        return self.radius * c, self.radius * s

    def vel(self, t):
        s, c = sincos(self.angle(t))
        v = self.radius * self.n
        return -v * s, v * c

    def state(self, t):
        s, c = sincos(self.angle(t))
        r, v = self.radius, self.radius * self.n
        return r * c, r * s, -v * s, v * c

    @property
    def period(self):
        from .detmath import TAU
        return TAU / self.n

    def to_json(self):
        return {"radius": self.radius, "phase0": self.phase0, "n": self.n}

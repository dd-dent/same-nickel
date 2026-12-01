"""Deterministic math for anything that changes what happens.

A tape is (seed, replies) and must replay bit for bit on any machine.
IEEE 754 guarantees correctly rounded + - * / and sqrt, and CPython never
fuses them, so those are safe. libm's sin, cos and pow are not guaranteed
to agree across platforms, so the dynamics use the versions below, built
only from the safe operations. Keep `math.sin` and friends out of the
engine; use them in views if you like.
"""

import math

sqrt = math.sqrt
PI = 3.141592653589793
TAU = 6.283185307179586

# fdlibm's split of pi/2 for Cody-Waite reduction
_PIO2_HI = 1.5707963267341256
_PIO2_LO = 6.077100506506192e-11
_INV_PIO2 = 0.6366197723675814


def _sin_poly(r):
    r2 = r * r
    return r * (1.0 - r2 / 6.0 * (1.0 - r2 / 20.0 * (1.0 - r2 / 42.0 * (
        1.0 - r2 / 72.0 * (1.0 - r2 / 110.0 * (1.0 - r2 / 156.0 * (
            1.0 - r2 / 210.0 * (1.0 - r2 / 272.0))))))))


def _cos_poly(r):
    r2 = r * r
    return 1.0 - r2 / 2.0 * (1.0 - r2 / 12.0 * (1.0 - r2 / 30.0 * (
        1.0 - r2 / 56.0 * (1.0 - r2 / 90.0 * (1.0 - r2 / 132.0 * (
            1.0 - r2 / 182.0 * (1.0 - r2 / 240.0)))))))


def sincos(x):
    """Return (sin x, cos x) using only IEEE-exact operations."""
    k = round(x * _INV_PIO2)
    r = (x - k * _PIO2_HI) - k * _PIO2_LO
    s, c = _sin_poly(r), _cos_poly(r)
    q = k & 3
    if q == 0:
        return s, c
    if q == 1:
        return c, -s
    if q == 2:
        return -s, -c
    return -c, s


def cbrt(x):
    """Cube root of x > 0 by a fixed number of Newton steps."""
    if x <= 0.0:
        return 0.0
    _, e = math.frexp(x)  # exact
    y = math.ldexp(1.0, e // 3)  # exact
    for _ in range(40):
        y = y - (y * y * y - x) / (3.0 * y * y)
    return y


def hypot(x, y):
    return sqrt(x * x + y * y)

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


_LN2_HI = 6.93147180369123816490e-01  # fdlibm's split of ln 2
_LN2_LO = 1.90821492927058770002e-10


def _atan_small(t):
    """atan(t) by Taylor series, for |t| <= tan(pi/32) < 0.1 (error < 1e-26)."""
    t2 = t * t
    s, term, k = 0.0, t, 1
    for _ in range(12):
        s += term / k
        term = -term * t2
        k += 2
    return s


def atan(x):
    """Arctangent from + - * / sqrt alone: fold to [0, 1], halve the angle
    three times (tan(a/2) = t / (1 + sqrt(1 + t^2))), then a short series."""
    neg = x < 0.0
    if neg:
        x = -x
    inv = x > 1.0
    if inv:
        x = 1.0 / x
    for _ in range(3):
        x = x / (1.0 + sqrt(1.0 + x * x))
    a = 8.0 * _atan_small(x)
    if inv:
        a = PI / 2.0 - a
    return -a if neg else a


def atan2(y, x):
    """Angle of (x, y) in (-pi, pi], deterministic. atan2(0, 0) is 0."""
    if x == 0.0 and y == 0.0:
        return 0.0
    if abs(x) >= abs(y):
        a = atan(y / x)
        if x > 0.0:
            return a
        return a + PI if y >= 0.0 else a - PI
    a = PI / 2.0 - atan(x / y)
    return a if y > 0.0 else a - PI


def log(x):
    """Natural log of x > 0: x = m 2^e exactly, then 2 atanh((m-1)/(m+1))."""
    if x <= 0.0:
        raise ValueError("log of a non-positive number")
    m, e = math.frexp(x)  # exact; m in [0.5, 1)
    if m < 0.7071067811865476:
        m, e = m * 2.0, e - 1  # exact
    s = (m - 1.0) / (m + 1.0)  # |s| < 0.172
    s2 = s * s
    acc, term, k = 0.0, s, 1
    for _ in range(14):
        acc += term / k
        term *= s2
        k += 2
    return (e * _LN2_HI + 2.0 * acc) + e * _LN2_LO

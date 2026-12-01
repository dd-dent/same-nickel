import math

from sn5.detmath import cbrt, sincos
from sn5.rng import Rng


def test_sincos_matches_libm_closely():
    r = Rng(1)
    for _ in range(20000):
        x = r.uniform(-2000.0, 2000.0)
        s, c = sincos(x)
        assert abs(s - math.sin(x)) < 1e-12
        assert abs(c - math.cos(x)) < 1e-12


def test_sincos_quadrants():
    for k in range(-8, 9):
        x = k * math.pi / 2
        s, c = sincos(x)
        assert abs(s - math.sin(x)) < 1e-15 and abs(c - math.cos(x)) < 1e-15


def test_cbrt():
    for x in (1e-6, 0.5, 1.0, 27.0, 3.3e4, 9.1e12):
        assert abs(cbrt(x) / x ** (1 / 3) - 1.0) < 1e-14


def test_rng_is_fixed():
    r = Rng(42)
    assert [r.next_u64() for _ in range(2)] == [13679457532755275413, 2949826092126892291]


def test_take_is_exact_and_fair():
    from sn5.mass import take
    pool = {"slag": 7, "fe": 5, "ni": 1}
    got = take(pool, 4)
    assert sum(got.values()) == 4 and sum(pool.values()) == 9
    assert all(v >= 0 for v in pool.values())
    rest = take(pool, 100)
    assert sum(rest.values()) == 9 and sum(pool.values()) == 0

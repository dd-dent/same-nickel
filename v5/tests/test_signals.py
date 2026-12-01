from hypothesis import given
from hypothesis import strategies as st

from sn5 import cfg, signals

TORCH = signals.plume_w(cfg.DRONE["thrust"], cfg.DRONE["ve"])
# the longest unblocked sight line in the field: a chord at the outer edge
# that just grazes the giant
CHORD = 2.0 * (122e6 ** 2 - cfg.R_GIANT ** 2) ** 0.5


def test_a_torch_burn_is_seen_on_every_unblocked_line_in_the_field():
    for sensor in ("telescope", "drone", "ant"):
        assert signals.detects(sensor, TORCH, CHORD), sensor


def test_the_giant_blocks_the_far_side():
    assert not signals.sees("telescope", TORCH, 105e6, 0.0, -105e6, 0.0)
    assert signals.sees("telescope", TORCH, 105e6, 0.0, 0.0, 105e6)  # a quarter turn round
    assert signals.line_clear(105e6, 0.0, 105e6, 0.0)


def test_no_flux_has_no_range():
    import pytest
    with pytest.raises(ValueError):
        signals.range_band(0.0, 1.0, 2.0)


def test_a_coasting_drone_is_quiet_beyond_close_range():
    hull = signals.thermal_w(area_m2=200.0, temp_k=150.0)  # a cold hull in shade
    assert not signals.detects("drone", hull, 2e6)
    assert not signals.detects("telescope", hull, 20e6)


@given(p=st.floats(1e3, 1e13), d=st.floats(10.0, 3e8))
def test_range_band_brackets_the_truth_when_the_power_class_does(p, d):
    lo, hi = signals.range_band(signals.flux(p, d), p * 0.5, p * 2.0)
    assert lo <= d * (1 + 1e-9) and d <= hi * (1 + 1e-9)


@given(p=st.floats(1.0, 1e13), sensor=st.sampled_from(sorted(signals.FLOOR)))
def test_max_range_is_where_detection_stops(p, sensor):
    r = signals.max_range(sensor, p)
    if r > 2.0:
        assert signals.detects(sensor, p, r * 0.999)
        assert not signals.detects(sensor, p, r * 1.001)

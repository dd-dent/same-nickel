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


def test_a_burning_spitter_cohort_is_not_magic():
    """Ambi, 2026-12-01: no free lunches. A 100 t cohort at 0.01 g, ve 3 km/s,
    eta 0.9 (the design doc's guesses) sheds ~1.6 MW while it burns."""
    heat = signals.waste_heat_w(1e5 * 0.0981, 3000.0, 0.9)
    assert 1.5e6 < heat < 1.7e6
    assert signals.detects("telescope", heat, CHORD)  # anywhere in sight of RING
    assert signals.detects("drone", heat, 30e6) and not signals.detects("drone", heat, 40e6)
    assert 3.5e8 < signals.max_range("telescope", heat) < 3.7e8
    assert 1.1e7 < signals.max_range("ant", heat) < 1.2e7
    # the torch's light alone (the doc's convention) is three orders louder
    assert heat * 1000 < signals.plume_w(cfg.DRONE["thrust"], cfg.DRONE["ve"])
    import pytest
    for eta in (0.0, -1.0, 1.5):
        with pytest.raises(ValueError):
            signals.waste_heat_w(1.0, 1.0, eta)


def test_a_coasting_hull_is_seen_by_the_station_telescope_to_about_15_mm():
    hull = signals.thermal_w(area_m2=200.0, temp_k=150.0)
    assert 1.4e7 < signals.max_range("telescope", hull) < 1.6e7

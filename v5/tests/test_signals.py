from hypothesis import given
from hypothesis import strategies as st

from sn5 import cfg, signals

TORCH = signals.plume_w(cfg.DRONE["thrust"], cfg.DRONE["ve"])
FIELD = 122e6 + 122e6  # opposite sides of the field, the worst case


def test_a_torch_burn_is_seen_across_the_whole_field_by_every_probe_sensor():
    for sensor in ("telescope", "drone"):
        assert signals.detects(sensor, TORCH, FIELD), sensor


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

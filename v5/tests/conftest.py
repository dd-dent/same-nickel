"""Hypothesis profiles. CI runs `ci` (the default); locally try
HYPOTHESIS_PROFILE=dev, and the nightly job runs `deep`."""

import os

from hypothesis import HealthCheck, settings

_slow = [HealthCheck.too_slow, HealthCheck.data_too_large]
# ci is derandomized: a PR run is the same run every time, so a red leg reruns red.
# Exploring is the nightly deep job's work. (Health checks for slow and large
# draws are off because a whole simulated match is one draw.)
settings.register_profile("ci", max_examples=12, deadline=None, suppress_health_check=_slow,
                          derandomize=True, print_blob=True)
settings.register_profile("dev", max_examples=60, deadline=None, suppress_health_check=_slow)
settings.register_profile("deep", max_examples=200, deadline=None, suppress_health_check=_slow,
                          print_blob=True)
_p = os.environ.get("HYPOTHESIS_PROFILE", "ci")
if _p not in ("ci", "dev", "deep"):
    raise SystemExit(f"HYPOTHESIS_PROFILE must be ci, dev or deep, not {_p!r}")
settings.load_profile(_p)

# how many rouses a generated match may run, per profile (a rouse is ~0.2 s)
MAX_ROUSES = {"ci": 4, "dev": 8, "deep": 24}[_p]
# the state machine: steps per run and runs (a play-out can cost MAX_ROUSES rouses)
MACHINE_STEPS = {"ci": 20, "dev": 40, "deep": 50}[_p]
MACHINE_RUNS = {"ci": 12, "dev": 25, "deep": 40}[_p]

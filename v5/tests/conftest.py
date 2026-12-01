"""Hypothesis profiles. CI runs `ci` (the default); locally try
HYPOTHESIS_PROFILE=dev, and the nightly job runs `deep`."""

import os

from hypothesis import HealthCheck, settings

_slow = [HealthCheck.too_slow, HealthCheck.data_too_large]
settings.register_profile("ci", max_examples=12, deadline=None, suppress_health_check=_slow,
                          print_blob=True)
settings.register_profile("dev", max_examples=60, deadline=None, suppress_health_check=_slow)
settings.register_profile("deep", max_examples=400, deadline=None, suppress_health_check=_slow,
                          print_blob=True)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "ci"))

# how many rouses a generated match may run, per profile (a rouse is ~0.2 s)
_p = os.environ.get("HYPOTHESIS_PROFILE", "ci")
MAX_ROUSES = {"ci": 4, "dev": 8, "deep": 24}[_p]
MACHINE_STEPS = {"ci": 20, "dev": 40, "deep": 80}[_p]  # steps per state-machine run

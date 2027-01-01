"""PHYSIS-LAB: Non-invasive readout, blind decomposition, causal replay & fast (<10s) demos.

Depends strictly on ``physis-dynamics >= 0.1.4`` and ``physis-worlds >= 0.1.4`` (zero ``torch``,
zero proprietary assets, zero post-birth weight edits).
"""

from __future__ import annotations

from .benchmarks import (
    BENCHMARK_SCHEMA_VERSION,
    BenchmarkRefusal,
    BodyState,
    DevelopmentalOrganism,
    EgocentricTorusForagingWorld,
    LogisticCommonsHabitat,
    PunishedModalTransitionLoopWorld,
    run_all_developmental_benchmarks,
    run_planted_violation_self_tests,
    verify_benchmark_receipt_integrity,
)
from .demos import run_all_fast_demos
from .interventions import (
    probe_anti_coffin_escape_intervention,
    probe_sk_channel_symmetry_intervention,
    probe_sleep_distillation_intervention,
)
from .observatory import (
    NonInvasiveObservatory,
    blind_channel_decomposition,
    verify_deterministic_causal_replay,
)

__version__ = "0.1.4"

__all__ = [
    "__version__",
    "BENCHMARK_SCHEMA_VERSION",
    "BenchmarkRefusal",
    "BodyState",
    "DevelopmentalOrganism",
    "EgocentricTorusForagingWorld",
    "LogisticCommonsHabitat",
    "PunishedModalTransitionLoopWorld",
    "run_all_developmental_benchmarks",
    "run_planted_violation_self_tests",
    "verify_benchmark_receipt_integrity",
    "NonInvasiveObservatory",
    "blind_channel_decomposition",
    "verify_deterministic_causal_replay",
    "probe_sk_channel_symmetry_intervention",
    "probe_sleep_distillation_intervention",
    "probe_anti_coffin_escape_intervention",
    "run_all_fast_demos",
]

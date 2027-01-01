"""Unit tests for ``physis-lab`` observatory, interventions, and <10s demos (zero bare asserts)."""

from __future__ import annotations

import unittest

from physis_lab import (
    BENCHMARK_SCHEMA_VERSION,
    probe_anti_coffin_escape_intervention,
    probe_sk_channel_symmetry_intervention,
    probe_sleep_distillation_intervention,
    run_all_fast_demos,
    run_planted_violation_self_tests,
    verify_deterministic_causal_replay,
)


class TestPhysisLab(unittest.TestCase):
    def test_fast_demos_pass_under_10_seconds(self) -> None:
        rep = run_all_fast_demos()
        self.assertTrue(rep["all_passed"])
        self.assertTrue(rep["under_10s_budget"])
        self.assertLess(rep["elapsed_seconds"], 10.0)
        self.assertEqual(len(rep["epistemic_scope"]["firewall_tiers"]), 5)

    def test_bit_exact_causal_replay_and_blind_decomposition(self) -> None:
        rep = verify_deterministic_causal_replay(steps=24)
        self.assertTrue(rep["bit_exact_replay"])
        self.assertTrue(rep["escaped_modal_stack"])
        self.assertGreater(len(rep["blind_decomposition"]["discovered_modal_exit_channels"]), 0)

    def test_counterfactual_interventions(self) -> None:
        self.assertTrue(probe_sk_channel_symmetry_intervention()["holds"])
        sleep = probe_sleep_distillation_intervention()
        self.assertTrue(sleep["holds"])
        self.assertTrue(sleep["awake_frozen"])
        self.assertTrue(sleep["nrem_consolidated"])
        self.assertTrue(probe_anti_coffin_escape_intervention(7)["holds"])

    def test_developmental_benchmark_planted_violation_refusals(self) -> None:
        self.assertEqual(BENCHMARK_SCHEMA_VERSION, "physis-developmental-benchmarks/v1")
        st = run_planted_violation_self_tests()
        self.assertTrue(st["self_test_passed"])
        self.assertEqual(st["checks_passed"], 7)
        self.assertEqual(st["checks_total"], 7)


if __name__ == "__main__":
    unittest.main()

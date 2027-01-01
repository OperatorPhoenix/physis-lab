"""Counterfactual intervention probes for PHYSIS organisms and blind worlds."""

from __future__ import annotations

from fractions import Fraction
from typing import Dict, Sequence

from physis_dynamics.certificates import (
    certify_anti_coffin_loop_breaker,
    certify_sk_channel_symmetry,
    certify_weber_norm_and_sleep_distillation,
)


def probe_sk_channel_symmetry_intervention(
    vec: Sequence[object] = (Fraction(5, 2), Fraction(-3, 4), Fraction(1, 8), Fraction(9, 4)),
    perm: Sequence[int] = (2, 0, 3, 1),
) -> Dict[str, object]:
    """Intervene by permuting sensor wires and verify Fraction(0) symmetry residual."""
    receipt = certify_sk_channel_symmetry(vec, perm)
    return {
        "intervention": "sk_channel_permutation",
        "holds": receipt["holds"],
        "residual_exact": receipt["summary"]["max_equivariance_residual_exact"],
        "receipt_sha256": receipt["receipt_sha256"],
    }


def probe_sleep_distillation_intervention() -> Dict[str, object]:
    """Compare awake sleep-gate=0 (deep weights frozen) vs NREM sleep-gate=1 (distillation active)."""
    awake = certify_weber_norm_and_sleep_distillation(
        w_slow=Fraction(1, 2),
        w_fast=Fraction(-3, 4),
        dt=Fraction(1, 8),
        lam_s=Fraction(1, 2),
        gate_sleep=Fraction(0, 1),
    )
    nrem = certify_weber_norm_and_sleep_distillation(
        w_slow=Fraction(1, 2),
        w_fast=Fraction(-3, 4),
        dt=Fraction(1, 8),
        lam_s=Fraction(1, 2),
        gate_sleep=Fraction(1, 1),
    )
    awake_frozen = awake["summary"]["w_slow_next_exact"] == "1/2"
    nrem_moved = nrem["summary"]["w_slow_next_exact"] != "1/2"
    return {
        "intervention": "sleep_gate_clamp_awake_vs_nrem",
        "holds": bool(awake["holds"] and nrem["holds"] and awake_frozen and nrem_moved),
        "awake_w_slow_next_exact": awake["summary"]["w_slow_next_exact"],
        "nrem_w_slow_next_exact": nrem["summary"]["w_slow_next_exact"],
        "awake_frozen": awake_frozen,
        "nrem_consolidated": nrem_moved,
    }


def probe_anti_coffin_escape_intervention(n_channels: int = 7) -> Dict[str, object]:
    """Inject sequential K-of-K union blocking and verify anti-coffin flush preserves NREM deep_id."""
    receipt = certify_anti_coffin_loop_breaker(n_channels=n_channels)
    return {
        "intervention": "k_of_k_union_coffin_injection",
        "holds": receipt["holds"],
        "summary": receipt["summary"],
        "receipt_sha256": receipt["receipt_sha256"],
    }

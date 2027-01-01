"""Fast (<10s), self-contained reproducible demonstration suite for PHYSIS (zero proprietary assets)."""

from __future__ import annotations

import time
from typing import Dict

from physis_dynamics.certificates import run_all_certificates
from physis_dynamics.epistemic import classify_claim_tier, epistemic_firewall_summary
from physis_worlds.certificates import certify_world_suite_all

from .interventions import (
    probe_anti_coffin_escape_intervention,
    probe_sk_channel_symmetry_intervention,
    probe_sleep_distillation_intervention,
)
from .observatory import verify_deterministic_causal_replay


def run_all_fast_demos() -> Dict[str, object]:
    """Execute all 5 reproducible PHYSIS demonstrations in <10 seconds with zero proprietary assets."""
    t0 = time.perf_counter()

    demo1_physis = run_all_certificates()
    demo2_worlds = certify_world_suite_all()
    demo3_replay = verify_deterministic_causal_replay(
        channel_perm=(3, 1, 0, 2, 4, 5, 6), steps=28
    )
    demo4_interventions = {
        "sk_symmetry": probe_sk_channel_symmetry_intervention(),
        "sleep_distillation": probe_sleep_distillation_intervention(),
        "anti_coffin": probe_anti_coffin_escape_intervention(7),
    }
    elapsed = time.perf_counter() - t0

    all_passed = bool(
        demo1_physis["all_certified"]
        and demo2_worlds["all_certified"]
        and demo3_replay["bit_exact_replay"]
        and demo3_replay["escaped_modal_stack"]
        and all(v["holds"] for v in demo4_interventions.values())
        and elapsed < 10.0
    )

    return {
        "suite": "physis-lab-fast-reproducible-demos",
        "elapsed_seconds": round(elapsed, 4),
        "under_10s_budget": elapsed < 10.0,
        "all_passed": all_passed,
        "epistemic_scope": {
            "tier_1_demo": classify_claim_tier(
                1,
                "D1-D6 invariant box, S_K commutation, W1/W4/W5 world contracts, and VCD_06 dispatch hold in exact rational arithmetic.",
            ),
            "tier_2_demo": classify_claim_tier(
                2,
                "PositiveConeModalController escapes a blind depth-2 modal stack in ModalEscapeWorld with bit-exact causal replay.",
            ),
            "firewall_tiers": epistemic_firewall_summary(),
        },
        "demos": {
            "1_physis_substrate_certificates": {
                "all_certified": demo1_physis["all_certified"],
                "certificate_count": demo1_physis["certificate_count"],
            },
            "2_blind_world_contracts_and_shidoku": {
                "all_certified": demo2_worlds["all_certified"],
                "certificate_count": demo2_worlds["certificate_count"],
                "shidoku_solved": demo2_worlds["shidoku_solved"],
                "modal_neutral_unwind_ok": demo2_worlds["modal_neutral_unwind_ok"],
            },
            "3_non_invasive_observatory_and_causal_replay": demo3_replay,
            "4_counterfactual_interventions": demo4_interventions,
        },
    }

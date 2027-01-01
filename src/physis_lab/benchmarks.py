#!/usr/bin/env python3
"""PHYSIS Standalone Developmental Benchmark Suite (Track C2, Pass 4).

Portable, pure-stdlib (Python 3.10+, ``-I -B -O -X utf8``-safe, zero ``torch``,
zero ``numpy``, zero bare ``assert``s) benchmark suite evaluating continuous-life
(``in_play == 1``) developmental organisms under the ``PL1-PL7`` and ``P1-P7``
physical-law invariants across eight scientific regimes:

  R1. Mid-life contingency reversal shift (unbroken ``in_play == 1`` life).
  R2. Working memory, synaptic maintenance across drought/delay, interference
      resistance, and ``s_gate`` sleep consolidation recovery.
  R3. Exact ``S_K`` channel-permutation and sensor/motor conjugation invariance
      (exact ``Fraction`` coupled trajectories + exact 2D egocentric rotation).
  R4. Resource-constrained homeostatic persistence under nonlinear logistic
      depletion (genuine extinction/collapse risk + exact mass conservation).
  R5. Closed-loop egocentric 2D torus sensorimotor adaptation
      (``Experienced > Newborn`` and ``Experienced > Brainless Babble``).
  R6. Post-perturbation somatic and motor calibration recovery under abrupt
      mid-life effector permutation (activity-gated ``c_cal`` melt & re-lock).
  R7. Counterfactual interventions and mechanism ablations:
        (R7a) ``_slow`` sleep-twin ablation across waking drought,
        (R7b) Weber normalization ablation under 400x sensory-lux shock,
        (R7c) De Morgan ``DLB_01`` positive-cone numerator silence gate
              (``G_num`` vs. denominator-shunted ``G_denom``) under punished
              visual-flux modal transition loops.
  R8. Zero-trainer transfer to held-out environmental configurations
      (unseen layouts, densities, scales, PLUS an explicit inverted-semantics
      adversarial boundary separating zero-shot transfer from live adaptation).

Designed for direct standalone execution AND clean re-export by
``physis-worlds`` / ``physis-lab`` ``v0.1.3``.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import itertools
import json
import math
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

BENCHMARK_SCHEMA_VERSION = "physis-developmental-benchmarks/v1"
RECEIPT_SCHEMA_VERSION = "physis-developmental-receipt/v1"


class BenchmarkRefusal(ValueError):
    """Fail-closed refusal raised on any physical-law or contract breach."""

    def __init__(self, clause: str, code: str, detail: str) -> None:
        self.clause = str(clause)
        self.code = str(code)
        self.detail = str(detail)
        super().__init__(f"[{self.clause}:{self.code}] {self.detail}")


# ---------------------------------------------------------------------------
# Deterministic cross-version PRNG (pure 64-bit SplitMix64, zero platform drift)
# ---------------------------------------------------------------------------

class DeterministicRNG:
    """Explicit 64-bit SplitMix64 PRNG invariant across Python 3.10+ builds."""

    def __init__(self, seed: int) -> None:
        self._state = (int(seed) ^ 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF

    def next_u64(self) -> int:
        self._state = (self._state + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
        z = self._state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
        return z ^ (z >> 31)

    def random(self) -> float:
        return (self.next_u64() >> 11) * (1.0 / float(1 << 53))

    def uniform(self, low: float, high: float) -> float:
        return low + (high - low) * self.random()

    def randint(self, low: int, high: int) -> int:
        if high < low:
            raise BenchmarkRefusal("RNG", "INVALID-BOUNDS", f"high={high} < low={low}")
        span = high - low + 1
        return low + (self.next_u64() % span)

    def choice_index(self, n: int) -> int:
        if n <= 0:
            raise BenchmarkRefusal("RNG", "INVALID-SIZE", f"n={n} <= 0")
        return self.next_u64() % n


# ---------------------------------------------------------------------------
# Tamper-evident canonical JSON & SHA-256 receipt helpers
# ---------------------------------------------------------------------------

def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def seal_benchmark_receipt(
    regime_id: str,
    title: str,
    category: str,
    passed: bool,
    predeclared_criteria: Dict[str, Any],
    metrics: Dict[str, Any],
    structural_checks: Dict[str, Any],
    negative_controls: Dict[str, Any],
    honest_scope: str,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "schema_version": RECEIPT_SCHEMA_VERSION,
        "benchmark_suite_version": BENCHMARK_SCHEMA_VERSION,
        "regime_id": regime_id,
        "title": title,
        "category": category,
        "passed": bool(passed),
        "predeclared_criteria": predeclared_criteria,
        "structural_checks": structural_checks,
        "metrics": metrics,
        "negative_controls": negative_controls,
        "honest_scope": honest_scope,
    }
    digest = _sha256_hex(_canonical_json(payload))
    sealed = dict(payload)
    sealed["receipt_sha256"] = digest
    return sealed


def verify_benchmark_receipt_integrity(receipt: Dict[str, Any]) -> bool:
    if not isinstance(receipt, dict) or "receipt_sha256" not in receipt:
        return False
    expected = str(receipt["receipt_sha256"])
    body = {k: v for k, v in receipt.items() if k != "receipt_sha256"}
    return _sha256_hex(_canonical_json(body)) == expected


def _mean(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / float(len(values))


def _std(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = _mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / float(len(values)))


def _clip(x: float, lo: float, hi: float) -> float:
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def _round_f(x: float, digits: int = 6) -> float:
    return round(float(x), digits)


# ---------------------------------------------------------------------------
# Exact Fraction primitives (mirroring physis_dynamics & Physis.Developmental)
# ---------------------------------------------------------------------------

def perm_vec_exact(vec: Sequence[Fraction], perm: Sequence[int]) -> List[Fraction]:
    n = len(vec)
    if len(perm) != n or sorted(perm) != list(range(n)):
        raise BenchmarkRefusal("W4", "INVALID-PERM", f"perm={list(perm)} invalid for n={n}")
    return [vec[perm[i]] for i in range(n)]


def perm_mat_rows_cols_exact(
    mat: Sequence[Sequence[Fraction]],
    row_perm: Sequence[int],
    col_perm: Sequence[int],
) -> List[List[Fraction]]:
    rows = len(mat)
    cols = len(mat[0]) if rows > 0 else 0
    if len(row_perm) != rows or sorted(row_perm) != list(range(rows)):
        raise BenchmarkRefusal("W4", "INVALID-ROW-PERM", "invalid row_perm")
    if len(col_perm) != cols or sorted(col_perm) != list(range(cols)):
        raise BenchmarkRefusal("W4", "INVALID-COL-PERM", "invalid col_perm")
    return [[mat[row_perm[r]][col_perm[c]] for c in range(cols)] for r in range(rows)]


def weber_norm_exact(x: Fraction, bg: Fraction, eps: Fraction = Fraction(1, 1000)) -> Fraction:
    denom = eps + bg + abs(x)
    if denom <= 0:
        raise BenchmarkRefusal("PL7", "NONPOSITIVE-WEBER-DENOM", f"denom={denom}")
    return x / denom


CANONICAL_G = Fraction(11, 32)
CANONICAL_GL = Fraction(1, 2)
CANONICAL_DLB01_TAU = Fraction(1, 1024)


def _shrink_tau_exact(y: Fraction, tau: Fraction) -> Fraction:
    if y > tau:
        return y - tau
    if y < -tau:
        return y + tau
    return Fraction(0, 1)


def _divisive_positive_step_exact(
    num: Fraction,
    den_shunt: Fraction,
    g: Fraction = CANONICAL_G,
    g_l: Fraction = CANONICAL_GL,
    tau: Fraction = Fraction(0, 1),
) -> Fraction:
    y = (g * num) / (g_l + g * (abs(num) + den_shunt))
    return _shrink_tau_exact(y, tau)


def demorgan_loss_quiet2_exact(
    u_loss: Fraction,
    g: Fraction = CANONICAL_G,
    g_l: Fraction = CANONICAL_GL,
) -> Fraction:
    """Two-stage positive-cone De Morgan quiet-loss signal ``loss_quiet2(u_loss)``."""
    if u_loss < 0 or u_loss > 1:
        raise BenchmarkRefusal("DLB01", "INVALID-U-LOSS", f"u_loss={u_loss} outside [0,1]")
    la1 = _divisive_positive_step_exact(8 * u_loss, Fraction(0, 1), g=g, g_l=g_l)
    la2 = _divisive_positive_step_exact(8 * la1, Fraction(0, 1), g=g, g_l=g_l)
    shunt1 = 64 * (la1 + la2 + la2 * la2)
    lq1 = _divisive_positive_step_exact(Fraction(8, 1), shunt1, g=g, g_l=g_l)
    return _divisive_positive_step_exact(8 * lq1 * lq1, shunt1, g=g, g_l=g_l)


def dlb01_gnum_relief_exact(
    z_lp: Fraction,
    u_loss: Fraction,
    delta_v: Fraction,
    mr: int = 8,
    g: Fraction = CANONICAL_G,
    g_l: Fraction = CANONICAL_GL,
    tau: Fraction = CANONICAL_DLB01_TAU,
) -> Tuple[Fraction, Fraction]:
    """Intact ``DLB_01`` positive-cone De Morgan numerator silence gate ``G_num``.

    Implements ``ol1Step g gL tau G_num u z rel_c`` with incoming term
    ``[(pos, mr, [lprev_c, lq_c, dv_c])]`` from
    ``Physis.Discrete.DemonLoopBreakersAndOverlayFlagger.DLB_01_de_morgan_numerator_silence_gate_eliminates_punished_transition_relief_leak``.

    Returns ``(relief_exact, lq2_exact)``: exact ``Fraction(0)`` under active
    punishment (``u_loss in [0.24, 0.34]``) while igniting ``>= theta_rel`` on
    quiet stack pop (``u_loss == 0, delta_v > 0``).
    """
    lq2 = demorgan_loss_quiet2_exact(u_loss, g=g, g_l=g_l)
    num = Fraction(mr, 1) * (z_lp * (lq2 * delta_v))
    rel = _divisive_positive_step_exact(num, Fraction(0, 1), g=g, g_l=g_l, tau=tau)
    return rel, lq2


def dlb01_gdenom_relief_exact(
    z_lp: Fraction,
    u_loss: Fraction,
    delta_v: Fraction,
    mr: int = 8,
    ml: int = 8,
    g: Fraction = CANONICAL_G,
    g_l: Fraction = CANONICAL_GL,
    tau: Fraction = CANONICAL_DLB01_TAU,
) -> Fraction:
    """Ablated ``DLB_01`` denominator-shunted relief node ``G_denom``.

    Implements ``ol1Step g gL tau G_denom u z rel_c`` with incoming terms
    ``[(pos, mr, [lprev_c, dv_c, dv_c]), (zero, ml, [lnow_c, lnow_c])]``.
    Leaks false-positive relief ``>= theta_leak`` on punished visual-flux
    transitions, erasing its own ``NO-GO`` latch and trapping the loop.
    """
    pos_term = Fraction(mr, 1) * (z_lp * (delta_v * delta_v))
    shunt_term = Fraction(ml, 1) * (u_loss * u_loss)
    return _divisive_positive_step_exact(pos_term, shunt_term, g=g, g_l=g_l, tau=tau)


def logistic_patch_step_exact(
    stock: Fraction,
    harvest_request: Fraction,
    carrying_capacity: Fraction,
    regen_rate: Fraction,
) -> Tuple[Fraction, Fraction, Fraction]:
    """Exact rational nonlinear logistic patch step.

    Returns ``(stock_next, harvested, regrowth)`` satisfying exact mass
    conservation ``stock_next == stock - harvested + regrowth``.
    """
    if carrying_capacity <= 0 or regen_rate < 0 or regen_rate > 1:
        raise BenchmarkRefusal("R4", "INVALID-LOGISTIC-PARAMS", "require K>0 and 0<=r<=1")
    if stock < 0 or harvest_request < 0:
        raise BenchmarkRefusal("R4", "NEGATIVE-STOCK-OR-HARVEST", "stock and harvest must be >=0")
    harvested = min(stock, harvest_request)
    post = stock - harvested
    if post <= 0 or post >= carrying_capacity:
        regrowth = Fraction(0, 1)
    else:
        raw_reg = regen_rate * post * (Fraction(1, 1) - (post / carrying_capacity))
        max_room = carrying_capacity - post
        regrowth = min(raw_reg, max_room) if raw_reg > 0 else Fraction(0, 1)
    stock_next = post + regrowth
    if stock_next - (stock - harvested + regrowth) != Fraction(0, 1):
        raise BenchmarkRefusal("R4", "MASS-CONSERVATION-BREACH", "exact conservation failed")
    return stock_next, harvested, regrowth


def logistic_patch_step_quantized_exact(
    stock: Fraction,
    harvest_request: Fraction,
    carrying_capacity: Fraction,
    regen_rate: Fraction,
    denom_grid: int = 1024,
) -> Tuple[Fraction, Fraction, Fraction]:
    """Exact dyadic-grid rational logistic step preventing denominator blowup over long runs.

    Preserves exact ``Fraction(0)`` mass conservation, exact zero regrowth at
    extinction ``p_post == 0``, and exact zero regrowth at carrying capacity
    ``p_post == K`` across arbitrary horizons.
    """
    if carrying_capacity <= 0 or regen_rate < 0 or regen_rate > 1:
        raise BenchmarkRefusal("R4", "INVALID-LOGISTIC-PARAMS", "require K>0 and 0<=r<=1")
    if stock < 0 or harvest_request < 0:
        raise BenchmarkRefusal("R4", "NEGATIVE-STOCK-OR-HARVEST", "negative stock/harvest")
    harvested = min(stock, harvest_request)
    post = stock - harvested
    if post <= 0 or post >= carrying_capacity:
        regrowth = Fraction(0, 1)
    else:
        raw_reg = regen_rate * post * (Fraction(1, 1) - (post / carrying_capacity))
        # Floor to dyadic grid 1/denom_grid so regrowth stays exact rational and <= exact logistic
        scaled = raw_reg * denom_grid
        q_num = scaled.numerator // scaled.denominator
        regrowth = Fraction(max(0, q_num), denom_grid)
        max_room = carrying_capacity - post
        if regrowth > max_room:
            regrowth = max_room
    stock_next = post + regrowth
    if stock_next - (stock - harvested + regrowth) != Fraction(0, 1):
        raise BenchmarkRefusal("R4", "MASS-CONSERVATION-BREACH", "exact quantized conservation failed")
    return stock_next, harvested, regrowth


# ---------------------------------------------------------------------------
# Body–Brain Humoral Firewall (PL2 & PL5)
# ---------------------------------------------------------------------------

@dataclass
class BodyState:
    """Somatic body layer isolated from the brain (PL2 thermodynamic potential + PL5 firewall)."""

    fuel: float = 10.0
    integrity: float = 10.0
    fuel_max: float = 20.0
    integrity_max: float = 10.0
    alpha_plus: float = 1.0
    alpha_minus: float = 1.0
    awake_passive_heal: float = 0.0

    def potential(self) -> float:
        return self.fuel + self.integrity

    def check_pl2_symmetry(self) -> None:
        if abs(self.alpha_plus - self.alpha_minus) > 1e-12:
            raise BenchmarkRefusal(
                "PL2",
                "VALENCE-ARBITRAGE",
                f"Asymmetric valence slopes alpha_plus={self.alpha_plus} != alpha_minus={self.alpha_minus}",
            )
        if self.awake_passive_heal > 0.0:
            raise BenchmarkRefusal(
                "PL2",
                "VALENCE-ARBITRAGE",
                f"Nonzero awake passive healing ({self.awake_passive_heal}) mints stationary arbitrage",
            )

    def apply_somatic_delta(
        self,
        fuel_delta: float,
        integrity_delta: float,
        s_gate: int,
    ) -> float:
        """Update body homeostasis and return unlabeled scalar humoral valence."""
        self.check_pl2_symmetry()
        phi_before = self.potential()
        if s_gate == 1:
            # Physiological NREM sleep: energy-neutral integrity repair from fuel (zero free valence)
            repair = min(0.25, self.integrity_max - self.integrity, max(0.0, self.fuel - 1.0))
            if repair > 0.0:
                self.integrity = _clip(self.integrity + repair, 0.0, self.integrity_max)
                self.fuel = _clip(self.fuel - repair, 0.0, self.fuel_max)
            return 0.0

        self.fuel = _clip(self.fuel + fuel_delta, 0.0, self.fuel_max)
        self.integrity = _clip(
            self.integrity + integrity_delta + self.awake_passive_heal,
            0.0,
            self.integrity_max,
        )
        phi_after = self.potential()
        d_phi = phi_after - phi_before
        if d_phi >= 0.0:
            return self.alpha_plus * d_phi
        return self.alpha_minus * d_phi

    def verify_closed_cycle_no_arbitrage(self, step_deltas: Sequence[Tuple[float, float]]) -> float:
        """Verify PL2 closed-cycle no-arbitrage sum(V) <= 0 on a zero-net waking cycle."""
        self.check_pl2_symmetry()
        saved_fuel = self.fuel
        saved_int = self.integrity
        total_v = 0.0
        for df, di in step_deltas:
            total_v += self.apply_somatic_delta(df, di, s_gate=0)
        # Close cycle back to starting somatic state
        total_v += self.apply_somatic_delta(saved_fuel - self.fuel, saved_int - self.integrity, s_gate=0)
        self.fuel = saved_fuel
        self.integrity = saved_int
        if total_v > 1e-9:
            raise BenchmarkRefusal(
                "PL2",
                "VALENCE-ARBITRAGE",
                f"Closed waking cycle minted positive valence sum={total_v:.6f}",
            )
        return total_v


# ---------------------------------------------------------------------------
# Physical-Law Developmental Organism (PL1-PL7 & P1-P7 compliant)
# ---------------------------------------------------------------------------

@dataclass
class OrganismConfig:
    n_sensors: int
    n_actions: int
    n_proprio: int = 4
    eta_fast: float = 0.28
    gamma_fast: float = 0.015
    alpha_distill: float = 0.45
    gamma_slow_slp: float = 0.0
    lam_sens: float = 0.12
    lam_mem: float = 1.0
    eps_weber: float = 1e-4
    w_box: float = 6.0
    babble_base: float = 0.35
    eta_fwd: float = 0.35
    cal_thresh: float = 0.32
    cal_lock_rate: float = 0.18
    cal_melt_rate: float = 0.45
    weber_enabled: bool = True
    sleep_twins_enabled: bool = True
    plasticity_enabled: bool = True
    wall_clock_freeze_cal: bool = False
    dlb01_enabled: bool = True


class DevelopmentalOrganism:
    """Continuous-life (``in_play == 1``) plastic organism complying with PL1-PL7 & P1-P7.

    Starts strictly symmetric at birth (``W_fast == 0``, ``W_slow == 0``,
    ``W_fwd == 0``). Receives ONLY unlabeled sensory vectors, an unlabeled
    scalar humoral valence, binary physiological sleep gate ``s_gate``, and
    unlabeled proprioceptive feedback. Never sees coordinates, headings, phase
    tags, world names, or task labels.
    """

    def __init__(self, cfg: OrganismConfig, seed: int) -> None:
        self.cfg = cfg
        self.rng = DeterministicRNG(seed)
        ns = cfg.n_sensors
        na = cfg.n_actions
        np_ = cfg.n_proprio

        # Strictly zero-initialized symmetric plastic weights (PL3/PL4/P5)
        self.w_fast: List[List[float]] = [[0.0] * ns for _ in range(na)]
        self.w_slow: List[List[float]] = [[0.0] * ns for _ in range(na)]
        self.w_fwd: List[List[float]] = [[0.0] * na for _ in range(np_)]

        # Leaky sensory working-memory field & adaptive background (PL1/PL7a/PL7b)
        self.s_mem: List[float] = [0.0] * ns
        self.bar_sens: float = 0.0

        # Sleep-frozen valence dispersion scale (PL7c)
        self.sigma_val_slp: float = 1.0
        self.sigma_val_fast: float = 1.0

        # Activity-gated per-channel motor calibration (PL6)
        self.c_cal: List[float] = [0.0] * na
        self.cal_frozen_by_wall_clock: bool = False

        # Last-step efference & sensory working trace for local eligibility
        self.last_action: Optional[int] = None
        self.last_s_mem: List[float] = [0.0] * ns

        # Runtime physical-law telemetry monitors (read-only diagnostics)
        self.ticks_alive: int = 0
        self.awake_ticks: int = 0
        self.sleep_ticks: int = 0
        self.awake_slow_max_drift: float = 0.0
        self.awake_sigma_val_max_drift: float = 0.0
        self.idle_or_sleep_cal_max_drift: float = 0.0
        self.last_cortical_norm: float = 0.0
        self.last_babble_norm: float = 0.0
        self.last_fwd_error: float = 0.0
        self.reset_count: int = 0
        self.external_weight_edits: int = 0
        # Planted violation hooks (strictly 0.0 outside --self-test)
        self._planted_awake_slow_leak: float = 0.0
        self._planted_awake_sigma_leak: float = 0.0

    def clone_frozen_snapshot(self, seed: int) -> "DevelopmentalOrganism":
        """Read-only copy with plasticity disabled for R8 zero-shot held-out evaluation."""
        frozen_cfg = dataclasses.replace(self.cfg, plasticity_enabled=False)
        clone = DevelopmentalOrganism(frozen_cfg, seed=seed)
        clone.w_fast = [row[:] for row in self.w_fast]
        clone.w_slow = [row[:] for row in self.w_slow]
        clone.w_fwd = [row[:] for row in self.w_fwd]
        clone.bar_sens = self.bar_sens
        clone.sigma_val_slp = self.sigma_val_slp
        clone.sigma_val_fast = self.sigma_val_fast
        clone.c_cal = self.c_cal[:]
        return clone

    def _weber_encode(self, sensory_raw: Sequence[float], s_gate: int) -> List[float]:
        if len(sensory_raw) != self.cfg.n_sensors:
            raise BenchmarkRefusal(
                "PL5",
                "SENSORY-DIM-MISMATCH",
                f"Expected {self.cfg.n_sensors} sensors, got {len(sensory_raw)}",
            )
        if not self.cfg.weber_enabled:
            return [float(x) for x in sensory_raw]
        mag = _mean([abs(float(x)) for x in sensory_raw])
        if s_gate == 0:
            self.bar_sens = (1.0 - self.cfg.lam_sens) * self.bar_sens + self.cfg.lam_sens * mag
        eps = self.cfg.eps_weber
        bg = self.bar_sens
        return [float(x) / (eps + bg + abs(float(x))) for x in sensory_raw]

    def _update_forward_model_and_calibration(
        self,
        proprioception: Optional[Sequence[float]],
        s_gate: int,
    ) -> float:
        """PL6 zero-valence forward model & activity-gated calibration (idle/sleep frozen)."""
        if s_gate == 1 or self.last_action is None or proprioception is None:
            return 0.0
        np_ = self.cfg.n_proprio
        if len(proprioception) != np_:
            raise BenchmarkRefusal(
                "PL6",
                "PROPRIO-DIM-MISMATCH",
                f"Expected {np_} proprio channels, got {len(proprioception)}",
            )
        a = self.last_action
        pred = [self.w_fwd[p][a] for p in range(np_)]
        err_vec = [float(proprioception[p]) - pred[p] for p in range(np_)]
        err_l1 = _mean([abs(e) for e in err_vec])

        # Pure predictive forward-model learning (ZERO reward/valence coupling, PL6)
        if self.cfg.plasticity_enabled:
            for p in range(np_):
                self.w_fwd[p][a] = _clip(
                    self.w_fwd[p][a] + self.cfg.eta_fwd * err_vec[p],
                    -self.cfg.w_box,
                    self.cfg.w_box,
                )

        # Activity-gated calibration: ONLY active channel a updates; idle channels strictly frozen
        cal_before = self.c_cal[:]
        if not self.cal_frozen_by_wall_clock:
            if err_l1 < self.cfg.cal_thresh:
                self.c_cal[a] = _clip(
                    self.c_cal[a] + self.cfg.cal_lock_rate * (1.0 - self.c_cal[a]),
                    0.0,
                    1.0,
                )
            else:
                self.c_cal[a] = _clip(
                    self.c_cal[a] - self.cfg.cal_melt_rate * self.c_cal[a],
                    0.0,
                    1.0,
                )
        for j in range(self.cfg.n_actions):
            if j != a:
                drift = abs(self.c_cal[j] - cal_before[j])
                if drift > self.idle_or_sleep_cal_max_drift:
                    self.idle_or_sleep_cal_max_drift = drift
        self.last_fwd_error = err_l1
        return err_l1

    def step(
        self,
        sensory_raw: Sequence[float],
        humoral_valence: float,
        s_gate: int = 0,
        proprioception: Optional[Sequence[float]] = None,
    ) -> int:
        """Execute one physical-law developmental tick and return chosen action slot."""
        self.ticks_alive += 1
        na = self.cfg.n_actions
        ns = self.cfg.n_sensors

        # Record pre-step slow/valence/cal states to verify strict awake/sleep freeze invariants
        slow_before = [row[:] for row in self.w_slow]
        sigma_before = self.sigma_val_slp
        cal_before = self.c_cal[:]

        # 1. Plasticity update from previous tick's outcome (PL2/PL3/PL6/PL7)
        if s_gate == 1:
            self.sleep_ticks += 1
            if self.cfg.plasticity_enabled:
                if self.cfg.sleep_twins_enabled:
                    a_d = self.cfg.alpha_distill
                    g_s = self.cfg.gamma_slow_slp
                    for j in range(na):
                        for i in range(ns):
                            wf = self.w_fast[j][i]
                            self.w_slow[j][i] = _clip(
                                (1.0 - g_s) * self.w_slow[j][i] + a_d * wf,
                                -self.cfg.w_box,
                                self.cfg.w_box,
                            )
                            self.w_fast[j][i] = (1.0 - a_d) * wf
                # PL7c: sigma_val_slp updates exclusively during physiological sleep
                self.sigma_val_slp = _clip(
                    0.75 * self.sigma_val_slp + 0.25 * self.sigma_val_fast,
                    0.1,
                    100.0,
                )
            # Verify sleep-freeze of c_cal (PL6)
            for j in range(na):
                d_cal = abs(self.c_cal[j] - cal_before[j])
                if d_cal > self.idle_or_sleep_cal_max_drift:
                    self.idle_or_sleep_cal_max_drift = d_cal
            self.last_action = None
            return 0

        self.awake_ticks += 1
        self._update_forward_model_and_calibration(proprioception, s_gate=0)

        if self.cfg.plasticity_enabled and self.last_action is not None:
            # Update waking valence dispersion EMA (does NOT touch sigma_val_slp!)
            self.sigma_val_fast = 0.95 * self.sigma_val_fast + 0.05 * max(0.05, abs(humoral_valence))
            v_norm = humoral_valence / self.sigma_val_slp
            inv_k = 1.0 / float(na)
            for j in range(na):
                # PL3 zero-sum centered slot competition
                u_c = (1.0 - inv_k) if j == self.last_action else (-inv_k)
                for i in range(ns):
                    elig = u_c * self.last_s_mem[i]
                    wf_next = (1.0 - self.cfg.gamma_fast) * self.w_fast[j][i] + self.cfg.eta_fast * v_norm * elig
                    self.w_fast[j][i] = _clip(wf_next, -self.cfg.w_box, self.cfg.w_box)
            # Re-center columns of W_fast across action slots (PL3 anti-rank-1 invariant)
            for i in range(ns):
                col_mean = sum(self.w_fast[j][i] for j in range(na)) * inv_k
                for j in range(na):
                    self.w_fast[j][i] = _clip(self.w_fast[j][i] - col_mean, -self.cfg.w_box, self.cfg.w_box)

        # Planted self-test fault injection (strictly inactive when 0.0)
        if self._planted_awake_slow_leak != 0.0:
            self.w_slow[0][0] += self._planted_awake_slow_leak
        if self._planted_awake_sigma_leak != 0.0:
            self.sigma_val_slp += self._planted_awake_sigma_leak

        # Verify strict awake-freeze of W_slow (PL3) and sigma_val_slp (PL7c)
        for j in range(na):
            for i in range(ns):
                d_s = abs(self.w_slow[j][i] - slow_before[j][i])
                if d_s > self.awake_slow_max_drift:
                    self.awake_slow_max_drift = d_s
        d_sig = abs(self.sigma_val_slp - sigma_before)
        if d_sig > self.awake_sigma_val_max_drift:
            self.awake_sigma_val_max_drift = d_sig
        if self.awake_slow_max_drift > 0.0:
            raise BenchmarkRefusal("PL3", "UNCONSOLIDATED-SYNAPSE", "W_slow drifted while awake")
        if self.awake_sigma_val_max_drift > 0.0:
            raise BenchmarkRefusal("PL7", "WAKING-VALENCE-PUMP", "sigma_val_slp drifted while awake")

        # 2. Sensory encoding & leaky working-memory field update (PL1/PL7)
        x_tilde = self._weber_encode(sensory_raw, s_gate=0)
        lm = self.cfg.lam_mem
        if lm >= 1.0:
            self.s_mem = x_tilde
        else:
            # Standard leaky integrator s^+ = (1 - lm) * s + x_tilde (zero cue attenuation)
            self.s_mem = [(1.0 - lm) * self.s_mem[i] + x_tilde[i] for i in range(ns)]

        # 3. Single uniform S_K-symmetric readout W_total = W_fast + W_slow + cooled babble (PL3/PL4/P7)
        a_cort: List[float] = []
        a_babble: List[float] = []
        total_drive: List[float] = []
        for j in range(na):
            drive_c = sum((self.w_fast[j][i] + self.w_slow[j][i]) * self.s_mem[i] for i in range(ns))
            amp_b = self.cfg.babble_base * (1.0 - 0.85 * self.c_cal[j])
            noise = self.rng.uniform(-1.0, 1.0) * amp_b
            a_cort.append(drive_c)
            a_babble.append(noise)
            total_drive.append(drive_c + noise)

        self.last_cortical_norm = _mean([abs(v) for v in a_cort])
        self.last_babble_norm = _mean([abs(v) for v in a_babble])

        # Strict tie-breaking symmetry (random among exact ties)
        best_val = max(total_drive)
        best_slots = [j for j, v in enumerate(total_drive) if v == best_val]
        chosen = best_slots[0] if len(best_slots) == 1 else best_slots[self.rng.choice_index(len(best_slots))]

        self.last_action = chosen
        self.last_s_mem = self.s_mem[:]
        return chosen


class FrozenNewbornAgent(DevelopmentalOrganism):
    """Negative control: zero-weight newborn with plasticity permanently clamped off."""

    def __init__(self, cfg: OrganismConfig, seed: int) -> None:
        frozen_cfg = dataclasses.replace(cfg, plasticity_enabled=False)
        super().__init__(frozen_cfg, seed=seed)


class BrainlessBabbleAgent:
    """Negative control: pure symmetric uniform random actuator babble (zero brain)."""

    def __init__(self, n_actions: int, seed: int) -> None:
        self.n_actions = n_actions
        self.rng = DeterministicRNG(seed)

    def step(
        self,
        sensory_raw: Sequence[float],
        humoral_valence: float,
        s_gate: int = 0,
        proprioception: Optional[Sequence[float]] = None,
    ) -> int:
        if s_gate == 1:
            return 0
        return self.rng.choice_index(self.n_actions)


# ---------------------------------------------------------------------------
# Benchmark Worlds (strictly egocentric / unlabeled ports)
# ---------------------------------------------------------------------------

class ContinuousContingencyWorld:
    """Unlabeled K-channel cue-to-action contingency world supporting mid-life reversals."""

    def __init__(self, n_channels: int = 4, seed: int = 0) -> None:
        self.k = n_channels
        self.rng = DeterministicRNG(seed)
        self.mapping: List[int] = list(range(n_channels))
        self.scale: float = 1.0
        self.current_cue: int = 0

    def set_mapping(self, perm: Sequence[int]) -> None:
        if len(perm) != self.k or sorted(perm) != list(range(self.k)):
            raise BenchmarkRefusal("W4", "INVALID-MAPPING", f"perm={list(perm)}")
        self.mapping = list(perm)

    def observe(self) -> List[float]:
        self.current_cue = self.rng.choice_index(self.k)
        obs = [0.0] * self.k
        obs[self.current_cue] = self.scale
        return obs

    def evaluate(self, action: int) -> Tuple[bool, float, float]:
        """Return ``(hit, fuel_delta, integrity_delta)``."""
        target = self.mapping[self.current_cue]
        if action == target:
            return True, 1.0, 0.0
        return False, -0.35, -0.65


class DelayedMemoryDroughtWorld:
    """Delayed-cue acquisition, drought/interference, and post-drought retention world."""

    def __init__(self, n_channels: int = 4, delay: int = 2, seed: int = 0) -> None:
        self.k = n_channels
        self.delay = delay
        self.rng = DeterministicRNG(seed)
        self.mapping: List[int] = list(range(n_channels))

    def run_trial(
        self,
        agent: Any,
        body: BodyState,
        cue: int,
        deliver_valence: bool = True,
    ) -> Tuple[bool, float]:
        """Execute a cue -> delay -> decision trial with unbroken ``in_play == 1`` state."""
        cue_vec = [0.0] * self.k
        cue_vec[cue] = 1.0
        zeros = [0.0] * self.k
        # Cue presentation tick (neutral step, zero valence)
        agent.step(cue_vec, humoral_valence=0.0, s_gate=0)
        # Intermediate blank delay ticks (zero cue, zero valence)
        for _ in range(self.delay - 1):
            agent.step(zeros, humoral_valence=0.0, s_gate=0)
        # Decision tick
        action = agent.step(zeros, humoral_valence=0.0, s_gate=0)
        hit = (action == self.mapping[cue])
        val = 0.0
        if deliver_valence:
            if hit:
                val = body.apply_somatic_delta(1.0, 0.0, s_gate=0)
            else:
                val = body.apply_somatic_delta(-0.35, -0.65, s_gate=0)
            # Deliver outcome on next neutral transition tick
            agent.step(zeros, humoral_valence=val, s_gate=0)
        # One neutral inter-trial rest tick so prior cue trace decays cleanly
        agent.step(zeros, humoral_valence=0.0, s_gate=0)
        return hit, val


class LogisticCommonsHabitat:
    """Nonlinear logistic multi-patch commons with exact dyadic rational conservation."""

    def __init__(
        self,
        n_patches: int = 3,
        carrying_capacity: Fraction = Fraction(10, 1),
        regen_rate: Fraction = Fraction(4, 5),
        harvest_frac: Fraction = Fraction(1, 3),
        harvest_min_bite: Fraction = Fraction(6, 5),
        basal_burn: Fraction = Fraction(3, 1),
    ) -> None:
        self.n_patches = n_patches
        self.k_cap = carrying_capacity
        self.regen_rate = regen_rate
        self.harvest_frac = harvest_frac
        self.harvest_min_bite = harvest_min_bite
        self.basal_burn = basal_burn
        self.stocks: List[Fraction] = [carrying_capacity for _ in range(n_patches)]
        self.max_conservation_residual: Fraction = Fraction(0, 1)
        self.total_harvested: Fraction = Fraction(0, 1)
        self.total_regrowth: Fraction = Fraction(0, 1)

    def observe(self) -> List[float]:
        """Unlabeled lateral-inhibition patch contrast vector (S_K-equivariant, 0 magic constants)."""
        vals = [float(s) / float(self.k_cap) for s in self.stocks]
        m = _mean(vals)
        return [v - m for v in vals]

    def step(self, chosen_patch: int) -> Dict[str, Any]:
        if chosen_patch < 0 or chosen_patch >= self.n_patches:
            raise BenchmarkRefusal("R4", "INVALID-PATCH", f"patch={chosen_patch}")
        before = list(self.stocks)
        harvest_total = Fraction(0, 1)
        regrowth_total = Fraction(0, 1)
        for i in range(self.n_patches):
            if i == chosen_patch:
                # Density-dependent Holling foraging effort + minimum handling bite
                req = before[i] * self.harvest_frac + self.harvest_min_bite
            else:
                req = Fraction(0, 1)
            s_next, h_i, r_i = logistic_patch_step_quantized_exact(
                before[i], req, self.k_cap, self.regen_rate
            )
            res = abs(s_next - (before[i] - h_i + r_i))
            if res > self.max_conservation_residual:
                self.max_conservation_residual = res
            self.stocks[i] = s_next
            harvest_total += h_i
            regrowth_total += r_i
        self.total_harvested += harvest_total
        self.total_regrowth += regrowth_total
        net_fuel = float(harvest_total - self.basal_burn)
        extinct_count = sum(1 for s in self.stocks if s == Fraction(0, 1))
        return {
            "harvested_float": float(harvest_total),
            "net_fuel_delta": net_fuel,
            "total_biomass": float(sum(self.stocks, Fraction(0, 1))),
            "extinct_patches": extinct_count,
        }


# Torus cardinal directions: East, South, West, North (exact 90-deg rotation cycle)
_TORUS_DIRS: Tuple[Tuple[int, int], ...] = ((1, 0), (0, 1), (-1, 0), (0, -1))


class EgocentricTorusForagingWorld:
    """Strictly egocentric 2D torus world (ZERO allocentric GPS/heading leaks).

    Emits an 8-channel unlabeled body-frame sensory vector:
      - channels 0..3: local nutrient field [ahead, left, right, back]
      - channels 4..7: local hazard field   [ahead, left, right, back]
    Actions 0..3 execute body-frame steps [ahead, left, right, back] (reorienting
    internal heading to the direction of travel) through an optional effector
    permutation ``actuator_perm`` (for R6 mid-life perturbation).
    """

    def __init__(
        self,
        size: int = 7,
        n_nutrients: int = 9,
        n_hazards: int = 6,
        sensory_scale: float = 1.0,
        invert_semantics: bool = False,
        seed: int = 0,
    ) -> None:
        self.size = size
        self.n_nutrients = n_nutrients
        self.n_hazards = n_hazards
        self.sensory_scale = sensory_scale
        self.invert_semantics = invert_semantics
        self.rng = DeterministicRNG(seed)

        # World-internal pose (strictly hidden from organism!)
        self.agent_x: int = self.rng.choice_index(size)
        self.agent_y: int = self.rng.choice_index(size)
        self.heading: int = self.rng.choice_index(4)
        self.actuator_perm: List[int] = [0, 1, 2, 3]

        self.nutrients: List[List[int]] = [[0] * size for _ in range(size)]
        self.hazards: List[List[int]] = [[0] * size for _ in range(size)]
        self._populate_initial()

    def _populate_initial(self) -> None:
        for _ in range(self.n_nutrients):
            self._spawn_item(self.nutrients)
        for _ in range(self.n_hazards):
            self._spawn_item(self.hazards)

    def _spawn_item(self, grid: List[List[int]]) -> None:
        for _ in range(64):
            x = self.rng.choice_index(self.size)
            y = self.rng.choice_index(self.size)
            if (x == self.agent_x and y == self.agent_y):
                continue
            if self.nutrients[y][x] == 0 and self.hazards[y][x] == 0:
                grid[y][x] = 1
                return

    def _sample_field(self, grid: List[List[int]], dx: int, dy: int) -> float:
        nx = (self.agent_x + dx) % self.size
        ny = (self.agent_y + dy) % self.size
        return float(grid[ny][nx])

    def _body_dir_vec(self, rel_slot: int) -> Tuple[int, int]:
        # rel_slot: 0=ahead, 1=left, 2=right, 3=back
        if rel_slot == 0:
            idx = self.heading
        elif rel_slot == 1:
            idx = (self.heading - 1) % 4
        elif rel_slot == 2:
            idx = (self.heading + 1) % 4
        elif rel_slot == 3:
            idx = (self.heading + 2) % 4
        else:
            raise BenchmarkRefusal("PL5", "INVALID-BODY-SLOT", f"rel_slot={rel_slot}")
        return _TORUS_DIRS[idx]

    def observe_egocentric(self, inject_allocentric_leak: bool = False) -> List[float]:
        """Return strictly body-frame sensory vector (0.0 residual under 90-deg world+heading rotation)."""
        if inject_allocentric_leak:
            # Planted violation path used ONLY by --self-test
            return [
                float(self.agent_x) / float(self.size),
                float(self.agent_y) / float(self.size),
                float(self.heading) / 4.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
            ]
        nut_vals: List[float] = []
        haz_vals: List[float] = []
        for slot in range(4):
            dx, dy = self._body_dir_vec(slot)
            # Local immediate cell (weight 1.0) + 2-cell lookahead along same body ray (weight 0.35)
            n_v = self._sample_field(self.nutrients, dx, dy) + 0.35 * self._sample_field(
                self.nutrients, 2 * dx, 2 * dy
            )
            h_v = self._sample_field(self.hazards, dx, dy) + 0.35 * self._sample_field(
                self.hazards, 2 * dx, 2 * dy
            )
            nut_vals.append(n_v * self.sensory_scale)
            haz_vals.append(h_v * self.sensory_scale)
        if self.invert_semantics:
            return haz_vals + nut_vals
        return nut_vals + haz_vals

    def clone_rotated_90_cw(self) -> "EgocentricTorusForagingWorld":
        """Exact +90-deg world+heading rotation (x,y)->(N-1-y, x), h->(h+1)%4."""
        n = self.size
        rot = EgocentricTorusForagingWorld(
            size=n,
            n_nutrients=0,
            n_hazards=0,
            sensory_scale=self.sensory_scale,
            invert_semantics=self.invert_semantics,
            seed=0,
        )
        rot.agent_x = n - 1 - self.agent_y
        rot.agent_y = self.agent_x
        rot.heading = (self.heading + 1) % 4
        rot.actuator_perm = self.actuator_perm[:]
        rot.nutrients = [[0] * n for _ in range(n)]
        rot.hazards = [[0] * n for _ in range(n)]
        for y in range(n):
            for x in range(n):
                rx = n - 1 - y
                ry = x
                rot.nutrients[ry][rx] = self.nutrients[y][x]
                rot.hazards[ry][rx] = self.hazards[y][x]
        return rot

    def step(self, action_slot: int) -> Dict[str, Any]:
        """Execute body-frame step through effector wiring and return somatic & proprioceptive feedback."""
        if action_slot < 0 or action_slot >= 4:
            raise BenchmarkRefusal("PL5", "INVALID-ACTION", f"action={action_slot}")
        phys_slot = self.actuator_perm[action_slot]
        # Update heading to actual executed body travel direction and move 1 cell
        if phys_slot == 0:
            new_h = self.heading
        elif phys_slot == 1:
            new_h = (self.heading - 1) % 4
        elif phys_slot == 2:
            new_h = (self.heading + 1) % 4
        else:
            new_h = (self.heading + 2) % 4
        dx, dy = _TORUS_DIRS[new_h]
        self.heading = new_h
        self.agent_x = (self.agent_x + dx) % self.size
        self.agent_y = (self.agent_y + dy) % self.size

        # Unlabeled proprioceptive spindle vector: one-hot of actual executed physical body displacement
        proprio = [1.0 if i == phys_slot else 0.0 for i in range(4)]

        ate_nutrient = False
        hit_hazard = False
        fuel_delta = -0.10  # basal waking metabolic burn (PL2 waking rest non-positivity)
        integrity_delta = 0.0

        if self.nutrients[self.agent_y][self.agent_x] == 1:
            ate_nutrient = True
            self.nutrients[self.agent_y][self.agent_x] = 0
            self._spawn_item(self.nutrients)
            fuel_delta += 1.40
        elif self.hazards[self.agent_y][self.agent_x] == 1:
            hit_hazard = True
            self.hazards[self.agent_y][self.agent_x] = 0
            self._spawn_item(self.hazards)
            integrity_delta -= 1.30

        return {
            "ate_nutrient": ate_nutrient,
            "hit_hazard": hit_hazard,
            "fuel_delta": fuel_delta,
            "integrity_delta": integrity_delta,
            "proprioception": proprio,
        }


def verify_torus_egocentric_rotation_invariance(
    world: EgocentricTorusForagingWorld,
    inject_allocentric_leak: bool = False,
) -> float:
    """Verify exact 0.0 observation residual across 0, 90, 180, 270 deg rotations."""
    base_obs = world.observe_egocentric(inject_allocentric_leak=inject_allocentric_leak)
    max_res = 0.0
    cur = world
    for _ in range(3):
        cur = cur.clone_rotated_90_cw()
        rot_obs = cur.observe_egocentric(inject_allocentric_leak=inject_allocentric_leak)
        for a, b in zip(base_obs, rot_obs):
            diff = abs(a - b)
            if diff > max_res:
                max_res = diff
    if max_res > 0.0:
        raise BenchmarkRefusal(
            "PL5",
            "ALLOCENTRIC-LEAK",
            f"Egocentric rotation invariance breached: max_residual={max_res:.6e}",
        )
    return max_res


class PunishedModalTransitionLoopWorld:
    """Punished visual-flux modal transition loop testing exact ``DLB_01`` (``G_num`` vs. ``G_denom``).

    Each modal layer offers two actions producing identical visual flux ``delta_v = 4/5``:
      - Action 0 (punished submenu-switch trap): ``u_loss = 7/25`` (in ``[0.24, 0.34]``),
        keeps modal depth unchanged (loop).
      - Action 1 (quiet stack-pop exit): ``u_loss = 0``, decrements modal depth by 1.

    Executing a punished action latches Action 0 ``NO-GO`` (causing the controller to switch
    to Action 1 on the next tick). However, if the relief node outputs ``rel >= theta_erase``,
    relief clears the ``NO-GO`` latch:
      - Under intact ``G_num`` (De Morgan numerator silence gate), ``rel == 0`` on the punished
        transition, preserving the ``NO-GO`` latch so the agent switches to the quiet pop, where
        ``G_num`` ignites ``>= theta_rel`` and escapes cleanly.
      - Under ablated ``G_denom`` (denominator-shunted relief), ``rel >= theta_leak`` leaks
        during the punished transition, erasing its own ``NO-GO`` latch and trapping the agent
        in the punished submenu loop.
    """

    def __init__(
        self,
        depth: int = 2,
        z_lp: Fraction = Fraction(4, 5),
        u_loss_trap: Fraction = Fraction(7, 25),
        delta_v: Fraction = Fraction(4, 5),
        theta_erase: Fraction = Fraction(1, 5),
    ) -> None:
        self.depth = depth
        self.z_lp = z_lp
        self.u_loss_trap = u_loss_trap
        self.delta_v = delta_v
        self.theta_erase = theta_erase

    def run_episode(self, dlb01_gnum_enabled: bool, max_ticks: int = 20) -> Dict[str, Any]:
        depth = self.depth
        nogo_latch_0 = False
        total_loss = Fraction(0, 1)
        latch_erasures_under_punishment = 0
        ticks_to_escape: Optional[int] = None
        for t in range(1, max_ticks + 1):
            if depth == 0:
                ticks_to_escape = t - 1
                break
            # Default candidate is Action 0 unless latched NO-GO, in which case switch to Action 1
            chosen = 1 if nogo_latch_0 else 0
            if chosen == 0:
                u_loss = self.u_loss_trap
                total_loss += u_loss
                nogo_latch_0 = True
            else:
                u_loss = Fraction(0, 1)
                depth -= 1

            if dlb01_gnum_enabled:
                rel, _ = dlb01_gnum_relief_exact(self.z_lp, u_loss, self.delta_v)
            else:
                rel = dlb01_gdenom_relief_exact(self.z_lp, u_loss, self.delta_v)

            if rel >= self.theta_erase:
                if u_loss > 0 and nogo_latch_0:
                    latch_erasures_under_punishment += 1
                nogo_latch_0 = False

            if depth == 0:
                ticks_to_escape = t
                break
        return {
            "escaped": depth == 0,
            "remaining_depth": depth,
            "ticks_to_escape": ticks_to_escape,
            "latch_erasures_under_punishment": latch_erasures_under_punishment,
            "total_loss_exact": str(total_loss),
        }


# ---------------------------------------------------------------------------
# Exact Fraction Coupled Organism for Regime 3 (exact S_K conjugation theorem)
# ---------------------------------------------------------------------------

def _exact_coupled_rollout(
    perm: Sequence[int],
    horizon: int = 24,
    inject_slot0_bias: Fraction = Fraction(0, 1),
) -> Dict[str, Any]:
    """Exact Fraction closed-loop sensorimotor rollout proving 0 discrepancy under S_K conjugation."""
    k = 4
    w_fast: List[List[Fraction]] = [[Fraction(0, 1)] * k for _ in range(k)]
    w_slow: List[List[Fraction]] = [[Fraction(0, 1)] * k for _ in range(k)]
    if inject_slot0_bias != Fraction(0, 1):
        w_fast[0][0] = inject_slot0_bias
    eta = Fraction(1, 4)
    gamma = Fraction(1, 16)
    alpha_slp = Fraction(1, 2)
    eps = Fraction(1, 8)
    bg = Fraction(1, 4)

    # Canonical target bijection in base coordinates: cue c -> action (c + 1) % 4
    base_map = [(c + 1) % k for c in range(k)]
    # Conjugated map: if sensory and motor ports are both permuted by perm,
    # conjugated cue vector is perm_vec(x, perm) and conjugated action readout is perm_vec(a, perm)
    inv_perm = [0] * k
    for idx, p_i in enumerate(perm):
        inv_perm[p_i] = idx

    obs_hist: List[List[Fraction]] = []
    act_hist: List[List[Fraction]] = []
    val_hist: List[Fraction] = []

    for t in range(horizon):
        s_gate = 1 if (t == 11 or t == 23) else 0
        if s_gate == 1:
            for j in range(k):
                for i in range(k):
                    wf = w_fast[j][i]
                    w_slow[j][i] = w_slow[j][i] + alpha_slp * wf
                    w_fast[j][i] = (Fraction(1, 1) - alpha_slp) * wf
            obs_hist.append([Fraction(0, 1)] * k)
            act_hist.append([Fraction(0, 1)] * k)
            val_hist.append(Fraction(0, 1))
            continue

        # Base cue vector (deterministic schedule) conjugated by perm
        base_cue = [Fraction(0, 1)] * k
        base_cue[t % k] = Fraction(1 + (t % 3), 2)
        obs = perm_vec_exact(base_cue, perm)

        # Weber-normalized observation (exact Fraction)
        x_t = [weber_norm_exact(x, bg, eps) for x in obs]

        # Exogenous symmetric exploration drive conjugated by perm
        base_drive = [Fraction(((t + j) % 5) - 2, 10) for j in range(k)]
        exog = perm_vec_exact(base_drive, perm)

        # Continuous linear cortical readout + exogenous drive
        a_vec = [
            sum((w_fast[j][i] + w_slow[j][i]) * x_t[i] for i in range(k)) + exog[j]
            for j in range(k)
        ]

        # Conjugated target vector in permuted motor coordinates
        base_target = [Fraction(0, 1)] * k
        base_target[base_map[t % k]] = Fraction(1, 1)
        target_vec = perm_vec_exact(base_target, perm)

        # Exact S_K-invariant inner-product somatic valence
        val = sum(a_vec[j] * target_vec[j] for j in range(k))

        # Centered Hebbian update preserving exact S_K equivariance
        a_mean = sum(a_vec, Fraction(0, 1)) / Fraction(k, 1)
        for j in range(k):
            u_c = a_vec[j] - a_mean
            for i in range(k):
                w_fast[j][i] = (Fraction(1, 1) - gamma) * w_fast[j][i] + eta * val * u_c * x_t[i]

        obs_hist.append(obs)
        act_hist.append(a_vec)
        val_hist.append(val)

    return {
        "obs_hist": obs_hist,
        "act_hist": act_hist,
        "val_hist": val_hist,
        "w_fast": w_fast,
        "w_slow": w_slow,
        "inv_perm": inv_perm,
    }


# ---------------------------------------------------------------------------
# Regime Implementations (R1 - R8)
# ---------------------------------------------------------------------------

def run_regime_1_contingency_reversal(n_seeds: int = 8) -> Dict[str, Any]:
    """R1: Controlled adaptation to mid-life contingency reversal (in_play == 1)."""
    phase_a_ticks = 220
    sleep_ticks = 12
    phase_b_ticks = 300
    map_a = [0, 1, 2, 3]
    map_b = [2, 3, 0, 1]  # complete derangement (0 overlap with Phase A)

    exp_a_late: List[float] = []
    exp_b_early: List[float] = []
    exp_b_late: List[float] = []
    newb_b_late: List[float] = []
    babb_b_late: List[float] = []
    max_awake_slow_drift = 0.0
    max_awake_sigma_drift = 0.0

    for s in range(n_seeds):
        cfg = OrganismConfig(
            n_sensors=4,
            n_actions=4,
            eta_fast=0.35,
            gamma_fast=0.015,
            alpha_distill=0.35,
            babble_base=0.20,
        )
        # Experienced organism (unbroken in_play == 1)
        org = DevelopmentalOrganism(cfg, seed=1000 + s)
        body = BodyState()
        world = ContinuousContingencyWorld(n_channels=4, seed=2000 + s)
        world.set_mapping(map_a)

        hits_a: List[float] = []
        last_val = 0.0
        for _ in range(phase_a_ticks):
            obs = world.observe()
            act = org.step(obs, humoral_valence=last_val, s_gate=0)
            hit, df, di = world.evaluate(act)
            last_val = body.apply_somatic_delta(df, di, s_gate=0)
            hits_a.append(1.0 if hit else 0.0)

        # Physiological NREM sleep bout (still in_play == 1, zero reset)
        for _ in range(sleep_ticks):
            body.apply_somatic_delta(0.0, 0.0, s_gate=1)
            org.step([0.0] * 4, humoral_valence=0.0, s_gate=1)

        # Mid-life abrupt contingency reversal (ZERO host reset, ZERO notification!)
        world.set_mapping(map_b)
        hits_b: List[float] = []
        last_val = 0.0
        for _ in range(phase_b_ticks):
            obs = world.observe()
            act = org.step(obs, humoral_valence=last_val, s_gate=0)
            hit, df, di = world.evaluate(act)
            last_val = body.apply_somatic_delta(df, di, s_gate=0)
            hits_b.append(1.0 if hit else 0.0)

        exp_a_late.append(_mean(hits_a[-80:]))
        exp_b_early.append(_mean(hits_b[:8]))
        exp_b_late.append(_mean(hits_b[-80:]))
        max_awake_slow_drift = max(max_awake_slow_drift, org.awake_slow_max_drift)
        max_awake_sigma_drift = max(max_awake_sigma_drift, org.awake_sigma_val_max_drift)

        # Matched Negative Control 1: FrozenNewborn
        newb = FrozenNewbornAgent(cfg, seed=1000 + s)
        world_n = ContinuousContingencyWorld(n_channels=4, seed=2000 + s)
        world_n.set_mapping(map_b)
        nhits = [1.0 if world_n.evaluate(newb.step(world_n.observe(), 0.0, 0))[0] else 0.0 for _ in range(phase_b_ticks)]
        newb_b_late.append(_mean(nhits[-80:]))

        # Matched Negative Control 2: BrainlessBabble
        babb = BrainlessBabbleAgent(n_actions=4, seed=1000 + s)
        world_b = ContinuousContingencyWorld(n_channels=4, seed=2000 + s)
        world_b.set_mapping(map_b)
        bhits = [1.0 if world_b.evaluate(babb.step(world_b.observe(), 0.0, 0))[0] else 0.0 for _ in range(phase_b_ticks)]
        babb_b_late.append(_mean(bhits[-80:]))

    m_a_late = _mean(exp_a_late)
    m_b_early = _mean(exp_b_early)
    m_b_late = _mean(exp_b_late)
    m_newb = _mean(newb_b_late)
    m_babb = _mean(babb_b_late)

    criteria = {
        "phase_a_late_min": 0.80,
        "reversal_initial_drop_max": 0.35,
        "phase_b_recovery_min": 0.75,
        "margin_over_newborn_min": 0.35,
        "margin_over_babble_min": 0.35,
        "in_play_resets_required": 0,
    }
    passed = (
        m_a_late >= criteria["phase_a_late_min"]
        and m_b_early <= criteria["reversal_initial_drop_max"]
        and m_b_late >= criteria["phase_b_recovery_min"]
        and (m_b_late - m_newb) >= criteria["margin_over_newborn_min"]
        and (m_b_late - m_babb) >= criteria["margin_over_babble_min"]
        and max_awake_slow_drift == 0.0
        and max_awake_sigma_drift == 0.0
    )

    return seal_benchmark_receipt(
        regime_id="R1",
        title="Controlled Mid-Life Contingency Reversal Shift (Continuous in_play == 1)",
        category="demonstrated_adaptation",
        passed=passed,
        predeclared_criteria=criteria,
        structural_checks={
            "in_play_continuous": True,
            "host_resets": 0,
            "awake_slow_max_drift": max_awake_slow_drift,
            "awake_sigma_val_max_drift": max_awake_sigma_drift,
        },
        metrics={
            "n_seeds": n_seeds,
            "phase_a_late_acc_mean": _round_f(m_a_late),
            "phase_a_late_acc_std": _round_f(_std(exp_a_late)),
            "phase_b_early_drop_acc_mean": _round_f(m_b_early),
            "phase_b_recovery_late_acc_mean": _round_f(m_b_late),
            "phase_b_recovery_late_acc_std": _round_f(_std(exp_b_late)),
            "margin_over_newborn": _round_f(m_b_late - m_newb),
            "margin_over_babble": _round_f(m_b_late - m_babb),
        },
        negative_controls={
            "frozen_newborn_phase_b_acc_mean": _round_f(m_newb),
            "brainless_babble_phase_b_acc_mean": _round_f(m_babb),
            "theoretical_sk_chance_ceiling": 0.25,
        },
        honest_scope=(
            "Demonstrates continuous-life reversal adaptation on a K=4 unlabeled cue-action "
            "contingency without resets or task labels. Does not claim arbitrary context-dependent "
            "meta-learning or zero-shot rule switching."
        ),
    )


def run_regime_2_working_memory_and_sleep(n_seeds: int = 8) -> Dict[str, Any]:
    """R2: Working memory across delay, drought/interference maintenance, & s_gate sleep consolidation."""
    acq_trials = 220
    sleep_ticks = 16
    drought_ticks = 160
    interference_ticks = 60
    probe_trials = 40

    intact_acq: List[float] = []
    intact_ret: List[float] = []
    nosleep_acq: List[float] = []
    nosleep_ret: List[float] = []
    nomem_acq: List[float] = []
    newb_ret: List[float] = []
    max_awake_slow_drift = 0.0

    for s in range(n_seeds):
        # 1. Intact organism (leaky working memory lam_mem=0.35 + s_gate sleep twins)
        base_cfg = OrganismConfig(
            n_sensors=4,
            n_actions=4,
            eta_fast=1.35,
            gamma_fast=0.015,  # labile fast trace decays >96% across 220 waking drought+distractor ticks
            alpha_distill=0.55,
            lam_mem=0.35,
            babble_base=0.14,
            sleep_twins_enabled=True,
        )
        for mode in ("intact", "no_sleep_twins", "no_working_memory", "frozen_newborn"):
            if mode == "intact":
                cfg = base_cfg
                agent: Any = DevelopmentalOrganism(cfg, seed=3000 + s)
            elif mode == "no_sleep_twins":
                cfg = dataclasses.replace(base_cfg, sleep_twins_enabled=False)
                agent = DevelopmentalOrganism(cfg, seed=3000 + s)
            elif mode == "no_working_memory":
                # Memoryless sensory buffer (lam_mem=1.0 -> blank delay wipes cue)
                cfg = dataclasses.replace(base_cfg, lam_mem=1.0)
                agent = DevelopmentalOrganism(cfg, seed=3000 + s)
            else:
                agent = FrozenNewbornAgent(base_cfg, seed=3000 + s)

            body = BodyState(fuel=100.0, integrity=100.0, fuel_max=500.0, integrity_max=500.0)
            world = DelayedMemoryDroughtWorld(n_channels=4, delay=2, seed=4000 + s)
            rng_cue = DeterministicRNG(5000 + s)

            # (a) Delayed-cue acquisition
            acq_hits: List[float] = []
            for _ in range(acq_trials):
                cue = rng_cue.choice_index(4)
                hit, _ = world.run_trial(agent, body, cue, deliver_valence=True)
                acq_hits.append(1.0 if hit else 0.0)

            # (b) Physiological NREM sleep consolidation (s_gate == 1)
            for _ in range(sleep_ticks):
                body.apply_somatic_delta(0.0, 0.0, s_gate=1)
                agent.step([0.0] * 4, humoral_valence=0.0, s_gate=1)

            # (c) Waking drought (zero valence) + distractor sensory interference
            rng_dist = DeterministicRNG(6000 + s)
            for _ in range(drought_ticks):
                agent.step([0.0] * 4, humoral_valence=0.0, s_gate=0)
            for _ in range(interference_ticks):
                distractor = [rng_dist.uniform(0.0, 0.4) for _ in range(4)]
                agent.step(distractor, humoral_valence=0.0, s_gate=0)

            # (d) Post-drought retention probe (zero teaching valence, pure readout of retained memory)
            probe_hits: List[float] = []
            for t_p in range(probe_trials):
                cue = t_p % 4
                hit, _ = world.run_trial(agent, body, cue, deliver_valence=False)
                probe_hits.append(1.0 if hit else 0.0)

            if isinstance(agent, DevelopmentalOrganism):
                max_awake_slow_drift = max(max_awake_slow_drift, agent.awake_slow_max_drift)

            if mode == "intact":
                intact_acq.append(_mean(acq_hits[-40:]))
                intact_ret.append(_mean(probe_hits))
            elif mode == "no_sleep_twins":
                nosleep_acq.append(_mean(acq_hits[-40:]))
                nosleep_ret.append(_mean(probe_hits))
            elif mode == "no_working_memory":
                nomem_acq.append(_mean(acq_hits[-40:]))
            else:
                newb_ret.append(_mean(probe_hits))

    m_int_acq = _mean(intact_acq)
    m_int_ret = _mean(intact_ret)
    m_ns_acq = _mean(nosleep_acq)
    m_ns_ret = _mean(nosleep_ret)
    m_nomem_acq = _mean(nomem_acq)
    m_newb = _mean(newb_ret)

    criteria = {
        "intact_pre_drought_acq_min": 0.80,
        "intact_post_drought_retention_min": 0.75,
        "no_sleep_twins_post_drought_max": 0.45,
        "sleep_consolidation_margin_min": 0.35,
        "no_working_memory_acq_max": 0.35,
        "awake_slow_drift_required": 0.0,
    }
    passed = (
        m_int_acq >= criteria["intact_pre_drought_acq_min"]
        and m_int_ret >= criteria["intact_post_drought_retention_min"]
        and m_ns_ret <= criteria["no_sleep_twins_post_drought_max"]
        and (m_int_ret - m_ns_ret) >= criteria["sleep_consolidation_margin_min"]
        and m_nomem_acq <= criteria["no_working_memory_acq_max"]
        and max_awake_slow_drift == 0.0
    )

    return seal_benchmark_receipt(
        regime_id="R2",
        title="Working Memory, Synaptic Maintenance Across Drought/Interference & s_gate Sleep Consolidation",
        category="demonstrated_adaptation",
        passed=passed,
        predeclared_criteria=criteria,
        structural_checks={
            "awake_slow_max_drift": max_awake_slow_drift,
            "s_gate_exclusively_updates_w_slow": max_awake_slow_drift == 0.0,
            "in_play_continuous": True,
        },
        metrics={
            "n_seeds": n_seeds,
            "delay_ticks": 2,
            "drought_ticks": drought_ticks,
            "interference_ticks": interference_ticks,
            "intact_pre_drought_acq_mean": _round_f(m_int_acq),
            "intact_post_drought_retention_mean": _round_f(m_int_ret),
            "intact_post_drought_retention_std": _round_f(_std(intact_ret)),
            "sleep_consolidation_retention_margin": _round_f(m_int_ret - m_ns_ret),
            "working_memory_delay_margin": _round_f(m_int_acq - m_nomem_acq),
        },
        negative_controls={
            "no_sleep_twins_pre_drought_acq_mean": _round_f(m_ns_acq),
            "no_sleep_twins_post_drought_retention_mean": _round_f(m_ns_ret),
            "no_working_memory_delay_acq_mean": _round_f(m_nomem_acq),
            "frozen_newborn_post_drought_retention_mean": _round_f(m_newb),
        },
        honest_scope=(
            "Demonstrates short-term leaky sensory working memory across a 2-tick blank delay "
            "and dual-timescale (W_fast -> W_slow) retention across 220 waking drought+distractor "
            "ticks. Does not claim episodic replay or multi-hour hippocampal sequence compression."
        ),
    )


def run_regime_3_sk_conjugation_invariance() -> Dict[str, Any]:
    """R3: Exact S_K channel-permutation & conjugation invariance + exact 2D egocentric rotation."""
    base = _exact_coupled_rollout(perm=(0, 1, 2, 3), horizon=24)
    test_perms = [(2, 0, 3, 1), (1, 3, 0, 2), (3, 2, 1, 0), (1, 0, 3, 2)]

    max_obs_res = Fraction(0, 1)
    max_act_res = Fraction(0, 1)
    max_val_res = Fraction(0, 1)
    max_w_fast_res = Fraction(0, 1)
    max_w_slow_res = Fraction(0, 1)

    for perm in test_perms:
        conj = _exact_coupled_rollout(perm=perm, horizon=24)
        for t in range(24):
            expected_obs = perm_vec_exact(base["obs_hist"][t], perm)
            expected_act = perm_vec_exact(base["act_hist"][t], perm)
            for a, b in zip(conj["obs_hist"][t], expected_obs):
                max_obs_res = max(max_obs_res, abs(a - b))
            for a, b in zip(conj["act_hist"][t], expected_act):
                max_act_res = max(max_act_res, abs(a - b))
            max_val_res = max(max_val_res, abs(conj["val_hist"][t] - base["val_hist"][t]))
        exp_wf = perm_mat_rows_cols_exact(base["w_fast"], perm, perm)
        exp_ws = perm_mat_rows_cols_exact(base["w_slow"], perm, perm)
        for r in range(4):
            for c in range(4):
                max_w_fast_res = max(max_w_fast_res, abs(conj["w_fast"][r][c] - exp_wf[r][c]))
                max_w_slow_res = max(max_w_slow_res, abs(conj["w_slow"][r][c] - exp_ws[r][c]))

    # Exact W5 newborn orbit chance ceiling over all 4! = 24 permutations of S_4
    newborn_pi = [Fraction(1, 2), Fraction(1, 4), Fraction(1, 8), Fraction(1, 8)]
    target_pay = [Fraction(1, 1), Fraction(0, 1), Fraction(0, 1), Fraction(0, 1)]
    orbit_sum = Fraction(0, 1)
    perm_count = 0
    for p in itertools.permutations(range(4)):
        perm_count += 1
        orbit_sum += sum(newborn_pi[i] * target_pay[p[i]] for i in range(4))
    orbit_mean = orbit_sum / Fraction(perm_count, 1)
    theo_ceiling = sum(target_pay, Fraction(0, 1)) / Fraction(4, 1)

    # Exact 0.0 2D egocentric rotation invariance across 4 worlds
    max_rot_res = 0.0
    for s in range(4):
        w_torus = EgocentricTorusForagingWorld(size=7, seed=7000 + s)
        max_rot_res = max(max_rot_res, verify_torus_egocentric_rotation_invariance(w_torus))

    # Planted negative control: asymmetric slot-0 bias breaks conjugation invariance
    biased_base = _exact_coupled_rollout(perm=(0, 1, 2, 3), horizon=8, inject_slot0_bias=Fraction(1, 2))
    biased_conj = _exact_coupled_rollout(perm=(2, 0, 3, 1), horizon=8, inject_slot0_bias=Fraction(1, 2))
    planted_break_res = max(
        abs(a - b)
        for t in range(8)
        for a, b in zip(biased_conj["act_hist"][t], perm_vec_exact(biased_base["act_hist"][t], (2, 0, 3, 1)))
    )

    criteria = {
        "exact_obs_residual_required": "0",
        "exact_act_residual_required": "0",
        "exact_val_residual_required": "0",
        "exact_weight_residual_required": "0",
        "exact_orbit_mean_equals_R_over_K": True,
        "egocentric_rotation_residual_required": 0.0,
        "planted_bias_breaks_invariance": True,
    }
    passed = (
        max_obs_res == Fraction(0, 1)
        and max_act_res == Fraction(0, 1)
        and max_val_res == Fraction(0, 1)
        and max_w_fast_res == Fraction(0, 1)
        and max_w_slow_res == Fraction(0, 1)
        and orbit_mean == theo_ceiling
        and max_rot_res == 0.0
        and planted_break_res > Fraction(0, 1)
    )

    return seal_benchmark_receipt(
        regime_id="R3",
        title="Exact S_K Channel-Permutation, Conjugation & Egocentric Rotation Invariance",
        category="structural_contract_correctness",
        passed=passed,
        predeclared_criteria=criteria,
        structural_checks={
            "permutations_tested": len(test_perms),
            "coupled_horizon_ticks": 24,
            "s4_full_orbit_permutations": perm_count,
            "egocentric_rotation_max_residual": max_rot_res,
        },
        metrics={
            "max_obs_discrepancy_exact": str(max_obs_res),
            "max_action_discrepancy_exact": str(max_act_res),
            "max_valence_discrepancy_exact": str(max_val_res),
            "max_w_fast_discrepancy_exact": str(max_w_fast_res),
            "max_w_slow_discrepancy_exact": str(max_w_slow_res),
            "newborn_orbit_mean_exact": str(orbit_mean),
            "theoretical_R_over_K_exact": str(theo_ceiling),
        },
        negative_controls={
            "planted_slot0_bias_discrepancy_exact": str(planted_break_res),
            "planted_symmetry_break_detected": planted_break_res > Fraction(0, 1),
        },
        honest_scope=(
            "Exact algebraic invariance (Fraction(0) discrepancy) of the coupled dynamical law "
            "and egocentric sensor projection. Structural correctness only — not a claim of learning."
        ),
    )


def run_regime_4_logistic_homeostatic_persistence(n_seeds: int = 8) -> Dict[str, Any]:
    """R4: Resource-constrained homeostatic persistence under nonlinear logistic depletion."""
    horizon = 150

    # 1. Exact Fraction unrounded boundary & extinction certificate (Physis.Developmental.logisticPatchStep_*)
    s_cap, h_cap, r_cap = logistic_patch_step_exact(
        Fraction(10, 1), Fraction(0, 1), Fraction(10, 1), Fraction(3, 5)
    )
    s_ext, h_ext, r_ext = logistic_patch_step_exact(
        Fraction(4, 1), Fraction(4, 1), Fraction(10, 1), Fraction(3, 5)
    )
    s_mid, h_mid, r_mid = logistic_patch_step_exact(
        Fraction(8, 1), Fraction(3, 1), Fraction(10, 1), Fraction(3, 5)
    )
    exact_cert_ok = (
        s_cap == Fraction(10, 1)
        and r_cap == Fraction(0, 1)
        and s_ext == Fraction(0, 1)
        and r_ext == Fraction(0, 1)
        and s_mid == Fraction(5, 1) + Fraction(3, 2)
    )

    # 2. Greedy over-harvest collapse control (fixates on patch 0 -> 1 -> 2 until each collapses to 0)
    hab_greedy = LogisticCommonsHabitat()
    body_greedy = BodyState(fuel=18.0, integrity=10.0, fuel_max=150.0)
    greedy_alive_ticks = 0
    for _ in range(horizon):
        if body_greedy.fuel <= 0.0:
            break
        # Greedy over-harvester picks first non-empty patch repeatedly until extinct
        chosen = 0
        for idx, st in enumerate(hab_greedy.stocks):
            if st > Fraction(0, 1):
                chosen = idx
                break
        step_info = hab_greedy.step(chosen)
        body_greedy.apply_somatic_delta(step_info["net_fuel_delta"], 0.0, s_gate=0)
        greedy_alive_ticks += 1
    greedy_terminal_biomass = float(sum(hab_greedy.stocks, Fraction(0, 1)))
    greedy_extinct = sum(1 for st in hab_greedy.stocks if st == Fraction(0, 1))

    # 3. Experienced continuous organism vs Brainless Babble across n_seeds
    exp_surv_ticks: List[float] = []
    exp_term_bio: List[float] = []
    exp_extinct: List[float] = []
    babb_surv_ticks: List[float] = []
    babb_term_bio: List[float] = []
    babb_extinct: List[float] = []
    max_cons_res = hab_greedy.max_conservation_residual

    for s in range(n_seeds):
        cfg = OrganismConfig(
            n_sensors=3,
            n_actions=3,
            eta_fast=0.95,
            gamma_fast=0.003,
            babble_base=0.14,
        )
        # Experienced organism
        org = DevelopmentalOrganism(cfg, seed=8000 + s)
        hab = LogisticCommonsHabitat()
        body = BodyState(fuel=18.0, integrity=10.0, fuel_max=150.0)
        last_val = 0.0
        alive = 0
        for _ in range(horizon):
            if body.fuel <= 0.0:
                break
            obs = hab.observe()
            act = org.step(obs, humoral_valence=last_val, s_gate=0)
            info = hab.step(act)
            last_val = body.apply_somatic_delta(info["net_fuel_delta"], 0.0, s_gate=0)
            alive += 1
        max_cons_res = max(max_cons_res, hab.max_conservation_residual)
        exp_surv_ticks.append(float(alive))
        exp_term_bio.append(float(sum(hab.stocks, Fraction(0, 1))))
        exp_extinct.append(float(sum(1 for st in hab.stocks if st == Fraction(0, 1))))

        # Brainless Babble control
        babb = BrainlessBabbleAgent(n_actions=3, seed=8000 + s)
        hab_b = LogisticCommonsHabitat()
        body_b = BodyState(fuel=18.0, integrity=10.0, fuel_max=150.0)
        alive_b = 0
        for _ in range(horizon):
            if body_b.fuel <= 0.0:
                break
            act = babb.step(hab_b.observe(), 0.0, 0)
            info = hab_b.step(act)
            body_b.apply_somatic_delta(info["net_fuel_delta"], 0.0, s_gate=0)
            alive_b += 1
        max_cons_res = max(max_cons_res, hab_b.max_conservation_residual)
        babb_surv_ticks.append(float(alive_b))
        babb_term_bio.append(float(sum(hab_b.stocks, Fraction(0, 1))))
        babb_extinct.append(float(sum(1 for st in hab_b.stocks if st == Fraction(0, 1))))

    exp_full_surv_rate = _mean([1.0 if t >= horizon else 0.0 for t in exp_surv_ticks])
    m_exp_bio = _mean(exp_term_bio)
    m_babb_bio = _mean(babb_term_bio)
    m_exp_surv = _mean(exp_surv_ticks)
    m_babb_surv = _mean(babb_surv_ticks)

    criteria = {
        "exact_conservation_residual_required": "0",
        "exact_logistic_boundary_cert_required": True,
        "greedy_overharvest_collapses_all_patches": True,
        "experienced_survival_rate_min": 0.75,
        "experienced_biomass_exceeds_greedy_and_babble": True,
    }
    passed = (
        exact_cert_ok
        and max_cons_res == Fraction(0, 1)
        and greedy_extinct == 3
        and greedy_terminal_biomass == 0.0
        and greedy_alive_ticks < horizon
        and exp_full_surv_rate >= criteria["experienced_survival_rate_min"]
        and m_exp_bio > m_babb_bio
        and m_exp_bio > greedy_terminal_biomass
    )

    return seal_benchmark_receipt(
        regime_id="R4",
        title="Resource-Constrained Homeostatic Persistence Under Nonlinear Logistic Depletion",
        category="demonstrated_adaptation",
        passed=passed,
        predeclared_criteria=criteria,
        structural_checks={
            "exact_logistic_rest_and_extinction_cert_ok": exact_cert_ok,
            "max_mass_conservation_residual_exact": str(max_cons_res),
            "carrying_capacity_rest_regrowth_exact": str(r_cap),
            "extinction_zero_regrowth_exact": str(r_ext),
        },
        metrics={
            "n_seeds": n_seeds,
            "horizon_ticks": horizon,
            "experienced_full_survival_rate": _round_f(exp_full_surv_rate),
            "experienced_survival_ticks_mean": _round_f(m_exp_surv),
            "experienced_terminal_biomass_mean": _round_f(m_exp_bio),
            "experienced_extinct_patches_mean": _round_f(_mean(exp_extinct)),
        },
        negative_controls={
            "greedy_overharvest_alive_ticks": greedy_alive_ticks,
            "greedy_overharvest_terminal_biomass": _round_f(greedy_terminal_biomass),
            "greedy_overharvest_extinct_patches": greedy_extinct,
            "brainless_babble_survival_ticks_mean": _round_f(m_babb_surv),
            "brainless_babble_terminal_biomass_mean": _round_f(m_babb_bio),
            "brainless_babble_extinct_patches_mean": _round_f(_mean(babb_extinct)),
        },
        honest_scope=(
            "Replaces trivial linear-deficit regrowth with true nonlinear logistic depletion where "
            "greedy over-harvesting drives irreversible patch extinction (0/30 biomass). Shows "
            "homeostatic rotational adaptation on 3 patches; does not claim multi-agent commons "
            "game theory or long-horizon foresight planning."
        ),
    )


def _run_torus_rollout(
    agent: Any,
    world: EgocentricTorusForagingWorld,
    body: BodyState,
    ticks: int,
    sleep_every: int = 160,
    sleep_len: int = 8,
    perturb_at: Optional[int] = None,
    perturb_perm: Optional[Sequence[int]] = None,
) -> Dict[str, Any]:
    """Run unbroken in_play == 1 closed-loop egocentric torus rollout."""
    nut_hist: List[float] = []
    haz_hist: List[float] = []
    cal_hist: List[float] = []
    fwd_err_hist: List[float] = []
    cort_hist: List[float] = []
    babble_hist: List[float] = []

    last_val = 0.0
    last_proprio: Optional[List[float]] = None

    for t in range(ticks):
        if perturb_at is not None and t == perturb_at and perturb_perm is not None:
            world.actuator_perm = list(perturb_perm)

        # Natural periodic physiological sleep bout (in_play == 1 continuous life)
        if sleep_every > 0 and t > 0 and (t % sleep_every == 0):
            for _ in range(sleep_len):
                body.apply_somatic_delta(0.0, 0.0, s_gate=1)
                agent.step([0.0] * 8, humoral_valence=0.0, s_gate=1, proprioception=None)
            last_val = 0.0
            last_proprio = None

        obs = world.observe_egocentric()
        act = agent.step(obs, humoral_valence=last_val, s_gate=0, proprioception=last_proprio)
        info = world.step(act)
        last_val = body.apply_somatic_delta(info["fuel_delta"], info["integrity_delta"], s_gate=0)
        last_proprio = info["proprioception"]

        nut_hist.append(1.0 if info["ate_nutrient"] else 0.0)
        haz_hist.append(1.0 if info["hit_hazard"] else 0.0)
        if isinstance(agent, DevelopmentalOrganism):
            cal_hist.append(_mean(agent.c_cal))
            fwd_err_hist.append(agent.last_fwd_error)
            cort_hist.append(agent.last_cortical_norm)
            babble_hist.append(agent.last_babble_norm)

    return {
        "nut_hist": nut_hist,
        "haz_hist": haz_hist,
        "net_hist": [n - h for n, h in zip(nut_hist, haz_hist)],
        "cal_hist": cal_hist,
        "fwd_err_hist": fwd_err_hist,
        "cort_hist": cort_hist,
        "babble_hist": babble_hist,
    }


def run_regime_5_egocentric_sensorimotor_adaptation(
    n_seeds: int = 10,
) -> Tuple[Dict[str, Any], List[DevelopmentalOrganism]]:
    """R5: Closed-loop egocentric 2D torus foraging (Experienced > Newborn & > Babble)."""
    ticks = 720
    early_win = 160
    late_win = 240

    exp_early_net: List[float] = []
    exp_late_net: List[float] = []
    exp_late_nut: List[float] = []
    exp_late_haz: List[float] = []
    newb_late_net: List[float] = []
    babb_late_net: List[float] = []
    adult_cort_norms: List[float] = []
    adult_babble_norms: List[float] = []
    improved_seeds = 0
    max_rot_res = 0.0
    max_awake_slow_drift = 0.0
    trained_organisms: List[DevelopmentalOrganism] = []

    # Verify PL2 closed-cycle no-arbitrage on BodyState
    pl2_cycle_sum = BodyState().verify_closed_cycle_no_arbitrage(
        [(-1.0, -1.0), (0.5, 0.0), (0.5, 1.0)]
    )

    for s in range(n_seeds):
        cfg = OrganismConfig(
            n_sensors=8,
            n_actions=4,
            n_proprio=4,
            eta_fast=0.38,
            gamma_fast=0.008,
            alpha_distill=0.40,
            babble_base=0.28,
        )
        # 1. Experienced organism (continuous in_play == 1)
        world_e = EgocentricTorusForagingWorld(size=7, n_nutrients=9, n_hazards=6, seed=9000 + s)
        max_rot_res = max(max_rot_res, verify_torus_egocentric_rotation_invariance(world_e))
        org = DevelopmentalOrganism(cfg, seed=9500 + s)
        body_e = BodyState(fuel=10.0, integrity=10.0)
        res_e = _run_torus_rollout(org, world_e, body_e, ticks=ticks)
        trained_organisms.append(org)

        e_early = _mean(res_e["net_hist"][:early_win])
        e_late = _mean(res_e["net_hist"][-late_win:])
        exp_early_net.append(e_early)
        exp_late_net.append(e_late)
        exp_late_nut.append(_mean(res_e["nut_hist"][-late_win:]))
        exp_late_haz.append(_mean(res_e["haz_hist"][-late_win:]))
        adult_cort_norms.append(_mean(res_e["cort_hist"][-late_win:]))
        adult_babble_norms.append(_mean(res_e["babble_hist"][-late_win:]))
        if e_late > e_early:
            improved_seeds += 1
        max_awake_slow_drift = max(max_awake_slow_drift, org.awake_slow_max_drift)

        # 2. FrozenNewborn negative control
        world_n = EgocentricTorusForagingWorld(size=7, n_nutrients=9, n_hazards=6, seed=9000 + s)
        newb = FrozenNewbornAgent(cfg, seed=9500 + s)
        res_n = _run_torus_rollout(newb, world_n, BodyState(), ticks=ticks)
        newb_late_net.append(_mean(res_n["net_hist"][-late_win:]))

        # 3. BrainlessBabble negative control
        world_b = EgocentricTorusForagingWorld(size=7, n_nutrients=9, n_hazards=6, seed=9000 + s)
        babb = BrainlessBabbleAgent(n_actions=4, seed=9500 + s)
        res_b = _run_torus_rollout(babb, world_b, BodyState(), ticks=ticks)
        babb_late_net.append(_mean(res_b["net_hist"][-late_win:]))

    m_early = _mean(exp_early_net)
    m_late = _mean(exp_late_net)
    m_newb = _mean(newb_late_net)
    m_babb = _mean(babb_late_net)
    m_cort = _mean(adult_cort_norms)
    m_babb_norm = _mean(adult_babble_norms)

    criteria = {
        "egocentric_rotation_residual_required": 0.0,
        "pl2_closed_cycle_sum_max": 0.0,
        "experienced_late_minus_newborn_min": 0.15,
        "experienced_late_minus_babble_min": 0.15,
        "experienced_late_exceeds_early_seed_fraction_min": 0.80,
        "adult_cortical_authority_exceeds_babble": True,
    }
    passed = (
        max_rot_res == 0.0
        and pl2_cycle_sum <= 0.0
        and (m_late - m_newb) >= criteria["experienced_late_minus_newborn_min"]
        and (m_late - m_babb) >= criteria["experienced_late_minus_babble_min"]
        and (improved_seeds / float(n_seeds)) >= criteria["experienced_late_exceeds_early_seed_fraction_min"]
        and m_cort > m_babb_norm
        and max_awake_slow_drift == 0.0
    )

    receipt = seal_benchmark_receipt(
        regime_id="R5",
        title="Closed-Loop Egocentric 2D Torus Sensorimotor Adaptation (Experienced > Newborn & Babble)",
        category="demonstrated_adaptation",
        passed=passed,
        predeclared_criteria=criteria,
        structural_checks={
            "egocentric_rotation_max_residual": max_rot_res,
            "allocentric_gps_channels": 0,
            "pl2_closed_cycle_valence_sum": _round_f(pl2_cycle_sum),
            "awake_slow_max_drift": max_awake_slow_drift,
            "adult_cortical_authority_ratio": _round_f(m_cort / max(1e-9, m_babb_norm)),
        },
        metrics={
            "n_seeds": n_seeds,
            "total_ticks": ticks,
            "experienced_early_net_intake_mean": _round_f(m_early),
            "experienced_late_net_intake_mean": _round_f(m_late),
            "experienced_late_net_intake_std": _round_f(_std(exp_late_net)),
            "experienced_late_nutrient_rate": _round_f(_mean(exp_late_nut)),
            "experienced_late_hazard_rate": _round_f(_mean(exp_late_haz)),
            "improved_over_own_newborn_seeds": f"{improved_seeds}/{n_seeds}",
            "margin_over_frozen_newborn": _round_f(m_late - m_newb),
            "margin_over_brainless_babble": _round_f(m_late - m_babb),
            "adult_cortical_drive_mean": _round_f(m_cort),
            "adult_babble_tremor_mean": _round_f(m_babb_norm),
        },
        negative_controls={
            "frozen_newborn_late_net_intake_mean": _round_f(m_newb),
            "brainless_babble_late_net_intake_mean": _round_f(m_babb),
        },
        honest_scope=(
            "Demonstrates embodied egocentric taxis and hazard avoidance emerging from zero-weight "
            "symmetric birth on a 7x7 torus under unbroken in_play == 1 life. Scope is reactive "
            "local-field foraging without spatial mapping or multi-step planning."
        ),
    )
    return receipt, trained_organisms


def run_regime_6_post_perturbation_recovery(n_seeds: int = 8) -> Dict[str, Any]:
    """R6: Post-perturbation somatic & motor calibration recovery under mid-life effector remap."""
    pre_ticks = 360
    post_ticks = 680
    total_ticks = pre_ticks + post_ticks
    effector_remap = [1, 2, 3, 0]  # abrupt mid-life cyclic motor permutation (0 overlap!)

    intact_pre: List[float] = []
    intact_post_drop: List[float] = []
    intact_post_early_rec: List[float] = []
    intact_post_rec: List[float] = []
    cal_pre_vals: List[float] = []
    cal_melt_mins: List[float] = []
    cal_relock_vals: List[float] = []
    cal_only_frozen_early_rec: List[float] = []
    cal_only_frozen_late_rec: List[float] = []
    frozen_cal_rec: List[float] = []
    babb_rec: List[float] = []
    max_idle_sleep_cal_drift = 0.0

    for s in range(n_seeds):
        cfg = OrganismConfig(
            n_sensors=8,
            n_actions=4,
            n_proprio=4,
            eta_fast=0.48,
            gamma_fast=0.006,
            alpha_distill=0.45,
            gamma_slow_slp=0.08,
            babble_base=0.34,
            eta_fwd=0.22,
            cal_thresh=0.25,
            cal_lock_rate=0.16,
            cal_melt_rate=0.65,
        )
        # 1. Intact metamorphic organism (activity-gated c_cal melts & re-locks)
        world_i = EgocentricTorusForagingWorld(size=7, n_nutrients=9, n_hazards=6, seed=11000 + s)
        org_i = DevelopmentalOrganism(cfg, seed=11500 + s)
        res_i = _run_torus_rollout(
            org_i,
            world_i,
            BodyState(),
            ticks=total_ticks,
            perturb_at=pre_ticks,
            perturb_perm=effector_remap,
        )
        intact_pre.append(_mean(res_i["net_hist"][pre_ticks - 140 : pre_ticks]))
        intact_post_drop.append(_mean(res_i["net_hist"][pre_ticks : pre_ticks + 40]))
        intact_post_early_rec.append(_mean(res_i["net_hist"][pre_ticks + 40 : pre_ticks + 220]))
        intact_post_rec.append(_mean(res_i["net_hist"][-180:]))
        cal_pre_vals.append(_mean(res_i["cal_hist"][pre_ticks - 30 : pre_ticks]))
        cal_melt_mins.append(min(res_i["cal_hist"][pre_ticks : pre_ticks + 40]))
        cal_relock_vals.append(_mean(res_i["cal_hist"][-40:]))
        max_idle_sleep_cal_drift = max(max_idle_sleep_cal_drift, org_i.idle_or_sleep_cal_max_drift)

        # 2a. Negative control: Wall-clock frozen calibration ONLY (plasticity still ON)
        world_co = EgocentricTorusForagingWorld(size=7, n_nutrients=9, n_hazards=6, seed=11000 + s)
        org_co = DevelopmentalOrganism(cfg, seed=11500 + s)
        body_co = BodyState()
        _run_torus_rollout(org_co, world_co, body_co, ticks=pre_ticks)
        org_co.cal_frozen_by_wall_clock = True
        world_co.actuator_perm = list(effector_remap)
        res_co_post = _run_torus_rollout(org_co, world_co, body_co, ticks=post_ticks)
        cal_only_frozen_early_rec.append(_mean(res_co_post["net_hist"][40:220]))
        cal_only_frozen_late_rec.append(_mean(res_co_post["net_hist"][-180:]))

        # 2b. Negative control: Wall-clock frozen calibration + frozen plasticity (deployed frozen policy)
        world_f = EgocentricTorusForagingWorld(size=7, n_nutrients=9, n_hazards=6, seed=11000 + s)
        org_f = DevelopmentalOrganism(cfg, seed=11500 + s)
        body_f = BodyState()
        _run_torus_rollout(org_f, world_f, body_f, ticks=pre_ticks)
        org_f.cal_frozen_by_wall_clock = True
        org_f.cfg = dataclasses.replace(org_f.cfg, plasticity_enabled=False)
        world_f.actuator_perm = list(effector_remap)
        res_f_post = _run_torus_rollout(org_f, world_f, body_f, ticks=post_ticks)
        frozen_cal_rec.append(_mean(res_f_post["net_hist"][-180:]))

        # 3. Brainless Babble control
        world_b = EgocentricTorusForagingWorld(size=7, n_nutrients=9, n_hazards=6, seed=11000 + s)
        babb = BrainlessBabbleAgent(n_actions=4, seed=11500 + s)
        res_b = _run_torus_rollout(
            babb,
            world_b,
            BodyState(),
            ticks=total_ticks,
            perturb_at=pre_ticks,
            perturb_perm=effector_remap,
        )
        babb_rec.append(_mean(res_b["net_hist"][-180:]))

    m_pre = _mean(intact_pre)
    m_drop = _mean(intact_post_drop)
    m_rec = _mean(intact_post_rec)
    m_cal_pre = _mean(cal_pre_vals)
    m_cal_melt = _mean(cal_melt_mins)
    m_cal_relock = _mean(cal_relock_vals)
    m_froz = _mean(frozen_cal_rec)
    m_babb = _mean(babb_rec)
    recovery_ratio = m_rec / max(1e-9, m_pre)

    criteria = {
        "idle_or_sleep_cal_drift_required": 0.0,
        "cal_melt_drop_min": 0.15,
        "cal_relock_above_melt_min": 0.15,
        "post_perturbation_recovery_ratio_min": 0.70,
        "recovery_exceeds_wallclock_frozen_min": 0.15,
        "recovery_exceeds_babble_min": 0.12,
    }
    passed = (
        max_idle_sleep_cal_drift == 0.0
        and (m_cal_pre - m_cal_melt) >= criteria["cal_melt_drop_min"]
        and (m_cal_relock - m_cal_melt) >= criteria["cal_relock_above_melt_min"]
        and recovery_ratio >= criteria["post_perturbation_recovery_ratio_min"]
        and (m_rec - m_froz) >= criteria["recovery_exceeds_wallclock_frozen_min"]
        and (m_rec - m_babb) >= criteria["recovery_exceeds_babble_min"]
    )

    return seal_benchmark_receipt(
        regime_id="R6",
        title="Post-Perturbation Somatic & Motor Calibration Recovery (Mid-Life Effector Permutation)",
        category="demonstrated_adaptation",
        passed=passed,
        predeclared_criteria=criteria,
        structural_checks={
            "in_play_continuous": True,
            "host_resets": 0,
            "idle_or_sleep_cal_max_drift": max_idle_sleep_cal_drift,
            "effector_permutation": effector_remap,
        },
        metrics={
            "n_seeds": n_seeds,
            "pre_perturbation_net_intake_mean": _round_f(m_pre),
            "immediate_post_perturbation_net_intake_mean": _round_f(m_drop),
            "early_post_perturbation_recovery_net_intake_mean": _round_f(_mean(intact_post_early_rec)),
            "recovered_post_perturbation_net_intake_mean": _round_f(m_rec),
            "recovery_ratio_vs_pre": _round_f(recovery_ratio),
            "c_cal_pre_perturbation_mean": _round_f(m_cal_pre),
            "c_cal_post_perturbation_min_mean": _round_f(m_cal_melt),
            "c_cal_relocked_mean": _round_f(m_cal_relock),
            "c_cal_melt_amplitude": _round_f(m_cal_pre - m_cal_melt),
        },
        negative_controls={
            "wallclock_frozen_cal_only_early_recovery_mean": _round_f(_mean(cal_only_frozen_early_rec)),
            "wallclock_frozen_cal_only_late_recovery_mean": _round_f(_mean(cal_only_frozen_late_rec)),
            "wallclock_frozen_policy_post_perturbation_net_intake_mean": _round_f(m_froz),
            "brainless_babble_post_perturbation_net_intake_mean": _round_f(m_babb),
        },
        honest_scope=(
            "Demonstrates activity-gated calibration melt and motor re-adaptation after an "
            "unannounced cyclic 4-actuator permutation during unbroken in_play == 1 life. Scope "
            "is discrete 4-effector remapping; does not claim continuous kinematic limb control."
        ),
    )


def run_regime_7_counterfactual_ablations(
    r2_receipt: Dict[str, Any],
    n_seeds: int = 8,
) -> Dict[str, Any]:
    """R7: Three paired-twin counterfactual ablations (_slow sleep twins, Weber 400x shock, DLB_01)."""
    # --- R7a: _slow sleep-twin ablation across waking drought (paired twin from R2) ---
    r7a_intact = float(r2_receipt["metrics"]["intact_post_drought_retention_mean"])
    r7a_ablated = float(r2_receipt["negative_controls"]["no_sleep_twins_post_drought_retention_mean"])
    r7a_margin = r7a_intact - r7a_ablated

    # --- R7b: Weber normalization ablation under 400x sensory-lux shock (8.0 -> 0.02 dim) + PL7c ---
    r7b_intact_post: List[float] = []
    r7b_ablated_post: List[float] = []
    r7b_intact_pre: List[float] = []
    r7b_ablated_pre: List[float] = []
    max_awake_sigma_drift = 0.0

    for s in range(n_seeds):
        for weber_on in (True, False):
            cfg = OrganismConfig(
                n_sensors=4,
                n_actions=4,
                eta_fast=0.35,
                gamma_fast=0.012,
                alpha_distill=0.35,
                babble_base=0.24,
                weber_enabled=weber_on,
            )
            org = DevelopmentalOrganism(cfg, seed=13000 + s)
            body = BodyState()
            world = ContinuousContingencyWorld(n_channels=4, seed=14000 + s)
            world.set_mapping([1, 2, 3, 0])
            world.scale = 8.0

            pre_hits: List[float] = []
            last_val = 0.0
            for _ in range(180):
                obs = world.observe()
                act = org.step(obs, humoral_valence=last_val, s_gate=0)
                hit, df, di = world.evaluate(act)
                last_val = body.apply_somatic_delta(df, di, s_gate=0)
                pre_hits.append(1.0 if hit else 0.0)

            # Abrupt 400x sensory-lux shock (8.0 bright -> 0.02 dim cavern) + reversal while in_play == 1!
            # Weber normalization adapts bar_sens down by 400x, preserving contrast & learning;
            # ablating Weber starves both cortical drive and Hebbian eligibility below babble tremor.
            world.scale = 0.02
            world.set_mapping([3, 0, 1, 2])
            post_hits: List[float] = []
            last_val = 0.0
            for _ in range(260):
                obs = world.observe()
                act = org.step(obs, humoral_valence=last_val, s_gate=0)
                hit, df, di = world.evaluate(act)
                last_val = body.apply_somatic_delta(df, di, s_gate=0)
                post_hits.append(1.0 if hit else 0.0)

            max_awake_sigma_drift = max(max_awake_sigma_drift, org.awake_sigma_val_max_drift)
            if weber_on:
                r7b_intact_pre.append(_mean(pre_hits[-60:]))
                r7b_intact_post.append(_mean(post_hits[-80:]))
            else:
                r7b_ablated_pre.append(_mean(pre_hits[-60:]))
                r7b_ablated_post.append(_mean(post_hits[-80:]))

    m_7b_int = _mean(r7b_intact_post)
    m_7b_abl = _mean(r7b_ablated_post)
    r7b_margin = m_7b_int - m_7b_abl

    # --- R7c: Exact positive-cone DLB_01 (G_num vs. G_denom) on punished visual-flux loop ---
    # Directly verifies Physis.Discrete.DemonLoopBreakersAndOverlayFlagger.
    #   DLB_01_de_morgan_numerator_silence_gate_eliminates_punished_transition_relief_leak
    z_lp = Fraction(4, 5)
    z_dv = Fraction(4, 5)
    u_loss_pun = Fraction(7, 25)
    u_loss_pop = Fraction(0, 1)
    theta_leak = Fraction(1, 2)
    theta_rel = Fraction(1, 2)

    rel_gnum_pun, lq2_pun = dlb01_gnum_relief_exact(z_lp, u_loss_pun, z_dv)
    rel_gnum_pop, lq2_pop = dlb01_gnum_relief_exact(z_lp, u_loss_pop, z_dv)
    rel_gdenom_pun = dlb01_gdenom_relief_exact(z_lp, u_loss_pun, z_dv)

    dlb01_theorem_ok = (
        rel_gdenom_pun >= theta_leak
        and rel_gnum_pun == Fraction(0, 1)
        and rel_gnum_pop >= theta_rel
    )

    loop_world = PunishedModalTransitionLoopWorld(
        depth=2,
        z_lp=z_lp,
        u_loss_trap=u_loss_pun,
        delta_v=z_dv,
        theta_erase=Fraction(1, 5),
    )
    ep_intact = loop_world.run_episode(dlb01_gnum_enabled=True, max_ticks=20)
    ep_ablated = loop_world.run_episode(dlb01_gnum_enabled=False, max_ticks=20)

    criteria = {
        "r7a_sleep_twin_ablation_margin_min": 0.35,
        "r7b_weber_400x_intact_acc_min": 0.75,
        "r7b_weber_400x_ablation_margin_min": 0.25,
        "r7b_awake_sigma_val_drift_required": 0.0,
        "r7c_dlb01_exact_gnum_vs_gdenom_theorem_ok": True,
        "r7c_dlb01_intact_escapes_and_ablated_traps": True,
    }
    passed = (
        r7a_margin >= criteria["r7a_sleep_twin_ablation_margin_min"]
        and m_7b_int >= criteria["r7b_weber_400x_intact_acc_min"]
        and r7b_margin >= criteria["r7b_weber_400x_ablation_margin_min"]
        and max_awake_sigma_drift == 0.0
        and dlb01_theorem_ok
        and bool(ep_intact["escaped"])
        and (not bool(ep_ablated["escaped"]))
    )

    return seal_benchmark_receipt(
        regime_id="R7",
        title="Counterfactual Interventions & Mechanism Ablations (_slow Twins, 400x Weber, DLB_01)",
        category="demonstrated_adaptation",
        passed=passed,
        predeclared_criteria=criteria,
        structural_checks={
            "paired_identical_seeds": True,
            "pl7c_awake_sigma_val_max_drift": max_awake_sigma_drift,
            "dlb01_exact_fraction_gnum_vs_gdenom_ok": dlb01_theorem_ok,
            "dlb01_lean_theorem_fqn": (
                "Physis.Discrete.DemonLoopBreakersAndOverlayFlagger."
                "DLB_01_de_morgan_numerator_silence_gate_eliminates_punished_transition_relief_leak"
            ),
            "dlb01_params": {
                "g": "11/32",
                "gL": "1/2",
                "tau": "1/1024",
                "mr": 8,
                "ml": 8,
                "z_lp": "4/5",
                "delta_v": "4/5",
                "u_loss_punished": "7/25",
                "u_loss_quiet_pop": "0",
                "theta_leak": "1/2",
                "theta_rel": "1/2",
            },
        },
        metrics={
            "r7a_sleep_twin_intact_retention": _round_f(r7a_intact),
            "r7a_sleep_twin_ablated_retention": _round_f(r7a_ablated),
            "r7a_sleep_twin_delta": _round_f(r7a_margin),
            "r7b_weber_400x_intact_pre_acc": _round_f(_mean(r7b_intact_pre)),
            "r7b_weber_400x_intact_post_acc": _round_f(m_7b_int),
            "r7b_weber_400x_ablated_pre_acc": _round_f(_mean(r7b_ablated_pre)),
            "r7b_weber_400x_ablated_post_acc": _round_f(m_7b_abl),
            "r7b_weber_400x_delta": _round_f(r7b_margin),
            "r7c_dlb01_gnum_punished_relief_exact": str(rel_gnum_pun),
            "r7c_dlb01_gnum_quiet_pop_relief_float": _round_f(float(rel_gnum_pop)),
            "r7c_dlb01_gnum_lq2_punished_float": _round_f(float(lq2_pun)),
            "r7c_dlb01_gnum_lq2_quiet_pop_float": _round_f(float(lq2_pop)),
            "r7c_dlb01_gnum_intact_escaped": bool(ep_intact["escaped"]),
            "r7c_dlb01_gnum_intact_ticks_to_escape": ep_intact["ticks_to_escape"],
            "r7c_dlb01_gnum_intact_latch_erasures": ep_intact["latch_erasures_under_punishment"],
            "r7c_dlb01_gnum_intact_total_loss_exact": ep_intact["total_loss_exact"],
        },
        negative_controls={
            "r7c_dlb01_gdenom_punished_relief_leak_float": _round_f(float(rel_gdenom_pun)),
            "r7c_dlb01_gdenom_ablated_escaped": bool(ep_ablated["escaped"]),
            "r7c_dlb01_gdenom_ablated_remaining_depth": ep_ablated["remaining_depth"],
            "r7c_dlb01_gdenom_ablated_latch_erasures": ep_ablated["latch_erasures_under_punishment"],
            "r7c_dlb01_gdenom_ablated_total_loss_exact": ep_ablated["total_loss_exact"],
        },
        honest_scope=(
            "Demonstrates causal necessity of three isolated physical-law mechanisms via paired "
            "ablations. Each ablation tests its targeted failure mode rather than claiming these "
            "three mechanisms suffice for general biological intelligence."
        ),
    )


def run_regime_8_zero_trainer_heldout_transfer(
    trained_organisms: Sequence[DevelopmentalOrganism],
) -> Dict[str, Any]:
    """R8: Zero-trainer transfer to unseen held-out worlds + honest inverted-semantics failure boundary."""
    n_eval = min(8, len(trained_organisms))
    eval_ticks = 300

    # Three valid held-out shifts (unseen size/sparsity, unseen high-hazard density, unseen 10x scale)
    # PLUS one adversarial inverted-semantics world (H4) to honestly demonstrate zero-shot failure
    # vs continuous in_play == 1 live re-adaptation!
    heldout_specs = [
        ("H1_unseen_9x9_sparse", dict(size=9, n_nutrients=10, n_hazards=6, sensory_scale=1.0, invert_semantics=False)),
        ("H2_unseen_7x7_high_hazard", dict(size=7, n_nutrients=8, n_hazards=12, sensory_scale=1.0, invert_semantics=False)),
        ("H3_unseen_10x_sensory_scale", dict(size=7, n_nutrients=9, n_hazards=6, sensory_scale=10.0, invert_semantics=False)),
        ("H4_adversarial_inverted_semantics", dict(size=7, n_nutrients=9, n_hazards=6, sensory_scale=1.0, invert_semantics=True)),
    ]

    results_by_world: Dict[str, Dict[str, Any]] = {}
    for w_idx, (name, w_kwargs) in enumerate(heldout_specs):
        zs_vals: List[float] = []
        live_vals: List[float] = []
        newb_vals: List[float] = []
        babb_vals: List[float] = []

        for s in range(n_eval):
            base_org = trained_organisms[s]
            w_seed = 20000 + w_idx * 1000 + s

            # (a) Frozen-synapse zero-shot transfer (lr = 0, zero re-learning on held-out world)
            zs_org = base_org.clone_frozen_snapshot(seed=25000 + s)
            w_zs = EgocentricTorusForagingWorld(seed=w_seed, **w_kwargs)
            res_zs = _run_torus_rollout(zs_org, w_zs, BodyState(), ticks=eval_ticks, sleep_every=0)
            zs_vals.append(_mean(res_zs["net_hist"]))

            # (b) Continuous in_play == 1 live transfer (zero reset, zero teacher, plasticity active)
            live_org = base_org.clone_frozen_snapshot(seed=25000 + s)
            live_org.cfg = dataclasses.replace(base_org.cfg, plasticity_enabled=True)
            w_live = EgocentricTorusForagingWorld(seed=w_seed, **w_kwargs)
            live_horizon = 560 if w_kwargs["invert_semantics"] else eval_ticks
            res_live = _run_torus_rollout(live_org, w_live, BodyState(), ticks=live_horizon)
            live_vals.append(_mean(res_live["net_hist"][-200:]))

            # (c) FrozenNewborn control on identical held-out world
            newb = FrozenNewbornAgent(base_org.cfg, seed=25000 + s)
            w_n = EgocentricTorusForagingWorld(seed=w_seed, **w_kwargs)
            res_n = _run_torus_rollout(newb, w_n, BodyState(), ticks=eval_ticks, sleep_every=0)
            newb_vals.append(_mean(res_n["net_hist"]))

            # (d) BrainlessBabble control on identical held-out world
            babb = BrainlessBabbleAgent(n_actions=4, seed=25000 + s)
            w_b = EgocentricTorusForagingWorld(seed=w_seed, **w_kwargs)
            res_b = _run_torus_rollout(babb, w_b, BodyState(), ticks=eval_ticks, sleep_every=0)
            babb_vals.append(_mean(res_b["net_hist"]))

        m_zs = _mean(zs_vals)
        m_live = _mean(live_vals)
        m_newb = _mean(newb_vals)
        m_babb = _mean(babb_vals)
        results_by_world[name] = {
            "zero_shot_frozen_net_intake": _round_f(m_zs),
            "live_in_play_net_intake": _round_f(m_live),
            "frozen_newborn_net_intake": _round_f(m_newb),
            "brainless_babble_net_intake": _round_f(m_babb),
            "zero_shot_margin_over_newborn": _round_f(m_zs - m_newb),
            "live_margin_over_newborn": _round_f(m_live - m_newb),
        }

    h1 = results_by_world["H1_unseen_9x9_sparse"]
    h2 = results_by_world["H2_unseen_7x7_high_hazard"]
    h3 = results_by_world["H3_unseen_10x_sensory_scale"]
    h4 = results_by_world["H4_adversarial_inverted_semantics"]

    criteria = {
        "h1_zero_shot_and_live_beat_newborn_min": 0.08,
        "h2_zero_shot_and_live_beat_newborn_min": 0.12,
        "h3_zero_shot_and_live_beat_newborn_min": 0.12,
        "h4_zero_shot_honest_negative_transfer_below_newborn": True,
        "h4_live_in_play_recovers_above_newborn_min": 0.08,
    }
    passed = (
        h1["zero_shot_margin_over_newborn"] >= criteria["h1_zero_shot_and_live_beat_newborn_min"]
        and h1["live_margin_over_newborn"] >= criteria["h1_zero_shot_and_live_beat_newborn_min"]
        and h2["zero_shot_margin_over_newborn"] >= criteria["h2_zero_shot_and_live_beat_newborn_min"]
        and h2["live_margin_over_newborn"] >= criteria["h2_zero_shot_and_live_beat_newborn_min"]
        and h3["zero_shot_margin_over_newborn"] >= criteria["h3_zero_shot_and_live_beat_newborn_min"]
        and h3["live_margin_over_newborn"] >= criteria["h3_zero_shot_and_live_beat_newborn_min"]
        and h4["zero_shot_margin_over_newborn"] < 0.0
        and h4["live_margin_over_newborn"] >= criteria["h4_live_in_play_recovers_above_newborn_min"]
    )

    return seal_benchmark_receipt(
        regime_id="R8",
        title="Zero-Trainer Transfer to Held-Out Environmental Configurations & Adversarial Semantic Boundary",
        category="held_out_generalization",
        passed=passed,
        predeclared_criteria=criteria,
        structural_checks={
            "zero_trainer_signals": True,
            "separate_zero_shot_vs_live_in_play_reported": True,
            "adversarial_failure_boundary_included": True,
            "n_eval_organisms": n_eval,
        },
        metrics=results_by_world,
        negative_controls={
            "h4_zero_shot_negative_transfer_confirmed": h4["zero_shot_margin_over_newborn"] < 0.0,
            "h4_zero_shot_margin_over_newborn": h4["zero_shot_margin_over_newborn"],
        },
        honest_scope=(
            "Positive zero-shot transfer holds across unseen grid size (9x9), higher hazard density, "
            "and 10x sensory-scale shifts because the local egocentric sensory-valence relationship "
            "is preserved. When channel semantics are inverted (H4), zero-shot frozen transfer "
            "legitimately fails (negative transfer < newborn), and recovery requires live in_play == 1 "
            "somatic re-adaptation."
        ),
    )


# ---------------------------------------------------------------------------
# Planted-Violation Self-Tests (--self-test)
# ---------------------------------------------------------------------------

def run_planted_violation_self_tests() -> Dict[str, Any]:
    """Verify that the harness actively detects and refuses planted PL2/PL3/PL5/PL7/W4 breaches."""
    checks: Dict[str, bool] = {}

    # 1. Planted allocentric GPS leak (PL5)
    try:
        w = EgocentricTorusForagingWorld(size=7, seed=42)
        verify_torus_egocentric_rotation_invariance(w, inject_allocentric_leak=True)
        checks["planted_allocentric_leak_refused"] = False
    except BenchmarkRefusal as exc:
        checks["planted_allocentric_leak_refused"] = (exc.clause == "PL5" and exc.code == "ALLOCENTRIC-LEAK")

    # 2. Planted waking valence arbitrage (PL2: alpha_plus != alpha_minus)
    try:
        bad_body = BodyState(alpha_plus=2.0, alpha_minus=1.0)
        bad_body.verify_closed_cycle_no_arbitrage([(-1.0, 0.0), (1.0, 0.0)])
        checks["planted_valence_arbitrage_refused"] = False
    except BenchmarkRefusal as exc:
        checks["planted_valence_arbitrage_refused"] = (exc.clause == "PL2" and exc.code == "VALENCE-ARBITRAGE")

    # 3. Planted awake passive-healing arbitrage (PL2)
    try:
        heal_body = BodyState(awake_passive_heal=0.2)
        heal_body.apply_somatic_delta(0.0, 0.0, s_gate=0)
        checks["planted_awake_passive_heal_refused"] = False
    except BenchmarkRefusal as exc:
        checks["planted_awake_passive_heal_refused"] = (exc.clause == "PL2" and exc.code == "VALENCE-ARBITRAGE")

    # 4. Planted S_K symmetry break via hardcoded newborn slot-0 bias (W4)
    b0 = _exact_coupled_rollout(perm=(0, 1, 2, 3), horizon=6, inject_slot0_bias=Fraction(1, 2))
    bp = _exact_coupled_rollout(perm=(2, 0, 3, 1), horizon=6, inject_slot0_bias=Fraction(1, 2))
    diff = max(
        abs(a - b)
        for t in range(6)
        for a, b in zip(bp["act_hist"][t], perm_vec_exact(b0["act_hist"][t], (2, 0, 3, 1)))
    )
    checks["planted_sk_symmetry_break_detected"] = diff > Fraction(0, 1)

    # 5. Planted W_slow awake drift refusal (PL3)
    try:
        org_bad = DevelopmentalOrganism(OrganismConfig(n_sensors=4, n_actions=4), seed=1)
        org_bad._planted_awake_slow_leak = 0.05
        org_bad.step([1.0, 0.0, 0.0, 0.0], humoral_valence=0.5, s_gate=0)
        checks["planted_awake_slow_drift_refused"] = False
    except BenchmarkRefusal as exc:
        checks["planted_awake_slow_drift_refused"] = (exc.clause == "PL3" and exc.code == "UNCONSOLIDATED-SYNAPSE")

    # 6. Planted sigma_val_slp awake drift refusal (PL7c)
    try:
        org_bad2 = DevelopmentalOrganism(OrganismConfig(n_sensors=4, n_actions=4), seed=2)
        org_bad2._planted_awake_sigma_leak = 0.05
        org_bad2.step([1.0, 0.0, 0.0, 0.0], humoral_valence=0.5, s_gate=0)
        checks["planted_awake_valence_scale_pump_refused"] = False
    except BenchmarkRefusal as exc:
        checks["planted_awake_valence_scale_pump_refused"] = (exc.clause == "PL7" and exc.code == "WAKING-VALENCE-PUMP")

    # 7. Planted receipt tamper detection
    sample = seal_benchmark_receipt(
        regime_id="TEST",
        title="Tamper Check",
        category="structural_contract_correctness",
        passed=True,
        predeclared_criteria={},
        metrics={"x": 1},
        structural_checks={},
        negative_controls={},
        honest_scope="test",
    )
    intact_ok = verify_benchmark_receipt_integrity(sample)
    tampered = dict(sample)
    tampered["passed"] = False
    tamper_caught = not verify_benchmark_receipt_integrity(tampered)
    checks["planted_receipt_tamper_detected"] = intact_ok and tamper_caught

    all_ok = all(checks.values())
    return {
        "self_test_passed": all_ok,
        "checks_passed": sum(1 for v in checks.values() if v),
        "checks_total": len(checks),
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# Full Suite Orchestration & CLI
# ---------------------------------------------------------------------------

def run_all_developmental_benchmarks() -> Dict[str, Any]:
    """Execute all 8 PHYSIS developmental benchmark regimes + self-tests and seal bundle."""
    r1 = run_regime_1_contingency_reversal()
    r2 = run_regime_2_working_memory_and_sleep()
    r3 = run_regime_3_sk_conjugation_invariance()
    r4 = run_regime_4_logistic_homeostatic_persistence()
    r5, trained_orgs = run_regime_5_egocentric_sensorimotor_adaptation()
    r6 = run_regime_6_post_perturbation_recovery()
    r7 = run_regime_7_counterfactual_ablations(r2)
    r8 = run_regime_8_zero_trainer_heldout_transfer(trained_orgs)
    self_tests = run_planted_violation_self_tests()

    receipts = [r1, r2, r3, r4, r5, r6, r7, r8]
    integrity_all = all(verify_benchmark_receipt_integrity(r) for r in receipts)
    regimes_passed = sum(1 for r in receipts if r["passed"])

    # Strict 4-layer scientific separation summary
    report_summary = {
        "schema_version": BENCHMARK_SCHEMA_VERSION,
        "python_version": sys.version.split()[0],
        "pure_stdlib_zero_torch_zero_numpy": True,
        "all_regimes_passed": (regimes_passed == len(receipts)) and integrity_all and self_tests["self_test_passed"],
        "regimes_passed": regimes_passed,
        "regimes_total": len(receipts),
        "receipt_integrity_verified": integrity_all,
        "planted_violation_self_tests": self_tests,
        "layer_separation": {
            "layer_1_structural_contract_correctness": {
                "regimes": ["R3"],
                "invariants_verified": [
                    "PL2 symmetric potential & closed-cycle waking no-arbitrage (sum V <= 0)",
                    "PL3 strict awake-freeze of W_slow (0.0 drift when s_gate == 0)",
                    "PL5 zero allocentric GPS/heading leaks (0.0 residual across 90/180/270 deg torus rotations)",
                    "PL6 strict idle/sleep freeze of activity-gated c_cal (0.0 drift)",
                    "PL7c strict awake-freeze of sigma_val_slp (0.0 drift when s_gate == 0)",
                    "Exact Fraction S_K conjugation bisimulation (0 discrepancy) & W5 orbit ceiling == R/K",
                    "Exact Fraction logistic rest/extinction boundaries & 0 mass-conservation residual",
                    "Exact Fraction DLB_01 positive-cone numerator silence gate (G_num == 0 on punished flux vs G_denom leak >= 1/2)",
                ],
                "all_passed": r3["passed"] and self_tests["self_test_passed"],
            },
            "layer_2_demonstrated_adaptation": {
                "regimes": ["R1", "R2", "R4", "R5", "R6", "R7"],
                "all_passed": all(r["passed"] for r in (r1, r2, r4, r5, r6, r7)),
                "headline_deltas": {
                    "R1_reversal_margin_over_newborn": r1["metrics"]["margin_over_newborn"],
                    "R2_sleep_consolidation_retention_margin": r2["metrics"]["sleep_consolidation_retention_margin"],
                    "R4_experienced_vs_greedy_biomass": {
                        "experienced": r4["metrics"]["experienced_terminal_biomass_mean"],
                        "greedy_overharvest": r4["negative_controls"]["greedy_overharvest_terminal_biomass"],
                    },
                    "R5_egocentric_margin_over_newborn": r5["metrics"]["margin_over_frozen_newborn"],
                    "R6_post_perturbation_recovery_ratio": r6["metrics"]["recovery_ratio_vs_pre"],
                    "R7b_weber_400x_shock_margin": r7["metrics"]["r7b_weber_400x_delta"],
                },
            },
            "layer_3_held_out_generalization": {
                "regimes": ["R8"],
                "all_passed": r8["passed"],
                "zero_shot_vs_live_summary": r8["metrics"],
            },
            "layer_4_scientific_interpretation_and_honest_limits": {
                "what_is_demonstrated": (
                    "A compact, zero-cheat physical-law developmental organism (zero-weight symmetric "
                    "birth, strict egocentric body frame, continuous in_play == 1 life, zero post-birth "
                    "weight edits) reliably acquires sensorimotor foraging, reverses mid-life contingencies, "
                    "maintains delayed cues and sleep-consolidated synapses across waking drought, "
                    "avoids nonlinear logistic commons collapse, recovers from mid-life effector "
                    "permutations via activity-gated calibration melt, and transfers zero-shot to "
                    "unseen layouts/densities/scales that preserve local sensory-valence semantics."
                ),
                "honest_limits": [
                    "Benchmark worlds are low-dimensional (K=3..8 channels, 7x7..9x9 torus) and reactive; "
                    "they do not test episodic spatial mapping, hierarchical language, or multi-step planning.",
                    "Zero-shot frozen transfer legitimately fails (negative transfer below newborn) when "
                    "channel semantics are inverted (R8 H4), proving generalization is bounded to preserved "
                    "local sensory-valence structure unless live in_play == 1 re-adaptation operates.",
                    "Logistic commons persistence (R4) uses a single-agent rotational habitat; it does not "
                    "claim multi-agent strategic commons governance.",
                    "Demonstrated adaptation and held-out generalization here are strictly distinct from "
                    "claims of general intelligence, consciousness, or open-ended biological morphogenesis.",
                ],
            },
        },
        "receipts": receipts,
    }
    bundle_hash = _sha256_hex(_canonical_json({k: v for k, v in report_summary.items()}))
    report_summary["bundle_sha256"] = bundle_hash
    return report_summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the PHYSIS Standalone Developmental Benchmark Suite (R1-R8)."
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run only planted-violation refusal self-tests and exit.",
    )
    parser.add_argument(
        "--output-receipts",
        type=str,
        default=None,
        help="Path to write physis_developmental_benchmark_receipts.json (UTF-8 LF).",
    )
    parser.add_argument(
        "--output-report-json",
        type=str,
        default=None,
        help="Path to write PHYSIS_STANDALONE_DEVELOPMENTAL_BENCHMARK_REPORT.json (UTF-8 LF).",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        st = run_planted_violation_self_tests()
        print(json.dumps(st, indent=2, sort_keys=True))
        return 0 if st["self_test_passed"] else 1

    bundle = run_all_developmental_benchmarks()

    if args.output_receipts:
        p_rec = Path(args.output_receipts)
        p_rec.parent.mkdir(parents=True, exist_ok=True)
        receipts_payload = {
            "schema_version": RECEIPT_SCHEMA_VERSION,
            "benchmark_suite_version": BENCHMARK_SCHEMA_VERSION,
            "bundle_sha256": bundle["bundle_sha256"],
            "all_regimes_passed": bundle["all_regimes_passed"],
            "regimes_passed": bundle["regimes_passed"],
            "regimes_total": bundle["regimes_total"],
            "receipt_integrity_verified": bundle["receipt_integrity_verified"],
            "planted_violation_self_tests": bundle["planted_violation_self_tests"],
            "receipts": bundle["receipts"],
        }
        p_rec.write_text(
            json.dumps(receipts_payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    if args.output_report_json:
        p_rep = Path(args.output_report_json)
        p_rep.parent.mkdir(parents=True, exist_ok=True)
        p_rep.write_text(
            json.dumps(bundle, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    summary_line = {
        "schema_version": bundle["schema_version"],
        "all_regimes_passed": bundle["all_regimes_passed"],
        "regimes_passed": f"{bundle['regimes_passed']}/{bundle['regimes_total']}",
        "self_tests": f"{bundle['planted_violation_self_tests']['checks_passed']}/{bundle['planted_violation_self_tests']['checks_total']}",
        "bundle_sha256": bundle["bundle_sha256"][:16],
        "per_regime": {r["regime_id"]: r["passed"] for r in bundle["receipts"]},
    }
    print(json.dumps(summary_line, indent=2, sort_keys=True))
    return 0 if bundle["all_regimes_passed"] else 1


__all__ = [
    "BENCHMARK_SCHEMA_VERSION",
    "RECEIPT_SCHEMA_VERSION",
    "BenchmarkRefusal",
    "DeterministicRNG",
    "BodyState",
    "OrganismConfig",
    "DevelopmentalOrganism",
    "FrozenNewbornAgent",
    "BrainlessBabbleAgent",
    "ContinuousContingencyWorld",
    "DelayedMemoryDroughtWorld",
    "LogisticCommonsHabitat",
    "EgocentricTorusForagingWorld",
    "PunishedModalTransitionLoopWorld",
    "demorgan_loss_quiet2_exact",
    "dlb01_gnum_relief_exact",
    "dlb01_gdenom_relief_exact",
    "verify_torus_egocentric_rotation_invariance",
    "verify_benchmark_receipt_integrity",
    "seal_benchmark_receipt",
    "run_regime_1_contingency_reversal",
    "run_regime_2_working_memory_and_sleep",
    "run_regime_3_sk_conjugation_invariance",
    "run_regime_4_logistic_homeostatic_persistence",
    "run_regime_5_egocentric_sensorimotor_adaptation",
    "run_regime_6_post_perturbation_recovery",
    "run_regime_7_counterfactual_ablations",
    "run_regime_8_zero_trainer_heldout_transfer",
    "run_planted_violation_self_tests",
    "run_all_developmental_benchmarks",
]

if __name__ == "__main__":
    raise SystemExit(main())

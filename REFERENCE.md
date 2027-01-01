# physis-lab: Technical Reference

Agent-ready technical specification for `physis-lab`, covering package coordinates, CLI commands, Python API signatures, observatory and intervention semantics, the full 4-layer `R1–R8` standalone developmental benchmark ledger (`7/7` planted-violation refusals), epistemic firewall mapping, and extended verification scripts.

---

## 1. Package and Build Coordinates

| Field | Value |
| :--- | :--- |
| GitHub Repository | `https://github.com/OperatorPhoenix/physis-lab` |
| PyPI Distribution Name | `physis-lab` |
| Python Import Path | `import physis_lab` |
| Package Version | `0.1.4` |
| Python Runtime | `>=3.10` (`3.10–3.12+` tested; zero `torch`, zero proprietary assets, zero bare `assert` statements; `physis_lab.benchmarks` uses Python stdlib only, with zero `numpy` dependency) |
| Python Dependencies | `numpy>=1.24`, `physis-dynamics>=0.1.4,<0.2`, `physis-worlds>=0.1.4,<0.2` |
| Backing Lean 4 Anchors | `Physis.Developmental.oneWayGlass_run` (`W10` one-way glass), `Physis.Developmental.{PhysicalLawContract,BlindWorldContract}`, `Physis.Discrete.DemonLoopBreakersAndOverlayFlagger.DLB_01_*` (hosted in [`physis`](https://github.com/OperatorPhoenix/physis), `leanprover/lean4:v4.32.1`, `0 sorry`) |
| License | Software: `MITNC-1.1` (`LicenseRef-MITNC-1.1`); explanatory documentation: `MITNC-1.1` |

### Clean-Environment CLI Commands

```bash
pip install "physis-lab>=0.1.4"

# Fast (<10s, typically <0.1s) reproducible observatory, causal replay & intervention demo suite
# Python 3.10: use -I -B -O -X utf8 (Python 3.11+: add -P for safe-path isolation)
python -I -B -O -X utf8 -m physis_lab demo
physis-lab demo

# Pure-stdlib R1-R8 benchmark planted-violation self-tests & full benchmark suite
python -I -B -O -X utf8 -m physis_lab.benchmarks --self-test
python -I -B -O -X utf8 -m physis_lab.benchmarks
```

---

## 2. Public Python API (`src/physis_lab/`)

| Module | Public Symbols and Behavior |
| :--- | :--- |
| `observatory.py` | `NonInvasiveObservatory` (`W10` one-way-glass recorder: `record(...)`, `trace_digest_sha256()`, logging exact rational `pay`/`loss`/`delta_v`, modal depth, overlay flags, flush triggers, blocked latch counts, and 6-class watchdog flags with zero state/weight edits); `blind_channel_decomposition(trace, n_channels=7)` (infers `discovered_progress_channels`, `discovered_modal_exit_channels`, `discovered_aversive_channels` from unlabeled traces without `channel_perm`); `verify_deterministic_causal_replay(channel_perm=..., steps=24)` (checks byte-identical canonical JSON SHA-256 digests `bit_exact_replay == True` and `escaped_modal_stack == True` in `ModalEscapeWorld`). |
| `interventions.py` | `probe_sk_channel_symmetry_intervention()` (`Fraction(0)` Weber equivariance under wire permutation); `probe_sleep_distillation_intervention()` (`gate_sleep = 0` frozen slow weights vs. `gate_sleep = 1` bounded NREM distillation); `probe_anti_coffin_escape_intervention(n_channels=7)` ($K$-of-$K$ union blocking flush with `deep_id` preserved). |
| `benchmarks.py` | Schema `BENCHMARK_SCHEMA_VERSION = "physis-developmental-benchmarks/v1"`; classes `BenchmarkRefusal`, `BodyState`, `DevelopmentalOrganism`, `EgocentricTorusForagingWorld`, `LogisticCommonsHabitat`, `PunishedModalTransitionLoopWorld`; runners `run_planted_violation_self_tests()` (`self_test_passed`, `7/7`), `run_all_developmental_benchmarks()` (`all_regimes_passed`, `receipts`, `bundle_sha256`), `verify_benchmark_receipt_integrity(receipt)`, and `run_regime_1_contingency_reversal` .. `run_regime_8_zero_trainer_heldout_transfer`. |
| `demos.py`, `__main__.py` | `run_all_fast_demos()` runs all `21` `physis-dynamics` certificates, all `4` `physis-worlds` certificates plus Shidoku/Modal checks, 28-step causal replay with `channel_perm=(3, 1, 0, 2, 4, 5, 6)`, and all `3` exact intervention probes under a `10.0s` budget. CLI accepts `demo` or `self-check`. |

---

## 3. Standalone Developmental Benchmark Suite (`R1–R8`, Four Epistemic Layers)

All developmental organisms initialize at symmetric zero weights (`W_fast = W_slow = W_fwd = 0`, `s_mem = bar_sens = c_cal = 0`), undergo zero post-birth weight edits (`external_weight_edits == 0`), and run unbroken continuous-life trajectories (`in_play == 1`, `host_resets == 0`) inside an unlabeled egocentric humoral firewall (`PL1–PL7`, `P1–P7`):

| Layer | Regimes / Checks | Verified Quantitative Metrics and Matched Negative Controls |
| :--- | :--- | :--- |
| Layer I: Structural Contract Correctness | `R3` + `--self-test` | `Fraction(0)` 24-tick $S_4$ conjugation residual (obs, act, valence, `W_fast`, `W_slow`); exact `W5` newborn orbit mean `1/4 == R/K`; `0.0` 2D torus egocentric rotation residual (`0°/90°/180°/270°`); `0.0` awake drift on slow weights (`W_slow`) and sleep-frozen slow valence scale (`sigma_val_slp`); `0.0` idle/sleep drift on calibration confidence (`c_cal`); `0` exact commons mass residual; `7/7` fail-closed refusals (`PL5:ALLOCENTRIC-LEAK`, `PL2:VALENCE-ARBITRAGE` [asymmetric slope and awake passive healing], `W4` slot-0 bias, `PL3:UNCONSOLIDATED-SYNAPSE`, `PL7:WAKING-VALENCE-PUMP`, tampered SHA-256 receipt). |
| Layer II: Demonstrated Adaptation | `R1` Mid-life reversal (`n=8`) | Phase A late `0.8609` $\to$ post-reversal drop `0.2969` $\to$ Phase B late `0.9359` vs. Frozen Newborn `0.2516` (`+0.6844`) and Brainless Babble `0.2750` (`+0.6609`). |
| | `R2` Working memory + sleep (`n=8`) | `2`-tick delay + `220`-tick drought/distractor: intact retention `0.9844` vs. No-Sleep Twins `0.3281` (`+0.6563`), Memoryless `0.2469` (`+0.7469`), Newborn `0.2969`. |
| | `R4` Nonlinear logistic commons (`n=8`) | `150` ticks under irreversible `regrowth(0) == 0`: `100%` survival, `0.000` extinct patches, `25.069/30` biomass vs. Greedy Over-Harvest collapse at tick `23` (`3/3` extinct, `0.000` biomass) and Babble `16.653`. |
| | `R5` 2D egocentric torus (`n=10`) | `720` ticks: late net intake `+0.4129` (`10/10` seeds improved, `129.3x` cortical dominance, `0.0` rotation residual) vs. Frozen Newborn `+0.0350` and Babble `+0.0296`. |
| | `R6` Effector permutation (`n=8`) | Cyclic wire shift `[1,2,3,0]`: pre `+0.3563` $\to$ drop `+0.0031` $\to$ recovery `+0.4340` (`121.8%` of pre) as activity-gated calibration confidence `c_cal` melts (`0.9961 -> 0.3094 -> 0.9996`) vs. Frozen Policy `0.0000`, Babble `+0.0368`, and `c_cal`-only freeze `+0.3771`. |
| | `R7a/b/c` Paired ablations (`n=8`) | `R7a` `_slow` sleep twins: `+0.6563` retention delta; `R7b` `400x` Weber lux shock (`8.0 -> 0.02`): `0.8563` vs. `0.2625` (`+0.5938`); `R7c` exact `Fraction` `DLB_01` two-stage De Morgan numerator silence gate (`G_num` vs. denominator-shunted `G_denom`): `G_num` quenches punished relief to `Fraction(0)` and escapes in `4` ticks (`0` erasures, loss `14/25`), whereas `G_denom` leaks `0.6620` relief, erases `20/20` `NO-GO` latches, and traps at depth `2/2` (loss `28/5`). |
| Layer III: Held-Out Generalization | `R8` (`H1–H4`, `n=8`) | Independent branches from `R5`-experienced adult snapshot (zero trainer signals): frozen zero-shot (`lr = 0`) beats newborn on unseen `9x9` sparse torus (`H1`: `+0.2850`, `+0.2479` vs. newborn), `2x` hazard density (`H2`: `+0.1729`, `+0.2317`), and `10x` sensory scale (`H3`: `+0.3713`, `+0.3163`). On adversarial semantic inversion (`H4`, nutrient/hazard swapped), frozen zero-shot fails (`-0.1258`, `-0.1875` below newborn), while unbroken `in_play == 1` plasticity re-adapts to `+0.2325` (`+0.1708` above newborn). |
| Layer IV: Honest Scope Limits | Technical non-claims | Low-dimensional reactive local-field benchmarks (`K = 3..8`, `7x7..9x9` tori, `2`-tick delay, single-agent commons). Zero claims of episodic spatial mapping, multi-step planning, multi-agent strategic commons equilibria, compositional language, vertebrate cortical functional-topology parity (`PL8`), general intelligence, or sentience. |

---

## 4. Epistemic Scope, Companion Manuscript, and Provenance

- Companion manuscript: `P09` (*Closed-Grammar Developmental Physics, Blind Physical Worlds, and Non-Invasive Observatories for Embodied Systems*).
- Five-Tier Epistemic Firewall: follows the five-tier classification in [`physis/REFERENCE.md`](https://github.com/OperatorPhoenix/physis). Observatory causal replay, counterfactual probes, and `R1–R8` standalone benchmarks are Tier 2 demonstrated behaviors backed by Tier 1 structural contract checks; multi-agent ecological scaling, episodic mapping, and `PL8` cortical parity remain Tier 3 active research hypotheses outside this package; Tier 5 philosophical conclusions (consciousness, sentience, moral patienthood) sit outside formal scope.
- Authorship and verification provenance: Phoenix directed the experimental protocols and adversarial falsification standards. Observatory, intervention, and benchmark software were co-developed with AI research agents and verified independently in clean-environment test suites.




### Citation and External Literature

Cite this repository via [`CITATION.cff`](CITATION.cff) (or GitHub's *Cite this repository* sidebar) as `Phoenix (2027), physis-lab, https://github.com/OperatorPhoenix/physis-lab`. Primary external literature engaged across this package and companion manuscript P09 includes Pearl (2009, DOI `10.1017/CBO9780511803161`), Hoel, Albantakis, and Tononi (2013, DOI `10.1073/pnas.1314922110`), Hoel (2025, `arXiv:2503.13395`), Carandini and Heeger (2012, DOI `10.1038/nrn3136`), and Byrnes (2022/2026, DOI `10.31219/osf.io/fe36n_v4`). Full bibliographic records and BibTeX templates live in [`open-library/REFERENCES.md`](https://github.com/OperatorPhoenix/open-library/blob/main/REFERENCES.md).

---

## 5. Extended Verification Recipes

```python
import physis_lab

# 1. Run bit-exact deterministic causal replay under a non-trivial wire permutation
replay = physis_lab.verify_deterministic_causal_replay(
    channel_perm=(3, 1, 0, 2, 4, 5, 6), steps=28
)
if not (replay["bit_exact_replay"] and replay["escaped_modal_stack"]):
    raise RuntimeError("Deterministic causal replay failed")

# 2. Run all 3 exact rational counterfactual intervention probes
probes = {
    "sk_symmetry": physis_lab.probe_sk_channel_symmetry_intervention(),
    "sleep_distillation": physis_lab.probe_sleep_distillation_intervention(),
    "anti_coffin": physis_lab.probe_anti_coffin_escape_intervention(7),
}
if not all(v["holds"] for v in probes.values()):
    raise RuntimeError("Counterfactual intervention probe failed")

# 3. Verify all 8 developmental benchmark receipts individually
bench = physis_lab.run_all_developmental_benchmarks()
for r in bench["receipts"]:
    if not (r["passed"] and physis_lab.verify_benchmark_receipt_integrity(r)):
        raise RuntimeError(f"Benchmark regime failed: {r['regime_id']}")
print(
    f"Replay SHA256={replay['digest_run_a'][:12]} | "
    f"Probes={len(probes)}/{len(probes)} | "
    f"Benchmarks={bench['regimes_passed']}/{bench['regimes_total']} (bundle={bench['bundle_sha256'][:12]})"
)
```

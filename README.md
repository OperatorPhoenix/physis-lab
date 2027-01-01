# physis-lab

**Non-invasive trajectory diagnostics, causal replay, and standalone developmental benchmarks.**

`physis-lab` inspects embodied dynamical controllers from the outside with zero post-birth weight edits. You can record unlabeled traces, infer functional motor roles blindly, verify bit-exact SHA-256 replay, and run exact rational intervention probes. The package also bundles a fast, eight-regime continuous-life benchmark suite with matched negative controls and planted-cheat self-tests.

> Open [REFERENCE.md](REFERENCE.md) for observatory APIs, all eight benchmark receipts, and CLI recipes.

---

## Why High Task Scores Hide Brittle Habits

Strong numbers on an embodied task can mask lucky initialization, reward-hacking, or habits that shatter under distribution shift. `physis-lab` pairs each developmental regime with matched controls and targeted ablations, and it reports honest zero-shot failures alongside wins:

| Developmental Test (Unbroken Life, Zero-Weight Birth) | Intact Plastic Controller | Matched Control / Ablation | What It Establishes |
| :--- | :---: | :---: | :--- |
| Post-drought working memory (`220`-tick drought + distractor) | **`0.9844`** retention | `0.3281` without sleep consolidation twins | Sleep-gated slow weights prevent waking plasticity washout (`+0.6563`). |
| Nonlinear logistic commons (`150` ticks, irreversible extinction) | **`100%` survival** (`25.07 / 30` biomass) | Greedy collapse at tick `23` (`3/3` extinct) | Rotational foraging emerges without resets or hardcoded conservation rules. |
| Held-out unseen `9×9` torus & `10×` sensor scale (frozen zero-shot) | **`+0.2479` to `+0.3163`** vs. newborn | Frozen newborn baseline | Egocentric Weber-normalized couplings transfer across unseen sizes and scales. |
| Adversarial semantic inversion (nutrient & hazard swapped) | **`-0.1875` frozen** $\to$ **`+0.2325` live** | Frozen newborn baseline | Prior habits hurt zero-shot until unbroken live plasticity re-adapts. |

Alongside the eight-regime benchmark suite, the package includes three diagnostic tools:
- A one-way-glass observatory that logs exact rational observables, modal depth, flush triggers, and watchdog flags without touching controller weights.
- Blind channel decomposition and causal replay that infer progress, exit, and aversive wires from unlabeled traces and check bit-exact SHA-256 replay.
- Three exact rational counterfactual probes testing wire-permutation symmetry, awake vs. sleep weight distillation, and all-blocked deadlock flushing.

---

## Quickstart

```bash
pip install "physis-lab>=0.1.4"
```

```python
import physis_lab

# 1. Fast (<10s) observatory, blind channel decomposition, causal replay & 3 rational probes
demo = physis_lab.run_all_fast_demos()
if not demo["all_passed"]:
    raise RuntimeError("Fast observatory demo suite failed")

# 2. Confirm all 7/7 planted-cheat self-tests fail closed (GPS leak, arbitrage, tampering, etc.)
self_test = physis_lab.run_planted_violation_self_tests()
if not self_test["self_test_passed"]:
    raise RuntimeError("Planted-violation refusal self-tests failed")

# 3. Run the 8-regime continuous-life developmental benchmark suite with SHA-256 receipts
bench = physis_lab.run_all_developmental_benchmarks()
if not (bench["all_regimes_passed"] and bench["receipt_integrity_verified"]):
    raise RuntimeError("Developmental benchmark suite failed")
print(f"Demos passed in {demo['elapsed_seconds']}s | Benchmarks: {bench['regimes_passed']}/{bench['regimes_total']}")
```

Run the fast observatory demo from the command line via `physis-lab demo`.

---

## Controls, Replay Guarantees, and Standalone Limits

The observatory logs exact rational traces, discovers quiet-progress, modal-exit, and aversive channels without reading the world's wire permutation, and confirms byte-for-byte identical SHA-256 replay with zero post-birth weight edits. All seven planted-cheat self-tests fail closed: global coordinate leaks, asymmetric valence arbitrage, awake passive healing, channel bias, illegal awake writes to slow weights or slow valence scale, and post-sealing receipt tampering.

Benchmark reports separate structural invariances, unbroken-life adaptation, and held-out generalization (including the `-0.1875` negative zero-shot boundary on inverted semantics). That four-layer split keeps mathematical symmetry checks distinct from empirical learning.

These standalone benchmarks cover compact reactive local-field tasks ($3\text{–}8$ unlabeled channels, $7\times 7$ to $9\times 9$ discrete tori, short `2`-tick memory delays, single-agent rotational commons) that run deterministically in seconds on CPU. They do not establish episodic spatial mapping, multi-step planning, multi-agent strategic commons governance, compositional language, vertebrate cortical parity, or any claim about sentience or consciousness. See [REFERENCE.md](REFERENCE.md) for all eight regime receipts, API signatures, and CLI recipes.

---

## Companion Tools in the Open Library

One-way trajectory readout, blind functional decomposition, and counterfactual ablation mirror the white-box measurement discipline used in `atlas-whitebox`, `theia`, and `theia-swarms`. Within the PHYSIS stack, `physis` certifies the dynamical laws, `physis-worlds` audits the physical environments, and `physis-lab` turns both into reproducible empirical experiments.

- Companion paper: Manuscript `P09` (*Developmental Physics and Embodied Systems*) in [open-library](https://github.com/OperatorPhoenix/open-library)
- Upstream foundations: [physis (`physis-dynamics`)](https://github.com/OperatorPhoenix/physis) · [physis-worlds](https://github.com/OperatorPhoenix/physis-worlds)
- Sister repositories: [theia](https://github.com/OperatorPhoenix/theia) · [theia-swarms](https://github.com/OperatorPhoenix/theia-swarms) · [atlas-whitebox](https://github.com/OperatorPhoenix/atlas-whitebox)
- Specification and license: [REFERENCE.md](REFERENCE.md) · `MITNC-1.1` (`LicenseRef-MITNC-1.1`; see `LICENSE` and `CITATION.cff`)

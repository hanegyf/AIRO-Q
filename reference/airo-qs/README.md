# AIRO-QS: span-program routing for hybrid quantum–classical materials simulation (research prototype)

AIRO-QS asks one narrow question: **given a material cut into small regions and a limited quantum budget, can a span-program routing rule decide which regions deserve the expensive high-fidelity calculation better than simpler rules?**
This repository contains the span program (with exhaustive tests), a leakage-free benchmark on a reduced materials model, machine-learning and routing baselines, a simulated quantum circuit and cost model, the experiments, figures and a report.

> **Result in one sentence.** The span-program router beats naive routers but **does not beat machine learning alone** on quantum cost at matched error, and the span program itself adds no accuracy (it computes the rule exactly). Details: `docs/BENCHMARK_REPORT.md`.

## What this is NOT showing

* **No quantum advantage.** For one region the quantum algorithm needs 14 queries against at most 6 classical reads; it needs M ≥ 6 regions to break even in the query model, and that model assumes coherent unit-cost reading of bits that classical computation produces.
* **No wall-clock saving, no hardware run, no result about real alloys, no industrial deployment.** Costs are modelled from stated assumptions.
* **No database structures.** Materials Project / JARVIS / OQMD were unreachable from the build sandbox; structures are generated from crystal prototypes. A CIF/POSCAR loader exists but was not exercised on database files.
* **A reduced model.** Regions are 3–6-atom fragments of a one-orbital-per-atom Hubbard-type model with assumed parameters; "ground truth" is exact diagonalisation of that model.

## Pipeline

structure → regions (disjoint atom fragments) → cheap classical pass (geometry, one-body descriptors, UHF mean-field) → ML probability and uncertainty (random forest) → **span-program router** (six threshold bits, `f = I ∨ P ∨ (C ∧ (S ∨ D ∨ U))`) → quantum solver or classical solver → combine energies. An optional resource-aware layer adds a knapsack with qubit, depth and budget limits. See `figures/default/fig1_architecture.png`.

## Quick start

```bash
pip install -r requirements.txt && pip install -e . --no-deps
python -m pytest -q                 # unit tests (span program, quantum circuits, data, routing, simulation)
bash run_all.sh --quick             # tests + span-program and quantum-circuit checks (~10 min)
bash run_all.sh                     # everything: dataset, solver calibration, 5-seed experiments, figures (~2–3 h on 2 cores, resumable)
python experiments/summarize_results.py   # tables + mechanical hypothesis verdicts
python experiments/make_figures.py        # figures 1–8 (+ CSV twins)
python experiments/make_notebooks.py      # execute notebooks 1–3
```

Seeds: `seed: 20261007` in `configs/default.yaml` (ML seeds 20261007–20261011). Every stage caches and resumes.

## Repository layout

```
configs/default.yaml           all parameters (data, model, cost model, experiments)
src/airo_qs/
  span_program/                core.py (program, acceptance, witnesses), formula.py (AND/OR composition), routing_function.py (f),
                               adversary.py (SDP bound), weights.py, threshold.py, classical.py (decision tree depth etc.)
  quantum/                     walk.py (QPE walk circuit), resources.py, hva.py (VQE solver), hw_model.py, noise_model.py
  data/                        structures.py, fragments.py, dataset.py (leakage-free splits), elements.py
  simulation/                  model.py (Hamiltonian), mean_field.py (UHF), exact.py (ED)
  features/ models/            descriptors, random-forest model with calibrated probability and uncertainty
  routing/                     routers.py (Boolean routers), resource_aware.py (knapsack)
  evaluation/                  protocol.py (fair tuning/evaluation protocol), metrics.py
experiments/                   build_dataset, calibrate_quantum, fit_hw_model, quantum_queries, quantum_crossover,
                               run_experiments, summarize_results, make_figures, make_notebooks
tests/                         span-program, quantum, data, routing, simulation tests
docs/                          DESIGN.md (design, hypotheses, deviations), MATH_SPEC.md (exact formulation), BENCHMARK_REPORT.md
notebooks/                     01 span program, 02 benchmark and routing, 03 quantum circuits (executed)
results/default/               result files, tables/ (one CSV per report table), hypothesis_verdicts.json
figures/default/               fig1–fig8 (+ fig3b)
```

## The span program in five lines

Target `t = (1,0)`; vectors (columns) `A = [[1,1,½,½,½,½],[0,0,½,−½,−½,−½]]` tagged with the bits `I,P,C,S,D,U`; accept iff `t` lies in the span of the columns whose bit is 1.
Positive witness: coefficients `w` with `A_x w = t`. Negative witness: `ω` with `ω A_x = 0`, `ω t = 1`. Witness size `W = √(W₊W₋)`: `√10` unweighted, `√6` after weight optimisation, equal to the general adversary bound (SDP), which equals quantum query complexity up to constants.
Verified against an independent implementation on all 64 inputs and 205,608 dataset rows. Full derivation: `docs/MATH_SPEC.md`.

## Expected outputs

`results/default/` (CSV/JSON per experiment), `results/default/tables/` (report tables), `results/default/hypothesis_verdicts.json`, `figures/default/*.png`, executed notebooks in `notebooks/`.
Headline numbers (test data, 5 seeds): classical-only error 0.0541 model-eV/atom; at matched error 0.010, quantum cost as a share of routing every region: D (AIRO-QS) 0.571, ML-only 0.581, ML-only with UHF output 0.566, best single descriptor 0.589, D without ML 0.634, D resource-aware 0.537, oracle 0.517.

## Status of each component

| Component | Status |
|---|---|
| Span program, witnesses, adversary SDP, tests | implemented, verified |
| QPE walk circuit for `f` (Qiskit) | implemented, simulated (noiseless) |
| Efficient reflection for large formulas; finding all critical regions | theory only |
| VQE fragment solver | implemented, simulated (calibration sample) |
| Quantum cost model | assumptions (documented) |
| Hardware | not run |

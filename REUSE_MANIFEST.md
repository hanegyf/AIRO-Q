# Reuse manifest for reference/airo-qs

`reference/` is read-only (enforced by .claude/settings.json; verify it works in your Claude Code version with one test edit). To reuse a module, copy it into `src/` and change the copy. Keep the original so results stay comparable.

## REUSE AS-IS (copy into src/ unchanged; its tests pass in the reference tree)
- `span_program/` (core, formula, routing_function, threshold, weights, classical): span-program object, construction from formulas, exact acceptance checks.
- `simulation/` (model, mean_field, exact): the Hamiltonian, UHF, exact diagonalisation. Only needed to build a fresh held-out dataset.
- `data/` (structures, elements, fragments, dataset) and `experiments/build_dataset.py`: needed to build the fresh held-out dataset with a new seed. `data/elements.py` needs ase (mendeleev optional).
- `features/descriptors.py`, `models/ml.py`: feature lists and the random-forest criticality model.
- `evaluation/` (protocol, metrics): the fair-comparison protocol, cluster bootstrap, matched-error interpolation. Extend, do not weaken.
- `routing/routers.py`, `routing/resource_aware.py`: signals, Boolean-router tuner, knapsack.
- `config.py`, `configs/default.yaml`: copy the config and change the seed for the held-out set.
- Tests under `tests/` except `test_quantum.py`.

## REFERENCE ONLY (read, do not depend on)
- `quantum/` (HVA/VQE, noise model, hardware regression, QPE walk circuit): the quantum side is a cost model plus circuit studies. Needs qiskit. Not needed for the routing goal; the walk circuit is only relevant if the quantum-evaluation of f is revisited.
- `experiments/run_experiments.py`: shows how stages, caching and bootstrap are assembled; adapt rather than import.
- `results/default/*`: the previous numbers. Read for comparison, never edit. `coarse_grid_run/` is the pre-refinement run.
- `data/processed/dataset_default.csv.gz`: the DEVELOPMENT dataset (burned for testing, see GOAL.md). Use its train and val rows for development; do not use its test rows for the final claim.

## DROP (not copied)
Figures, notebooks, the 2025 demo (`demo/`, its hard-coded performance claims), `.venv`, tarballs, caches.

#!/usr/bin/env bash
# One-command reproduction of every number, table and figure in docs/BENCHMARK_REPORT.md.
#   bash run_all.sh            full run  (about 2-3 hours on 2 CPU cores; every stage is resumable)
#   bash run_all.sh --quick    tests + span-program / quantum-circuit checks only (about 10 minutes, needs no dataset)
# Outputs: results/default/*.csv|json, results/default/tables/, figures/default/*.png, notebooks/*.ipynb
set -euo pipefail
cd "$(dirname "$0")"
CFG=${CFG:-configs/default.yaml}
PY=${PY:-python3}
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1

echo "== 1/11 unit tests";                      $PY -m pytest -q
echo "== 2/11 quantum query study (QPE walk circuit, SDP bound, OR_M o f crossover)"
$PY experiments/quantum_queries.py --config "$CFG"
( cd experiments && $PY quantum_crossover.py )        # reads configs/default.yaml relative to the repo root; run from experiments/ for the sibling import
if [[ "${1:-}" == "--quick" ]]; then echo "quick run done"; exit 0; fi

echo "== 3/11 dataset (structures -> fragments -> UHF + exact diagonalisation)"; $PY experiments/build_dataset.py --config "$CFG"
echo "== 4/11 quantum-solver calibration (UHF-initialised HVA/VQE, circuit resources)"; $PY experiments/calibrate_quantum.py --config "$CFG"
echo "== 5/11 hardware cost regression";         $PY experiments/fit_hw_model.py --config "$CFG"
echo "== 6/11 Experiment 1: routing correctness (span program vs independent Boolean code)"; $PY experiments/run_experiments.py --config "$CFG" --only exp1
echo "== 7/11 ML + routers, Experiments 2-4 + ablation (5 seeds)"; $PY experiments/run_experiments.py --config "$CFG" --only main
echo "== 8/11 Experiments 5-6 (generalisation, robustness, hardware, noise)"; $PY experiments/run_experiments.py --config "$CFG" --only loso,shift,robust,hardware
echo "== 9/11 tables and hypothesis verdicts";   $PY experiments/summarize_results.py --config "$CFG"
echo "== 10/11 figures";                         $PY experiments/make_figures.py --config "$CFG"
echo "== 11/11 notebooks";                       $PY experiments/make_notebooks.py
echo "done: see results/default, figures/default, notebooks"

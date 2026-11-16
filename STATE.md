# State

Updated 2026-11-15. v2 is closed (negative result, docs/FINAL_REPORT.md, DECISIONS.md D1 to D15). v3 wave 0 (planning) is written and waits for the user's approval. No worker or job is running. For v3 read spec/GOAL_V3.md for spec/GOAL.md and spec/ACCEPTANCE_V3.md for spec/ACCEPTANCE.md.

## Done
- Wave 0: planning files approved by the user 2026-11-15 (sweep for business parameters); D16, D17.
- Wave 1: src/airoq/bits/ anderson.py (T), mp2.py (M), uhfmult.py (G), vqe1.py (V), signals.py: Qwen. conformal.py (K): Qwen, alpha fix by Sonnet after two Qwen failures. experiments/augment.py: Sonnet after two Qwen failures. hva_np.py: copy of reference code. Review: APPROVE (D18).

## Status (2026-11-16, late morning): waves 2 and 3 code merged, development run in progress
- User permissions for the unattended run: DECISIONS.md D19 (all waves, held-out builds after the freeze, local commits only because the push needs a passphrase).
- Data: dataset_default_aug.csv.gz (J1 + J2 columns), dataset_v3_devL_aug.csv.gz (Dev-L, 7 to 8 atoms). Held-out configs written, NOT built: configs/v3_ho_core.yaml, configs/v3_ho_L.yaml.
- Code merged. Qwen: spv3/formula.py, spv3/lazy.py, evalx3/plus.py, evalx3/prep.py, evalx3/routers.py, evalx3/cells_mod.py, evalx3/cells_hw.py, evalx3/leakage.py. Sonnet (each after two Qwen failures): spv3/tune.py, evalx3/cells_core.py, evalx3/stats_points.py, evalx3/stats_area.py, evalx3/area_eval.py, evalx3/run_cell.py, experiments/run_v3.py. Orchestrator: configs, copies of reference hw_model.py and noise_model.py.
- Running: development run `python -m airoq.experiments.run_v3 --dev data/processed/dataset_default_aug.csv.gz --test-large data/processed/dataset_v3_devL_aug.csv.gz --out results/v3/dev --jobs 18` (about 250 cell-seed files in results/v3/dev; rerunning the command skips finished files). Qwen task v3-report (experiments/report_v3.py): gate with `scripts/gate.sh v3-report 1 src/airoq/experiments/report_v3.py tests/test_v3_report.py`.

## Next
1. Report: `python -m airoq.experiments.report_v3 --dir results/v3/dev --mode select --champions results/v3/champions.json`, then `--mode final` on the development files for the development expectation.
2. Wave review by opus-reviewer of the wave 2 and 3 files.
3. Freeze entry in DECISIONS.md (champions, suite, commit, development expectation), then build HO-core (seed 20261201, with layers 1 and 3) and HO-L (seed 20261202), run the leakage audit, evaluate once with `--only` champions and `--keep`, write the reports.
4. Not built: S10 (coupled regions), areas R and Q, F10, F12, CA-PSF, the appendix C statistics beyond cost at matched error. Decide per item: build before the freeze or record as DROPPED with the reason.

## One-seed development smoke result (S1, seed 20261007, not a claim)
Oracle .634 .517 .342 .208; CA5H+ .637 .520 .346 .211; best hybrid about .638 .520 .346 .211; CA5H .640 .524 .349 .215; F1 .641 .526 .349 .216; physics-only F14 .656 .542 .362 .224; CU3 .656 .550 .381 .242.

## Risks
- T coverage may be near zero; V's charge is close to a full solve; S10 may reduce to S1 (5% drop rule); S9 depends on the VQE job time.
- v2 evidence (D7) says ML with the same bits and feedback matches the span program in-distribution, so wins are only plausible in S2-low, S3 to S6, S15, X, R and Q.

## Qwen lessons (unchanged)
- About half of single-file tasks pass; tasks above about 80 lines or needing a second file read fail; forbid scratch files and stray copies in the spec; merge only on status pass; scripts/gate.sh for new files, scripts/gate_edit.sh for edits.
- Untracked on disk from v2: results/dev_eval, results/dev_eval2, results/heldout_eval, .claude/worktrees (not touched).

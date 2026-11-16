# State

Updated 2026-11-15. v2 is closed (negative result, docs/FINAL_REPORT.md, DECISIONS.md D1 to D15). v3 wave 0 (planning) is written and waits for the user's approval. No worker or job is running. For v3 read spec/GOAL_V3.md for spec/GOAL.md and spec/ACCEPTANCE_V3.md for spec/ACCEPTANCE.md.

## Done
- Wave 0: planning files approved by the user 2026-11-15 (sweep for business parameters); D16, D17.
- Wave 1: src/airoq/bits/ anderson.py (T), mp2.py (M), uhfmult.py (G), vqe1.py (V), signals.py: Qwen. conformal.py (K): Qwen, alpha fix by Sonnet after two Qwen failures. experiments/augment.py: Sonnet after two Qwen failures. hva_np.py: copy of reference code. Review: APPROVE (D18).

## Stopped mid wave 2 (2026-11-16, usage limit reached)
- User permissions for the unattended run: DECISIONS.md D19 (all waves, held-out builds after the freeze, local commits only because the push needs a passphrase).
- J1 done and committed: data/processed/dataset_default_aug.csv.gz. Findings in D20 (T valid but loose, V dropped, M strongest new signal).
- Merged in wave 2 (Qwen): src/airoq/spv3/formula.py, lazy.py. Committed by the orchestrator: configs/v3.yaml, configs/v3_candidates.yaml, configs/v3_hw_fit.json, src/airoq/hw/ (copies of reference hw_model.py and noise_model.py).
- Running when the session stopped: Qwen attempt 2 of v2-tune (spv3/tune.py) and v2-plus (evalx3/plus.py), with gate.sh after them: check `git log` and .orchestration/results/v2-tune-a2.result.json, v2-plus-a2.result.json; a second failure goes to sonnet-implementer with ESCALATION.
- Running when the session stopped: job J2 (three-layer VQE energies, 16 processes), output in the session scratch folder as dev_l3.csv.gz. If that file is gone, rerun: `python -m airoq.experiments.augment --config configs/default.yaml --data data/processed/dataset_default.csv.gz --out <file> --jobs 16 --layers 3`, then copy columns v_gain3 and v_nfev3 into dataset_default_aug.csv.gz (join on mat_id, frag_id).
- Specs and failing tests committed, not yet dispatched: v2-prep (evalx3/prep.py), v2-routers (evalx3/routers.py), v3-cells-core (evalx3/cells_core.py).

## Next
1. Gate tune and plus; dispatch prep, then routers and cells-core.
2. Still to specify: evalx3/cells_mod.py (S7, S8, S9, S11 to S14, X: frame changes, offsets, eps grids; design notes below), evalx3/run_cell.py (one cell and seed: prepare3, run_routers, CA4 knapsack, sums per base structure and per block of 50 stream materials), evalx3/stats.py (point metrics, ML* choice, 10,000-replicate paired bootstrap, Holm), reports, S10 generator, S16 audit, F10, F12, CA-PSF.
3. Development runs for all areas, champion selection, freeze entry in DECISIONS.md, held-out builds (seeds 20261201 to 20261203), one evaluation, reports, reviews.

## Design notes for the unwritten modules
- S9: E_c is replaced by the gain E_c - residual, residual from `quantum_region_error` with recovered = v_gain3 / E_c per region; offset = residual sum per atom; targets 0.60, 0.70, 0.85 of the original all-classical error. S14: E_c set to 0 on infeasible regions, offset = their error. S13: test cost = shots_per_eval x depth from `attach_hw_columns`.
- Cells with an offset or relative targets tune on eps values that are fractions (REL_EPS) of the validation all-classical error, in addition to the absolute grid.
- Area X: one priced read (the UHF run), D20. Feedback versions are not run when prices are set.

## Risks
- T coverage may be near zero; V's charge is close to a full solve; S10 may reduce to S1 (5% drop rule); S9 depends on the VQE job time.
- v2 evidence (D7) says ML with the same bits and feedback matches the span program in-distribution, so wins are only plausible in S2-low, S3 to S6, S15, X, R and Q.

## Qwen lessons (unchanged)
- About half of single-file tasks pass; tasks above about 80 lines or needing a second file read fail; forbid scratch files and stray copies in the spec; merge only on status pass; scripts/gate.sh for new files, scripts/gate_edit.sh for edits.
- Untracked on disk from v2: results/dev_eval, results/dev_eval2, results/heldout_eval, .claude/worktrees (not touched).

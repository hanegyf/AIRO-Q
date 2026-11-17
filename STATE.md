# State

Updated 2026-11-15. v2 is closed (negative result, docs/FINAL_REPORT.md, DECISIONS.md D1 to D15). v3 wave 0 (planning) is written and waits for the user's approval. No worker or job is running. For v3 read spec/GOAL_V3.md for spec/GOAL.md and spec/ACCEPTANCE_V3.md for spec/ACCEPTANCE.md.

## Done
- Wave 0: planning files approved by the user 2026-11-15 (sweep for business parameters); D16, D17.
- Wave 1: src/airoq/bits/ anderson.py (T), mp2.py (M), uhfmult.py (G), vqe1.py (V), signals.py: Qwen. conformal.py (K): Qwen, alpha fix by Sonnet after two Qwen failures. experiments/augment.py: Sonnet after two Qwen failures. hva_np.py: copy of reference code. Review: APPROVE (D18).

## Status (2026-11-16 evening): two reviews done, second fix set in progress, NO freeze yet
- Development run 2 (after the D21 fixes): results/v3/dev (250 files), results/v3/dev_report.md, results/v3/champions_dev.json. No win in any area (D22).
- Reviews: wave 1 APPROVE (D18); waves 2-3 REQUEST_CHANGES (D21), fixed; re-review REQUEST_CHANGES (D22), fixes in progress.
- Merged from the second fix set: f13 run_v3 (Qwen). In progress: f15 report suite check (Sonnet), f14 audit driver (Qwen attempt 2), scorecard_v3.py per .orchestration/specs/v3-scorecard2.md (Sonnet).
- Sonnet commits arrive on worktree branches and are cherry-picked onto main. Stray worker edits in the main tree are discarded with `git checkout -- <file>`.
- Dispatch helper for Qwen edit tasks: scratchpad batch.sh (attempt number, then "task file test" triples). Do not use zsh word splitting for this.

## Next
1. Land f14, f15, scorecard; run the fast tests; third review (must be APPROVE before the freeze).
2. Freeze entry in DECISIONS.md: commit hash, champions (copy results/v3/champions_dev.json to results/v3/champions.json), suite, grids, seeds, development expectation (D22 table).
3. Held-out builds: `scripts/build_dataset.py --config configs/v3_ho_core.yaml --jobs 20`, augment with `--layers 1 3`; the same for configs/v3_ho_L.yaml with `--layers 1`. Then audit_v3, then one run: `run_v3 --dev data/processed/dataset_default_aug.csv.gz --test <ho core aug> --test-large <ho L aug> --out results/v3/heldout --only <all champion names without -F> --jobs 18`, then report_v3 --mode final with results/v3/champions.json, then scorecard_v3.
4. docs/FINAL_REPORT_V3.md, docs/BUSINESS_SCORECARD_V3.md, final review, scripts/report.py.

## Risks
- T coverage may be near zero; V's charge is close to a full solve; S10 may reduce to S1 (5% drop rule); S9 depends on the VQE job time.
- v2 evidence (D7) says ML with the same bits and feedback matches the span program in-distribution, so wins are only plausible in S2-low, S3 to S6, S15, X, R and Q.

## Qwen lessons (unchanged)
- About half of single-file tasks pass; tasks above about 80 lines or needing a second file read fail; forbid scratch files and stray copies in the spec; merge only on status pass; scripts/gate.sh for new files, scripts/gate_edit.sh for edits.
- Untracked on disk from v2: results/dev_eval, results/dev_eval2, results/heldout_eval, .claude/worktrees (not touched).

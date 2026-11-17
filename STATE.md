# State

Updated 2026-11-15. v2 is closed (negative result, docs/FINAL_REPORT.md, DECISIONS.md D1 to D15). v3 wave 0 (planning) is written and waits for the user's approval. No worker or job is running. For v3 read spec/GOAL_V3.md for spec/GOAL.md and spec/ACCEPTANCE_V3.md for spec/ACCEPTANCE.md.

## Done
- Wave 0: planning files approved by the user 2026-11-15 (sweep for business parameters); D16, D17.
- Wave 1: src/airoq/bits/ anderson.py (T), mp2.py (M), uhfmult.py (G), vqe1.py (V), signals.py: Qwen. conformal.py (K): Qwen, alpha fix by Sonnet after two Qwen failures. experiments/augment.py: Sonnet after two Qwen failures. hva_np.py: copy of reference code. Review: APPROVE (D18).

## Status (2026-11-16 night): FROZEN (commit 5c37d38, DECISIONS.md "FREEZE v3"); held-out builds running
- Development run 3: results/v3/dev, results/v3/dev_report.md. No win in any area (D24). Fourth review APPROVE (D24).
- Champions: results/v3/champions.json. Nothing under src, configs, scripts or tests may change any more.
- Held-out: HO-core (seed 20261201) and HO-L (seed 20261202) build, augmentation and audit (results/v3/audit_heldout.json) run in one background job.

## Next
1. Read the audit: shared structures > 0 stops everything. Near-duplicates only: also evaluate the files in data/processed/dedup into results/v3/heldout_dedup.
2. One run: `run_v3 --dev data/processed/dataset_default_aug.csv.gz --test data/processed/dataset_v3_ho_core_aug.csv.gz --test-large data/processed/dataset_v3_ho_L_aug.csv.gz --out results/v3/heldout --only F11 H11 H4 F3a F6k2 H15 F4 F13 H13 --jobs 20`, then `report_v3 --dir results/v3/heldout --mode final --champions results/v3/champions.json`, then `scorecard_v3`.
3. docs/FINAL_REPORT_V3.md, docs/BUSINESS_SCORECARD_V3.md, final review (second APPROVE in a row), scripts/report.py.

## Risks
- T coverage may be near zero; V's charge is close to a full solve; S10 may reduce to S1 (5% drop rule); S9 depends on the VQE job time.
- v2 evidence (D7) says ML with the same bits and feedback matches the span program in-distribution, so wins are only plausible in S2-low, S3 to S6, S15, X, R and Q.

## Qwen lessons (unchanged)
- About half of single-file tasks pass; tasks above about 80 lines or needing a second file read fail; forbid scratch files and stray copies in the spec; merge only on status pass; scripts/gate.sh for new files, scripts/gate_edit.sh for edits.
- Untracked on disk from v2: results/dev_eval, results/dev_eval2, results/heldout_eval, .claude/worktrees (not touched).

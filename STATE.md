# State

Updated 2026-11-15. v2 is closed (negative result, docs/FINAL_REPORT.md, DECISIONS.md D1 to D15). v3 wave 0 (planning) is written and waits for the user's approval. No worker or job is running. For v3 read spec/GOAL_V3.md for spec/GOAL.md and spec/ACCEPTANCE_V3.md for spec/ACCEPTANCE.md.

## Done
- Wave 0: planning files approved by the user 2026-11-15 (sweep for business parameters); D16, D17.
- Wave 1: src/airoq/bits/ anderson.py (T), mp2.py (M), uhfmult.py (G), vqe1.py (V), signals.py: Qwen. conformal.py (K): Qwen, alpha fix by Sonnet after two Qwen failures. experiments/augment.py: Sonnet after two Qwen failures. hva_np.py: copy of reference code. Review: APPROVE (D18).

## Status (2026-11-17): held-out evaluation DONE, final review running
- Held-out run (commit 2b43623, code identical to freeze 5c37d38): results/v3/heldout, results/v3/final_report.*, results/v3/scorecard.*, results/v3/pareto.svg. Audit PASS (results/v3/audit_heldout.json).
- Outcome: documented negative result. No WIN in any area; Holm family empty. SP champions LOSS everywhere non-void; hybrids LOSS or TIE (TIE in S5, S6, S15); S9 VOID; S10 DROPPED.
- docs/FINAL_REPORT_V3.md and docs/BUSINESS_SCORECARD_V3.md written (commit 6f6ecb0).

## Next
1. Final opus-reviewer review of the held-out procedure and both documents. The stop rule needs APPROVE twice in a row; D24 was APPROVE. Fix documents only; nothing under src, configs, scripts or tests changes.
2. D25 entry, scripts/report.py, final status.

## Risks
- T coverage may be near zero; V's charge is close to a full solve; S10 may reduce to S1 (5% drop rule); S9 depends on the VQE job time.
- v2 evidence (D7) says ML with the same bits and feedback matches the span program in-distribution, so wins are only plausible in S2-low, S3 to S6, S15, X, R and Q.

## Qwen lessons (unchanged)
- About half of single-file tasks pass; tasks above about 80 lines or needing a second file read fail; forbid scratch files and stray copies in the spec; merge only on status pass; scripts/gate.sh for new files, scripts/gate_edit.sh for edits.
- Untracked on disk from v2: results/dev_eval, results/dev_eval2, results/heldout_eval, .claude/worktrees (not touched).

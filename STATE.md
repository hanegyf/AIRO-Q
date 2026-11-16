# State

Updated 2026-11-15. v2 is closed (negative result, docs/FINAL_REPORT.md, DECISIONS.md D1 to D15). v3 wave 0 (planning) is written and waits for the user's approval. No worker or job is running. For v3 read spec/GOAL_V3.md for spec/GOAL.md and spec/ACCEPTANCE_V3.md for spec/ACCEPTANCE.md.

## Done
- spec/V3_CANDIDATES.md, spec/GOAL_V3.md, spec/ACCEPTANCE_V3.md, spec/FEASIBILITY_V3.md, DECISIONS.md D16 (author: none).

## Waiting on the user
- Approval of spec/ACCEPTANCE_V3.md (areas, points, win rule, seeds, added areas X, R, Q and S2-low).
- Business parameters: price per circuit execution, CPU cost per core-hour, penalty per target miss (default: sweeps).
- Approval of a timing pilot (under 2 minutes) before the first build.

## Next wave (W1, only after approval)
- One Qwen task per bit module: T (Anderson bound), V (numpy HVA L = 1), M (MP2-type), G (UHF multiplicity), K (split conformal), each with a brute-force or ED test; certificate bits tested for zero violations on all development rows.
- Then ask for job J1 (augmentation of the development set).

## Risks
- T coverage may be near zero; V's charge is close to a full solve; S10 may reduce to S1 (5% drop rule); S9 depends on the VQE job time.
- v2 evidence (D7) says ML with the same bits and feedback matches the span program in-distribution, so wins are only plausible in S2-low, S3 to S6, S15, X, R and Q.

## Qwen lessons (unchanged)
- About half of single-file tasks pass; tasks above about 80 lines or needing a second file read fail; forbid scratch files and stray copies in the spec; merge only on status pass; scripts/gate.sh for new files, scripts/gate_edit.sh for edits.
- Untracked on disk from v2: results/dev_eval, results/dev_eval2, results/heldout_eval, .claude/worktrees (not touched).

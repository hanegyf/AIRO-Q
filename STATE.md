# State

Updated 2026-11-18. v1 to v3 are closed negative results (docs/FINAL_REPORT_V3.md, D25). v4 runs under the launch prompt: read spec/GOAL_V4.md for spec/GOAL.md and spec/ACCEPTANCE_V4.md for spec/ACCEPTANCE.md.

## Done
- v4 wave 0 (planning only): spec/V4_CANDIDATES.md, spec/GOAL_V4.md, spec/ACCEPTANCE_V4.md, spec/FEASIBILITY_V4.md, D26. Author: none (orchestrator).

## Status (2026-11-18, W1 done, W2/W3 in progress; power-limited, user asked to keep the load low)
- Viability verdicts (D29, D34, D35, D38, D39):
  - PASS: O4 (coupling share 0.734), O6 (Krylov certificate: 21.3% of critical regions, 0 violations), O9 (tiers), O7 (provisional: 186-region partial sample, coverage 83%, 0 violations).
  - DROP: O1 (+0.95% vs CA6+), O3, O5, O11 (ΔI < 0.10), O8 (D39).
  - Pending: O2 (results/v4/o2_dev running, 1 process), O10.
- Development numbers (no held-out data exists):
  - T1: best SP F11 +1.26% vs CA5H+4 (the strongest ML).
  - T3: verifiability price +4.24% (threshold 1.5%).
  - T5: O4 routers +6.7% to +8.9% vs CA-NB4 (4 seeds; seed 5 running).
- O7 sample: stopped at 186/999 rows (data/v4/sdp_sample_dev.csv); resume with `PYTHONPATH=src python scripts/v4_sdp_sample.py --max-workers 12 --max-big 12 --reserve-gb 20` (block solver, D37). The full Dev-core pass (about 4 to 5 h) needs the user's go-ahead.
- Merged code authors: see D27 to D39 and the commit messages (Qwen or Sonnet; orchestrator = none).

## Next
1. When O2 finishes: O2 gate (λ = 0 within 0.5% of CA6+), and the λ sweep W against cost for T2.
2. Specs: T2 point rule and query counts (ML-k path, ML-tree-b Adv±, SP W(P)); the O10 gate (permutation importance of ML*); the T4 priced harness (O6 must-route certificate plus O7 safe-skip plus phase-estimation probe, against CA-ACQ4 / CA-ALL4 with the same prices).
3. W4: champion selection on development data and FREEZE v4 (DECISIONS.md), then W5 held-out builds (J5, J6), approved in D27 but heavy on power: confirm timing with the user.

## Risks
- Small ΔI (CA5H+ already reads M and the UHF quantities); O7 speed; O4 coupling share; T4 collapsing to T1 (cheap classical tiers); ML-tree-b matching the query counts in T2.

## Qwen lessons (unchanged)
- About half of single-file tasks pass first time. Tasks above about 80 lines, or needing a second file read, fail. Forbid scratch files. Merge only on status pass, with scripts/gate.sh for new files and scripts/gate_edit.sh for edits.

## Crash and battery recovery (00:13 Nov 19)

scripts/v4_guard.sh runs in the background: it commits a checkpoint every 30 min and, below 20% battery, checkpoints, stops all jobs and checkpoints again. The latest state and the exact resume commands are in results/v4/CHECKPOINT.md. Resume granularity: O7 per region, J1 per chunk, O2/T2/T1/T5 per seed, Qwen tasks per task (rerun with the same QWEN_ATTEMPT).

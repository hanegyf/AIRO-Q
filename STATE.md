# State

Updated 2026-11-19 05:00 EST. v1 to v3 are closed negative results (docs/FINAL_REPORT_V3.md, D25). v4 runs under the launch prompt: read spec/GOAL_V4.md for spec/GOAL.md and spec/ACCEPTANCE_V4.md for spec/ACCEPTANCE.md. Decisions D26 to D47 in DECISIONS.md.

## Done
- W0 planning (D26). W1 viability and W2 oracle/SP modules merged (see DECISIONS D27 to D41).
- Gates. PASS: O4 (coupling share 0.734), O6 (Krylov, 21.3% of critical, 0 violations), O7 (all 15,816 Dev-core rows: 78.6% of non-critical, 0 violations, D47), O9 (tiers), O10 (k = 31 inputs, D46). DROP: O1, O3, O5, O8, O11. O2: provisional FAIL on 2 seeds (+1.12% vs CA6+ at best, D45), 3 seeds running.
- Dev numbers: T1 best Boolean SP F11 +1.26% vs CA5H+4 (D35); T3 π = +4.24% (NOT SUPPORTED expected); T5 O4-cl +6.72% vs CA-NB4 (LOSS expected); T2: O2 candidates read the ML score r, so their count includes every model input (D45); T2 SP candidates without score bits are V1 to V4.
- W3 harness merged: agg4 (Qwen), return_z in t1_dev/t5_dev (Sonnet, after 2 Qwen timeouts), t4/charges (Qwen), v4/verdict4 (Qwen, a2), ml4 feats4 (Qwen, a1r after an orchestrator test fix), t4/acq4 (Qwen).
- Data: data/v4/sdp_dev_full.csv (e_sdp, all Dev-core rows), results/v4/t1_dev, t5_dev, t2_dev (5 seeds each), o2_dev (2 of 5).

## Running (05:00)
- Qwen v4w3-t4dev (T4 dev runner, src/airoq/experiments/t4_dev.py; QWEN_TIMEOUT=5400).
- O2 seeds 20261009, 20261010, 20261011, one process each (results/v4/o2_dev/seed_*.json; logs results/v4/o2_dev_<seed>.log).
- scripts/v4_guard.sh: checkpoint commit every 30 min; below 20% battery it checkpoints, stops all jobs, checkpoints again. Resume commands: results/v4/CHECKPOINT.md.

## Next
1. Gate t4dev; run the T4 dev job (5 seeds; data needs e_sdp merged, done in its main()).
2. O2 final verdict on 5 seeds; T2 dev table with V1 to V4 as SP candidates (W(P) of physics-only programs) against ML-k and ML-tree-b; O10 recheck against the T2 champion's W(P).
3. W4: champion per test by the section 3 rule on dev, a held-out driver (run_seed with return_z on HO4 data, agg4.to_result, verdict4, Holm), then FREEZE v4 (record in DECISIONS before any held-out row).
4. W5: ask before J5 (HO4-core build + augmentation + SDP, seed 20261301; SDP about 3.5 h at 17 workers) and J6 (HO4-C, seed 20261302). Then one evaluation, reports, opus-reviewer.

## Risks
- T4 may collapse to T1 (classical tiers cost about 1e-12 of a solve); T2 likely LOSS or TIE once score bits are counted; the HO4-core SDP pass is long.
- Qwen workers under full CPU load time out at 3000 s and often also write their file into the main tree: move the stray copy to the scratchpad (never merge it) and gate only the worktree.

## Qwen lessons
- About half of single-file tasks pass first time. Tasks above about 80 lines, or needing a second file read, fail. Forbid scratch files. Merge only on status pass, with scripts/gate.sh for new files and scripts/gate_edit.sh for edits.

## Crash and battery recovery
scripts/v4_guard.sh runs in the background (see Running). Resume granularity: O7 per region, J1 per chunk, O2/T2/T1/T5/T4 per seed, Qwen tasks per task (rerun with the same QWEN_ATTEMPT). Latest state and exact commands: results/v4/CHECKPOINT.md.

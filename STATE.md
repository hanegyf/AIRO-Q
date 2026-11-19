# State

Updated 2026-11-19 05:00 EST. v1 to v3 are closed negative results (docs/FINAL_REPORT_V3.md, D25). v4 runs under the launch prompt: read spec/GOAL_V4.md for spec/GOAL.md and spec/ACCEPTANCE_V4.md for spec/ACCEPTANCE.md. Decisions D26 to D47 in DECISIONS.md.

## Done
- W0 planning (D26). W1 viability and W2 oracle/SP modules merged (see DECISIONS D27 to D41).
- Gates. PASS: O4 (coupling share 0.734), O6 (Krylov, 21.3% of critical, 0 violations), O7 (all 15,816 Dev-core rows: 78.6% of non-critical, 0 violations, D47), O9 (tiers), O10 (k = 31 inputs, D46). DROP: O1, O2 (+1.09% vs CA6+ at best, 5 seeds, D50), O3, O5, O8, O11.
- Dev numbers: T1 best Boolean SP F11 +1.26% vs CA5H+4 (D35); T3 π = +4.24% (NOT SUPPORTED expected); T5 O4-cl +6.72% vs CA-NB4 (LOSS expected); T2: O2 candidates read the ML score r, so their count includes every model input (D45); T2 SP candidates without score bits are V1 to V4.
- W3 harness merged: agg4 (Qwen), return_z in t1_dev/t5_dev (Sonnet, after 2 Qwen timeouts), t4/charges (Qwen), v4/verdict4 (Qwen, a2), ml4 feats4 (Qwen, a1r after an orchestrator test fix), t4/acq4 (Qwen).
- Data: data/v4/sdp_dev_full.csv (e_sdp, all Dev-core rows), results/v4/t1_dev, t5_dev, t2_dev (rerun, D48), t2_dev_prim (first run), t4_dev, o2_dev (5 seeds each).

## Checkpoint 07:05 Nov 19 (laptop unplugged at 07:30; nothing is running)
- All dev jobs finished and are committed: O2 (5 seeds, DROP), T2 rerun (5 seeds), T4 (5 seeds), O7 full pass, O10. No job is half-done, so nothing needs resuming.
- Dev summary (D50): T1 TIE/LOSS expected (F11 +1.26%); T2 dev champion V2 wins 3 of 4 points by point estimate (query model only); T3 π = +4.24% (NOT SUPPORTED expected); T4 T4b +1.56% vs CA-ACQ4; T5 O4-cl +6.72% vs CA-NB4.

## Next (resume here)
1. Escalate v4w3-t4load to sonnet-implementer (prompt line "ESCALATION: v4w3-t4load"; results v4w3-t4load-a1 and -a2 are scope violations; spec .orchestration/specs/v4w3-t4load.md, test tests/test_v4_t4_load.py). Cherry-pick its commit.
2. T2 dev bootstrap: a T2 dev job that stores decisions (ML-k, ML-tree-b and V2 with return_z) so that verdict4.t2_points can give dev p-values. Optional: the dev verdict tables for T1/T4/T5 via verdict4.evaluate4.
3. W4: champion per test (section 3 rule) on dev; held-out driver (HO4-core: t1_dev.run_seed, t4_dev.run_seed4, T2 job, all with return_z, then agg4.to_result, verdict4, Holm; HO4-C: t5_dev.run_seed5); FREEZE v4 in DECISIONS before any held-out row; opus-reviewer batch review of W3 files (agg4, verdict4, charges, acq4, t4_dev, t1_dev/t5_dev return_z, ml4 feats4).
4. W5: ask the user before J5 (HO4-core build + augmentation + SDP, seed 20261301; the SDP takes about 3.5 to 4.5 h at 17 workers) and J6 (HO4-C, seed 20261302).

## Risks
- T4 may collapse to T1 (classical tiers cost about 1e-12 of a solve); T2 likely LOSS or TIE once score bits are counted; the HO4-core SDP pass is long.
- Qwen workers under full CPU load time out at 3000 s and often also write their file into the main tree: move the stray copy to the scratchpad (never merge it) and gate only the worktree.

## Qwen lessons
- About half of single-file tasks pass first time. Tasks above about 80 lines, or needing a second file read, fail. Forbid scratch files. Merge only on status pass, with scripts/gate.sh for new files and scripts/gate_edit.sh for edits.

## Crash and battery recovery
scripts/v4_guard.sh runs in the background (see Running). Resume granularity: O7 per region, J1 per chunk, O2/T2/T1/T5/T4 per seed, Qwen tasks per task (rerun with the same QWEN_ATTEMPT). Latest state and exact commands: results/v4/CHECKPOINT.md.

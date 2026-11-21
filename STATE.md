# State

Updated 2026-11-19 05:00 EST. v1 to v3 are closed negative results (docs/FINAL_REPORT_V3.md, D25). v4 runs under the launch prompt: read spec/GOAL_V4.md for spec/GOAL.md and spec/ACCEPTANCE_V4.md for spec/ACCEPTANCE.md. Decisions D26 to D47 in DECISIONS.md.

## Done
- W0 planning (D26). W1 viability and W2 oracle/SP modules merged (see DECISIONS D27 to D41).
- Gates. PASS: O4 (coupling share 0.734), O6 (Krylov, 21.3% of critical, 0 violations), O7 (all 15,816 Dev-core rows: 78.6% of non-critical, 0 violations, D47), O9 (tiers), O10 (k = 31 inputs, D46). DROP: O1, O2 (+1.09% vs CA6+ at best, 5 seeds, D50), O3, O5, O8, O11.
- Dev numbers: T1 best Boolean SP F11 +1.26% vs CA5H+4 (D35); T3 π = +4.24% (NOT SUPPORTED expected); T5 O4-cl +6.72% vs CA-NB4 (LOSS expected); T2: O2 candidates read the ML score r, so their count includes every model input (D45); T2 SP candidates without score bits are V1 to V4.
- W3 harness merged: agg4 (Qwen), return_z in t1_dev/t5_dev (Sonnet, after 2 Qwen timeouts), t4/charges (Qwen), v4/verdict4 (Qwen, a2), ml4 feats4 (Qwen, a1r after an orchestrator test fix), t4/acq4 (Qwen).
- Data: data/v4/sdp_dev_full.csv (e_sdp, all Dev-core rows), results/v4/t1_dev, t5_dev, t2_dev (rerun, D48), t2_dev_prim (first run), t4_dev, o2_dev (5 seeds each).

## FREEZE v4 (Nov 20): DECISIONS.md "## FREEZE v4", commit f0fd7d7, tag v4-freeze (frozen code bd4b08e, 332 tests pass)
- Champions: T1 B1, T2 V1, T3 B6, T4 B2, T5 O4-cl. Dev expectation: T1, T2, T4, T5 LOSS; T3 SUPPORTED on dev (π +1.13%, upper 1.42%), about 35% on held-out data.
- Work since 07:05 Nov 19: B0 to B7 bound programs (D53, D54), non-ML champion pools (user), T2 counting by stored columns (user, D52), three T2 fairness fixes (D55 raw bounds and c counted for ML, D56 the ML-1 family), two opus reviews (D52, D57).

## Running (Nov 20, 22:40)
- J5 and J6 builds (scripts/v4_build_ho.sh core|c4; logs results/v4/build_ho_*.log), approved (D58).
- scripts/v4_heldout_eval.sh (log results/v4/heldout_eval.log), approved (D59): waits for both builds, then runs the held-out evaluation. To resume after a stop, start the builds and this script again with the same commands; every step skips finished outputs.

## Next (resume here)
1. Builds and evaluation run unattended (above).
2. J5 HO4-core: build_dataset with configs/v4_ho_core.yaml, the v3 augmentation, the v4 augmentation (scripts/v4_augment_job.py), then the SDP pass on all rows (scripts/v4_sdp_sample.py needs data and output path arguments; the computation is unchanged).
3. J6 HO4-C: build with configs/v4_ho_c4.yaml, pair solves, and the T5 signal columns, as for Dev-C4 (D29).
4. Held-out evaluation, one time: scripts/v4_eval_job.py run --tag ho (5 seeds) with --ho-core, --ho-sdp, --ho-c4, --ho-pairs; the T2 job and the T2_SINGLE job in held-out mode (argv 4 and 6); then report --tag ho --t2 DIR. Then docs/FINAL_REPORT_V4.md and docs/BUSINESS_SCORECARD_V4.md.

## Risks
- T4 may collapse to T1 (classical tiers cost about 1e-12 of a solve); T2 likely LOSS or TIE once score bits are counted; the HO4-core SDP pass is long.
- Qwen workers under full CPU load time out at 3000 s and often also write their file into the main tree: move the stray copy to the scratchpad (never merge it) and gate only the worktree.

## Qwen lessons
- About half of single-file tasks pass first time. Tasks above about 80 lines, or needing a second file read, fail. Forbid scratch files. Merge only on status pass, with scripts/gate.sh for new files and scripts/gate_edit.sh for edits.

## Crash and battery recovery
scripts/v4_guard.sh runs in the background (see Running). Resume granularity: O7 per region, J1 per chunk, O2/T2/T1/T5/T4 per seed, Qwen tasks per task (rerun with the same QWEN_ATTEMPT). Latest state and exact commands: results/v4/CHECKPOINT.md.

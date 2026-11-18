# State

Updated 2026-11-18. v1 to v3 are closed negative results (docs/FINAL_REPORT_V3.md, D25). v4 runs under the launch prompt: read spec/GOAL_V4.md for spec/GOAL.md and spec/ACCEPTANCE_V4.md for spec/ACCEPTANCE.md.

## Done
- v4 wave 0 (planning only): spec/V4_CANDIDATES.md, spec/GOAL_V4.md, spec/ACCEPTANCE_V4.md, spec/FEASIBILITY_V4.md, D26. Author: none (orchestrator).

## Status (2026-11-18 overnight: STOPPED after a memory event, D30)
- Approved 2026-11-18 (D27). Dev-C4 built, 39,187 pairs solved, O4 gate PASS (share 0.734, D29, results/v4/gate_O4_dev.json).
- Merged and tested (author): bits4 laplacian, spectral (Qwen); krylov, feedback_ev, sdp_maps, sdp_rdm (Sonnet); v4 delta_i, cost4, mlk, mltree (Qwen); v4 ml4, soft (Sonnet); t5 pairs, pair_build, objective, greedy5 (Qwen); t5 tune5 (Sonnet); spv4 amplitude, learned (Qwen); spv4 region_graph (Sonnet); experiments gates4a, t1_dev (Qwen); gates4b (Sonnet).
- Stopped by the memory event and NOT restarted (waiting for the user): the inhibitor lock, Qwen v4w1-aug4 (augmentation driver), Qwen v4w3-nb4 attempt 2, the O7 SDP sample.
- Blocked on augment4 -> J1: the ΔI gates (O3, O5, O6, O11), the O6 certificate gate, the probe-cost and tier gates (O5, O6, O9), and the T1 development run (O1, O2 gates, T3 verifiable candidates V1 to V4 in configs/v4_candidates.yaml). Blocked on nb4: the T5 runner (spec v4w3-t5dev ready).

## Next (when the user says to resume)
1. Restart the inhibitor lock if wanted. Redispatch Qwen v4w1-aug4 (attempt 1) and v4w3-nb4 (attempt 2); then v4w3-t5dev.
2. J1: augment4 on Dev-core without SDP (minutes), then run_gates_a and gates4b -> ΔI, certificate, probe and tier verdicts into DECISIONS.md.
3. O7: rerun the 1,000-region sample with at most 4 processes, or restrict O7 to n <= 4 (decision to log). Scratch script: the session scratchpad sdp_sample.py.
4. T1 dev run (t1_dev.run_seed with v3 SP candidates + V1 to V4) -> O1, O2 gates and the T3 development price; T5 dev run.

## Risks
- Small ΔI (CA5H+ already reads M and the UHF quantities); O7 speed; O4 coupling share; T4 collapsing to T1 (cheap classical tiers); ML-tree-b matching the query counts in T2.

## Qwen lessons (unchanged)
- About half of single-file tasks pass first time. Tasks above about 80 lines, or needing a second file read, fail. Forbid scratch files. Merge only on status pass, with scripts/gate.sh for new files and scripts/gate_edit.sh for edits.

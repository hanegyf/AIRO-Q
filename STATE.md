# State

Updated 2026-11-18. v1 to v3 are closed negative results (docs/FINAL_REPORT_V3.md, D25). v4 runs under the launch prompt: read spec/GOAL_V4.md for spec/GOAL.md and spec/ACCEPTANCE_V4.md for spec/ACCEPTANCE.md.

## Done
- v4 wave 0 (planning only): spec/V4_CANDIDATES.md, spec/GOAL_V4.md, spec/ACCEPTANCE_V4.md, spec/FEASIBILITY_V4.md, D26. Author: none (orchestrator).

## Status
- Waiting for the user's approval of spec/ACCEPTANCE_V4.md and of jobs J1 to J3 (FEASIBILITY_V4 section 2). No worker or job is running. No v4 data exists.
- A systemd inhibitor lock (lid switch, power key, sleep, idle; block mode) is held by a background process of this session. No system file was changed.

## Next (W1, after approval)
- Signal modules bits4/laplacian.py, spectral.py, krylov.py, sdp_rdm.py, feedback_ev.py, and t5/pairs.py, pair_solve.py (Qwen).
- J1 augmentation, J2 SDP sample, J3 Dev-C4 pilot and build.
- Gate scripts: ΔI (O3, O5, O6, O11), coverage (O6, O7), probe-cost ratio (O5, O6), coupling share (O4), tier ratio (O9). Verdicts go into DECISIONS.md.

## Risks
- Small ΔI (CA5H+ already reads M and the UHF quantities); O7 speed; O4 coupling share; T4 collapsing to T1 (cheap classical tiers); ML-tree-b matching the query counts in T2.

## Qwen lessons (unchanged)
- About half of single-file tasks pass first time. Tasks above about 80 lines, or needing a second file read, fail. Forbid scratch files. Merge only on status pass, with scripts/gate.sh for new files and scripts/gate_edit.sh for edits.

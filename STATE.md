# State

Updated 2026-11-26 05:15 UTC. v1 to v4 are closed negative results. v5 (D63 to D68) is closed as a documented negative result on development data: docs/FINAL_REPORT_V5.md. No v5 held-out evaluation was run.

## Done (v5)
- Orchestration: opus-implementer (Opus 5.5, high effort) replaces Qwen; the Sonnet fallback is removed (repo and Claude outputs/orchestration-kit.sh). selftest ALL PASS.
- Sector PQG SDP bound (src/airoq/v5/sdp_sector.py), PQG+T2 bound (src/airoq/v5/sdp_t2.py), certified routing module and driver (src/airoq/v5/certified.py, scripts/v5_eval.py). 23 v5 tests pass.
- Dev results: T6-dev LOSS (SP-C 0.3603 vs clf-loso 0.3541), T7-dev LOSS, best-case exact 4-site certificate still LOSS (0.3475 vs 0.3457).

## Held-out data
- HO4 sets are spent. HO5-new (configs/v5_ho_new.yaml) is partly built and unread: copies in /mnt/project-files/airo-q-v2/data/v5_heldout_unread/. HO5-core is not built. Both remain valid fresh held-out sets for a design frozen on dev only.

## Next (resume here)
- v6 options in docs/FINAL_REPORT_V5.md: a cheaper strong 5-site certificate, the certificate-veto hybrid, larger regions on a bigger machine.

## Risks and lessons
- The cloud container restarts when the thread is idle; run long jobs inside an active turn.
- Clarabel ignores OMP_NUM_THREADS; set the thread limits and watch memory.
- Probe at the full scope before a freeze: the 4-site probe (D65) did not hold at 5 sites.

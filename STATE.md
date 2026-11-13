# State

Updated 2026-11-13, wave 1 in progress.

## Mode
- The user approved spec/ACCEPTANCE.md and docs/ARCHITECTURE.md on 2026-11-13 and asked for an autonomous overnight run: every action that affects only files inside this folder is allowed without asking (this includes the held-out build once the design is frozen); earlier limits for anything outside the folder still stand.
- A sleep inhibitor is running so lid close and the power key do not suspend the machine: `systemd-inhibit ... sleep infinity`, who = "AIRO-Q build". Stop it when the project is done: `pkill -f "systemd-inhibit --what=handle-lid-switch"`.
- The user asked to use the 24 cores and 64 GB RAM (and the GPU where a library can use it; no GPU library is installed, adding one needs approval).

## Done
- Wave 0: ACCEPTANCE.md, ARCHITECTURE.md, DECISIONS.md (D1 oracle frozen: exact diagonalisation), QWEN_SLOTS = 2.
- Wave 1 (closed, opus-reviewer APPROVE): environment, reference copies, scores.py (Qwen), matched.py (Sonnet), dev_baseline.py (Qwen); 5-seed baseline reproduces the reference within 0.003 (results/dev_baseline.json).
- Wave 2 modules merged with passing tests: feedback/stream.py, suite/direct.py, evalx/build.py, spstar/function.py, evalx/criteria.py (all Qwen); evalx/ablation.py, spstar/tune.py, suite/knapsack.py (Sonnet after two Qwen failures each).
- Design decisions D6 to D9 in DECISIONS.md (SP* form, eta = 0.035, suite clarifications).

## Wave 2 and 3 status (updated 2026-11-13)
- Merged since the last entry: evalx/decide.py (Qwen), experiments/run_eval.py and experiments/final_report.py (Sonnet after two Qwen failures each). Full test suite passes.
- Wave 2 review (opus-reviewer): APPROVE; fixes applied (DECISIONS.md D10).
- Development evaluation running: `python -m airoq.experiments.run_eval --test dev --out results/dev_eval` (13 settings x 5 seeds). Next: `python -m airoq.experiments.final_report --dir results/dev_eval --out-json results/dev_report.json --out-md results/dev_report.md`.

## HOLD: waiting for the user's decision (asked 2026-11-13)
The user asked to change the approach because development evidence points to a negative result (DECISIONS.md D7). Options put to the user:
1. Two-part result (recommended): keep the approved routing test, add a second pre-registered total-cost test (quantum solve cost plus a price per signal read, lazy ML allowed, quantum span-program query counts).
2. Total-cost test only. 3. Graph-connectivity span program. 4. Stop at the documented negative result.
Do NOT start the held-out build or evaluation until the user answers. Options 1 and 2 change spec/ACCEPTANCE.md (allowed, no held-out data exists; log the change).

## Lessons about the Qwen workers
- They leave scratch test files (scope violation) unless the spec forbids it in so many words.
- They also write a copy of the target file into the main working tree; delete that untracked copy before merging.
- Check `status == pass` in the result file before any merge command.

## Exploration on development data (seed 20261007, scratch scripts, not a claim)
- In-distribution cost fraction at the four targets: CU1 .733 .582 .382 .241; CA1 .651 .533 .355 .218; CA2 .643 .526 .351 .216; direct E_c regressors (CA5) .642 .524 .349 .215; oracle ranking .635 .517 .342 .208.
- The strongest ML rankings are within about 0.007 of the oracle ranking. Thermometer bits on the ML score combined with I, I/cost or C bits changed nothing (within 0.001).
- Leave-one-system-out (run with relative eps grid, not yet the registered protocol): validation-tuned thresholds on ML scores do not transfer to Ni-Co, Ni-Fe and Ti-V (target unreachable, cost set to 1.0), while a threshold on spin contamination * n_sites / cost transfers. Threshold transfer under shift, and feedback that corrects it, is the most promising direction for SP*.

## Next
1. Merge w1-matched, dispatch w1-devbase, reproduce development numbers, review, close wave 1.
2. Wave 2: CA5, CA6, SP* bits and router; development table.

## Risks
- In-distribution room for any router is about 0.007 cost fraction; criteria 1 and 2 are unlikely to be met unless feedback adds information. A negative result is the likely outcome and will be reported as such.
- Development data is heavily reused; only the held-out run counts.

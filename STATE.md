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

## Status (updated 2026-11-14)
- All modules of Parts A, B and C are merged; full test suite passed at 65f1ab9, fix tasks w5-provenance (89802e4) and w5-speedfix (83eac38) merged with their tests passing (both Sonnet after two Qwen failures).
- User decision (DECISIONS D12): two-part result. ACCEPTANCE amendment 1 adds Part B (speed) and Part C (hard subsets). The user's go-ahead covers the held-out build after the freeze.
- Pre-freeze review (D13): REQUEST_CHANGES; both blocking findings fixed in w5-provenance and w5-speedfix. A re-review is still required before the freeze.
- Development results (superseded numbers in results/dev_report.md, results/dev_speed.md): SP-F does not beat ML* (CA6); criteria 1 to 3 fail on development data.

## Next steps, in order
1. Development rerun with provenance is running: `python -m airoq.experiments.run_eval --test dev --out results/dev_eval2`.
2. `python -m airoq.experiments.final_report --dir results/dev_eval2 --out-json results/dev_report.json --out-md results/dev_report.md`
3. `python -m airoq.experiments.speed_report --test dev --report-json results/dev_report.json --out-json results/dev_speed.json --out-md results/dev_speed.md`
4. Full test suite, then opus-reviewer re-check of the two fixes (send to the same reviewer or start a new one with D13 as the checklist).
5. Freeze: record the commit in DECISIONS.md as "FREEZE".
6. Held-out build: `PYTHONPATH=src .venv/bin/python scripts/build_dataset.py --config configs/heldout.yaml --jobs 20` -> data/processed/dataset_heldout.csv.gz.
7. Held-out evaluation once: run_eval --test data/processed/dataset_heldout.csv.gz --out results/heldout_eval; final_report; speed_report.
8. Final report in docs/FINAL_REPORT.md (Parts A, B, C, limits, what can be claimed), final review, report.py, stop the sleep inhibitor.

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

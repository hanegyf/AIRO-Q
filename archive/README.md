# Archive

This folder keeps code that the project tried and dropped, and scratch files. Nothing here is part of the v7 pipeline.
The refactor of 2026-12-15 moved these files here. It changed only import lines and path strings.

To run archived code, start from the repository root with
`PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src:archive/src`. pytest collects `archive/tests/`.

| file | what it tested | result |
|---|---|---|
| src/airoq/experiments/o2_dev.py, src/airoq/spv4/learned.py, tests/test_v4_o2_dev.py, tests/test_v4_learned.py | v4 option O2: a span-program geometry learned from development data. | Dropped. The best candidate cost 1.09% more than CA6+ (DECISIONS.md D50). |
| src/airoq/experiments/o8_gate.py, scripts/v4_o8_gate_job.py, tests/test_v4_o8.py | v4 option O8: an approximate span program that defers the regions it cannot decide. | Dropped. No candidate passed the development gate (DECISIONS.md D39). |
| explore/probe7_anytime.py | v7 idea: stop the SDP solver early and keep a safe certificate (development data). Output: results/v7/probes/probe7_anytime.*. | Not adopted. It saves about 13% of the SDP time, but it cannot change the total cost (DECISIONS.md D70). |
| explore/probe8_cluster.py | v7 idea: a cheap cluster lower bound (one Hubbard dimer per bond) as the first certificate (development data). Output: results/v7/probes/probe8_cluster.csv. | Not adopted. Reason not recorded. |
| debug/debug_score.py | Scratch: the column mask of a score with void points. | Debug script, no result. |
| debug/debug_test.py | Scratch: the v3 test fixture through evalx3 `prepare3`, `fit_plus` and `predict_plus`. | Debug script, no result. |
| debug/test_debug.py | Scratch: a copy of `conformal_quantile`. | Debug script, no result. |
| debug/test_function.py | Scratch: the signature of `scorecard_v3.risk_area` with the `void` parameter. | Debug script, no result. |
| debug/test_import.py | Scratch: the import of `evalx3.plus`. | Debug script, no result. |
| debug/test_t4_dev.py | Scratch: `t4_dev.run_seed4` on a small synthetic data set. | Debug script, no result. |
| debug/test_tree_is_clean.py | Scratch: `run_v3.tree_is_clean`. It uses an absolute path to the original folder. | Debug script, no result. |
| worktree_leftovers/agent-a79ef09dd85fd4d5d/speed_report.py | An uncommitted variant of the v2 speed report (versions/v2/src/airoq/experiments/speed_report.py) from an agent worktree. | Not in git history before the refactor. |

The debug scripts and the worktree file were not in git before the refactor, so they stay untracked.

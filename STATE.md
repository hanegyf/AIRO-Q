# State

Updated 2026-11-14 UTC. The project has reached the negative-result exit of spec/GOAL.md. No worker or job is running.

## Outcome
- Held-out evaluation run once at commit 6ea0847 (code frozen at e65e582) on data/processed/dataset_heldout.csv.gz (seed 20261113, 15,898 regions).
- Criteria 1, 2 and 3 FAIL against ML* (CA5H, cost-aware gradient boosting): SP-F costs 0.0008 to 0.0027 more cost fraction at every target, intervals exclude zero.
- SP-F beats the strongest cost-unaware router (CU3) at all four targets by 2.2% to 11.4%; that gain comes from cost-awareness, which ML* has too.
- Part B: SP-F is not faster (reads 1.15 vs 1.00, quantum reads 6.4 vs 2.1, decision time 47 vs 12 microseconds per region). Part C: no advantage on hard subsets.
- Full account: docs/FINAL_REPORT.md. Machine tables: results/heldout_report.md, results/heldout_speed.md. Decisions and reviews: DECISIONS.md D1 to D15 and FREEZE.

## Reviews
Wave 1 APPROVE; wave 2 APPROVE; waves 3 and 4 REQUEST_CHANGES then APPROVE (pre-freeze); final report REQUEST_CHANGES twice on wording, corrections applied (see DECISIONS.md D15 and its follow-up line for the last verdict).

## Not done / open for the user
- The held-out seed 20261113 is spent. Any new design needs a new seed and a new pre-registration.
- Clean-up task never dispatched: style nits in Qwen files (copied spec comments, blank lines), stronger tests for decide.py.
- Untracked on disk: results/dev_eval, results/dev_eval2, results/heldout_eval (hash list in results/heldout_eval.sha256), agent worktrees under .claude/worktrees (the workspace guard blocks their removal from this session).
- Ideas not tested, each needing a benchmark change rather than a new router: signals that carry information ML cannot learn from the features (for example neighbouring-region coupling), a regime with very few routed regions (where quantum read counts could break even), a real quantum solver instead of a cost model.

## Lessons about the Qwen workers
- They pass about half of single-file tasks with fully specified interfaces; they failed every task that needed a second file read or more than about 80 lines.
- They leave scratch files (scope violation) unless told not to, and also write a stray copy of the target into the main tree.
- Check `status == pass` before any merge; use scripts/gate.sh (new files) or scripts/gate_edit.sh (edits).

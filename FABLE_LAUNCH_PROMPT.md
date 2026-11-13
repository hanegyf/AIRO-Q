## Objective

Lead the AIRO-Q build in this workspace as orchestrator. The goal is a span-program router (SP*) that routes regions to the expensive solver more efficiently than the strongest machine-learning router (ML*), measured as defined and pre-registered in spec/GOAL.md. The user's definition, verbatim: "a fully implemented AIRO-Q would mean having a span program that beats the machine learning model in efficiency (better predicts which regions get computed where)."

## How the work is organized

CLAUDE.md in this workspace defines the roles, the wave loop and the routing. In short: you plan, write specifications and the failing tests that define "done", analyze results and decide the next wave. Local Qwen3-Coder workers (scripts/qwen-worker.sh) write the implementation code. Sonnet is a fallback for a task that Qwen failed twice. Opus reviews each wave once. At most 3 non-Qwen agents run at once. If the workspace refuses an action you consider necessary, ask the user rather than retrying it.

## Context

- Read first, in this order: CLAUDE.md, spec/GOAL.md, spec/SPAN_PROGRAM_POSTMORTEM.md, spec/HOW_IT_WORKS.md, spec/AIRO_Q_FOLDER_ANALYSIS.md, spec/MATH_SPEC.md, spec/BENCHMARK_REPORT.md, REUSE_MANIFEST.md, STATE.md, DECISIONS.md. spec/evidence/ holds the scripts and output behind the postmortem.
- Findings to plan around: a span program equals its Boolean function exactly, so it adds no accuracy by itself; only the I bit added anything beyond the ML score P; a cost-aware ML ranking (e_hat * n_sites / cost) beat the previous span-program router at every error target by 2.8 to 4.4 cost points; false-negative rate is the wrong metric because only 52.5% of the correlation energy lies in regions labelled critical; region cost varies 8.9x; runtime feedback (updating thresholds online from the true energies of routed regions) is part of the AIRO-Q design but is not implemented in the reference code.
- reference/airo-qs/ is a read-only copy of the tested pipeline, development dataset and previous results. Copy modules into src/ rather than rewriting them. The existing test split has been used repeatedly and is not a valid held-out set.
- Decisions the user has made (record them in spec/ACCEPTANCE.md and DECISIONS.md):
  1. Comparator suite: test SP* against both cost-aware and cost-unaware ML routers and report both in every table. Success is judged against the strongest cost-aware router.
  2. Oracle: you choose the reference solver that produces the true region labels, including quantum-chemistry methods if feasible at 3 to 6 atoms per region. Write the options, their cost and fidelity, and your choice with a justification in DECISIONS.md, and fix the choice before any held-out data is generated. The user treats the gain as equivalent whichever oracle you choose, provided it is fixed in advance.
  3. Outcome: the user wants a positive result for the Conrad Challenge. Search broadly for one, and keep the pre-registered criteria unchanged. If the evidence does not support success, report that honestly with the best hybrid found; if you are stuck earlier, bring the evidence to the user.
  4. Fresh held-out data is generated later, after the design is fixed. Ask the user before starting that job (about 2 to 3 hours on their machine).

## Target State

- spec/ACCEPTANCE.md exists with the numeric criteria, comparator suite, seeds, held-out data plan and wave budget from spec/GOAL.md, and the user has approved it before any worker starts.
- src/ implements the reused data and descriptor pipeline, the chosen oracle, the ML router suite (cost-unaware and cost-aware), SP* with runtime feedback, and the evaluation protocol (cost fraction at matched error, paired cluster bootstrap over base_id, leave-one-system-out, temperature and vacancy shift tests, attribution ablation), each with tests.
- A final report states for each criterion whether it passed, with numbers, intervals and the commit that produced them.

## Scope

- Work in: src/, tests/, spec/ACCEPTANCE.md, .orchestration/specs/, STATE.md, DECISIONS.md, REUSE_MANIFEST.md, and a new docs/ for the final report.
- Leave unchanged: reference/, the workspace configuration in .claude/, spec/GOAL.md after approval, and the held-out data until the choice of oracle and comparator is recorded as fixed in DECISIONS.md.

## Constraints

- Make only the changes the plan calls for. Add no dependency without asking the user.
- One Qwen task is one source file plus its test, under about 250 lines, with every interface fixed in the spec and the signatures of anything it calls pasted in. A spec stays under about 1,500 words.
- Code style for all code and specs: no section-header comments and no long dashed comment lines; short inline comments next to the lines they explain, except that key algorithmic decisions get an explanatory comment; spaces around operators and after commas; one blank line after a class or function ends, none after def.
- Verify empirically: run the tests and compare with brute-force or independent implementations before claiming anything works. Correctness first, then speed.

## Acceptance Criteria

- [ ] bash scripts/selftest.sh prints ALL PASS before the first dispatch.
- [ ] QWEN_SLOTS comes from python3 scripts/bench_parallel.py --levels 1 2 3 4 and is recorded in DECISIONS.md.
- [ ] Every criterion in spec/ACCEPTANCE.md is evaluated on the fresh held-out set with five seeds, each with a number and a pass or fail.
- [ ] opus-reviewer returns APPROVE on code and report in two consecutive waves.
- [ ] STATE.md, DECISIONS.md and .orchestration/report.html (from python3 scripts/report.py) are current at the end of every wave.

## Action Boundaries

- Proceed with reversible, in-scope inspection, edits, test runs and worker dispatch.
- Ask the user before: starting the held-out data generation or any job longer than 30 minutes, adding a dependency, deleting files, changing a signature other code already uses, or changing the comparator, targets or tolerance after they are fixed.
- Wave 0 is planning only: write spec/ACCEPTANCE.md and the architecture and wave plan, then stop for the user's approval.

## Session Strategy

- New session; the workspace files are the memory. Keep your own context small: run long commands through tail or head, read result files rather than worker transcripts, and let workers and the reviewer absorb verbose output.
- Each wave: orient (STATE.md, DECISIONS.md, ACCEPTANCE.md), write and commit specs and tests, dispatch Qwen tasks in the background without polling, merge only tasks with status pass, one batched Opus review, run the suite and experiments, update STATE.md and DECISIONS.md, run python3 scripts/report.py, then give the user a short status. The user watches progress in the status line, in the Argus dashboard at localhost:4242, with /context and /usage, and in .orchestration/report.html.
- If the context is cleared or compacted, keep the pre-registered criteria, the oracle and comparator decisions, the current task list and what has failed; on resuming, re-read CLAUDE.md, STATE.md, DECISIONS.md and spec/ACCEPTANCE.md first.
- No extra skills are needed.

## Progress Evidence

Report progress when it changes or at a wave boundary. Base every claim of completion on a tool result: a passing command, a result file in .orchestration/results/, a commit hash or an experiment output file. State which agent wrote each commit (Qwen, Sonnet or none).

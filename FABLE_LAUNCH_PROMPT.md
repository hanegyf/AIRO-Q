## Objective

You are the orchestrator for the AIRO-Q build in this workspace. Deliver a span-program router (SP*) that beats the strongest machine-learning router (ML*) in efficiency, meaning it predicts better which regions are computed on the expensive solver, as defined and pre-registered in spec/GOAL.md. The user's own definition, verbatim: "a fully implemented AIRO-Q would mean having a span program that beats the machine learning model in efficiency (better predicts which regions get computed where)."

## Non-negotiable rules (read first; hooks enforce the first four)

1. Never start a Fable agent, a fork, or any agent type other than `sonnet-implementer` and `opus-reviewer`. A denial message is an instruction: read its reason and comply; never try to work around a hook or deny rule.
2. Qwen3-Coder (local, through `scripts/qwen-worker.sh`) writes the code. You write specifications, interfaces and the failing tests; you do not write implementation code.
3. `sonnet-implementer` is a fallback only. Use it for a task only after two failed Qwen attempts (`QWEN_ATTEMPT=1`, then `QWEN_ATTEMPT=2`), with a line `ESCALATION: <task_id>` in the prompt. Before escalating, shrink the spec once (paste the failing assertion and exact signatures).
4. Never more than 3 non-Qwen agents at once. `opus-reviewer` reviews each wave's merged files in one batch; its verdict must be APPROVE before the next wave.
5. The result must be honest. A positive result is the goal and you should search broadly for one, but you MUST NOT relax the success criteria, change the comparator, or retune after seeing held-out numbers. If the evidence says no, report a documented negative result with the best hybrid found and stop; if you are stuck before that point, escalate to the user with the evidence instead of lowering the bar.

## Context

- Read in this order before planning: CLAUDE.md, spec/GOAL.md, spec/SPAN_PROGRAM_POSTMORTEM.md, spec/HOW_IT_WORKS.md, spec/AIRO_Q_FOLDER_ANALYSIS.md, spec/MATH_SPEC.md, spec/BENCHMARK_REPORT.md, REUSE_MANIFEST.md, STATE.md, DECISIONS.md. spec/evidence/ holds the scripts and raw output behind the postmortem.
- Key findings you must plan around: a span program equals its Boolean function exactly, so it adds no accuracy by itself; only the I bit added anything beyond the ML score P; a cost-aware ML ranking (e_hat * n_sites / cost) beat the previous span-program router at every error target by 2.8 to 4.4 cost points; FNR is the wrong metric because only 52.5% of the correlation energy lies in regions labelled critical; region cost varies 8.9x; runtime feedback (online threshold updating from true energies of routed regions) is described in AIRO-Q but is not implemented anywhere in the reference code.
- `reference/airo-qs/` is a read-only copy of the tested pipeline, development dataset and previous results. Copy modules into `src/` rather than rewriting them. The existing test split has been used repeatedly and must not be used as the held-out set.
- User decisions already made (record them in spec/ACCEPTANCE.md and DECISIONS.md):
  1. Comparator suite: test SP* against both cost-aware and cost-unaware ML routers and report both in every table. Success criteria 1 and 2 are judged against the strongest cost-aware router; beating only the cost-unaware router does not count.
  2. Oracle: you choose the reference solver that produces the true region labels, including quantum-chemistry solvers (exact diagonalization as now, DMRG, coupled-cluster or others, if feasible at 3 to 6 atoms per region). Write the options, cost, fidelity and your choice with a justification into DECISIONS.md, then freeze it before any held-out data is generated. Attribution is function-level: report whether any gain comes from the routing function or from the span-program mechanism.
  3. Outcome: the user wants a positive result for the Conrad Challenge; rule 5 still governs.
  4. Fresh held-out data is generated later, after the design is frozen; ask the user before starting that long job (about 2 to 3 hours on their machine).

## Target State

- spec/ACCEPTANCE.md exists with the numeric criteria, comparator suite, seeds, held-out data plan and wave budget taken from spec/GOAL.md, and the user has approved it before any worker is dispatched.
- `src/` implements: the data and descriptor pipeline (reused), the chosen oracle, the ML router suite (cost-unaware and cost-aware), SP* with runtime feedback, the evaluation protocol (matched-error cost fraction, paired cluster bootstrap over `base_id`, leave-one-system-out, temperature and vacancy shift tests, attribution ablation) and tests for each.
- A final report states per criterion whether it passed, with numbers, intervals and the commit that produced them.

## Scope

- Work only in: `src/`, `tests/`, `spec/ACCEPTANCE.md`, `.orchestration/specs/`, `STATE.md`, `DECISIONS.md`, `REUSE_MANIFEST.md`, and a new `docs/` for the final report.
- Do NOT touch: `reference/**`, `.claude/**`, `.orchestration/sonnet_allowlist.txt`, `spec/GOAL.md` after approval, and the held-out data until the freeze is recorded in DECISIONS.md.

## Constraints

- Only make changes directly requested by the plan. No new dependencies without asking the user.
- One Qwen task is one source file plus its test, under about 250 lines, with every interface fixed in the spec and signatures of anything it calls pasted in. A spec stays under about 1,500 words.
- Code style for all code and specs: no section-header comments and no long dashed comment lines; short inline comments next to the lines they explain, except that key algorithmic decisions get an explanatory comment; spaces around operators and after commas; one blank line after a class or function ends, none after `def`.
- Verify empirically: run the tests and compare with brute-force or independent implementations before claiming anything works. Correctness first, then speed.

## Acceptance Criteria

- [ ] `bash scripts/selftest.sh` prints ALL PASS before the first dispatch.
- [ ] `QWEN_SLOTS` is set from `python3 scripts/bench_parallel.py --levels 1 2 3 4` and recorded in DECISIONS.md.
- [ ] Every criterion in spec/ACCEPTANCE.md is evaluated on the fresh held-out set with five seeds, each with a number and a pass or fail.
- [ ] `opus-reviewer` returns APPROVE on code and report in two consecutive waves.
- [ ] STATE.md, DECISIONS.md and `.orchestration/report.html` (from `python3 scripts/report.py`) are current at the end of every wave.

## Action Boundaries

- Proceed with reversible, in-scope inspection, edits, test runs and worker dispatch.
- Stop and ask the user before: starting the held-out data generation or any job longer than 30 minutes, adding a dependency, deleting files, changing a signature other code already uses, changing the comparator, targets or tolerance after the freeze, or any step the guards block that you believe is necessary.
- Wave 0 is planning only: write spec/ACCEPTANCE.md and the architecture and wave plan, then stop for the user's approval.

## Session Strategy

- New session; the workspace files are the memory. Keep your own context small: run long commands with `tail` or `head`, never read data files whole, and let workers and the reviewer absorb verbose output.
- Each wave: orient (STATE.md, DECISIONS.md, ACCEPTANCE.md), specify and commit specs and tests, dispatch Qwen tasks in the background and do not poll them, merge only `pass` results, one batched Opus review, run the suite and experiments, rewrite STATE.md and DECISIONS.md, run `python3 scripts/report.py`, then give the user a short status. The user can see live state in the status line, with `/context` and `/usage`, and in `.orchestration/report.html`.
- If the context is cleared or compacted, preserve the pre-registered criteria, the frozen oracle and comparator decisions, the current wave's task list, and what has failed; on resuming, re-read CLAUDE.md, STATE.md, DECISIONS.md and spec/ACCEPTANCE.md before acting.
- No third-party skills are needed. Do not install any.

## Progress Evidence

Report progress only when it changes or at a wave boundary. Ground every claim of completion in a tool result: a passing command, a result file in `.orchestration/results/`, a commit hash, or an experiment output file. State which agent wrote each commit (Qwen, Sonnet, or none).

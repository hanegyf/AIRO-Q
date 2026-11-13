# Goal and definition of done

## 1. The user's definition (verbatim)
"a fully implemented AIRO-Q would mean having a span program that beats the machine learning model in efficiency (better predicts which regions get computed where)."

## 2. Why this needs an operational form
The evidence in `SPAN_PROGRAM_POSTMORTEM.md` shows that (a) a span program computes its Boolean function exactly and adds no accuracy by itself, (b) the previous router beat ML-only only at tight error targets and lost at loose ones, and (c) an ML router that is cost-aware beat the previous router by 2.8 to 4.4 points of cost at matched error. "Beats the ML model" is therefore ambiguous until the comparator and the metric are fixed in advance. The wording below is a PROPOSAL for the user to approve or change. Fable must not start Wave 2 until `spec/ACCEPTANCE.md` (derived from this file) is approved.

## 3. Proposed operationalisation (pre-registered)

Metric. Cost fraction at matched test error: the cost of a router, as a fraction of "route everything", read off its own (error, cost) curve at fixed error targets E in {0.005, 0.010, 0.020, 0.030} model-eV per atom. Lower is better. This is the efficiency measure in "better predicts which regions get computed where", because it directly measures how well routing spends the quantum budget.

Candidate (SP*). A routing function realised as a span program (accepts exactly when the function is 1), with any bits, thresholds and weights, tuned on validation rows only. It may use runtime feedback (section 5). The span-program evaluation of the function must be verified against an independent implementation (as in H5).

Comparator (ML*). The strongest ML router the team can build, fixed before the held-out run. It may use any ML output (p, u, e_hat, and any new learned score), the region cost, and any allocation rule (top-k by score, knapsack). It gets the same validation data, the same tuning budget (number of tuned parameters at most equal to SP*'s) and the same runtime feedback as SP*. Comparator suite (user decision): both cost-unaware routers (the previous "rank by P" ML-only router) and cost-aware routers (e_hat * n_sites / cost and anything stronger) are built, and every result table reports SP* against both. Criteria 1 and 2 are judged against the strongest cost-aware member, which is the minimum acceptable headline comparator; beating only the cost-unaware router does not satisfy them.

Oracle (user decision). The oracle is the reference solver that produces the true region labels (E_c per region). Fable chooses it, quantum-chemistry solvers included (for example exact diagonalization of the Hubbard-type model as now, DMRG, or coupled-cluster methods where feasible at 3 to 6 atoms per region), weighing fidelity, cost per region and consistency with the cheap solver. The options, their costs and the choice with its justification go into DECISIONS.md, and the oracle is frozen before any held-out data is generated. Changing it after seeing held-out results is not allowed. The user regards the gain as equivalent whichever oracle is chosen, provided the choice is frozen.

Held-out data. A fresh dataset generated with a new seed and not opened until the design is frozen (the existing test split has been used repeatedly). Five seeds of ML retraining and router re-tuning; cluster bootstrap over `base_id` with paired differences.

Success (all of):
1. SP* has lower cost than ML* at all four targets, or at three of four with the fourth within 1 point of cost.
2. The paired bootstrap 95% interval for the relative cost difference (SP* minus ML*) excludes zero in favour of SP* at no fewer than two targets and is not significantly in favour of ML* at any.
3. The advantage holds on the leave-one-system-out test and on the temperature and vacancy shift tests (at least as many wins as losses, no significant loss).
4. Attribution: an ablation that replaces SP*'s function by the best monotone threshold function of the same bits without span-program structure (or by a continuous logistic stack of the same signals) loses the advantage, OR the report states plainly that the gain comes from the routing function and not from the span-program mechanism.
5. Reviewer (Opus) returns APPROVE on code and report in two consecutive waves.

Failure exit. If after the waves budgeted in `spec/ACCEPTANCE.md` (suggested: 6) SP* has not met criterion 1 against ML*, Fable stops, reports a documented negative result with the best hybrid found and the evidence, and does not relax the criteria. Changing the comparator, targets, grids or tolerance after seeing held-out results is not allowed; any change before the freeze must be logged in `STATE.md`.

## 4. Decisions (answered by the user)
1. Comparator: test against both cost-aware and cost-unaware ML models. Headline judged against the strongest cost-aware one (section 3).
2. Attribution and oracle: the gain is treated as equivalent across oracles; Fable decides the oracle, quantum-chemistry oracles allowed, and freezes it before held-out runs.
3. Outcome: ideally no negative result, and a positive result is wanted for the Conrad Challenge. The pre-registered criteria are not relaxed to get one: Fable explores broadly, escalates to the user if stuck, and a negative result, if the evidence says so, is reported honestly with the best hybrid found.
4. Fresh test data is generated later, after the design is frozen (about 2 to 3 hours on the user's machine; ask before starting).

## 5. Candidate directions Fable should test (order is a suggestion)
1. Cost-aware bits: derive bits from cost-aware scores, so the span program composes cost-aware evidence (postmortem 5A).
2. Robustness under shift: exploit model-free physical bits (I, C) where ML degrades (5B).
3. Runtime feedback: implement online threshold updating from true E_c on routed regions, with an equally-informed ML comparator (5C). This feature is part of AIRO-Q's description and is absent from `airo-qs`.
4. Lazy bit evaluation, only if bit-acquisition cost is shown to matter (5D).

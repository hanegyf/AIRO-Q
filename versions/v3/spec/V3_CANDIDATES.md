# AIRO-Q v3 candidates, scenarios and statistics

Copied without changes from the user's v3 launch prompt (appendices A, B and C). Definitions that make these testable are in spec/ACCEPTANCE_V3.md.

## Appendix A: functions

A and B are threshold bits on r = (HGB predicted E_c) / cost. Every new bit is also an ML feature.
F1 certified skip: not T and (A or (B and (I or U))). T = rigorous lower bound on E0 shows E_c/cost < t (Anderson or Temple bound). Report certificate coverage.
F2 variational certificate: V or A or (B and (I or Q)). V uses E_UHF - E_VQE(L=1), which is <= E_c. Charge the VQE cost.
F3 MP2-type surrogate M: M or (B and I).
F4 UHF multiplicity G (distinct solutions or energy spread over guesses): A or (B and G).
F5 size selector: OR over k of (size = k and r >= a_k).
F6 THR_k^n vote with SDP-optimal weights over the HGB, RF, M and I bits.
F7 MAJ3(r_HGB, r_RF, M) or (A and U).
F8 neighbour context: A_i or (B_i and OR over neighbours j of A_j).
F9 material screen OR_M o f before the region-level decision.
F10 learned monotone DNF (depth <= 3, <= 4 terms), validation-only search.
F11 conformal bit K: K or A.
F12 one feedback multiplier per clause.
F13 lazy read order from the certificates C0 and C1, with bit costs.
F14 physics-only span program on M, G, I, C and T.
F15 hybrid: route if ML or V; skip only if T.

## Appendix B: scenarios

S1 fresh core held-out set. S2 label scarcity 1/3/10/30/100%. S3 cold start on a new system. S4 leave one prototype out. S5 train 3-6 atoms, test 7-8 atoms. S6 train <= 600 K and <= 2% vacancies, test 1200-1500 K and 4-6%. S7 routed fraction 1/2/5% and errors 0.001/0.002. S8 missing or noisy UHF features (0.5-1.0 SD). S9 VQE solver for routed regions plus depolarising p = 1e-5/1e-4/1e-3. S10 coupled regions. S11 easy-to-hard, hard-to-easy and abrupt-switch streams. S12 noisy and biased feedback labels. S13 depth-based cost model at test time. S14 Q_max 8/10 and depth limits. S15 Ni-Co only and Ti-V only. S16 near-duplicate leakage audit.

## Appendix C: statistics

Technical: cost fraction at matched error; normalised area under the error-cost curve; regret and percent of the oracle gap closed; energy-weighted recall; precision; FNR; AUROC; per-material error (worst, P95, P99); CVaR95; target-miss rate; realised/target error; validation-to-test gap; labels needed to reach within 1% of the best cost; degradation ratio per scenario; decision flip rate; variance across seeds; certificate coverage, bound tightness and length; feedback settling time; signal reads; quantum query counts; decision time; throughput; model size; tuned-parameter count; error under hardware limits and noise.
Business: dollars per material; savings against route-everything and against ML*; ROI; break-even budget; risk-weighted cost (cost + penalty x misses, swept over the penalty); onboarding labels, oracle hours and time for a new system; retraining frequency and cost; auditable-decision share; latency against a service-level target; projection to 1e6 regions; dependencies, lines of code and parameters; Pareto chart; recommended router per scenario and budget.

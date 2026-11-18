# AIRO-Q v4 goal

Status: DRAFT 2026-11-18, waits for the user's approval together with spec/ACCEPTANCE_V4.md. For this run, read this file wherever CLAUDE.md says spec/GOAL.md.

## 1. Question

Does any span-program router built on the new oracles of spec/V4_CANDIDATES.md (appendix A) beat the strongest equally informed ML router on at least one of five pre-registered tests, T1 to T5, on fresh held-out data? A documented negative result on a test is a valid outcome. Each test also gets a business recommendation.

## 2. What v1 to v3 settled (measured, DECISIONS.md D7, D20 to D25)

- If ML gets the same bits with enough capacity and labels, a Boolean span-program router computes a function the ML can also represent. The v3 SP champions lost by 0.45% to 3.1% at matched error, the hybrids came within 0.02% to 0.6%, and S8 (corrupted UHF inputs) lost by 9.5%.
- Hard thresholds rank coarsely. F3a (4 thresholds) lost 3.1% to CA6+ (4 linear weights) on the same signals.
- Little room is left. In S1 at error 0.010, ML* costs 0.4901 and the oracle ranking 0.4859, and ML* at 1% labels is only 3.4% worse than at 100%. The exact cost (which varies 8.9x) and the MP2 signal M (Spearman 0.83 with E_c/cost) do most of the ranking.
- Certificates and priced bits: the Anderson bound certified 0.47% of regions. V at L = 1 gains exactly zero (Brillouin condition), and V at L = 2 costs more than a full solve. Area X priced only one read, so lazy reading could not help.
- So v4 does not repeat the S1 to S15 areas. It tests four reframed questions (T2 to T5) and one completeness check (T1), and every one of them gives the ML side the same information and the same prices.

## 3. The five tests

| test | question | candidate oracles | expected result before any data |
|---|---|---|---|
| T1 | matched-error cost against ML*_area with the same inputs | O1, O2, O3, O7, O8, O11 | TIE or LOSS (completeness: the ML sees every signal) |
| T2 | primitive-query Pareto: at matched cost, does the span program need fewer primitive queries? (query model only) | O2, O10 | open; the sqrt(M) factor of O10 cancels under fair counting (section 7, E3) |
| T3 | verifiability price: the cost of the best exhaustively checkable SP router relative to ML* | (no new oracle; primitive and physics bits) | open; F14-type physics programs were within 3% at 1% labels in v3 |
| T4 | total cost with honestly priced oracle reads, against an ML cascade with the same tiers and prices | O5, O6, O7, O8, O9 | TIE likely: classical tiers are nearly free next to a quantum solve (section 7, E6) |
| T5 | coupled regions with a non-additive error | O4 | open; depends on the coupling share (gate O4) |

The exact win rules, points, seeds and cost models are in spec/ACCEPTANCE_V4.md.

## 4. Roles in every comparison

- Champion: one span-program router per test, chosen on development data by the champion rule (ACCEPTANCE_V4 section 4), then frozen.
- ML*_test: the strongest equally informed cost-aware ML router for that test, chosen mechanically on the held-out run (as v3 D2). Success is judged against it.
- CU*: the strongest cost-unaware router, reported in every table.
- Oracle ranking: routing by the true E_c/cost, an unrealisable lower reference, reported in every table.

## 5. Comparator rules (all tests)

1. Same inputs. Every signal or bit a champion reads is a feature of every ML comparator (both the continuous value and the bit).
2. Same prices. A priced read (T4 tiers, the phase-estimation probe) is charged to every router that reads it, at the same price.
3. Same labels and feedback: the same training rows, validation rows and feedback stream, in the same order.
4. Same tuning freedom: ML*_area(K) allows at most the champion's K validation-tuned parameters (v3 rule); models fitted on training rows do not count, for either side.
5. Same mechanism. If the champion defers, screens a material, reads lazily, uses neighbours or uses feedback, the suite has an ML member with that mechanism (ACCEPTANCE_V4 section 5).
6. The ML comparator is never weakened. Members can be added before the freeze; none can be removed; nothing changes after it.

## 6. Outcome rule

- Per test: WIN, LOSS, TIE or VOID (T1, T2, T4, T5); SUPPORTED or NOT SUPPORTED (T3); NOT TESTABLE when every candidate oracle of the test fails its viability gate (the gate numbers are reported).
- One Holm family across every claimed WIN and the T3 SUPPORTED claim, family level 0.05.
- Overall positive result: at least one WIN after Holm. Otherwise the result is a documented negative result, reported test by test with the business recommendation.
- Negative exit: at the end of W5, or when the 8-wave budget ends, the best candidates are frozen as champions whatever the development numbers say, the held-out data is built (after the user's approval), and every test is evaluated once.

## 7. Errata and clarifications to appendix A (recorded before any v4 data exists)

- E1 (O6, direction). The two-step Lanczos value E_K is the lowest eigenvalue of the Krylov matrix [[μ, σ], [σ, μ + a]], a Rayleigh–Ritz value, so E_K ≥ E₀, not ≤. The certificate stays valid in the other direction: E_c = E_UHF − E₀ ≥ E_UHF − E_K, so E_UHF − E_K ≥ 0.07·n certifies a critical region (a must-route 1-certificate). A violation means a certified region with E_c_site ≤ 0.07.
- E2 (O3, citations, checked by web search 2026-11-18). Belovs and Reichardt (arXiv:1203.2603, 2012) show that the positive witness size of the st-connectivity span program is the effective resistance R_st (up to a normalisation factor of 1/2 in some conventions). Jeffery and Kimmel (Quantum 1, 26, 2017) reduce formula evaluation to st-connectivity. The negative witness size equals the effective capacitance, a result of Jarret, Jeffery, Kimmel and Piedrafita (ESA 2018, arXiv:1804.10591). For a connected graph, Kf = n·tr(L⁺) = Σ_{i<j} R_ij. Here the bond graph of a region is fixed and weighted, so R_eff and Kf are classical graph quantities. They carry no quantum information and are given to ML as features.
- E3 (O10, fairness). Amplitude amplification gives OR_M of any per-region decision about sqrt(M) times that decision's query count, so ML-k at material level gets sqrt(M)·k (or sqrt(M)·Adv± of its thresholded function), not k·M. The k·M figure is reported but does not decide T2 (hard rule 4).
- E4 (O7, direction). The SDP gives E_SDP ≤ E₀, so E_c ≤ E_UHF − E_SDP. The safe-skip (0-)certificate is E_UHF − E_SDP ≤ 0.07·n, using the dual objective minus a numerical margin (ACCEPTANCE_V4 section 6).
- E5 (O5, idealisation). The router reads the exact p₀ and the exact gap from exact diagonalisation (an idealised probe), charged by the pre-registered phase-estimation formula. Both sides see the same values.
- E6 (cost model). Exact diagonalisation is cheaper than UHF in this benchmark (median 6 ms against 20 ms), so every price is a projection. The frozen VQE cost (shots × 100 evaluations) is far larger than a phase-estimation run under the same units. Section 6 of ACCEPTANCE_V4 states the consequence. On the development rows the phase-estimation probe costs a median 5.7e-4 of a full solve (maximum 1.1e-3), and a UHF read costs at most 1.2e-9 of a full solve at the most CPU-expensive price pair (wave 0 estimate from the dataset columns, not a claim). SDP is the only classical tier that may cost more (W1 measures it). T4 can therefore differ from T1 only through the probe, the SDP tier and the tier order.
- E7 (O1, O2, O8 gates). These gates are router-level development costs, so a minimal router module is built in W2 to measure each gate. No other router is built on an oracle before its gate passes.

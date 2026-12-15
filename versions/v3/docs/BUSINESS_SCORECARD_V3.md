# AIRO-Q v3 business scorecard

**Projection, not a measurement.** In this benchmark the exact-diagonalisation oracle is cheaper than UHF, and the quantum cost is a model (`quantum_cost_columns`, 8.94 million circuit executions per region routed in full). Every dollar figure below is a projection from that model. No real saving is claimed.

Source tables: results/v3/scorecard.json and results/v3/scorecard.md (machine-readable), results/v3/final_report.json, results/v3/pareto.svg. Held-out run: commit 2b43623, frozen at 5c37d38. Technical verdicts are in docs/FINAL_REPORT_V3.md.

## 1. Recommendation per scenario

Recommendation rule (D23): the champion is recommended only if it WINs; on a TIE or LOSS the ML router is recommended. The recommendation is the same at every execution price (1e-5, 1e-4 and 1e-3 dollars), because the cost of every router scales linearly with the price. It is also the same at every penalty level in area R.

| scenario | recommended router | reason |
|---|---|---|
| S1 fresh core set | CA5H+ | significantly cheaper than both champions |
| S2, S2-low few labels | CA6+ against the SP champion, CA5H+ against the hybrid | significantly cheaper; the gap grows as labels shrink |
| S3 cold start | CA5H+-F | significantly cheaper than both feedback champions |
| S4 prototype out | CA5H+ | significantly cheaper (hybrid by only 0.06%) |
| S5 larger regions | CA5H+ | tie with hybrid H15; the ML router needs no extra bits |
| S6 temperature and vacancy shift | CA5H+ | tie with hybrid H4; the ML router needs no extra bits |
| S7 few routed regions | CA5H+ | significantly cheaper |
| S8 missing or noisy UHF features | CAS (structure-only) | thresholds on corrupted signals cost 8 to 10% more |
| S9 VQE solver and noise | CA5H+ | targets mostly unreachable (VOID); no evidence for a span program |
| S11, S12 stream order, feedback noise | CA5H+ | significantly cheaper |
| S13 depth-based cost | CA5H+ | significantly cheaper |
| S14 hardware limits | CA5H+ | significantly cheaper (hybrid by only 0.05%) |
| S15 single system | CA5R+ | tie with hybrid H11; the ML router needs no extra bits |
| X priced bits | CAS | reading the extra bits costs more than they save |
| R risk | CA1 or CA1-F at penalties 0 to 1e3 (and 1e4 in S1, S3); CA5H+ in S6 at 1e4; CA-MAT or CA5H+-F at 1e5 (per source area, docs/FINAL_REPORT_V3.md section 3) | no WIN at any penalty; the cheap low-penalty choice accepts frequent target misses |
| Q query model | none | quantum search speeds up the ML score equally |

## 2. Projected spend per million regions at 1e-4 dollars per execution

Routing every region costs 893.7 million dollars per million regions at this price. Columns: champion, ML\*, and the champion's saving against ML\* (negative means the champion costs more). Multiply by 0.1 or 10 for the other two prices.

| scenario | SP champion | SP saving vs ML\* | hybrid champion | hybrid saving vs ML\* | ML\* |
|---|---|---|---|---|---|
| S1 | 362.27 M | -3.79 M | 359.34 M | -0.86 M | 358.48 M |
| S2 | 376.37 M | -8.65 M | 369.38 M | -0.91 M | 367.72 M / 368.48 M |
| S2-low | 382.51 M | -11.30 M | 373.64 M | -1.17 M | 371.21 M / 372.47 M |
| S3 | 468.80 M | -8.87 M | 460.16 M | -0.24 M | 459.92 M |
| S4 | 468.56 M | -6.93 M | 461.89 M | -0.26 M | 461.63 M |
| S5 | 682.56 M | -11.34 M | 671.32 M | -0.10 M | 671.22 M |
| S6 | 443.96 M | -7.98 M | 436.24 M | -0.27 M | 435.98 M |
| S7 | 288.16 M | -2.23 M | 286.16 M | -0.23 M | 285.93 M |
| S8 | 405.58 M | -36.42 M | 401.13 M | -31.98 M | 369.16 M |
| S9 | 286.26 M | -5.67 M | 281.02 M | -0.43 M | 280.59 M |
| S11, S12 | 365.65 M | -4.40 M | 361.92 M | -0.66 M | 361.26 M |
| S13 | 332.75 M | -3.68 M | 329.60 M | -0.53 M | 329.07 M |
| S14 | 190.17 M | -1.62 M | 188.63 M | -0.08 M | 188.55 M |
| S15 | 386.16 M | -1.25 M | 385.39 M | -0.47 M | 384.92 M |
| X | 370.81 M | -1.66 M | 371.17 M | -2.01 M | 369.16 M |

Where two ML\* values are given, the first is matched to the SP champion and the second to the hybrid; ML\*_area(K) depends on the champion's parameter count. Against routing everything, ML\* saves 25% (S5, larger regions) to 79% (S14). That saving comes from cost-aware ranking, which ML already provides.

## 3. Risk (area R)

Risk-weighted cost = cost fraction + penalty × miss rate, at penalties of 0, 1e3, 1e4 and 1e5 dollars per miss. No champion wins at any penalty. Two hybrid rows at penalty 1e5 (S3, S6) are 0.2% cheaper than ML\*, but not significantly (Holm p 0.553 and 0.784, TIE); S1 hybrid also ties there. At low penalties the best member is the simple CA1, which misses its target in about half of all blocks, so risk-weighted cost at those penalties mostly rewards accepting misses; it is not a matched-error comparison. A business with a real penalty per miss should set it on the scale where misses cost as much as routing; the highest penalty of this sweep converts to 0.21 to 0.22 cost-fraction units per miss, which is still small next to the cost differences between routers.

## 4. Pareto chart

results/v3/pareto.svg: cost fraction against error per atom on S1 for F11, H11, CA5H+, CU3 and the oracle. The ML\* and H11 curves almost coincide; F11 lies above both; CU3 is highest at low error.

## 5. Appendix C statistics

- Produced: gap closed, regret against the oracle, seed SD (scorecard table 1), risk-weighted cost (table 2), query counts (table 3), dollar projection (table 4).
- Not measured: the CPU-cost sweep (0.02, 0.05 and 0.20 dollars per core-hour); energy-weighted recall, precision, FNR and AUROC; decision flip rate; feedback settling time; decision time and throughput (v2 measurements apply); retraining frequency.
- DROPPED before the freeze: S10 coupled regions, the V-bit clause and per-signal prices in area X (DECISIONS.md D20).

## 6. Bottom line

Use a cost-aware gradient-boosted regressor that has the physics signals as features: CA5H+ by default, and CAS when UHF features may be missing or are expensive to read. A span-program router adds a Boolean decision layer and parameters to tune but no saving in any tested condition. A hybrid costs at most 0.6% more than ML\* at matched error outside S8, so it is acceptable where an auditable rule is required for other reasons. Its expected price is 0.1 to 2.0 million dollars per million regions at 1e-4 dollars per execution.

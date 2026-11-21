# AIRO-Q v4: business scorecard

Date 2026-11-21. Source: docs/FINAL_REPORT_V4.md and results/v4/eval_ho/verdicts.json. Every cost here is a projection (GOAL_V4 E6): in this benchmark exact diagonalisation is cheaper than UHF, and the quantum cost is a model.

## Recommendation

**Use the cost-aware ML router (CA-ALL4 for routing, CA-ACQ4 when probe tiers are bought).** The decision rule is pre-registered in ACCEPTANCE_V4 section 11: routers within 0.5% relative cost are called equivalent and the simpler one is recommended; on a tie the ML router is recommended. No span-program router comes within 0.5% of ML* in any efficiency test.

| decision | ML router | best span program | extra cost of the span program | verdict |
|---|---|---|---|---|
| route regions to the quantum solver (T1) | CA-ALL4 | B1 | +1.63% | ML |
| fewest oracle queries (T2) | ML-k / ML-1 / ML-tree family | V1 (2 queries) | wins 0 of 4 points | ML |
| buy probe tiers first (T4) | CA-ACQ4 | B2 | +1.47% | ML |
| coupled region pairs (T5) | CA-NB4 | O4-cl | +6.71% | ML |

## When a span program is worth considering

When each routing decision must carry a checkable certificate (an audit trail of which bound or bit forced the decision), B6 is a real option. It is a 6-bit Boolean program over physics and SDP-bound bits, checked on all 64 inputs, and every decision has a witness. It costs +0.89% at error 0.010 (upper 95% bound 0.99%; T3 SUPPORTED). At the other error targets it costs more: +0.97% at 0.005 and about +2.6% to +2.8% at 0.020 and 0.030.

The SDP bound it reads costs CPU time: on average 0.04 s, 1.1 s, 11 s and 66 s per region at 3, 4, 5 and 6 sites. That is far more than an ML inference (microseconds). This matters only where the classical CPU cost is not negligible next to the quantum cost.

## Not yet computed

The pre-registered price sweep (ACCEPTANCE_V4 section 6) and the risk-penalty sweep {0, 1e3, 1e4, 1e5} dollars per miss on the held-out runs. The frozen report step does not produce them. They need a short analysis of the stored held-out outputs, which waits for the user's approval. Since the ML router is cheaper at every matched-error point, a price that scales all quantum costs by the same factor cannot reverse any verdict. A per-miss penalty acts at matched error, so it cannot reverse one either.

## Part B: which router is faster

Averages over 5 seeds. SP is the span-program router, SP-F is the same router with runtime feedback, ML* is CA5H, the strongest cost-aware machine-learning router, CU* is CU3, the strongest cost-unaware router, and PHYS is a physics-only span program. Each error target eps is in model-eV per atom: the correlation energy per atom the router may leave uncomputed.

### Signal reads per region

| error target eps (model-eV per atom) | router | routed fraction | signals available | classical reads per region | quantum reads per region (1 read per call) | quantum reads per region (compute and uncompute of all signals) | break-even routed fraction (1 read per call) | break-even routed fraction (compute and uncompute) |
|---|---|---|---|---|---|---|---|---|
| 0.006 | SP | 64.7% | 3 | 1.10 | 1.264 | 7.582 | 49.1% | 1.4% |
| 0.006 | SP-F | 64.7% | 3 | 1.10 | 1.264 | 7.582 | 49.1% | 1.4% |
| 0.006 | ML* (CA5H) | 64.9% | 1 | 1.00 | 1.266 | 2.532 | 40.5% | 10.1% |
| 0.006 | CU* (CU3) | 63.0% | 1 | 1.00 | 1.247 | 2.493 | 40.5% | 10.1% |
| 0.006 | PHYS | 66.0% | 2 | 1.36 | 1.276 | 5.106 | 75.0% | 4.7% |
| 0.010 | SP | 56.8% | 3 | 1.08 | 1.184 | 7.105 | 47.6% | 1.3% |
| 0.010 | SP-F | 57.1% | 3 | 1.08 | 1.187 | 7.123 | 47.6% | 1.3% |
| 0.010 | ML* (CA5H) | 57.1% | 1 | 1.00 | 1.186 | 2.373 | 40.5% | 10.1% |
| 0.010 | CU* (CU3) | 53.9% | 1 | 1.00 | 1.153 | 2.305 | 40.5% | 10.1% |
| 0.010 | PHYS | 57.7% | 2 | 1.43 | 1.193 | 4.772 | 82.5% | 5.2% |
| 0.020 | SP | 39.6% | 3 | 1.34 | 0.989 | 5.934 | 72.5% | 2.0% |
| 0.020 | SP-F | 40.3% | 3 | 1.34 | 0.997 | 5.984 | 72.5% | 2.0% |
| 0.020 | ML* (CA5H) | 39.7% | 1 | 1.00 | 0.989 | 1.979 | 40.5% | 10.1% |
| 0.020 | CU* (CU3) | 36.9% | 1 | 1.00 | 0.954 | 1.909 | 40.5% | 10.1% |
| 0.020 | PHYS | 46.6% | 2 | 1.71 | 1.072 | 4.288 | 118.7% | 7.4% |
| 0.030 | SP | 25.2% | 3 | 1.09 | 0.788 | 4.730 | 48.2% | 1.3% |
| 0.030 | SP-F | 26.0% | 3 | 1.09 | 0.801 | 4.805 | 48.2% | 1.3% |
| 0.030 | ML* (CA5H) | 25.2% | 1 | 1.00 | 0.788 | 1.576 | 40.5% | 10.1% |
| 0.030 | CU* (CU3) | 23.3% | 1 | 1.00 | 0.759 | 1.517 | 40.5% | 10.1% |
| 0.030 | PHYS | 32.9% | 2 | 2.00 | 0.901 | 3.604 | 162.0% | 10.1% |

Read order of the span program at each target (the order with the fewest expected reads on validation data): eps 0.006: r i q, eps 0.010: r i q, eps 0.020: r q i, eps 0.030: r q i.

How the read counts are made. A signal is one of r, q and i. The span program reads the signals one at a time and stops as soon as the decision is settled. SP and SP-F read counts both use the static thresholds of the span program at the same eps and the validation-best order, so they are identical; only the routed fraction of SP-F differs because it comes from the feedback decisions. The stacked router CA6, when it is ML* or CU*, is credited with lazy reading: it reads its three weighted terms in turn and stops once the sum is settled against its threshold given the largest value each remaining term had on validation data. PHYS reads the spin-contamination bit first and the correlation bit only when the first is off. Every other router reads one score, counted as one read. A count can fall below 1 when the decision is settled before any read.

The break-even routed fraction is the routed fraction below which the quantum count is lower than the classical count of the same router. Quantum counts are (pi / 2) times the square root of the routed fraction times the reads per call, per region, from amplitude-amplified search. They assume coherent access to the signals and count compute plus uncompute for the realistic column.

### Decision time (wall clock)

Measured on this machine, every model and decision step single-threaded, best of 3 runs, in microseconds per region. A router's time includes every model whose output it reads and one decision step. Every router also needs the cheap solver output for the region, which is not included in these times. Reference from the earlier development dataset build (reported in spec/BENCHMARK_REPORT.md, not re-measured here): cheap solver 22.38 ms per region, exact solver 6.95 ms per region.

| router | wall clock time per region (microseconds) |
|---|---|
| PHYS | 0.00 |
| CA5H | 12.35 |
| CA5H-F | 12.35 |
| CA5R | 19.18 |
| CA5R-F | 19.18 |
| CU1 | 34.82 |
| CA1 | 34.82 |
| CA1-F | 34.82 |
| CA3 | 34.82 |
| CA3-F | 34.82 |
| CU2 | 34.91 |
| CU3 | 34.91 |
| CA2 | 34.91 |
| CA2-F | 34.91 |
| CA3A | 34.91 |
| CA3A-F | 34.91 |
| CA6 | 47.26 |
| CA6-F | 47.26 |
| SP | 47.27 |
| SP-F | 47.27 |

Model inference alone, in microseconds per region: hgb 12.35, rf_all 34.91, rf_struct 34.82, rf_direct 19.18, lookup_sp 0.01, threshold 0.00.

### Model size

| router | tuned parameters | trees |
|---|---|---|
| SP | 4 | 1200 |
| SP-F | 5 | 1200 |
| ML* (CA5H) | 1 | 600 |
| CU* (CU3) | 1 | 600 |
| PHYS | 2 | 0 |

Tuned parameters are the values fitted on validation data: four thresholds for SP, one threshold for a single-score router, three weights and a threshold for CA6, two thresholds for PHYS, plus one for each feedback variant. Trees are the nominal counts of the fitted models a router reads (600 for each boosted or all-features or structure-only forest, 300 for the direct forest).

### Verdicts

Each verdict compares SP-F with ML* on the same measure, in the realistic quantum column for B2. No overall pass or fail is derived from Part B.
- B1 classical reads: SP-F (1.15 reads per region) is higher than CA5H (1.00 reads per region).
- B2 quantum reads: SP-F (6.374 quantum reads per region) is higher than CA5H (2.115 quantum reads per region).
- B3 wall clock: SP-F (47.27 microseconds per region) is higher than CA5H (12.35 microseconds per region).

## Part C: hard subsets

PHYS is an OR of two threshold bits, spin contamination per cost and correlation index per cost, evaluated directly with no machine learning. Its thresholds are tuned on validation data like those of the other routers.

### Cost at matched error targets

Fraction of the full computation cost a router needs to reach each absolute error target (in model-eV per atom). This is a cost at matched error, not the cost of one operating point.

| router | cost at error 0.005 | cost at error 0.010 | cost at error 0.020 | cost at error 0.030 |
|---|---|---|---|---|
| SP | 60.8% | 49.4% | 32.2% | 19.1% |
| SP-F | 61.0% | 49.6% | 32.4% | 19.2% |
| ML* (CA5H) | 60.7% | 49.4% | 32.2% | 19.1% |
| CU* (CU3) | 62.4% | 51.8% | 35.4% | 21.6% |
| PHYS | 66.2% | 55.3% | 37.3% | 22.6% |

### Hard subsets

At the operating point tuned for eps = 0.010 model-eV per atom. Each router cell shows the share of the subset's correlation energy left unrouted, then the share of the subset's cost routed. C1 is defined from the label and is a diagnostic; the other subsets use features only.

| subset | regions | SP unrouted / routed cost | SP-F unrouted / routed cost | ML* (CA5H) unrouted / routed cost | CU* (CU3) unrouted / routed cost | PHYS unrouted / routed cost | unrouted share, SP-F minus ML*: mean and 95% interval |
|---|---|---|---|---|---|---|---|
| all | 15898 | 18.7% / 49.9% | 18.5% / 50.2% | 18.4% / 50.1% | 19.5% / 51.4% | 20.3% / 54.2% | +0.08% [-0.17%, +0.33%] |
| C1 label boundary | 4710 | 9.9% / 84.2% | 10.1% / 84.2% | 9.4% / 85.0% | 10.8% / 86.6% | 15.4% / 82.3% | +0.70% [+0.32%, +1.12%] |
| C2 instability onset | 5531 | 22.6% / 60.0% | 22.3% / 60.6% | 21.0% / 62.0% | 20.5% / 65.6% | 26.9% / 61.7% | +1.31% [+0.95%, +1.71%] |
| C3 correlation crossover | 3180 | 12.8% / 66.1% | 12.4% / 66.7% | 12.4% / 66.4% | 16.2% / 63.7% | 24.2% / 60.1% | -0.03% [-0.53%, +0.46%] |
| C4 hardest circuits | 3284 | 16.7% / 56.3% | 16.7% / 56.4% | 16.7% / 56.2% | 7.2% / 69.2% | 16.4% / 61.8% | +0.06% [-0.42%, +0.55%] |
| C5 ML-flat region | 3180 | 62.5% / 5.4% | 61.2% / 5.8% | 62.1% / 5.5% | 60.6% / 6.3% | 54.1% / 9.9% | -0.85% [-1.48%, -0.27%] |

A negative difference means the span program with feedback leaves less correlation energy uncomputed than ML* on that subset. The interval is the 2.5th to 97.5th percentile of the cluster-bootstrap replicates of that difference after averaging the replicates over seeds; it reflects resampling of the test structures, not variation between seeds.

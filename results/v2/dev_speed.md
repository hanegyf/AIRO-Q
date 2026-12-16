## Part B: which router is faster

Averages over 5 seeds. SP is the span-program router, SP-F is the same router with runtime feedback, ML* is CA6, the strongest cost-aware machine-learning router, CU* is CU3, the strongest cost-unaware router, and PHYS is a physics-only span program. Each error target eps is in model-eV per atom: the correlation energy per atom the router may leave uncomputed.

### Signal reads per region

| error target eps (model-eV per atom) | router | routed fraction | signals available | classical reads per region | quantum reads per region (1 read per call) | quantum reads per region (compute and uncompute of all signals) | break-even routed fraction (1 read per call) | break-even routed fraction (compute and uncompute) |
|---|---|---|---|---|---|---|---|---|
| 0.006 | SP | 67.6% | 3 | 1.11 | 1.291 | 7.748 | 50.4% | 1.4% |
| 0.006 | SP-F | 67.6% | 3 | 1.11 | 1.292 | 7.752 | 50.4% | 1.4% |
| 0.006 | ML* (CA6) | 67.9% | 3 | 1.11 | 1.294 | 7.763 | 50.1% | 1.4% |
| 0.006 | CU* (CU3) | 65.9% | 1 | 1.00 | 1.275 | 2.551 | 40.5% | 10.1% |
| 0.006 | PHYS | 68.2% | 2 | 1.34 | 1.298 | 5.190 | 72.7% | 4.5% |
| 0.010 | SP | 59.5% | 3 | 1.08 | 1.212 | 7.270 | 47.7% | 1.3% |
| 0.010 | SP-F | 59.7% | 3 | 1.08 | 1.214 | 7.281 | 47.7% | 1.3% |
| 0.010 | ML* (CA6) | 59.9% | 3 | 1.14 | 1.216 | 7.296 | 52.6% | 1.5% |
| 0.010 | CU* (CU3) | 55.5% | 1 | 1.00 | 1.170 | 2.341 | 40.5% | 10.1% |
| 0.010 | PHYS | 59.4% | 2 | 1.41 | 1.211 | 4.844 | 80.8% | 5.0% |
| 0.020 | SP | 41.8% | 3 | 1.36 | 1.015 | 6.091 | 74.8% | 2.1% |
| 0.020 | SP-F | 42.1% | 3 | 1.36 | 1.020 | 6.118 | 74.8% | 2.1% |
| 0.020 | ML* (CA6) | 41.7% | 3 | 1.15 | 1.014 | 6.086 | 53.8% | 1.5% |
| 0.020 | CU* (CU3) | 37.8% | 1 | 1.00 | 0.966 | 1.932 | 40.5% | 10.1% |
| 0.020 | PHYS | 50.1% | 2 | 1.70 | 1.112 | 4.447 | 116.7% | 7.3% |
| 0.030 | SP | 26.2% | 3 | 1.10 | 0.803 | 4.821 | 48.7% | 1.4% |
| 0.030 | SP-F | 28.4% | 3 | 1.10 | 0.837 | 5.024 | 48.7% | 1.4% |
| 0.030 | ML* (CA6) | 26.4% | 3 | 1.12 | 0.807 | 4.843 | 51.0% | 1.4% |
| 0.030 | CU* (CU3) | 24.2% | 1 | 1.00 | 0.773 | 1.546 | 40.5% | 10.1% |
| 0.030 | PHYS | 34.9% | 2 | 2.00 | 0.928 | 3.712 | 162.1% | 10.1% |

Read order of the span program at each target (the order with the fewest expected reads on validation data): eps 0.006: r i q, eps 0.010: r i q, eps 0.020: r q i, eps 0.030: r q i.

How the read counts are made. A signal is one of r, q and i. The span program reads the signals one at a time and stops as soon as the decision is settled. SP and SP-F read counts both use the static thresholds of the span program at the same eps and the validation-best order, so they are identical; only the routed fraction of SP-F differs because it comes from the feedback decisions. The stacked router CA6, when it is ML* or CU*, is credited with lazy reading: it reads its three weighted terms in turn and stops once the sum is settled against its threshold given the largest value each remaining term had on validation data. PHYS reads the spin-contamination bit first and the correlation bit only when the first is off. Every other router reads one score, counted as one read. A count can fall below 1 when the decision is settled before any read.

The break-even routed fraction is the routed fraction below which the quantum count is lower than the classical count of the same router. Quantum counts are (pi / 2) times the square root of the routed fraction times the reads per call, per region, from amplitude-amplified search. They assume coherent access to the signals and count compute plus uncompute for the realistic column.

### Decision time (wall clock)

Measured on this machine, every model and decision step single-threaded, best of 3 runs, in microseconds per region. A router's time includes every model whose output it reads and one decision step. Every router also needs the cheap solver output for the region, which is not included in these times. Reference from the dataset build: cheap solver 22.38 ms per region, exact solver 6.95 ms per region.

| router | wall clock time per region (microseconds) |
|---|---|
| PHYS | 0.00 |
| CA5H | 12.94 |
| CA5H-F | 12.94 |
| CA5R | 23.56 |
| CA5R-F | 23.56 |
| CU1 | 42.40 |
| CA1 | 42.40 |
| CA1-F | 42.40 |
| CA3 | 42.40 |
| CA3-F | 42.40 |
| CU2 | 42.50 |
| CU3 | 42.50 |
| CA2 | 42.50 |
| CA2-F | 42.50 |
| CA3A | 42.50 |
| CA3A-F | 42.50 |
| CA6 | 55.44 |
| CA6-F | 55.44 |
| SP | 55.45 |
| SP-F | 55.45 |

Model inference alone, in microseconds per region: hgb 12.94, rf_all 42.50, rf_struct 42.40, rf_direct 23.56, lookup_sp 0.02, threshold 0.00.

### Model size

| router | tuned parameters | trees |
|---|---|---|
| SP | 4 | 1200 |
| SP-F | 5 | 1200 |
| ML* (CA6) | 4 | 1200 |
| CU* (CU3) | 1 | 600 |
| PHYS | 2 | 0 |

Tuned parameters are the values fitted on validation data: four thresholds for SP, one threshold for a single-score router, three weights and a threshold for CA6, two thresholds for PHYS, plus one for each feedback variant. Trees are the nominal counts of the fitted models a router reads (600 for each boosted or all-features or structure-only forest, 300 for the direct forest).

### Verdicts

Each verdict compares SP-F with ML* on the same measure, in the realistic quantum column for B2. No overall pass or fail is derived from Part B.
- B1 classical reads: SP-F (1.16 reads per region) is equal to (within 5%) CA6 (1.13 reads per region).
- B2 quantum reads: SP-F (6.544 quantum reads per region) is equal to (within 5%) CA6 (6.497 quantum reads per region).
- B3 wall clock: SP-F (55.45 microseconds per region) is equal to (within 5%) CA6 (55.44 microseconds per region).

## Part C: hard subsets

PHYS is an OR of two threshold bits, spin contamination per cost and correlation index per cost, evaluated directly with no machine learning. Its thresholds are tuned on validation data like those of the other routers.

### Cost at matched error targets

Fraction of the full computation cost a router needs to reach each absolute error target (in model-eV per atom). This is a cost at matched error, not the cost of one operating point.

| router | cost at error 0.005 | cost at error 0.010 | cost at error 0.020 | cost at error 0.030 |
|---|---|---|---|---|
| SP | 64.3% | 52.5% | 35.0% | 21.5% |
| SP-F | 64.5% | 52.7% | 35.2% | 21.7% |
| ML* (CA6) | 64.2% | 52.4% | 34.9% | 21.5% |
| CU* (CU3) | 65.7% | 55.0% | 38.1% | 24.2% |
| PHYS | 69.8% | 58.5% | 40.4% | 25.1% |

### Hard subsets

At the operating point tuned for eps = 0.010 model-eV per atom. Each router cell shows the share of the subset's correlation energy left unrouted, then the share of the subset's cost routed. C1 is defined from the label and is a diagnostic; the other subsets use features only.

| subset | regions | SP unrouted / routed cost | SP-F unrouted / routed cost | ML* (CA6) unrouted / routed cost | CU* (CU3) unrouted / routed cost | PHYS unrouted / routed cost | unrouted share, SP-F minus ML*: mean and 95% interval |
|---|---|---|---|---|---|---|---|
| all | 3992 | 18.7% / 52.3% | 18.6% / 52.6% | 18.1% / 52.8% | 20.5% / 53.0% | 21.8% / 55.3% | +0.49% [+0.08%, +0.93%] |
| C1 label boundary | 1268 | 8.3% / 86.3% | 8.7% / 85.9% | 7.4% / 87.5% | 10.9% / 86.2% | 17.7% / 79.5% | +1.30% [+0.60%, +2.05%] |
| C2 instability onset | 1465 | 25.2% / 55.8% | 25.3% / 56.0% | 23.4% / 58.0% | 26.1% / 57.8% | 31.4% / 56.4% | +1.96% [+1.20%, +2.77%] |
| C3 correlation crossover | 798 | 10.2% / 73.2% | 10.4% / 73.3% | 10.5% / 72.6% | 14.6% / 69.7% | 22.3% / 66.8% | -0.14% [-0.91%, +0.63%] |
| C4 hardest circuits | 816 | 16.8% / 58.2% | 16.7% / 58.6% | 15.7% / 59.5% | 6.4% / 72.7% | 17.9% / 62.9% | +1.01% [+0.02%, +2.09%] |
| C5 ML-flat region | 799 | 65.4% / 6.1% | 63.6% / 6.9% | 63.8% / 6.7% | 62.1% / 7.7% | 56.9% / 11.2% | -0.13% [-1.27%, +1.08%] |

A negative difference means the span program with feedback leaves less correlation energy uncomputed than ML* on that subset. The interval is the 2.5th to 97.5th percentile of the cluster-bootstrap replicates of that difference after averaging the replicates over seeds; it reflects resampling of the test structures, not variation between seeds.

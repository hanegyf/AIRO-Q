# Final evaluation report

Provenance: test file data/processed/dataset_heldout.csv.gz, sha256 f621548dbd642759e20c29f2c568bdd7649aaa6a4c5b0ce6dcb765313fe13348, commit 6ea0847c4d2b06134cd7437889b2d14c28f88738, test regions 15898.
Candidate (SP*): SP-F. Strongest cost-aware machine learning router (ML*): CA5H. Strongest cost-unaware router: CU3.
Seeds in the in-distribution test: 5. Tables show mean compute cost, lower is better.

## In-distribution, cost at absolute error targets

| router | 0.005 | 0.010 | 0.020 | 0.030 |
|---|---|---|---|---|
| Oracle | 0.5992 | 0.4847 | 0.3140 | 0.1849 |
| CA5H | 0.6072 | 0.4936 | 0.3221 | 0.1909 |
| CA6 | 0.6072 | 0.4938 | 0.3220 | 0.1908 |
| CA5R | 0.6076 | 0.4941 | 0.3225 | 0.1907 |
| SP | 0.6083 | 0.4942 | 0.3223 | 0.1909 |
| ABL-mono | 0.6083 | 0.4942 | 0.3223 | 0.1909 |
| CA2 | 0.6088 | 0.4955 | 0.3231 | 0.1912 |
| CA5H-F | 0.6088 | 0.4953 | 0.3244 | 0.1916 |
| CA6-F | 0.6088 | 0.4953 | 0.3244 | 0.1916 |
| CA4 | 0.6078 | 0.4961 | 0.3238 | 0.1926 |
| SP-F | 0.6099 | 0.4959 | 0.3245 | 0.1917 |
| CA5R-F | 0.6093 | 0.4966 | 0.3250 | 0.1926 |
| CA2-F | 0.6113 | 0.4981 | 0.3263 | 0.1928 |
| CA1 | 0.6188 | 0.5023 | 0.3270 | 0.1932 |
| CA1-F | 0.6206 | 0.5044 | 0.3300 | 0.1953 |
| CA3A | 0.6317 | 0.5146 | 0.3366 | 0.2033 |
| CA3A-F | 0.6318 | 0.5156 | 0.3372 | 0.2042 |
| CU3 | 0.6235 | 0.5185 | 0.3540 | 0.2164 |
| CA3 | 0.6473 | 0.5232 | 0.3399 | 0.2051 |
| CA3-F | 0.6472 | 0.5235 | 0.3406 | 0.2061 |
| CU2 | 0.6789 | 0.5321 | 0.3455 | 0.2161 |
| CU1 | 0.6995 | 0.5507 | 0.3510 | 0.2170 |

## Leave-one-system-out, cost at relative error targets (mean over held-out systems)

| router | 0.10 | 0.20 | 0.40 |
|---|---|---|---|
| CA6-F | 0.6577 | 0.5393 | 0.3584 |
| SP-F | 0.6580 | 0.5404 | 0.3580 |
| CA5H-F | 0.6579 | 0.5401 | 0.3591 |
| CA5R-F | 0.6611 | 0.5413 | 0.3703 |
| CA1-F | 0.7448 | 0.5568 | 0.3681 |
| CA4 | 0.7698 | 0.5650 | 0.3561 |
| Oracle | 0.7736 | 0.5940 | 0.3354 |
| SP | 0.7901 | 0.6155 | 0.3568 |
| ABL-mono | 0.7901 | 0.6157 | 0.3569 |
| CA3A | 0.7762 | 0.6119 | 0.3771 |
| CA2-F | 0.7902 | 0.6151 | 0.3692 |
| CA3A-F | 0.7923 | 0.6221 | 0.3784 |
| CU2 | 0.7721 | 0.6203 | 0.4097 |
| CA3-F | 0.8094 | 0.6173 | 0.3906 |
| CA3 | 0.7836 | 0.6306 | 0.4082 |
| CA2 | 0.7880 | 0.6882 | 0.3571 |
| CA6 | 0.7890 | 0.6906 | 0.3568 |
| CA5H | 0.7895 | 0.6914 | 0.3575 |
| CA5R | 0.7903 | 0.6914 | 0.3583 |
| CU1 | 0.8024 | 0.6588 | 0.4376 |
| CU3 | 0.8116 | 0.7211 | 0.3962 |
| CA1 | 0.8580 | 0.6993 | 0.4513 |

## shift_temperature, cost at relative error targets

| router | 0.10 | 0.20 | 0.40 |
|---|---|---|---|
| Oracle | 0.5985 | 0.4811 | 0.3036 |
| CA5H | 0.6117 | 0.4957 | 0.3177 |
| CA6 | 0.6126 | 0.4959 | 0.3172 |
| ABL-mono | 0.6127 | 0.4959 | 0.3181 |
| SP | 0.6127 | 0.4960 | 0.3181 |
| CA5R | 0.6133 | 0.4963 | 0.3185 |
| CA2 | 0.6177 | 0.4984 | 0.3176 |
| CA4 | 0.6181 | 0.4983 | 0.3179 |
| CA6-F | 0.6173 | 0.4991 | 0.3197 |
| CA5H-F | 0.6172 | 0.4989 | 0.3203 |
| SP-F | 0.6172 | 0.5001 | 0.3201 |
| CA5R-F | 0.6178 | 0.5016 | 0.3215 |
| CA2-F | 0.6210 | 0.5026 | 0.3197 |
| CA1 | 0.6388 | 0.5124 | 0.3247 |
| CA1-F | 0.6386 | 0.5149 | 0.3273 |
| CA3A | 0.6383 | 0.5190 | 0.3317 |
| CA3A-F | 0.6492 | 0.5197 | 0.3326 |
| CU3 | 0.6358 | 0.5258 | 0.3488 |
| CA3 | 0.6594 | 0.5276 | 0.3359 |
| CA3-F | 0.6607 | 0.5285 | 0.3363 |
| CU2 | 0.6866 | 0.5410 | 0.3450 |
| CU1 | 0.7278 | 0.5639 | 0.3528 |

## shift_vacancy, cost at relative error targets

| router | 0.10 | 0.20 | 0.40 |
|---|---|---|---|
| Oracle | 0.5749 | 0.4601 | 0.2897 |
| CA6 | 0.5868 | 0.4710 | 0.2991 |
| CA5H | 0.5874 | 0.4711 | 0.2991 |
| ABL-mono | 0.5887 | 0.4710 | 0.3003 |
| SP | 0.5887 | 0.4711 | 0.3002 |
| CA5R | 0.5872 | 0.4728 | 0.3003 |
| CA6-F | 0.5881 | 0.4732 | 0.3016 |
| CA5H-F | 0.5883 | 0.4733 | 0.3017 |
| SP-F | 0.5891 | 0.4734 | 0.3020 |
| CA4 | 0.5901 | 0.4757 | 0.3000 |
| CA2 | 0.5909 | 0.4752 | 0.3005 |
| CA5R-F | 0.5890 | 0.4753 | 0.3035 |
| CA2-F | 0.5921 | 0.4774 | 0.3033 |
| CA1 | 0.6112 | 0.4878 | 0.3079 |
| CA1-F | 0.6106 | 0.4897 | 0.3108 |
| CU3 | 0.6038 | 0.4967 | 0.3294 |
| CA3A | 0.6275 | 0.4946 | 0.3118 |
| CA3 | 0.6425 | 0.5022 | 0.3165 |
| CA3-F | 0.6415 | 0.5025 | 0.3172 |
| CA3A-F | 0.6559 | 0.4949 | 0.3123 |
| CU2 | 0.7005 | 0.5255 | 0.3233 |
| CU1 | 0.7264 | 0.5422 | 0.3325 |

## Criteria for SP-F against CA5H

Criterion 1: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0027, 0.0023, 0.0024, 0.0008.

Criterion 2: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.4%, +0.5%, +0.7%, +0.5%; 95% interval low: +0.4%, +0.4%, +0.6%, +0.2%, high: +0.5%, +0.6%, +0.9%, +0.7%.

Criterion 3: FAIL. Overall result over leave-one-system-out and the two shift tests.
- Leave-one-system-out: FAIL. Wins 12, losses 18. Relative difference, mean: -12.9%, -14.1%, -0.3%; 95% interval low: -13.5%, -15.4%, -5.0%, high: -11.5%, -7.3%, +2.9%.
- Temperature shift: FAIL. Wins 0, losses 3. Relative difference, mean: +0.9%, +0.9%, +0.8%; 95% interval low: +0.6%, +0.6%, +0.5%, high: +1.2%, +1.2%, +1.0%.
- Vacancy shift: FAIL. Wins 0, losses 3. Relative difference, mean: +0.3%, +0.5%, +1.1%; 95% interval low: +0.1%, +0.3%, +0.8%, high: +0.6%, +0.7%, +1.4%.

## SP-F against the strongest cost-unaware router (CU3)

Criterion 1 (vs cost-unaware): PASS. The candidate is cheaper at 4 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: -0.0136, -0.0226, -0.0296, -0.0247.

Criterion 2 (vs cost-unaware): PASS. Relative cost difference per target (negative means the candidate is cheaper), mean: -2.2%, -4.3%, -8.4%, -11.4%; 95% interval low: -2.5%, -4.8%, -9.0%, -12.3%, high: -1.9%, -3.9%, -7.8%, -10.6%.

## SP-F against the strongest feedback comparator (CA5H-F)

Criterion 1 (vs feedback): FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0011, 0.0006, 0.0001, 0.0000.

Criterion 2 (vs feedback): FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.2%, +0.1%, +0.0%, +0.0%; 95% interval low: +0.1%, +0.1%, -0.0%, -0.0%, high: +0.3%, +0.2%, +0.1%, +0.1%.

Criterion 3 (vs feedback): FAIL. Overall result over leave-one-system-out and the two shift tests.
- Leave-one-system-out: PASS. Wins 20, losses 10. Relative difference, mean: +0.0%, +0.0%, -0.2%; 95% interval low: -0.1%, -0.1%, -1.3%, high: +0.1%, +0.1%, -0.1%.
- Temperature shift: FAIL. Wins 1, losses 2. Relative difference, mean: +0.0%, +0.2%, -0.0%; 95% interval low: -0.1%, +0.1%, -0.2%, high: +0.1%, +0.4%, +0.1%.
- Vacancy shift: FAIL. Wins 0, losses 3. Relative difference, mean: +0.1%, +0.0%, +0.1%; 95% interval low: +0.0%, -0.1%, -0.1%, high: +0.3%, +0.2%, +0.3%.

## Ablation: SP-F against each variant

### ABL-mono

Mean cost at the absolute targets: 0.6083, 0.4942, 0.3223, 0.1909.

Criterion 1 vs ABL-mono: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0016, 0.0018, 0.0022, 0.0008.

Criterion 2 vs ABL-mono: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.3%, +0.4%, +0.6%, +0.4%; 95% interval low: +0.2%, +0.3%, +0.5%, +0.2%, high: +0.3%, +0.4%, +0.8%, +0.7%.

### CA6

Mean cost at the absolute targets: 0.6072, 0.4938, 0.3220, 0.1908.

Criterion 1 vs CA6: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0028, 0.0022, 0.0024, 0.0009.

Criterion 2 vs CA6: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.5%, +0.4%, +0.7%, +0.5%; 95% interval low: +0.4%, +0.4%, +0.6%, +0.2%, high: +0.5%, +0.5%, +0.9%, +0.7%.

### CA6-F

Mean cost at the absolute targets: 0.6088, 0.4953, 0.3244, 0.1916.

Criterion 1 vs CA6-F: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0011, 0.0006, 0.0001, 0.0001.

Criterion 2 vs CA6-F: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.2%, +0.1%, +0.0%, +0.0%; 95% interval low: +0.1%, +0.1%, -0.0%, -0.0%, high: +0.3%, +0.2%, +0.1%, +0.1%.

### SP

Mean cost at the absolute targets: 0.6083, 0.4942, 0.3223, 0.1909.

Criterion 1 vs SP: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0016, 0.0018, 0.0022, 0.0008.

Criterion 2 vs SP: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.3%, +0.4%, +0.6%, +0.4%; 95% interval low: +0.2%, +0.3%, +0.5%, +0.2%, high: +0.3%, +0.4%, +0.8%, +0.7%.

## Attribution (criterion 4)

Any difference between SP-F and a comparator comes from the routing function and its bits, and not from the span-program mechanism. Cost difference between SP (static) and ABL-mono per target (negative means SP is cheaper): 0.0000, 0.0000, 0.0000, 0.0000.


# Final evaluation report

Provenance: test file dev, sha256 824391918a870a005a21b1394990564e34c49efac7b56bd03e36f7493ef0c417, commit 89802e4b5e890c61021809608717c04943bec645, test regions 3992.
Candidate (SP*): SP-F. Strongest cost-aware machine learning router (ML*): CA6. Strongest cost-unaware router: CU3.
Seeds in the in-distribution test: 5. Tables show mean compute cost, lower is better.

## In-distribution, cost at absolute error targets

| router | 0.005 | 0.010 | 0.020 | 0.030 |
|---|---|---|---|---|
| Oracle | 0.6349 | 0.5165 | 0.3418 | 0.2080 |
| CA6 | 0.6416 | 0.5243 | 0.3493 | 0.2149 |
| CA5H | 0.6419 | 0.5243 | 0.3493 | 0.2150 |
| CA5R | 0.6415 | 0.5246 | 0.3505 | 0.2147 |
| SP | 0.6427 | 0.5250 | 0.3497 | 0.2152 |
| ABL-mono | 0.6427 | 0.5250 | 0.3497 | 0.2153 |
| CA4 | 0.6424 | 0.5262 | 0.3505 | 0.2158 |
| CA2 | 0.6431 | 0.5258 | 0.3508 | 0.2160 |
| CA5H-F | 0.6439 | 0.5266 | 0.3521 | 0.2167 |
| CA6-F | 0.6435 | 0.5269 | 0.3523 | 0.2168 |
| SP-F | 0.6450 | 0.5274 | 0.3524 | 0.2169 |
| CA5R-F | 0.6443 | 0.5274 | 0.3533 | 0.2180 |
| CA2-F | 0.6449 | 0.5287 | 0.3551 | 0.2194 |
| CA1 | 0.6514 | 0.5333 | 0.3546 | 0.2183 |
| CA1-F | 0.6536 | 0.5353 | 0.3601 | 0.2226 |
| CA3A-F | 0.6673 | 0.5488 | 0.3663 | 0.2300 |
| CA3A | 0.6672 | 0.5489 | 0.3668 | 0.2296 |
| CU3 | 0.6570 | 0.5497 | 0.3811 | 0.2420 |
| CA3 | 0.6775 | 0.5549 | 0.3713 | 0.2315 |
| CA3-F | 0.6786 | 0.5552 | 0.3710 | 0.2315 |
| CU2 | 0.7119 | 0.5654 | 0.3746 | 0.2409 |
| CU1 | 0.7286 | 0.5802 | 0.3807 | 0.2409 |

## Leave-one-system-out, cost at relative error targets (mean over held-out systems)

| router | 0.10 | 0.20 | 0.40 |
|---|---|---|---|
| CA4 | 0.7721 | 0.5678 | 0.3566 |
| CA6-F | 0.7980 | 0.5426 | 0.3616 |
| SP-F | 0.7981 | 0.5428 | 0.3614 |
| CA5H-F | 0.7982 | 0.5431 | 0.3619 |
| CA5R-F | 0.8017 | 0.5473 | 0.3635 |
| Oracle | 0.7808 | 0.5969 | 0.3375 |
| CA3A | 0.7871 | 0.6043 | 0.3805 |
| CA3A-F | 0.7897 | 0.6195 | 0.3799 |
| CA3-F | 0.7717 | 0.6326 | 0.3976 |
| CU2 | 0.7713 | 0.6212 | 0.4100 |
| CA3 | 0.7722 | 0.6333 | 0.4158 |
| CA2 | 0.8523 | 0.6934 | 0.3575 |
| CU1 | 0.8051 | 0.6596 | 0.4386 |
| CA6 | 0.8530 | 0.6946 | 0.3584 |
| CA1-F | 0.8259 | 0.7102 | 0.3705 |
| SP | 0.8533 | 0.6956 | 0.3583 |
| ABL-mono | 0.8533 | 0.6956 | 0.3583 |
| CA5H | 0.8536 | 0.6947 | 0.3593 |
| CA5R | 0.8548 | 0.6971 | 0.3600 |
| CA2-F | 0.8550 | 0.6971 | 0.3609 |
| CU3 | 0.8720 | 0.7226 | 0.3969 |
| CA1 | 0.8636 | 0.7080 | 0.4536 |

## shift_temperature, cost at relative error targets

| router | 0.10 | 0.20 | 0.40 |
|---|---|---|---|
| Oracle | 0.6166 | 0.4944 | 0.3119 |
| CA6 | 0.6279 | 0.5077 | 0.3257 |
| CA5H | 0.6276 | 0.5070 | 0.3268 |
| SP | 0.6285 | 0.5078 | 0.3259 |
| ABL-mono | 0.6285 | 0.5078 | 0.3259 |
| CA5R | 0.6297 | 0.5082 | 0.3261 |
| CA5H-F | 0.6303 | 0.5078 | 0.3276 |
| CA6-F | 0.6299 | 0.5085 | 0.3274 |
| CA2 | 0.6315 | 0.5090 | 0.3255 |
| CA4 | 0.6317 | 0.5092 | 0.3255 |
| SP-F | 0.6306 | 0.5089 | 0.3278 |
| CA5R-F | 0.6312 | 0.5100 | 0.3284 |
| CA2-F | 0.6335 | 0.5113 | 0.3273 |
| CA1 | 0.6420 | 0.5173 | 0.3293 |
| CA1-F | 0.6439 | 0.5184 | 0.3317 |
| CA3A-F | 0.6553 | 0.5301 | 0.3420 |
| CA3A | 0.6560 | 0.5303 | 0.3413 |
| CU3 | 0.6472 | 0.5312 | 0.3516 |
| CA3 | 0.6656 | 0.5309 | 0.3432 |
| CA3-F | 0.6682 | 0.5314 | 0.3436 |
| CU2 | 0.6974 | 0.5499 | 0.3504 |
| CU1 | 0.7324 | 0.5677 | 0.3573 |

## shift_vacancy, cost at relative error targets

| router | 0.10 | 0.20 | 0.40 |
|---|---|---|---|
| Oracle | 0.6228 | 0.5017 | 0.3191 |
| CA6 | 0.6292 | 0.5137 | 0.3288 |
| CA5H | 0.6296 | 0.5138 | 0.3287 |
| SP | 0.6300 | 0.5138 | 0.3286 |
| ABL-mono | 0.6300 | 0.5138 | 0.3286 |
| CA6-F | 0.6323 | 0.5149 | 0.3306 |
| CA5H-F | 0.6325 | 0.5151 | 0.3308 |
| CA5R | 0.6341 | 0.5133 | 0.3313 |
| SP-F | 0.6332 | 0.5154 | 0.3321 |
| CA2 | 0.6357 | 0.5157 | 0.3323 |
| CA4 | 0.6356 | 0.5160 | 0.3331 |
| CA5R-F | 0.6355 | 0.5156 | 0.3337 |
| CA2-F | 0.6375 | 0.5180 | 0.3349 |
| CA1 | 0.6477 | 0.5258 | 0.3381 |
| CA1-F | 0.6506 | 0.5281 | 0.3408 |
| CA3A | 0.6492 | 0.5341 | 0.3457 |
| CA3A-F | 0.6683 | 0.5341 | 0.3452 |
| CU3 | 0.6548 | 0.5437 | 0.3591 |
| CA3-F | 0.6701 | 0.5411 | 0.3503 |
| CA3 | 0.6691 | 0.5422 | 0.3504 |
| CU2 | 0.7121 | 0.5524 | 0.3602 |
| CU1 | 0.7290 | 0.5654 | 0.3682 |

## Criteria for SP-F against CA6

Criterion 1: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0034, 0.0031, 0.0030, 0.0019.

Criterion 2: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.5%, +0.6%, +0.9%, +1.1%; 95% interval low: +0.4%, +0.4%, +0.7%, +0.7%, high: +0.7%, +0.8%, +1.2%, +1.6%.

Criterion 3: FAIL. Overall result over leave-one-system-out and the two shift tests.
- Leave-one-system-out: FAIL. Wins 9, losses 19. Relative difference, mean: -5.0%, -12.3%, +0.9%; 95% interval low: -7.7%, -15.9%, -3.5%, high: +0.4%, -4.2%, +3.3%.
- Temperature shift: FAIL. Wins 0, losses 3. Relative difference, mean: +0.4%, +0.3%, +0.7%; 95% interval low: -0.0%, -0.3%, +0.3%, high: +0.8%, +0.7%, +1.3%.
- Vacancy shift: FAIL. Wins 0, losses 3. Relative difference, mean: +0.5%, +0.4%, +1.0%; 95% interval low: +0.3%, +0.0%, +0.3%, high: +0.9%, +0.7%, +1.6%.

## SP-F against the strongest cost-unaware router (CU3)

Criterion 1 (vs cost-unaware): PASS. The candidate is cheaper at 4 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: -0.0120, -0.0223, -0.0287, -0.0251.

Criterion 2 (vs cost-unaware): PASS. Relative cost difference per target (negative means the candidate is cheaper), mean: -1.8%, -4.0%, -7.4%, -10.3%; 95% interval low: -2.4%, -4.8%, -8.6%, -11.9%, high: -1.3%, -3.2%, -6.5%, -8.7%.

## SP-F against the strongest feedback comparator (CA5H-F)

Criterion 1 (vs feedback): FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0011, 0.0008, 0.0002, 0.0002.

Criterion 2 (vs feedback): FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.2%, +0.1%, +0.1%, +0.1%; 95% interval low: +0.1%, +0.0%, -0.0%, +0.0%, high: +0.3%, +0.2%, +0.2%, +0.4%.

Criterion 3 (vs feedback): FAIL. Overall result over leave-one-system-out and the two shift tests.
- Leave-one-system-out: PASS. Wins 15, losses 13. Relative difference, mean: +0.0%, +0.9%, +0.0%; 95% interval low: -1.5%, -1.6%, -0.3%, high: +2.5%, +6.1%, +2.1%.
- Temperature shift: FAIL. Wins 0, losses 3. Relative difference, mean: +0.1%, +0.2%, +0.1%; 95% interval low: -0.2%, -0.1%, -0.2%, high: +0.3%, +0.5%, +0.4%.
- Vacancy shift: FAIL. Wins 0, losses 3. Relative difference, mean: +0.1%, +0.1%, +0.4%; 95% interval low: -0.0%, -0.1%, +0.0%, high: +0.3%, +0.4%, +0.8%.

## Ablation: SP-F against each variant

### ABL-mono

Mean cost at the absolute targets: 0.6427, 0.5250, 0.3497, 0.2153.

Criterion 1 vs ABL-mono: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0023, 0.0024, 0.0027, 0.0016.

Criterion 2 vs ABL-mono: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.4%, +0.5%, +0.8%, +0.9%; 95% interval low: +0.3%, +0.3%, +0.5%, +0.6%, high: +0.5%, +0.6%, +1.1%, +1.4%.

### CA6

Mean cost at the absolute targets: 0.6416, 0.5243, 0.3493, 0.2149.

Criterion 1 vs CA6: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0034, 0.0031, 0.0030, 0.0019.

Criterion 2 vs CA6: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.5%, +0.6%, +0.9%, +1.1%; 95% interval low: +0.4%, +0.4%, +0.7%, +0.7%, high: +0.7%, +0.8%, +1.2%, +1.6%.

### CA6-F

Mean cost at the absolute targets: 0.6435, 0.5269, 0.3523, 0.2168.

Criterion 1 vs CA6-F: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0015, 0.0005, 0.0001, 0.0001.

Criterion 2 vs CA6-F: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.2%, +0.1%, +0.0%, +0.1%; 95% interval low: +0.1%, -0.0%, -0.1%, -0.1%, high: +0.4%, +0.2%, +0.2%, +0.3%.

### SP

Mean cost at the absolute targets: 0.6427, 0.5250, 0.3497, 0.2152.

Criterion 1 vs SP: FAIL. The candidate is cheaper at 0 of 4 error targets. Cost difference (candidate minus rival, negative is better) per target: 0.0023, 0.0024, 0.0027, 0.0016.

Criterion 2 vs SP: FAIL. Relative cost difference per target (negative means the candidate is cheaper), mean: +0.4%, +0.5%, +0.8%, +1.0%; 95% interval low: +0.3%, +0.3%, +0.5%, +0.6%, high: +0.5%, +0.6%, +1.1%, +1.4%.

## Attribution (criterion 4)

Any difference between SP-F and a comparator comes from the routing function and its bits, and not from the span-program mechanism. Cost difference between SP (static) and ABL-mono per target (negative means SP is cheaper): 0.0000, 0.0000, 0.0000, -0.0001.


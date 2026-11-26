# v5 verdicts, tag dev

## T6-dev

12118 regions, 4125 critical, 500 bases, seeds used [20261007], 10000 bootstrap replicates (seed 778), SP-C certifies 0.593 of the regions.

| member | cost | misses over seeds | max missed E_c/n | hindsight cost | diff vs SP-C [95%] |
|---|---|---|---|---|---|
| SP-C | 0.3603 | 0 | 0.0000 | - | - |
| oracle | 0.2936 | 0 | 0 | - | - |
| reg-pooled | 0.3526 | 15 | 0.0833 | 0.4378 | -0.0077 [-0.0127, -0.0029] |
| reg-loso | 0.4130 | 1 | 0.0702 | 0.4015 | +0.0527 [+0.0454, +0.0602] |
| q95-pooled | 0.3671 | 2 | 0.0725 | 0.3750 | +0.0067 [+0.0035, +0.0100] |
| q95-loso | 0.3702 | 2 | 0.0706 | 0.3693 | +0.0099 [+0.0060, +0.0139] |
| clf-pooled | 0.3547 | 2 | 0.0707 | 0.3641 | -0.0056 [-0.0081, -0.0031] |
| clf-loso | 0.3541 | 0 | 0.0000 | 0.3519 | -0.0063 [-0.0085, -0.0043] |

Context (matched error 0.01): SP-C ranked by ub 0.4814, reg-pooled seed 1 0.4766.

Status: LOSS (a safe ML router is significantly cheaper); safe members: clf-loso; Holm: not in the family.

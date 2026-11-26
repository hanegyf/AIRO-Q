# v5 verdicts, tag dev

## T6-dev

12118 regions, 4125 critical, 500 bases, seeds used [20261007], 2000 bootstrap replicates (seed 778), SP-C certifies 0.607 of the regions.

| member | cost | misses over seeds | max missed E_c/n | hindsight cost | diff vs SP-C [95%] |
|---|---|---|---|---|---|
| SP-C | 0.3475 | 0 | 0.0000 | - | - |
| oracle | 0.2936 | 0 | 0 | - | - |
| reg-pooled | 0.3623 | 4 | 0.0833 | 0.4280 | +0.0148 [+0.0101, +0.0196] |
| reg-loso | 0.4203 | 0 | 0.0000 | 0.3729 | +0.0729 [+0.0647, +0.0821] |
| q95-pooled | 0.3554 | 1 | 0.0711 | 0.3628 | +0.0079 [+0.0047, +0.0111] |
| q95-loso | 0.3731 | 1 | 0.0702 | 0.3524 | +0.0256 [+0.0217, +0.0299] |
| clf-pooled | 0.3381 | 2 | 0.0720 | 0.3420 | -0.0093 [-0.0123, -0.0067] |
| clf-loso | 0.3457 | 0 | 0.0000 | 0.3333 | -0.0018 [-0.0034, -0.0002] |

Context (matched error 0.01): SP-C ranked by ub 0.4804, reg-pooled seed 1 0.4761.

Status: LOSS (a safe ML router is significantly cheaper); safe members: clf-loso, reg-loso; Holm: not in the family.

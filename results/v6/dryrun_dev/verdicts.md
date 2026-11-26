# v6 verdicts (DRY RUN on dev)

3072 regions, 1042 critical, 125 bases, systems ['Co-Al', 'Fe-Al', 'Fe-Cr', 'Nb-Mo', 'Ni-Al', 'Ni-Co', 'Ni-Cr', 'Ni-Fe', 'Ti-Al', 'Ti-V']; oracle cost 0.2942.

## WIT: WIN (every safe ML router is significantly costlier); cost 0.3457, misses [0, 0, 0, 0, 0], max missed 0.0000

| ML member | cost | misses (seeds) | ML minus router [95%] |
|---|---|---|---|
| reg-pooled | 0.3515 | [0, 2, 2, 1, 2] | +0.0058 [-0.0008, +0.0127] |
| reg-loso | 0.3936 | [0, 0, 0, 0, 0] | +0.0479 [+0.0383, +0.0583] |
| q95-pooled | 0.3631 | [0, 0, 0, 0, 0] | +0.0175 [+0.0121, +0.0234] |
| q95-loso | 0.3688 | [0, 0, 0, 0, 0] | +0.0231 [+0.0166, +0.0302] |
| clf-pooled | 0.3476 | [0, 0, 0, 0, 0] | +0.0020 [+0.0001, +0.0040] |
| clf-loso | 0.3528 | [0, 0, 0, 0, 0] | +0.0071 [+0.0035, +0.0112] |

## AND: WIN (every safe ML router is significantly costlier); cost 0.3454, misses [0, 0, 0, 0, 0], max missed 0.0000

| ML member | cost | misses (seeds) | ML minus router [95%] |
|---|---|---|---|
| reg-pooled | 0.3515 | [0, 2, 2, 1, 2] | +0.0061 [-0.0002, +0.0128] |
| reg-loso | 0.3936 | [0, 0, 0, 0, 0] | +0.0482 [+0.0387, +0.0583] |
| q95-pooled | 0.3631 | [0, 0, 0, 0, 0] | +0.0177 [+0.0121, +0.0239] |
| q95-loso | 0.3688 | [0, 0, 0, 0, 0] | +0.0234 [+0.0168, +0.0306] |
| clf-pooled | 0.3476 | [0, 0, 0, 0, 0] | +0.0022 [+0.0007, +0.0040] |
| clf-loso | 0.3528 | [0, 0, 0, 0, 0] | +0.0074 [+0.0037, +0.0115] |

## WIT-bool: WIN (every safe ML router is significantly costlier); cost 0.3454, misses [0, 0, 0, 0, 0], max missed 0.0000

| ML member | cost | misses (seeds) | ML minus router [95%] |
|---|---|---|---|
| reg-pooled | 0.3515 | [0, 2, 2, 1, 2] | +0.0061 [-0.0002, +0.0128] |
| reg-loso | 0.3936 | [0, 0, 0, 0, 0] | +0.0482 [+0.0387, +0.0583] |
| q95-pooled | 0.3631 | [0, 0, 0, 0, 0] | +0.0177 [+0.0121, +0.0239] |
| q95-loso | 0.3688 | [0, 0, 0, 0, 0] | +0.0234 [+0.0168, +0.0306] |
| clf-pooled | 0.3476 | [0, 0, 0, 0, 0] | +0.0022 [+0.0007, +0.0040] |
| clf-loso | 0.3528 | [0, 0, 0, 0, 0] | +0.0074 [+0.0037, +0.0115] |

## LIN: WIN (every safe ML router is significantly costlier); cost 0.3451, misses [0, 0, 0, 0, 0], max missed 0.0000

| ML member | cost | misses (seeds) | ML minus router [95%] |
|---|---|---|---|
| reg-pooled | 0.3515 | [0, 2, 2, 1, 2] | +0.0064 [-0.0000, +0.0131] |
| reg-loso | 0.3936 | [0, 0, 0, 0, 0] | +0.0485 [+0.0389, +0.0588] |
| q95-pooled | 0.3631 | [0, 0, 0, 0, 0] | +0.0181 [+0.0125, +0.0241] |
| q95-loso | 0.3688 | [0, 0, 0, 0, 0] | +0.0237 [+0.0171, +0.0309] |
| clf-pooled | 0.3476 | [0, 0, 0, 0, 0] | +0.0026 [+0.0009, +0.0044] |
| clf-loso | 0.3528 | [0, 0, 0, 0, 0] | +0.0077 [+0.0040, +0.0119] |

## ML-leaf: TIE (cost difference not significant); cost 0.3479, misses [0, 0, 0, 0, 0], max missed 0.0000

| ML member | cost | misses (seeds) | ML minus router [95%] |
|---|---|---|---|
| reg-pooled | 0.3515 | [0, 2, 2, 1, 2] | +0.0036 [-0.0030, +0.0105] |
| reg-loso | 0.3936 | [0, 0, 0, 0, 0] | +0.0457 [+0.0359, +0.0560] |
| q95-pooled | 0.3631 | [0, 0, 0, 0, 0] | +0.0152 [+0.0093, +0.0216] |
| q95-loso | 0.3688 | [0, 0, 0, 0, 0] | +0.0209 [+0.0141, +0.0283] |
| clf-pooled | 0.3476 | [0, 0, 0, 0, 0] | -0.0003 [-0.0008, +0.0003] |
| clf-loso | 0.3528 | [0, 0, 0, 0, 0] | +0.0049 [+0.0011, +0.0090] |

## SP-C: LOSS (a safe ML router is significantly cheaper); cost 0.3688, misses [0, 0, 0, 0, 0], max missed 0.0000

| ML member | cost | misses (seeds) | ML minus router [95%] |
|---|---|---|---|
| reg-pooled | 0.3515 | [0, 2, 2, 1, 2] | -0.0173 [-0.0274, -0.0076] |
| reg-loso | 0.3936 | [0, 0, 0, 0, 0] | +0.0248 [+0.0147, +0.0349] |
| q95-pooled | 0.3631 | [0, 0, 0, 0, 0] | -0.0056 [-0.0119, +0.0004] |
| q95-loso | 0.3688 | [0, 0, 0, 0, 0] | +0.0000 [-0.0067, +0.0064] |
| clf-pooled | 0.3476 | [0, 0, 0, 0, 0] | -0.0211 [-0.0283, -0.0143] |
| clf-loso | 0.3528 | [0, 0, 0, 0, 0] | -0.0160 [-0.0215, -0.0107] |

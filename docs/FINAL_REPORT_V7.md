# AIRO-Q v7: final report

Date: 2026-11-26. Branch `v7`. Freeze commit dd56e8a. Binding spec: spec/ACCEPTANCE_V7.md. Evidence: results/v7/.

## 1. Result

The pre-registered v7 span program AND wins the primary test on the fresh held-out set HO7-new.

- AND = AND(NOT C, OR(K, M)). C is the SDP certificate "the region is not critical". K is the Krylov certificate "the region is critical". M is an ML leaf.
- Total cost (fraction of the all-quantum cost, mean over 5 seeds): AND 0.2442 with 0 missed critical regions. The industry-practice ML router IND costs 0.6903 and misses 4 critical regions (seeds 2, 3 and 5).
- Status: WIN. Because IND is not safe, the rule labels this a "safety WIN". The cost difference is also significant: IND minus AND = +0.446 [+0.403, +0.489] (95% cluster bootstrap, 10,000 replicates).
- Secondary, industry family: WIN. The safe members (IND-RF 0.9036, IND-reg 0.7488, IND-MP2 0.7185) are all significantly costlier.
- Secondary, all ML members, research-grade ones included: WIN. This is the first held-out WIN against the research-grade ML in v1 to v7. The cheapest safe research-grade member is full-clf-loso (0.2470). Its difference from AND is +0.0028 [+0.0012, +0.0047]. That is a small gain: 0.28 points of the all-quantum cost, or about 1.1% of the AND cost.

## 2. Data

HO7-new: configs/v7_ho_new.yaml, seed 20261701, 180 bases. The six systems are new to the project: Al-Li, Ti-Zr, Ni-Nb, Ni-W, Ta-W and Nb-Hf. The scope is regions with 3 to 5 sites: 4,080 regions, of which 841 are critical. The config was committed (26c2ed8) before any held-out row existed. The build started before the freeze. No held-out row was read before the single evaluation at the freeze commit.

## 3. Main table (HO7-new, 5 seeds)

| router | total cost | misses (per seed) | recall | precision | waste | SDP CPU-h |
|---|---|---|---|---|---|---|
| oracle | 0.1768 | 0 | 1.000 | 1.000 | 0.000 | 0 |
| LIN (not primary) | 0.2419 | 0 | 1.000 | 0.778 | 0.065 | 2.39 |
| WIT (not primary) | 0.2424 | 0 | 1.000 | 0.777 | 0.066 | 2.39 |
| **AND (champion)** | **0.2442** | **0** | 1.000 | 0.773 | 0.067 | 2.39 |
| full-clf-loso (research ML) | 0.2470 | 0 | 1.000 | 0.765 | 0.070 | 2.39 |
| full-clf-pooled (research ML) | 0.2473 | 0 | 1.000 | 0.764 | 0.071 | 2.39 |
| SP-C (certificate only) | 0.2539 | 0 | 1.000 | 0.746 | 0.077 | 2.30 |
| IND (primary comparator) | 0.6903 | 0, 1, 2, 0, 1 | 0.999 | 0.286 | 0.514 | 0 |
| IND-MP2 | 0.7185 | 0 | 1.000 | 0.281 | 0.542 | 0 |
| IND-reg | 0.7488 | 0 | 1.000 | 0.265 | 0.572 | 0 |
| IND-RF | 0.9036 | 0 | 1.000 | 0.225 | 0.727 | 0 |

Waste is the quantum cost spent on non-critical regions. The full tables, with all 24 routers, edge cases, the cost on 5-site regions and calibration, are in results/v7/eval_ho/verdicts.md and verdicts.json.

## 4. Edge cases and per system

- AND missed 0 of the 297 critical regions near the threshold (E_c / n in (0.07, 0.08]). The 4 misses of IND all had E_c / n above 0.08; the largest was 0.089.
- AND cost per system: Al-Li 0.000, Ni-W 0.152, Ta-W 0.163, Nb-Hf 0.235, Ni-Nb 0.252, Ti-Zr 0.755. AND had 0 misses in every system. All 4 misses of IND are in Ni-W.
- Calibration (AUROC of the seed-mean score): the AND leaf 0.988, IND 0.950, IND-MP2 0.984.

## 5. Where the gain comes from (function level)

| step | total cost |
|---|---|
| IND alone | 0.6903 |
| OR(K, IND): the Krylov bit added | 0.6903 |
| AND(NOT C, OR(K, IND)): the certificate veto on IND itself | 0.2470 (unsafe, because IND misses) |
| SP-C: the certificate alone, no ML | 0.2539 |
| AND: the certificate veto on a research-grade ML leaf | 0.2442 |

- Most of the gain over IND comes from the SDP certificate. IND does not read it, because it is our research and not industry practice (user decision). Compared with IND, v7 shows the value of the certificate inside a span program. It does not show that the structure alone is better.
- The structural gain is shown by AND against its own leaf, M = full-clf-loso: 0.2442 against 0.2470. The veto removes only regions that the certificate proves non-critical. So AND can never miss more than its leaf, and it always costs the same or less. The held-out run confirmed this.
- By H5, span-program acceptance equals a Boolean function. The gains are therefore function-level gains (the AND / OR structure over exact certificates), not a quantum mechanism.

## 6. Total cost

- Prices: one circuit execution = 2.5e-4 QPU-s at 1.60 USD per QPU-s (IBM pay-as-you-go list price, $96 per minute); CPU at 0.05 USD per core-hour.
- The SDP for all 4,080 regions took 2.39 CPU-hours, about 0.12 USD. All-quantum cost is about 1.4e7 USD. Total cost therefore equals quantum cost to 6 decimals. The result does not change when the shot time is 5e-5 to 1e-3 s or when the CPU price is 100 times higher (AND 0.24415 in every case).
- Consequence: SDP time savings (lazy route leaf, early-stop certificate) are real but do not change total cost. The routing decision is the only thing that matters.

## 7. Development re-test (before the freeze)

All earlier span programs that can win under the v7 rules were re-tested on dev data (DECISIONS D71, spec/ACCEPTANCE_V7.md section 9). On T6-dev, a leave-one-system-out test, every industry ML member missed critical regions. The safe span programs were LIN 0.3502, AND 0.3529, FB 0.3538 and SP-C 0.3603. The champion was selected as the cheapest router with 0 misses on T6-dev, T7-dev and the v6 HO5-new run. LIN and WIT had missed on HO5-new, so AND was selected. On HO7-new, LIN and WIT had 0 misses and were slightly cheaper than AND. They were not pre-registered, so they do not count.

## 8. Limits

- Regions have 3 to 5 sites. At this size, exact diagonalisation on a CPU is cheaper than the SDP. The quantum cost is a model (circuit executions), not a measured hardware run.
- The win against the research-grade ML is small (0.28 points), although it is significant.
- One held-out set. Six new systems; one of them (Al-Li) has almost no critical regions.
- No opus-implementer agent was available in this session. The orchestrator wrote the v7 code (explore/v7/, scripts/v7_eval.py). The code passed a dry run that reproduces the dev numbers. No independent review has run yet.

## 9. Reproduce

```
bash scripts/v7_build_ho.sh new 4
PYTHONPATH=src:reference/airo-qs/src OMP_NUM_THREADS=1 python3 scripts/v7_eval.py --out results/v7/eval_ho --jobs 4
```

The dev frame (`--dev`) is built from data/v4 and data/v5 by scripts/v5_eval.load_dev, with sec_time and the PQG sdp_time added as pqg_time.

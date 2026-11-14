# AIRO-Q v2: final report

Date: 2026-11-14. Held-out evaluation produced by commit `6ea0847` (code frozen at `e65e582`), on `data/processed/dataset_heldout.csv.gz` (seed 20261113, 15,898 regions, SHA-256 `f621548dbd642759e20c29f2c568bdd7649aaa6a4c5b0ce6dcb765313fe13348`). Full machine-generated tables: `results/heldout_report.md` and `results/heldout_speed.md`.

## 1. Result in one paragraph

The goal was "a span program that beats the machine learning model in efficiency (better predicts which regions get computed where)". On fresh held-out data the span-program router does not beat the strongest cost-aware machine-learning router: it costs 0.1 to 0.3 points more quantum budget at every error target, and the difference is statistically clear. It does beat the strongest cost-unaware machine-learning router (the kind of "ML-only" router the previous project compared against) at every target, by 2.2% to 11.4%. It is not faster than the machine-learning router on any measure. This is a documented negative result on the pre-registered test, with a positive result against the weaker comparator. The criteria were fixed before the held-out data existed and were not changed afterwards.

## 2. What was tested

- Task: each material is cut into regions of 3 to 6 atoms. A cheap solver (UHF) is run everywhere; a router chooses which regions also get the expensive solver. Error is the correlation energy left uncomputed per atom (model-eV per atom); cost is the modelled quantum cost of the routed regions as a fraction of routing everything.
- Metric: cost fraction needed to reach a fixed error, at four error targets. Lower is better.
- Candidate SP* ("SP-F"): four threshold bits on three signals (a gradient-boosting prediction of region energy per cost, a random-forest prediction per cost, spin contamination per cost), combined by f = A or (B and (Q or I)), realised as a span program whose acceptance equals f on all 16 inputs, with thresholds tuned on validation data and a common online multiplier updated from the true energies of routed regions (runtime feedback).
- Comparators: 3 cost-unaware and 8 cost-aware machine-learning routers, each cost-aware one also with the same runtime feedback. ML* is the cost-aware router with the lowest mean held-out cost: CA5H, a single gradient-boosting prediction of region energy divided by cost.
- Oracle for the true region energies: exact diagonalisation of the fragment model, chosen and frozen before any held-out data (DECISIONS.md D1).
- Protocol: models fitted on development training rows, routers tuned on development validation rows, every held-out row used only for testing, 5 seeds, paired cluster bootstrap over base structures (1,000 replicates).

## 3. Part A: the pre-registered criteria (held-out data)

Cost fraction at each error target, mean of 5 seeds:

| router | 0.005 | 0.010 | 0.020 | 0.030 |
|---|---|---|---|---|
| Oracle ranking (uses the true energies, not realisable) | 0.5992 | 0.4847 | 0.3140 | 0.1849 |
| ML* = CA5H (cost-aware gradient boosting) | 0.6072 | 0.4936 | 0.3221 | 0.1909 |
| SP, span program without feedback | 0.6083 | 0.4942 | 0.3223 | 0.1909 |
| CA5H-F, ML* with feedback | 0.6088 | 0.4953 | 0.3244 | 0.1916 |
| SP-F, span program with feedback (the candidate) | 0.6099 | 0.4959 | 0.3245 | 0.1917 |
| CU3, strongest cost-unaware ML router | 0.6235 | 0.5185 | 0.3540 | 0.2164 |
| CU1, ML-only ranking by probability (previous project's comparator) | 0.6995 | 0.5507 | 0.3510 | 0.2170 |

| criterion | verdict | numbers |
|---|---|---|
| 1. SP* cheaper than ML* at 4 of 4 targets, or 3 of 4 with the fourth within 0.010 | FAIL | cheaper at 0 of 4; SP* minus ML*: +0.0027, +0.0023, +0.0024, +0.0008 |
| 2. 95% interval of the relative difference favours SP* at 2 or more targets, ML* at none | FAIL | +0.4% [+0.4, +0.5], +0.5% [+0.4, +0.6], +0.7% [+0.6, +0.9], +0.5% [+0.2, +0.7]; all four favour ML* |
| 3. Robustness: at least as many wins as losses and no significant loss, on unseen systems and on both shift tests | FAIL | unseen systems: 12 wins, 18 losses, mean relative difference -12.9%, -14.1%, -0.3%; temperature shift: 0 wins, 3 losses, +0.9%, +0.9%, +0.8%; vacancy shift: 0 wins, 3 losses, +0.3%, +0.5%, +1.1% |
| 4. Attribution | reported | the best monotone function of the same bits chosen by plain table lookup (no span program) gives the same cost as SP to four decimals at every target; any difference between SP* and a comparator comes from the routing function, its bits and the feedback rule, not from the span-program mechanism. No ablation loses an advantage, because there is no advantage over ML* to lose |
| 5. Reviewer APPROVE in two consecutive waves | see section 8 | |

Notes on criterion 3. On unseen chemical systems SP-F is much cheaper than ML* on average (12.9% and 14.1% at the two tighter targets) because ML* has no feedback and its validation-tuned thresholds do not transfer to some systems, while SP-F corrects its thresholds online. It still fails the criterion because it loses more cells than it wins: where thresholds do transfer, feedback costs a little. Against the strongest feedback comparator (CA5H-F) the unseen-system result is 20 wins to 10 losses with differences of 0.0% to -0.2%: with the same feedback the two are indistinguishable.

SP* against the strongest cost-unaware router (CU3): cheaper at 4 of 4 targets, by -2.2% [-2.5, -1.9], -4.3% [-4.8, -3.9], -8.4% [-9.0, -7.8], -11.4% [-12.3, -10.6]. Both criteria 1 and 2 would pass against this comparator. By the user's decision this comparison is reported in every table but does not decide success.

Development data predicted every one of these verdicts before the held-out data was generated (DECISIONS.md, FREEZE entry).

## 4. Part B: which router is faster (held-out data)

| measure | SP-F | ML* (CA5H) | verdict |
|---|---|---|---|
| signal reads per region, best lazy classical policy | 1.15 | 1.00 | SP-F higher |
| quantum reads per region (amplitude-amplified search, compute and uncompute counted) | 6.37 | 2.12 | SP-F higher |
| decision time per region, single thread, including every model the router reads | 47.3 microseconds | 12.4 microseconds | SP-F higher |
| validation-tuned parameters | 5 | 1 | |
| fitted trees the router depends on | 1,200 | 600 | |

- The span program reads three signals lazily and usually stops after the first; ML* reads one signal. A physics-only span program (no machine learning) needs no model inference but costs 3.5 to 5.9 points more quantum budget at every target (for example 55.3% against 49.4% at error 0.010).
- Quantum read counts assume the signals can be read in superposition, which is not available in this pipeline. Even under that assumption a quantum algorithm needs about sqrt(M * K) reads to decide M regions of which K are routed, so the gain depends on how few regions are routed, not on batch size. Break-even for the span program's realistic count needs under 1.3% to 2.0% of regions routed; this benchmark routes 25% to 65%.
- Every router also needs the cheap solver's output, about 22 ms per region in the earlier development build (not re-measured), which is several hundred times larger than any decision time above. Decision speed is not a bottleneck for either router.
- Literature check (DECISIONS.md D11): span-program algorithms with more than quadratic speed-up exist only for artificial total functions or for promise problems with hidden structure that region data does not have. None of them changes which regions are routed.

## 5. Part C: hard subsets (held-out data, operating point tuned for error 0.010)

Share of the subset's correlation energy left uncomputed (lower is better), SP-F against ML*, and the difference with its 95% interval:

| subset | regions | SP-F | ML* | SP-F minus ML* |
|---|---|---|---|---|
| all regions | 15,898 | 18.5% | 18.4% | +0.08 [-0.17, +0.33] |
| C1 label boundary (sharp transition in the label) | 4,710 | 10.1% | 9.4% | +0.70 [+0.32, +1.12] |
| C2 instability onset (sharp transition in the cheap solver) | 5,531 | 22.3% | 21.0% | +1.31 [+0.95, +1.71] |
| C3 correlation crossover | 3,180 | 12.4% | 12.4% | -0.03 [-0.53, +0.46] |
| C4 hardest circuits (stand-in for barren-plateau risk) | 3,284 | 16.7% | 16.7% | +0.06 [-0.42, +0.55] |
| C5 region where the ML ensemble is flat | 3,180 | 61.2% | 62.1% | -0.85 [-1.48, -0.27] |

SP-F is slightly worse at the two sharp transitions, slightly better where the machine-learning ensemble is flat, and the same elsewhere. The intervals cover the held-out sample, not variation between training seeds. The benchmark's quantum solver is a cost model, so "barren plateau" could only be represented by the regions with the largest circuits; no trainability was measured.

## 6. Why the span program cannot win on this benchmark

- A span program computes its Boolean function exactly, so it adds no accuracy by itself (confirmed again: the table-lookup ablation is identical).
- The best machine-learning ranking is within 0.006 to 0.009 cost fraction of the oracle ranking that sees the true energies. That is all the room any router has.
- No signal was found that a span program can use and a machine-learning router cannot: physics bits were switched off by validation tuning, rank blends with physics signals were worse than machine learning alone on every unseen system, and runtime feedback helps both sides equally.

## 7. What can be claimed, and what cannot

Supported by held-out data:
- A four-bit span-program router with runtime feedback matches the strongest machine-learning router to within 0.3 points of quantum cost at every error target.
- It beats the strongest cost-unaware machine-learning router at every target by 2.2% to 11.4%, with intervals that exclude zero.
- On unseen chemical systems, runtime feedback (the AIRO-Q idea that the earlier code did not implement) cuts cost by about 13% to 14% at the two tighter targets relative to the best router without feedback.
- Every decision of the span-program router is exactly reproducible from four bits, and its span program was verified against an independent implementation on all inputs.

Not supported:
- That the span program beats the best machine-learning router in routing efficiency. It does not.
- That it is faster, classically or in the quantum query model, on this problem.
- Any quantum advantage, any statement about real alloys (the system is a one-orbital model on synthetic structures), or any hardware prediction (the quantum cost is a modelled quantity).

## 8. Process record

- Reviews (opus-reviewer): wave 1 APPROVE; wave 2 APPROVE; waves 3 and 4 REQUEST_CHANGES (provenance and incomplete amendment reporting), then APPROVE after the fixes; all before the freeze. The review of this report is recorded in DECISIONS.md.
- Authorship of code: local Qwen wrote `suite/scores.py`, `suite/direct.py`, `feedback/stream.py`, `evalx/build.py`, `evalx/decide.py`, `evalx/criteria.py`, `spstar/function.py`, `experiments/dev_baseline.py`. Sonnet wrote, each after two failed Qwen attempts, `evalx/matched.py`, `evalx/ablation.py`, `evalx/speed.py`, `spstar/tune.py`, `suite/knapsack.py`, `experiments/run_eval.py`, `experiments/final_report.py`, `experiments/speed_report.py`. The orchestrator wrote specifications, tests and documents, and made a few small edits to code (about a dozen lines in total: a seed list, a tolerance, solver arguments, a fit setting, two checks in the completeness test, one sentence), each named in a commit message. `src/airo_qs` is an unchanged copy of the reference code.
- Changes to the pre-registration: one amendment (Parts B and C), requested by the user and committed before any held-out data existed. Criteria 1 to 5 were never changed.
- Deviations to disclose: the feedback step size was chosen on development training and validation rows by emulating unseen systems; the research subagent requested by the user was refused by the workspace configuration, so the literature check was done by the orchestrator; development data was inspected many times, which is why only the held-out run is used for the verdicts.

## 9. Reproduction

```
PYTHONPATH=src .venv/bin/python scripts/build_dataset.py --config configs/heldout.yaml --jobs 20
PYTHONPATH=src .venv/bin/python -m airoq.experiments.run_eval --test data/processed/dataset_heldout.csv.gz --out results/heldout_eval
PYTHONPATH=src .venv/bin/python -m airoq.experiments.final_report --dir results/heldout_eval --out-json results/heldout_report.json --out-md results/heldout_report.md
PYTHONPATH=src .venv/bin/python -m airoq.experiments.speed_report --test data/processed/dataset_heldout.csv.gz --report-json results/heldout_report.json --out-json results/heldout_speed.json --out-md results/heldout_speed.md
```
Run at commit `6ea0847`. Wall-clock numbers depend on the machine.

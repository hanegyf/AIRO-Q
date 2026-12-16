# Earlier versions (v1 to v6)

This folder keeps the code, tests, configs and documents of the versions before v7. Each version gave a negative result.
The current design is v7: its code is in `src/` and `scripts/` at the repository root.
The structure refactor of 2026-12-15 moved these files here. It changed only import lines and path strings.

## Versions

One line per version: what it tried, the result, and the recorded reason. The source of each line is in brackets.

- v1 (AIRO-QS, `v1/airo-qs/`): tried the routing function I OR P OR (C AND (S OR D OR U)) as a span program against ML routers. Result: negative. H1 (cheaper than ML-only) and H2 (lower miss rate) are not supported against ML-only. Reason recorded: the span program computes f exactly, so it cannot make f more accurate (H5). [v1/docs/SPAN_PROGRAM_POSTMORTEM.md, sections 1 and 2]
- v2: tried a cost-aware span-program router (SP-F) against the strongest cost-aware ML router (ML*). Result: negative on held-out data. The span program costs 0.1 to 0.3 points more at every error target. Reason recorded: the span program adds no accuracy, and the ML ranking is within 0.006 to 0.009 of the oracle. No signal helps only the span program. [v2/docs/FINAL_REPORT.md, sections 1 and 6]
- v3: tried span-program routers and hybrid routers in the test areas S1 to S15, X, R and Q. Result: negative. No span-program or hybrid router beats the cost-aware ML router in any area. In area Q, the amplitude-amplification gain applies equally to the ML score. Reason recorded: the best span-program routers read the ML score, and the physics-only routers are worse. The rigorous lower-bound bit certifies only 0.47% of the regions. [v3/docs/FINAL_REPORT_V3.md; v4/docs/V4_SUMMARY_STE.md, section 3]
- v4: tried 17 span programs with new bound bits (Krylov lower bound, SDP upper bound) in the tests T1 to T5. Result: negative. T1, T2, T4 and T5 are LOSS. T3 is SUPPORTED (+0.89% cost, the price of verifiability), which is not a win. Reason recorded: the programs that read the ML score lose resolution through thresholds. The ML comparator also receives every bound as a feature. [v4/docs/FINAL_REPORT_V4.md, "Why the span programs lose"]
- v5: tried the certificate span program SP-C = OR(K, NOT C) with a spin-sector SDP bound. Result: negative on development data (T6-dev 0.3603 against 0.3541 for clf-loso). No held-out run occurred. Reason recorded: the ML classifier with leave-one-system-out calibration was also safe and used all 50 features. The certificate is loose on 5-site regions. [docs/FINAL_REPORT_V5.md at commit 2edb183, branch origin/v5; this file is not in the working tree]
- v6: tried the soft-witness program WIT (primary) and the certificate veto AND (secondary) on the held-out set HO5-new. Result: WIT LOSS (4 misses over 5 seeds); AND TIE (cost 0.4852, 0 misses). Reason recorded: the soft OR with the bound leaf caused the misses. [DECISIONS.md D68; results/v6/eval_ho]

## How to run code of an earlier version

Run every command from the repository root.

- v2 to v6 and archive/: set `PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src` (add `:archive/src` for archived code). The package `airoq` is a namespace package over these folders, so the module names did not change (for example `airoq.evalx3.prep`).
- v1: the snapshot is self-contained. Work inside `versions/v1/airo-qs/` with its own `src/`, configs, data and results. Some v1 modules need qiskit (see its requirements.txt).
- pytest: `pyproject.toml` lists all source and test folders, so `pytest` runs the tests of the core, v2, v3, v4 and archive/.

## Path map (old path -> new path)

Historical records (DECISIONS.md, STATE.md, reports, specs, logs, results and notes inside configs) keep the old paths. CLAUDE.md also keeps the old `spec/` paths of its v2 orchestration text; only its v1 path changed. Use this map to find a file. `FILE_INVENTORY.csv` in the repository root lists every file: the column `path` is the old path and `destination` is the new path (empty = not moved).

Folders and files:

| old path | new path |
|---|---|
| reference/airo-qs/ | versions/v1/airo-qs/ |
| spec/{AIRO_Q_FOLDER_ANALYSIS,BENCHMARK_REPORT,DESIGN,HOW_IT_WORKS,MATH_SPEC,SPAN_PROGRAM_POSTMORTEM}.md | versions/v1/docs/ |
| spec/evidence/*.py, spec/evidence/*.json | versions/v1/postmortem/, results/v1/postmortem/ |
| src/airoq/{evalx,spstar,suite (knapsack, scores),feedback}/ | versions/v2/src/airoq/ (same subfolders) |
| src/airoq/{bits (conformal),evalx3,hw,spv3}/ | versions/v3/src/airoq/ (same subfolders) |
| src/airoq/{bits4 (feedback_ev),t4,t5,v4}/, src/airoq/spv4/{amplitude,region_graph}.py | versions/v4/src/airoq/ (same subfolders) |
| src/airoq/experiments/{dev_baseline,final_report,run_eval,speed_report}.py | versions/v2/src/airoq/experiments/ |
| src/airoq/experiments/{audit_v3,report_v3,run_v3,scorecard_v3}.py | versions/v3/src/airoq/experiments/ |
| src/airoq/experiments/{gates4a,gates4b,t1_dev,t4_dev,t5_dev}.py | versions/v4/src/airoq/experiments/ |
| src/airoq/experiments/{o2_dev,o8_gate}.py, src/airoq/spv4/learned.py | archive/src/airoq/ (same subfolders) |
| src/airoq/experiments/augment.py, augment4.py | src/airoq/augment.py, src/airoq/augment4.py |
| explore/v7/v7_dev.py, explore/v7/v7_lib.py, explore/v6sp/probe5.py | scripts/ |
| explore/v6sp/probe{1,2,3,4_lazy,6_t7}.py | versions/v6/explore/ |
| explore/v6sp/probe{7_anytime,8_cluster}.py | archive/explore/ |
| explore/v6sp/ outputs (json, log, npz, csv) | results/v6/probes/ (probes 1 to 6), results/v7/probes/ (probes 7 and 8) |
| scripts/v4_*.py, scripts/v4_*.sh (not v4_augment_job.py, v4_o8_gate_job.py) | versions/v4/scripts/ |
| scripts/v4_o8_gate_job.py | archive/scripts/ |
| scripts/v5_build_ho.sh | versions/v5/scripts/ |
| scripts/v6_eval.py | versions/v6/scripts/ |
| configs/heldout.yaml; configs/v3*; configs/v4*; configs/v5* | versions/v2/configs/; versions/v3/configs/; versions/v4/configs/; versions/v5/configs/ |
| docs/ and spec/ files of v2 to v6 | versions/vN/docs/, versions/vN/spec/ |
| tests of v2, v3 and v4 (with v3_fixture.py, v4_small.py) | versions/vN/tests/ |
| tests/test_v4_{learned,o2_dev,o8}.py | archive/tests/ |
| debug_*.py and test_*.py in the repository root | archive/debug/ |
| data/processed/dataset_heldout.csv.gz | data/heldout/v2/ |
| data/processed/dataset_v3_ho_*.csv.gz | data/heldout/v3/ |
| data/processed/dataset_v4_ho_*.csv.gz; data/v4/{dataset_v4_ho_core_aug4.csv.gz (+ .parts/), pairs_v4_ho_c4.csv.gz, sdp_ho_core.csv} | data/heldout/v4/ |
| data/v7/ (HO7-new) | data/heldout/v7/ |
| results/{dev_baseline,dev_report,dev_speed,heldout_report,heldout_speed}.*, results/heldout_eval.sha256 | results/v2/ |
| results/{dev_eval,dev_eval2,heldout_eval}/ | results/v2/ (same names) |
| results/heldout/ | results/v2/datasets/heldout/ |
| results/{v3_devL,v3_ho_L,v3_ho_core}/ | results/v3/datasets/ (same names) |
| results/{v4_c4dev,v4_ho_c4,v4_ho_core}/ | results/v4/datasets/ (same names) |
| results/v5_smoke/ | results/v5/smoke/ |

`data/heldout/` and its files are read-only. Development data stays in `data/processed/`, `data/v4/` and `data/v5/`.

Merged modules (old module -> new module; the code is unchanged, each part has a header with its old path):

| old module | new module |
|---|---|
| airoq.bits.{anderson,mp2,uhfmult,hva_np,vqe1,signals}, airoq.bits4.{laplacian,spectral,krylov} | airoq.signals |
| airoq.bits4.{sdp_maps,sdp_rdm,sdp_block}, airoq.v5.sdp_sector | airoq.sdp |
| airoq.suite.direct, airoq.v5.certified | airoq.certified |
| airoq.experiments.augment, airoq.experiments.augment4 | airoq.augment, airoq.augment4 |

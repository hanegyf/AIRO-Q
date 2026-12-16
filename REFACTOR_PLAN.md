# REFACTOR_PLAN.md: airo-q-v2 structure refactor (Phase 2, step 3)

Date: 2026-12-15. Source: the verified snapshot `airo-q-v2_original/` (40,457 files, SHA-256 checked). Work copy: `airo-q-v2_refactored/`. Git HEAD: `v7-prototype` (870902b), 530 commits, 118 refs.

**Status: PLAN ONLY. No file in `airo-q-v2_refactored/` is moved, merged or deleted yet. I wait for your approval.**

## 1. Summary

- The plan keeps the v7 pipeline, the ML baselines and the held-out evaluation in a small core: `src/`, `scripts/`, `tests/`, `prototype/`.
- It merges 14 small core files into 3 modules. It moves the v1 to v6 records to `versions/v1/` to `versions/v6/`. It moves dropped experiments and leftover copies to `archive/`.
- It moves every held-out set to `data/heldout/` and makes that folder read-only. It moves stray result folders into `results/v1/` to `results/v7/`. It does not change, regenerate or delete any data or result file.
- It changes no scientific logic, parameter, seed, split or algorithm. Code edits are limited to import lines, path strings and `sys.path` lists, plus the concatenation of the merged files.
- It deletes only regenerable or duplicated material: the local `.venv/`, Python caches, the 32 agent worktree checkouts (their content is in `.git`), and 6 empty files. You must approve these deletions (decision D3).
- The table in section 13 lists every file. Large folders with one action for all files have one row with a file count. `FILE_INVENTORY.csv` (same folder) lists all 40,458 files one per row, with the same columns.

File count by class, before and after:

| class | before | after | note |
|---|---|---|---|
| CORE-V7 | 80 | 82 | +2 merged modules (signals.py, sdp.py) |
| FRAGMENT | 14 | 0 | merged into 3 modules |
| NEGATIVE-RESULT | 258 | 259 | moved to versions/; +versions/README.md |
| DEAD-EXPERIMENT | 16 | 17 | moved to archive/; +archive/README.md |
| DUPLICATE | 11,767 | 1 | worktree checkouts deleted; 1 unique file kept in archive/ |
| DATA/RESULT | 2,546 | 2,546 | none deleted; 352 moved |
| PROJECT | 25,777 | 4,222 | .venv, caches, worktree metadata and 6 empty files removed; +this plan and the CSV |
| total | 40,458 | 7,127 | |

## 2. Classes

I use your six classes. I added one label, PROJECT, for files that serve the whole project and fit none of the six. Please confirm this label (decision D1).

| class | meaning | default action |
|---|---|---|
| CORE-V7 | Code that the v7 pipeline, the ML baseline routers, the held-out evaluation or the v7 prototype import or run; their tests; the v7 spec and report. | keep (some files move inside the core) |
| FRAGMENT | A small core file that belongs in a larger module. | merge |
| NEGATIVE-RESULT | Code, configs, tests, specs and reports of v1 to v6. | move to versions/vN/ |
| DEAD-EXPERIMENT | A test script or variant for a design option that was dropped, and scratch debug scripts. | move to archive/ |
| DUPLICATE | An older or copied version of another file. | delete if the content is in git, else move to archive/ |
| DATA/RESULT | Data sets, held-out sets, generated outputs, figures and logs. | keep or move only |
| PROJECT (added) | Project tooling and records for all versions: .git, .claude, orchestration specs, CLAUDE.md, DECISIONS.md, STATE.md, pyproject.toml, .venv and caches. | keep, except regenerable items |

How I decided: I parsed every Python file and built the import graph (static imports, `sys.path` lists and file paths in strings). The CORE-V7 set is the closure from the v7 entry points: `scripts/v7_eval.py`, `scripts/v7_build_dev.py`, `scripts/v7_build_ho.sh`, `explore/v7/v7_dev.py`, `prototype/engine.py` and `prototype/server.py`. I mapped each test to the modules it imports. I dated each file by the commit that added it (v2 = commits 1 to 77, v3 = 78 to 233, v4 = 234 to 503, v5 = 504 to 514, v6 = 515 to 517, v7 = 518 to 530). I matched the dropped options to DECISIONS.md (O2 dropped in D50, O8 in D39; the v7 early-stop idea in D70).

## 3. Proposed directory tree

```
airo-q-v2_refactored/
├── REFACTOR_PLAN.md, FILE_INVENTORY.csv        this plan and the per-file inventory
├── CLAUDE.md, DECISIONS.md, STATE.md, REUSE_MANIFEST.md, FABLE_LAUNCH_PROMPT.md
├── pyproject.toml, .gitignore
├── .git/                     history kept; worktree metadata pruned
├── .claude/                  agents, hooks, settings (worktrees/ removed)
├── .orchestration/           specs/, results/ (worker logs), events.jsonl, report.html
├── Claude outputs/           orchestration-kit.sh
├── configs/                  default.yaml (dev data), v7_ho_new.yaml (HO7-new build)
├── src/
│   ├── airo_qs/              unchanged base library (data, simulation, features, metrics, routers, span_program)
│   └── airoq/                v7 core only (namespace package, see D4)
│       ├── signals.py        <- bits/{anderson,mp2,uhfmult,hva_np,vqe1,signals}.py + bits4/{laplacian,spectral,krylov}.py
│       ├── sdp.py            <- bits4/{sdp_maps,sdp_rdm,sdp_block}.py + v5/sdp_sector.py
│       ├── certified.py      <- suite/direct.py + v5/certified.py
│       ├── augment.py        <- experiments/augment.py
│       └── augment4.py       <- experiments/augment4.py
├── scripts/                  v7 pipeline and tooling
│   ├── build_dataset.py, v4_augment_job.py, v5_sdp_sector.py, v7_build_ho.sh     data build
│   ├── v5_eval.py, v7_build_dev.py, probe5.py, v7_lib.py, v7_dev.py, v7_eval.py dev study and held-out evaluation
│   └── gate.sh, selftest.sh, report.py, install_dashboard.sh                      tooling
├── tests/                    26 core tests and helpers (prototype, v7 modules, airo_qs)
├── prototype/                engine.py, server.py, static/, models/ (fitted, gitignored), README.md
├── website/                  QuAero Labs site and demo (untracked)
├── docs/FINAL_REPORT_V7.md
├── spec/ACCEPTANCE_V7.md
├── data/
│   ├── processed/            dev datasets; also the output folder of scripts/build_dataset.py
│   ├── v4/                   dev derived data (aug4, aug4_t4in, sdp_dev_full, sdp_sample_dev, pairs_v4_c4dev, job chunks)
│   ├── v5/                   sec_dev.csv
│   └── heldout/              READ-ONLY (chmod a-w)
│       ├── v2/               dataset_heldout.csv.gz
│       ├── v3/               HO-core and HO-L sets
│       ├── v4/               HO4-core and HO4-C sets, aug4 (+chunks), pairs, SDP bounds
│       └── v7/               HO7-new: dataset_v7_ho_new, ho_new_aug, ho_new_aug4, sec_ho_new
├── results/
│   ├── v1/postmortem/        outputs of the v1 postmortem scripts
│   ├── v2/                   top-level v2 files, dev_eval/, dev_eval2/, heldout_eval/, datasets/heldout/
│   ├── v3/                   unchanged + datasets/ + tmp_scorecard_agent-ac106fe9/
│   ├── v4/                   unchanged + datasets/
│   ├── v5/                   unchanged + smoke/
│   ├── v6/                   unchanged + probes/
│   └── v7/                   unchanged + probes/
├── versions/
│   ├── README.md             one line per version + old-to-new path map
│   ├── v1/                   airo-qs/ (whole v1 snapshot, see D2), docs/, postmortem/
│   ├── v2/                   src/airoq/{evalx,spstar,suite,feedback,experiments}, tests/, configs/, docs/, spec/
│   ├── v3/                   src/airoq/{evalx3,spv3,hw,bits,experiments}, tests/, configs/, docs/, spec/
│   ├── v4/                   src/airoq/{bits4,spv4,t4,t5,v4,experiments}, scripts/, tests/, configs/, docs/, spec/
│   ├── v5/                   scripts/v5_build_ho.sh, configs/, spec/   (all other v5 code is v7 core)
│   └── v6/                   explore/ (probe1-4, probe6), scripts/v6_eval.py, spec/
└── archive/
    ├── README.md             what each file tested
    ├── src/airoq/            experiments/o2_dev.py, experiments/o8_gate.py, spv4/learned.py
    ├── scripts/              v4_o8_gate_job.py
    ├── tests/                test_v4_o2_dev.py, test_v4_learned.py, test_v4_o8.py
    ├── explore/              probe7_anytime.py, probe8_cluster.py
    ├── debug/                7 scratch scripts from the repo root
    └── worktree_leftovers/   agent-a79ef09dd85fd4d5d/speed_report.py
```

## 4. Merges (FRAGMENT to module)

| new module | merged files (in this order) | function |
|---|---|---|
| src/airoq/signals.py | bits/anderson, bits/mp2, bits/uhfmult, bits/hva_np, bits/vqe1, bits/signals, bits4/laplacian, bits4/spectral, bits4/krylov (9 files, 336 lines) | Cheap per-region signals: Anderson skip bound, MP2, UHF multiplicity, HVA/VQE gain, graph, spectral and Krylov moments (bit K). |
| src/airoq/sdp.py | bits4/sdp_maps, bits4/sdp_rdm, bits4/sdp_block, v5/sdp_sector (4 files, 277 lines) | SDP lower bounds: PQG maps, RDM SDP, block SDP, spin-sector SDP (certificate C). |
| src/airoq/certified.py | suite/direct, v5/certified (2 files, 191 lines) | ML feature list and direct models, certificate span program OR(K, NOT C), ML leaf calibration, costs and verdict. |

Merge method: I put the files one after the other, each under a comment that names the old path. I combine the import lines at the top (`from __future__ import annotations` from hva_np goes first). I remove only the imports between files of the same group. I checked every top-level name: no function, class or constant name occurs in two files of a group, so no rename is necessary. After the merge I compare the abstract syntax tree of each function and constant with the original, so a change in logic cannot pass unseen.

Not merged, with reason: `augment.py` and `augment4.py` each have their own command-line `main()`, so a merge would remove one command. `v7_dev.py`, `v7_lib.py`, `probe5.py` and `v5_eval.py` are scripts that other scripts import; `v7_lib.py` defines `fit_and` and `verdict`, the same names as in `probe5.py` and `certified.py`. These files move to `scripts/` without a change of name, so their `import` lines stay the same. I do not split any file.

## 5. Reference edits

After each move I update every import line, `sys.path` list, path string, usage comment and config reference that points to a moved file. 95 files contain such references. I do not edit historical records (DECISIONS.md, STATE.md, reports, specs, logs, results, and free-text notes inside configs such as the `note:` fields in `configs/v4_candidates.yaml`); `versions/README.md` gets an old-to-new path map for them.

<details><summary>Files with reference edits (95)</summary>

| file (current path) | reference type |
|---|---|
| .claude/settings.json | path of the v1 snapshot |
| .gitignore | held-out data path |
| CLAUDE.md | path of the v1 snapshot |
| explore/v6sp/probe1.py | import of a merged or moved core module; path of the v1 snapshot |
| explore/v6sp/probe3.py | import of a merged or moved core module; path of the v1 snapshot |
| explore/v6sp/probe4_lazy.py | import of a merged or moved core module; path of the v1 snapshot |
| explore/v6sp/probe5.py | import of a merged or moved core module; path of the v1 snapshot |
| explore/v6sp/probe6_t7.py | import of a merged or moved core module; path of the v1 snapshot; path of a moved v7 script |
| explore/v6sp/probe7_anytime.py | import of a merged or moved core module; path of the v1 snapshot |
| explore/v6sp/probe8_cluster.py | path of the v1 snapshot |
| explore/v7/v7_dev.py | import of a merged or moved core module; path of the v1 snapshot; path of a moved v7 script |
| explore/v7/v7_lib.py | import of a merged or moved core module; path of the v1 snapshot; path of a moved v7 script |
| prototype/README.md | held-out data path |
| prototype/engine.py | import of a merged or moved core module; path of the v1 snapshot; path of a moved v7 script |
| prototype/server.py | held-out data path |
| scripts/v4_augment_job.py | import of a merged or moved core module |
| scripts/v4_build_ho.sh | import of a merged or moved core module; held-out data path; config path; path of a moved script |
| scripts/v4_eval_job.py | import of a merged or moved core module; config path; path of a moved script |
| scripts/v4_gates_w1.py | path of a moved script |
| scripts/v4_guard.sh | path of a moved script |
| scripts/v4_heldout_eval.sh | held-out data path; path of a moved script |
| scripts/v4_o10_gate.py | import of a merged or moved core module; path of a moved script |
| scripts/v4_o8_gate_job.py | config path |
| scripts/v4_proto_nonml.py | config path |
| scripts/v4_sdp_sample.py | import of a merged or moved core module; held-out data path; config path; path of a moved script |
| scripts/v4_t1_dev_job.py | config path; path of a moved script |
| scripts/v4_t2_dev_job.py | config path; path of a moved script |
| scripts/v4_t5_dev_job.py | path of a moved script |
| scripts/v5_build_ho.sh | import of a merged or moved core module; config path; path of a moved script |
| scripts/v5_eval.py | import of a merged or moved core module |
| scripts/v5_sdp_sector.py | import of a merged or moved core module |
| scripts/v6_eval.py | import of a merged or moved core module; path of the v1 snapshot; path of a moved v7 script; path of a moved script |
| scripts/v7_build_dev.py | path of the v1 snapshot |
| scripts/v7_build_ho.sh | import of a merged or moved core module; held-out data path |
| scripts/v7_eval.py | path of the v1 snapshot; path of a moved v7 script; held-out data path |
| src/airoq/bits/signals.py | import of a merged or moved core module |
| src/airoq/bits/vqe1.py | import of a merged or moved core module |
| src/airoq/bits4/sdp_block.py | import of a merged or moved core module |
| src/airoq/bits4/sdp_rdm.py | import of a merged or moved core module |
| src/airoq/evalx/build.py | import of a merged or moved core module |
| src/airoq/evalx3/plus.py | import of a merged or moved core module |
| src/airoq/evalx3/prep.py | import of a merged or moved core module |
| src/airoq/experiments/audit_v3.py | import of a merged or moved core module |
| src/airoq/experiments/augment.py | import of a merged or moved core module |
| src/airoq/experiments/augment4.py | import of a merged or moved core module |
| src/airoq/experiments/dev_baseline.py | result path |
| src/airoq/experiments/gates4a.py | import of a merged or moved core module |
| src/airoq/experiments/o2_dev.py | import of a merged or moved core module; config path |
| src/airoq/experiments/report_v3.py | config path |
| src/airoq/experiments/run_v3.py | config path |
| src/airoq/experiments/scorecard_v3.py | config path |
| src/airoq/experiments/speed_report.py | import of a merged or moved core module |
| src/airoq/experiments/t1_dev.py | config path |
| src/airoq/experiments/t4_dev.py | config path |
| src/airoq/experiments/t5_dev.py | import of a merged or moved core module |
| src/airoq/t5/nb4.py | import of a merged or moved core module |
| src/airoq/v4/ml4.py | import of a merged or moved core module |
| src/airoq/v5/certified.py | import of a merged or moved core module |
| src/airoq/v5/sdp_sector.py | import of a merged or moved core module |
| test_t4_dev.py | config path |
| tests/test_augment.py | import of a merged or moved core module |
| tests/test_bits_anderson.py | import of a merged or moved core module |
| tests/test_bits_hva_np.py | import of a merged or moved core module |
| tests/test_bits_mp2.py | import of a merged or moved core module |
| tests/test_bits_signals.py | import of a merged or moved core module |
| tests/test_bits_uhfmult.py | import of a merged or moved core module |
| tests/test_bits_vqe1.py | import of a merged or moved core module |
| tests/test_build.py | import of a merged or moved core module |
| tests/test_direct.py | import of a merged or moved core module |
| tests/test_v3_cells_hw.py | config path |
| tests/test_v3_plus.py | import of a merged or moved core module |
| tests/test_v3_routers.py | config path |
| tests/test_v3_run_cell.py | config path |
| tests/test_v3_run_v3.py | config path |
| tests/test_v4_augment4.py | import of a merged or moved core module |
| tests/test_v4_eval_job.py | path of a moved script |
| tests/test_v4_ho_core.py | config path |
| tests/test_v4_krylov.py | import of a merged or moved core module |
| tests/test_v4_laplacian.py | import of a merged or moved core module |
| tests/test_v4_nb4.py | import of a merged or moved core module |
| tests/test_v4_o2_dev.py | config path |
| tests/test_v4_pair_build.py | config path |
| tests/test_v4_pairs.py | config path |
| tests/test_v4_return_z.py | config path |
| tests/test_v4_sdp_block.py | import of a merged or moved core module |
| tests/test_v4_sdp_maps.py | import of a merged or moved core module |
| tests/test_v4_sdp_rdm.py | import of a merged or moved core module |
| tests/test_v4_soft.py | config path |
| tests/test_v4_spectral.py | import of a merged or moved core module |
| tests/test_v4_t1_dev.py | config path |
| tests/test_v4_t4_dev.py | config path |
| tests/test_v5_certified.py | import of a merged or moved core module |
| tests/test_v5_eval.py | import of a merged or moved core module |
| tests/v3_fixture.py | import of a merged or moved core module; config path |
| website/serve.py | held-out data path |

</details>

## 6. Deletions (need your approval, decision D3)

| what | files | why it is safe |
|---|---|---|
| .claude/worktrees/ (32 agent worktree checkouts) | 11,766 | Every file equals a blob on its worktree-agent-* branch or elsewhere in git history (checked by hash). The 4 files that are not in git move first (to archive/ and results/v3/). |
| .git/worktrees/ (worktree metadata, "git worktree prune") | 246 | Points to worktree folders on your computer. Without the prune, the copy would claim the original folder's worktrees. All branches stay. |
| .venv/ (local Python environment) | 21,065 | Third-party packages only, machine-specific, gitignored. Its python link points outside the folder. The original keeps its .venv. Recreate with `pip install -r versions/v1/airo-qs/requirements.txt` (the exact versions of the results, including cvxpy and the SDP solvers). |
| 6 empty files: src/airoq/__init__.py, src/airoq/experiments/__init__.py, src/airoq/spv4/__init__.py, src/airoq/v5/__init__.py, src/.gitkeep, tests/.gitkeep | 6 | Each file is empty (0 bytes). Removing the four __init__.py files makes airoq a namespace package (D4). The two .gitkeep files are placeholders in folders that are not empty. |
| __pycache__/ and .pytest_cache/ (caches) | 240 | Regenerated automatically. |

No source code of the project is deleted. No data or result file is deleted.

## 7. Held-out safeguards

- All held-out sets (v2, v3, v4 and HO7-new) move to `data/heldout/<version>/`. I make the folder and its files read-only (`chmod -R a-w`).
- The development loaders (`scripts/v5_eval.py` DEV_PATHS, `scripts/v7_build_dev.py`) and all tuning code keep reading only `data/processed/`, `data/v4/` and `data/v5/`. After the refactor I check with grep that no training or tuning path points into `data/heldout/`.
- Only the frozen evaluation entry points read HO7-new: `scripts/v7_eval.py` (fits on dev rows only, asserts disjoint systems) and `prototype/engine.py` with its test `tests/test_proto_engine.py` (models fitted on dev only). This is the same as before the refactor.
- The v4 and v7 held-out build scripts will look for their files in `data/heldout/`. Because the files exist and the folder is read-only, the scripts cannot rebuild or overwrite a held-out set (decision D5).
- The v5 held-out paths in `scripts/v5_eval.py` and `versions/v6/scripts/v6_eval.py` point to files that are not in the folder (`data/v5/ho_*`, `data/v5_heldout_unread/`). Nothing moves, so I leave these strings as they are.

## 8. Verification plan (step 5, after the refactor)

- Baseline: I run the full test suite (358 tests in 92 files) on an untouched copy of the original before step 4 starts. After the refactor, the same 358 tests must give the same result (`pyproject.toml` will collect tests from `tests/`, `versions/v2/tests/` to `versions/v4/tests/` and `archive/tests/`).
- Import check: import every module in `src/` with only `src/` on the path (this proves that the core does not need `versions/` or `archive/`), and every module in `versions/` and `archive/` with the test paths.
- v7 dev study: build the dev frame with `scripts/v7_build_dev.py` and run `scripts/v7_dev.py` (dev rows only) into a scratch folder outside the repo. Compare with `results/v7/dev/v7_dev.json`. Expected run time: about 40 to 60 minutes on this 4-core machine.
- v7 held-out evaluation and ML baselines: run the frozen `scripts/v7_eval.py` once into a scratch folder outside the repo. Compare with `results/v7/eval_ho/verdicts.json` (AND 0.2442, 0 misses; IND 0.6903; full-clf-loso 0.2470). This reads HO7-new through the frozen evaluation path only, as in the original run (decision D6).
- Merge check: abstract-syntax-tree comparison of each merged function and constant with the original file.
- No output of a verification run is written into `results/` or `data/`.

## 9. Git plan

- I work on a new branch `refactor/structure` from `v7-prototype`. I do not change or delete any other branch or tag.
- One commit per logical step: (1) v1 snapshot to versions/v1; (2) v2 records; (3) v3 records; (4) v4 records; (5) v5 and v6 records; (6) archive and archive/README.md; (7) signals.py merge; (8) sdp.py merge; (9) certified.py merge and augment moves; (10) v7 scripts from explore/ to scripts/; (11) held-out data and result moves, .gitignore; (12) pyproject.toml and versions/README.md. Each commit updates its own references, so the tests can run after each commit.
- Untracked and ignored files (for example most held-out sets, `website/`, the v2 eval folders) move on disk only. I do not add them to git, so the status of each file (tracked, untracked or ignored) stays the same.

## 10. Decisions that need your approval

| id | decision | my recommendation |
|---|---|---|
| D1 | Add the label PROJECT for project-wide tooling and records. | Yes. |
| D2 | The v1 snapshot (`reference/airo-qs/`) moves as one unit to `versions/v1/airo-qs/`, with its own `data/` (1 file, a byte-identical copy of `data/processed/dataset_default.csv.gz`) and `results/default/` (62 files). The alternative moves them to `data/v1/` and `results/v1/`, but then the v1 code needs a change in its `config.py`. | Keep v1 self-contained. CLAUDE.md calls it a read-only copy. |
| D3 | Delete `.venv/`, the caches, the 32 worktree checkouts, the worktree metadata and 6 empty files (section 6). | Yes. The original keeps all of them. |
| D4 | Make `airoq` a namespace package (remove its empty `__init__.py` files) so that the moved v2 to v4 modules keep their import names (for example `airoq.evalx3.prep`) without edits. pytest gets the extra source and test folders. | Yes. Fewer edits in the records. |
| D5 | The held-out build scripts point to `data/heldout/`, which is read-only. A rebuild from scratch would need a manual step. | Yes. No held-out set can be overwritten. |
| D6 | Re-run the frozen v7 held-out evaluation once for the exact comparison. It reads HO7-new through the frozen evaluation path, as the original run did. | Yes. HO7-new is already spent; the run fits on dev rows only. |
| D7 | Do not rewrite historical documents; add an old-to-new path map in `versions/README.md`. Edit only operational text: CLAUDE.md (v1 path), .claude/settings.json (deny rule), prototype/README.md and website/serve.py (HO7 folder), .gitignore, pyproject.toml. | Yes. |

## 11. Uncertain files (kept in place)

| file | why I am not sure | action |
|---|---|---|
| data/v4/j1_devcore.log | Crash log of a v4 augmentation job. The log does not say if the job ran on dev or on HO4-core data. | keep in data/v4/ |
| src/airo_qs/span_program/adversary.py, classical.py, weights.py | Part of the airo_qs package (identical to v1). The v7 pipeline does not import them; tests/test_span_program.py tests them. | keep in src/airo_qs/ |
| Claude outputs/orchestration-kit.sh | Exported orchestration kit (untracked). Not used by any code in the repo. | keep in place |
| website/ | QuAero Labs website and demo (untracked); its server imports the prototype. Not research code. | keep in place |

Notes on borderline classifications (not uncertain, but you may want to know): `configs/v3.yaml` is the v3 config that built the dev augmentation columns; it moves to versions/v3. `scripts/v4_sdp_sample.py` produced `data/v4/sdp_dev_full.csv`, a v7 input; it moves to versions/v4. `spv4/amplitude.py` (option O1, dropped) and `bits4/feedback_ev.py` (option O11, dropped) stay with v4, not archive, because v4 code that ran to the end imports them (v4/soft.py for T1; experiments/gates4a.py). `src/airoq/hw/` is a byte-identical copy of the v1 quantum hardware model; it stays with v3 because v3 cells_hw imports it.

## 12. Draft text for the two README files

`versions/README.md` (one line per version; source in brackets; v7 is the current core and is not in versions/):

- v1 (AIRO-QS, `v1/airo-qs`): tried the routing function I OR P OR (C AND (S OR D OR U)) written as a span program against ML routers. Result: negative; H1 (cheaper than ML-only) and H2 (fewer misses) not supported; reason recorded: H5, the span program computes f exactly and cannot make f more accurate [spec/SPAN_PROGRAM_POSTMORTEM.md sections 1 and 2].
- v2: tried a cost-aware span-program router (SP-F) against the cost-aware ML router ML*. Result: negative on held-out data, SP costs 0.1 to 0.3 points more at every error target; reason recorded: the span program adds no accuracy, the ML ranking is within 0.006 to 0.009 of the oracle, and no signal helps only the span program [docs/FINAL_REPORT.md sections 1 and 6].
- v3: tried span-program and hybrid routers in areas S1 to S7, R, Q and X. Result: negative, no span-program or hybrid router beats the cost-aware ML router in any area (in area Q the quantum search helps the ML score equally); reason recorded: the best SP routers read the ML score, physics-only SP routers are worse, and the rigorous lower-bound bit certified only 0.47% of regions [docs/FINAL_REPORT_V3.md; docs/V4_SUMMARY_STE.md section 3].
- v4: tried new oracles (Krylov and SDP bounds) in tests T1 to T5 against stronger comparators. Result: negative, T1, T2, T4 and T5 LOSS, T3 SUPPORTED (not a win); reason recorded: ML-score programs lose resolution through thresholds, and the ML comparator also receives every bound as a feature [docs/FINAL_REPORT_V4.md, "Why the span programs lose"].
- v5: tried the certificate span program SP-C = OR(K, NOT C) with the spin-sector SDP. Result: negative on dev (T6-dev 0.3603 vs clf-loso 0.3541), no held-out run; reason recorded: the LOSO-calibrated ML classifier was also safe and used all features, and the certificate is loose on 5-site regions [docs/FINAL_REPORT_V5.md at commit 2edb183, branch v5].
- v6: tried the soft-witness program WIT (primary) and the certificate veto AND (secondary) on HO5-new. Result: WIT LOSS (4 misses), AND TIE (0.4852, 0 misses); reason recorded: the soft OR with the bound leaf caused the misses [DECISIONS.md D68; results/v6/eval_ho].

`archive/README.md` (one line per file or group):

- src/airoq/experiments/o2_dev.py, src/airoq/spv4/learned.py, tests/test_v4_o2_dev.py, tests/test_v4_learned.py: v4 option O2, learned region geometry; dropped (DECISIONS.md D50: best candidate +1.09% against CA6+).
- src/airoq/experiments/o8_gate.py, scripts/v4_o8_gate_job.py, tests/test_v4_o8.py: v4 option O8, approximate span program; dropped (DECISIONS.md D39: no candidate passed the gate).
- explore/probe7_anytime.py: v7 idea, early-stop SDP certificate; saves about 13% SDP time but cannot change total cost (DECISIONS.md D70). explore/probe8_cluster.py: v7 idea, cheap cluster (Hubbard dimer) lower bound as a first certificate; not adopted, reason not recorded.
- debug/: scratch scripts from the repo root (score debug, v3 fixture debug, conformal quantile check, scorecard risk-area check, evalx3 import check, t4_dev check, clean-tree check with an absolute path).
- worktree_leftovers/agent-a79ef09dd85fd4d5d/speed_report.py: uncommitted variant of the v2 speed report from an agent worktree.

## 13. File table

Columns: path, class, action, destination (empty = stays), reason. A row that ends in "/ (N files)" covers every file in that folder; FILE_INVENTORY.csv lists them one by one. Paths are the current paths.

| path | class | action | destination | reason |
|---|---|---|---|---|
| **/__pycache__/ (235 files) | PROJECT | delete |  | Python bytecode cache; regenerated automatically. |
| .claude/agents/opus-implementer.md | PROJECT | keep |  | Claude Code agent definitions, hooks, local settings and status line. |
| .claude/agents/opus-reviewer.md | PROJECT | keep |  | Claude Code agent definitions, hooks, local settings and status line. |
| .claude/hooks/agent_guard.py | PROJECT | keep |  | Claude Code agent definitions, hooks, local settings and status line. |
| .claude/hooks/bash_guard.py | PROJECT | keep |  | Claude Code agent definitions, hooks, local settings and status line. |
| .claude/hooks/event_log.py | PROJECT | keep |  | Claude Code agent definitions, hooks, local settings and status line. |
| .claude/hooks/session_start.py | PROJECT | keep |  | Claude Code agent definitions, hooks, local settings and status line. |
| .claude/settings.json | PROJECT | keep (edit path) |  | Agent permissions and hooks. Change "Edit(reference/**)" to the new v1 path. |
| .claude/settings.local.json | PROJECT | keep |  | Claude Code agent definitions, hooks, local settings and status line. |
| .claude/statusline.py | PROJECT | keep |  | Claude Code agent definitions, hooks, local settings and status line. |
| .claude/worktrees/ (32 checkouts with their caches, except the 4 files listed above) (11,766 files) | DUPLICATE | delete |  | Checkout of a worktree-agent-* branch; every file equals committed content in .git (hash check). |
| .claude/worktrees/agent-a79ef09dd85fd4d5d/src/airoq/experiments/speed_report.py | DUPLICATE | move | archive/worktree_leftovers/agent-a79ef09dd85fd4d5d/speed_report.py | Uncommitted variant of src/airoq/experiments/speed_report.py (v2) left in an agent worktree; not in git history. |
| .claude/worktrees/agent-ac106fe9ec0dafc37/results/v3/tmp_scorecard/card.json | DATA/RESULT | move | results/v3/tmp_scorecard_agent-ac106fe9/card.json | v3 scorecard output left in an agent worktree; not in git history. |
| .claude/worktrees/agent-ac106fe9ec0dafc37/results/v3/tmp_scorecard/card.md | DATA/RESULT | move | results/v3/tmp_scorecard_agent-ac106fe9/card.md | v3 scorecard output left in an agent worktree; not in git history. |
| .claude/worktrees/agent-ac106fe9ec0dafc37/results/v3/tmp_scorecard/pareto.svg | DATA/RESULT | move | results/v3/tmp_scorecard_agent-ac106fe9/pareto.svg | v3 scorecard output left in an agent worktree; not in git history. |
| .git/ (except worktrees/) (4,064 files) | PROJECT | keep |  | Git history: 530 commits, 118 refs. Kept unchanged except for the new refactor branch and commits. |
| .git/worktrees/ (246 files) | PROJECT | prune |  | Git metadata for the 32 agent worktrees; removed by "git worktree prune" after the worktree folders are removed. Branches stay. |
| .gitignore | PROJECT | keep (edit paths) |  | Git ignore rules. Update the data/v7 and data/v5 entries to the new held-out paths. |
| .orchestration/events.jsonl | DATA/RESULT | keep |  | Orchestration log or report written by the hooks and scripts/report.py; stays where the tooling writes it. |
| .orchestration/inhibit.log | DATA/RESULT | keep |  | Orchestration log or report written by the hooks and scripts/report.py; stays where the tooling writes it. |
| .orchestration/report.html | DATA/RESULT | keep |  | Orchestration log or report written by the hooks and scripts/report.py; stays where the tooling writes it. |
| .orchestration/results/ (928 files) | DATA/RESULT | keep |  | Orchestration log or report written by the hooks and scripts/report.py; stays where the tooling writes it. |
| .orchestration/specs/ (121 files) | PROJECT | keep |  | Task specification for an orchestration worker (v2 to v7 records). |
| .pytest_cache/ (5 files) | PROJECT | delete |  | pytest cache; regenerated automatically. |
| .venv/ (21,065 files) | PROJECT | delete |  | Local Python 3.14 environment (third-party packages); machine-specific and gitignored. Recreate with pip from the requirements files. |
| CLAUDE.md | PROJECT | keep (edit path) |  | Orchestrator rules loaded by Claude Code. Update the reference/airo-qs path. |
| Claude outputs/orchestration-kit.sh | PROJECT | keep |  | Exported project-neutral orchestration kit (untracked). |
| DECISIONS.md | PROJECT | keep |  | Project decision log / state for v1 to v7. A record: text not changed. |
| FABLE_LAUNCH_PROMPT.md | PROJECT | keep |  | Orchestration launch prompt / record of what was copied from reference/airo-qs. A record: text not changed. |
| REUSE_MANIFEST.md | PROJECT | keep |  | Orchestration launch prompt / record of what was copied from reference/airo-qs. A record: text not changed. |
| STATE.md | PROJECT | keep |  | Project decision log / state for v1 to v7. A record: text not changed. |
| configs/default.yaml | CORE-V7 | keep |  | Config of the dev data (default.yaml) / of the HO7-new held-out build (v7_ho_new.yaml). |
| configs/heldout.yaml | NEGATIVE-RESULT | move | versions/v2/configs/heldout.yaml | v2 held-out build config. |
| configs/v3.yaml | NEGATIVE-RESULT | move | versions/v3/configs/v3.yaml | v3 config (experiment grid, candidates or dataset build). |
| configs/v3_candidates.yaml | NEGATIVE-RESULT | move | versions/v3/configs/v3_candidates.yaml | v3 config (experiment grid, candidates or dataset build). |
| configs/v3_devL.yaml | NEGATIVE-RESULT | move | versions/v3/configs/v3_devL.yaml | v3 config (experiment grid, candidates or dataset build). |
| configs/v3_ho_L.yaml | NEGATIVE-RESULT | move | versions/v3/configs/v3_ho_L.yaml | v3 config (experiment grid, candidates or dataset build). |
| configs/v3_ho_core.yaml | NEGATIVE-RESULT | move | versions/v3/configs/v3_ho_core.yaml | v3 config (experiment grid, candidates or dataset build). |
| configs/v3_hw_fit.json | NEGATIVE-RESULT | move | versions/v3/configs/v3_hw_fit.json | v3 hardware-fit config (byte-identical to the v1 hw_fit.json); read by v3 tests. |
| configs/v4_c4dev.yaml | NEGATIVE-RESULT | move | versions/v4/configs/v4_c4dev.yaml | v4 config (candidates or dataset build). |
| configs/v4_candidates.yaml | NEGATIVE-RESULT | move | versions/v4/configs/v4_candidates.yaml | v4 config (candidates or dataset build). |
| configs/v4_ho_c4.yaml | NEGATIVE-RESULT | move | versions/v4/configs/v4_ho_c4.yaml | v4 config (candidates or dataset build). |
| configs/v4_ho_core.yaml | NEGATIVE-RESULT | move | versions/v4/configs/v4_ho_core.yaml | v4 config (candidates or dataset build). |
| configs/v5_ho_core.yaml | NEGATIVE-RESULT | move | versions/v5/configs/v5_ho_core.yaml | v5 held-out build config (v5 closed on dev; the build was partial). |
| configs/v5_ho_new.yaml | NEGATIVE-RESULT | move | versions/v5/configs/v5_ho_new.yaml | v5 held-out build config (v5 closed on dev; the build was partial). |
| configs/v7_ho_new.yaml | CORE-V7 | keep |  | Config of the dev data (default.yaml) / of the HO7-new held-out build (v7_ho_new.yaml). |
| data/processed/dataset_default.csv.gz | DATA/RESULT | keep |  | Development dataset. data/processed/ is also where scripts/build_dataset.py writes new builds. |
| data/processed/dataset_default_aug.csv.gz | DATA/RESULT | keep |  | Development dataset. data/processed/ is also where scripts/build_dataset.py writes new builds. |
| data/processed/dataset_heldout.csv.gz | DATA/RESULT | move | data/heldout/v2/dataset_heldout.csv.gz | v2 held-out set (spent). Held-out data goes to read-only data/heldout/. |
| data/processed/dataset_v3_devL.csv.gz | DATA/RESULT | keep |  | Development dataset. data/processed/ is also where scripts/build_dataset.py writes new builds. |
| data/processed/dataset_v3_devL_aug.csv.gz | DATA/RESULT | keep |  | Development dataset. data/processed/ is also where scripts/build_dataset.py writes new builds. |
| data/processed/dataset_v3_ho_L.csv.gz | DATA/RESULT | move | data/heldout/v3/dataset_v3_ho_L.csv.gz | v3 held-out set HO-core / HO-L (spent). |
| data/processed/dataset_v3_ho_L_aug.csv.gz | DATA/RESULT | move | data/heldout/v3/dataset_v3_ho_L_aug.csv.gz | v3 held-out set HO-core / HO-L (spent). |
| data/processed/dataset_v3_ho_core.csv.gz | DATA/RESULT | move | data/heldout/v3/dataset_v3_ho_core.csv.gz | v3 held-out set HO-core / HO-L (spent). |
| data/processed/dataset_v3_ho_core_aug.csv.gz | DATA/RESULT | move | data/heldout/v3/dataset_v3_ho_core_aug.csv.gz | v3 held-out set HO-core / HO-L (spent). |
| data/processed/dataset_v4_c4dev.csv.gz | DATA/RESULT | keep |  | Development dataset. data/processed/ is also where scripts/build_dataset.py writes new builds. |
| data/processed/dataset_v4_ho_c4.csv.gz | DATA/RESULT | move | data/heldout/v4/dataset_v4_ho_c4.csv.gz | v4 held-out set HO4 (spent). |
| data/processed/dataset_v4_ho_c4_raw.csv.gz | DATA/RESULT | move | data/heldout/v4/dataset_v4_ho_c4_raw.csv.gz | v4 held-out set HO4 (spent). |
| data/processed/dataset_v4_ho_core.csv.gz | DATA/RESULT | move | data/heldout/v4/dataset_v4_ho_core.csv.gz | v4 held-out set HO4 (spent). |
| data/processed/dataset_v4_ho_core_aug.csv.gz | DATA/RESULT | move | data/heldout/v4/dataset_v4_ho_core_aug.csv.gz | v4 held-out set HO4 (spent). |
| data/v4/dataset_default_aug4.csv.gz | DATA/RESULT | keep |  | v4 development data (augmentation, SDP bounds, pairs); dataset_default_aug4_t4in and sdp_dev_full are v7 inputs. |
| data/v4/dataset_default_aug4.csv.gz.parts/ (20 files) | DATA/RESULT | keep |  | v4 development data (augmentation, SDP bounds, pairs); dataset_default_aug4_t4in and sdp_dev_full are v7 inputs. |
| data/v4/dataset_default_aug4_t4in.csv.gz | DATA/RESULT | keep |  | v4 development data (augmentation, SDP bounds, pairs); dataset_default_aug4_t4in and sdp_dev_full are v7 inputs. |
| data/v4/dataset_v4_ho_core_aug4.csv.gz | DATA/RESULT | move | data/heldout/v4/dataset_v4_ho_core_aug4.csv.gz | v4 held-out derived data (augmentation, pairs or SDP bounds of HO4). |
| data/v4/dataset_v4_ho_core_aug4.csv.gz.parts/ (40 files) | DATA/RESULT | move | data/heldout/v4/dataset_v4_ho_core_aug4.csv.gz.parts/ | Chunk of the resumable v4 augmentation of the HO4-core held-out set. |
| data/v4/j1_devcore.log | DATA/RESULT | keep |  | Crash log of a v4 augmentation job (see uncertain list). |
| data/v4/pairs_v4_c4dev.csv.gz | DATA/RESULT | keep |  | v4 development data (augmentation, SDP bounds, pairs); dataset_default_aug4_t4in and sdp_dev_full are v7 inputs. |
| data/v4/pairs_v4_ho_c4.csv.gz | DATA/RESULT | move | data/heldout/v4/pairs_v4_ho_c4.csv.gz | v4 held-out derived data (augmentation, pairs or SDP bounds of HO4). |
| data/v4/sdp_dev_full.csv | DATA/RESULT | keep |  | v4 development data (augmentation, SDP bounds, pairs); dataset_default_aug4_t4in and sdp_dev_full are v7 inputs. |
| data/v4/sdp_dev_full.log | DATA/RESULT | keep |  | v4 development data (augmentation, SDP bounds, pairs); dataset_default_aug4_t4in and sdp_dev_full are v7 inputs. |
| data/v4/sdp_ho_core.csv | DATA/RESULT | move | data/heldout/v4/sdp_ho_core.csv | v4 held-out derived data (augmentation, pairs or SDP bounds of HO4). |
| data/v4/sdp_sample_dev.csv | DATA/RESULT | keep |  | v4 development data (augmentation, SDP bounds, pairs); dataset_default_aug4_t4in and sdp_dev_full are v7 inputs. |
| data/v4/sdp_sample_dev.log | DATA/RESULT | keep |  | v4 development data (augmentation, SDP bounds, pairs); dataset_default_aug4_t4in and sdp_dev_full are v7 inputs. |
| data/v5/sec_dev.csv | DATA/RESULT | keep |  | v5 spin-sector SDP bounds on the dev set; a v7 input. |
| data/v7/dataset_v7_ho_new.csv.gz | DATA/RESULT | move | data/heldout/v7/dataset_v7_ho_new.csv.gz | HO7-new held-out set (spent once by the frozen v7 evaluation). |
| data/v7/ho_new_aug.csv.gz | DATA/RESULT | move | data/heldout/v7/ho_new_aug.csv.gz | HO7-new held-out set (spent once by the frozen v7 evaluation). |
| data/v7/ho_new_aug4.csv.gz | DATA/RESULT | move | data/heldout/v7/ho_new_aug4.csv.gz | HO7-new held-out set (spent once by the frozen v7 evaluation). |
| data/v7/sec_ho_new.csv | DATA/RESULT | move | data/heldout/v7/sec_ho_new.csv | HO7-new held-out set (spent once by the frozen v7 evaluation). |
| debug_score.py | DEAD-EXPERIMENT | move | archive/debug/debug_score.py | Untracked debug scratch script at the repo root; not imported, not collected by pytest. |
| debug_test.py | DEAD-EXPERIMENT | move | archive/debug/debug_test.py | Untracked debug scratch script at the repo root; not imported, not collected by pytest. |
| docs/ARCHITECTURE.md | NEGATIVE-RESULT | move | versions/v2/docs/ARCHITECTURE.md | v2 report / architecture and wave plan. |
| docs/BUSINESS_SCORECARD_V3.md | NEGATIVE-RESULT | move | versions/v3/docs/BUSINESS_SCORECARD_V3.md | v3 report or scorecard. |
| docs/BUSINESS_SCORECARD_V4.md | NEGATIVE-RESULT | move | versions/v4/docs/BUSINESS_SCORECARD_V4.md | v4 report, scorecard or v1-v4 summary. |
| docs/FINAL_REPORT.md | NEGATIVE-RESULT | move | versions/v2/docs/FINAL_REPORT.md | v2 report / architecture and wave plan. |
| docs/FINAL_REPORT_V3.md | NEGATIVE-RESULT | move | versions/v3/docs/FINAL_REPORT_V3.md | v3 report or scorecard. |
| docs/FINAL_REPORT_V4.md | NEGATIVE-RESULT | move | versions/v4/docs/FINAL_REPORT_V4.md | v4 report, scorecard or v1-v4 summary. |
| docs/FINAL_REPORT_V7.md | CORE-V7 | keep |  | v7 report / pre-registered acceptance spec. |
| docs/V4_SUMMARY_STE.md | NEGATIVE-RESULT | move | versions/v4/docs/V4_SUMMARY_STE.md | v4 report, scorecard or v1-v4 summary. |
| explore/v6sp/probe1.json | DATA/RESULT | move | results/v6/probes/probe1.json | Output of a v6 probe on dev data. |
| explore/v6sp/probe1.log | DATA/RESULT | move | results/v6/probes/probe1.log | Output of a v6 probe on dev data. |
| explore/v6sp/probe1.py | NEGATIVE-RESULT | move | versions/v6/explore/probe1.py | v6 span-program probe on dev data (study that led to the v6 freeze). |
| explore/v6sp/probe1_routes.npz | DATA/RESULT | move | results/v6/probes/probe1_routes.npz | Output of a v6 probe on dev data. |
| explore/v6sp/probe2.json | DATA/RESULT | move | results/v6/probes/probe2.json | Output of a v6 probe on dev data. |
| explore/v6sp/probe2.log | DATA/RESULT | move | results/v6/probes/probe2.log | Output of a v6 probe on dev data. |
| explore/v6sp/probe2.py | NEGATIVE-RESULT | move | versions/v6/explore/probe2.py | v6 span-program probe on dev data (study that led to the v6 freeze). |
| explore/v6sp/probe3.json | DATA/RESULT | move | results/v6/probes/probe3.json | Output of a v6 probe on dev data. |
| explore/v6sp/probe3.log | DATA/RESULT | move | results/v6/probes/probe3.log | Output of a v6 probe on dev data. |
| explore/v6sp/probe3.py | NEGATIVE-RESULT | move | versions/v6/explore/probe3.py | v6 span-program probe on dev data (study that led to the v6 freeze). |
| explore/v6sp/probe4_lazy.json | DATA/RESULT | move | results/v6/probes/probe4_lazy.json | Output of a v6 probe on dev data. |
| explore/v6sp/probe4_lazy.py | NEGATIVE-RESULT | move | versions/v6/explore/probe4_lazy.py | v6 span-program probe on dev data (study that led to the v6 freeze). |
| explore/v6sp/probe5.json | DATA/RESULT | move | results/v6/probes/probe5.json | Output of a v6 probe on dev data. |
| explore/v6sp/probe5.log | DATA/RESULT | move | results/v6/probes/probe5.log | Output of a v6 probe on dev data. |
| explore/v6sp/probe5.py | CORE-V7 | move | scripts/probe5.py | Span-program rule constructions (AND, SIZE, WIT, LIN); v7_lib imports fit_and and r_and. |
| explore/v6sp/probe5_s1.json | DATA/RESULT | move | results/v6/probes/probe5_s1.json | Output of a v6 probe on dev data. |
| explore/v6sp/probe6_t7.json | DATA/RESULT | move | results/v6/probes/probe6_t7.json | Output of a v6 probe on dev data. |
| explore/v6sp/probe6_t7.py | NEGATIVE-RESULT | move | versions/v6/explore/probe6_t7.py | v6 span-program probe on dev data (study that led to the v6 freeze). |
| explore/v6sp/probe7_anytime.csv | DATA/RESULT | move | results/v7/probes/probe7_anytime.csv | Output of a v7 idea probe on dev data. |
| explore/v6sp/probe7_anytime.json | DATA/RESULT | move | results/v7/probes/probe7_anytime.json | Output of a v7 idea probe on dev data. |
| explore/v6sp/probe7_anytime.py | DEAD-EXPERIMENT | move | archive/explore/probe7_anytime.py | v7 idea probe: early-stop SDP certificate; saves SDP time but cannot change total cost (D70); not adopted. |
| explore/v6sp/probe8_cluster.csv | DATA/RESULT | move | results/v7/probes/probe8_cluster.csv | Output of a v7 idea probe on dev data. |
| explore/v6sp/probe8_cluster.py | DEAD-EXPERIMENT | move | archive/explore/probe8_cluster.py | v7 idea probe: cheap cluster (dimer) lower bound as a first certificate; not adopted, reason not recorded. |
| explore/v7/v7_dev.py | CORE-V7 | move | scripts/v7_dev.py | v7 dev study driver and the ML member definitions (IND and others); imported by v7_eval and the prototype. |
| explore/v7/v7_lib.py | CORE-V7 | move | scripts/v7_lib.py | v7 span-program routes, total-cost model, metrics and verdict; imported by v7_dev, v7_eval and the prototype. |
| prototype/README.md | CORE-V7 | keep (edit path) |  | Prototype instructions; update the HO7 folder to data/heldout/v7/. |
| prototype/__init__.py | CORE-V7 | keep |  | v7 prototype web app (engine reproduces the frozen numbers; server and static UI). |
| prototype/engine.py | CORE-V7 | keep |  | v7 prototype web app (engine reproduces the frozen numbers; server and static UI). |
| prototype/models/models.joblib | DATA/RESULT | keep |  | Fitted prototype models (dev rows only; gitignored); loaded by prototype/engine.py. |
| prototype/requirements.txt | CORE-V7 | keep |  | v7 prototype web app (engine reproduces the frozen numbers; server and static UI). |
| prototype/server.py | CORE-V7 | keep |  | v7 prototype web app (engine reproduces the frozen numbers; server and static UI). |
| prototype/static/app.css | CORE-V7 | keep |  | v7 prototype web app (engine reproduces the frozen numbers; server and static UI). |
| prototype/static/app.js | CORE-V7 | keep |  | v7 prototype web app (engine reproduces the frozen numbers; server and static UI). |
| prototype/static/index.html | CORE-V7 | keep |  | v7 prototype web app (engine reproduces the frozen numbers; server and static UI). |
| pyproject.toml | PROJECT | keep (edit) |  | pytest settings. Add the versions/ and archive/ test and source folders to testpaths and pythonpath. |
| reference/airo-qs/Makefile | NEGATIVE-RESULT | move | versions/v1/airo-qs/Makefile | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/README.md | NEGATIVE-RESULT | move | versions/v1/airo-qs/README.md | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/configs/default.yaml | NEGATIVE-RESULT | move | versions/v1/airo-qs/configs/default.yaml | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/data/processed/dataset_default.csv.gz | DATA/RESULT | move | versions/v1/airo-qs/data/processed/dataset_default.csv.gz | v1 data or result inside the read-only v1 snapshot; kept inside it (see decision D2). |
| reference/airo-qs/experiments/build_dataset.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/build_dataset.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/experiments/calibrate_quantum.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/calibrate_quantum.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/experiments/fit_hw_model.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/fit_hw_model.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/experiments/make_figures.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/make_figures.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/experiments/make_notebooks.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/make_notebooks.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/experiments/quantum_crossover.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/quantum_crossover.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/experiments/quantum_queries.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/quantum_queries.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/experiments/run_experiments.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/run_experiments.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/experiments/summarize_results.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/experiments/summarize_results.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/pyproject.toml | NEGATIVE-RESULT | move | versions/v1/airo-qs/pyproject.toml | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/requirements.txt | NEGATIVE-RESULT | move | versions/v1/airo-qs/requirements.txt | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/results/default/ (19 files) | DATA/RESULT | move | versions/v1/airo-qs/results/default/ | v1 data or result inside the read-only v1 snapshot; kept inside it (see decision D2). |
| reference/airo-qs/results/default/coarse_grid_run/exp2_operating_points.csv | DATA/RESULT | move | versions/v1/airo-qs/results/default/coarse_grid_run/exp2_operating_points.csv | v1 data or result inside the read-only v1 snapshot; kept inside it (see decision D2). |
| reference/airo-qs/results/default/coarse_grid_run/exp2_scores.csv | DATA/RESULT | move | versions/v1/airo-qs/results/default/coarse_grid_run/exp2_scores.csv | v1 data or result inside the read-only v1 snapshot; kept inside it (see decision D2). |
| reference/airo-qs/results/default/coarse_grid_run/exp4_bootstrap.json | DATA/RESULT | move | versions/v1/airo-qs/results/default/coarse_grid_run/exp4_bootstrap.json | v1 data or result inside the read-only v1 snapshot; kept inside it (see decision D2). |
| reference/airo-qs/results/default/coarse_grid_run/hypothesis_verdicts.json | DATA/RESULT | move | versions/v1/airo-qs/results/default/coarse_grid_run/hypothesis_verdicts.json | v1 data or result inside the read-only v1 snapshot; kept inside it (see decision D2). |
| reference/airo-qs/results/default/coarse_grid_run/tables/ (12 files) | DATA/RESULT | move | versions/v1/airo-qs/results/default/coarse_grid_run/tables/ | v1 data or result inside the read-only v1 snapshot; kept inside it (see decision D2). |
| reference/airo-qs/results/default/tables/ (27 files) | DATA/RESULT | move | versions/v1/airo-qs/results/default/tables/ | v1 data or result inside the read-only v1 snapshot; kept inside it (see decision D2). |
| reference/airo-qs/run_all.sh | NEGATIVE-RESULT | move | versions/v1/airo-qs/run_all.sh | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/config.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/config.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/data/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/data/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/data/dataset.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/data/dataset.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/data/elements.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/data/elements.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/data/fragments.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/data/fragments.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/data/structures.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/data/structures.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/evaluation/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/evaluation/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/evaluation/metrics.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/evaluation/metrics.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/evaluation/protocol.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/evaluation/protocol.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/features/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/features/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/features/descriptors.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/features/descriptors.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/models/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/models/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/models/ml.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/models/ml.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/plotting/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/plotting/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/quantum/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/quantum/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/quantum/hva.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/quantum/hva.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/quantum/hw_model.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/quantum/hw_model.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/quantum/noise_model.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/quantum/noise_model.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/quantum/resources.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/quantum/resources.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/quantum/walk.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/quantum/walk.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/routing/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/routing/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/routing/resource_aware.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/routing/resource_aware.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/routing/routers.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/routing/routers.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/simulation/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/simulation/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/simulation/exact.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/simulation/exact.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/simulation/mean_field.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/simulation/mean_field.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/simulation/model.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/simulation/model.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/span_program/__init__.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/span_program/__init__.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/span_program/adversary.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/span_program/adversary.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/span_program/classical.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/span_program/classical.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/span_program/core.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/span_program/core.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/span_program/formula.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/span_program/formula.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/span_program/routing_function.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/span_program/routing_function.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/span_program/threshold.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/span_program/threshold.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/src/airo_qs/span_program/weights.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/src/airo_qs/span_program/weights.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/tests/test_data.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/tests/test_data.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/tests/test_quantum.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/tests/test_quantum.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/tests/test_routing.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/tests/test_routing.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/tests/test_simulation.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/tests/test_simulation.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| reference/airo-qs/tests/test_span_program.py | NEGATIVE-RESULT | move | versions/v1/airo-qs/tests/test_span_program.py | v1 (AIRO-QS) snapshot: code, config and tests of the first, negative version. |
| results/dev_baseline.json | DATA/RESULT | move | results/v2/dev_baseline.json | v2 result file at the top of results/. |
| results/dev_eval/ (65 files) | DATA/RESULT | move | results/v2/dev_eval/ | v2 evaluation output (untracked). |
| results/dev_eval2/ (65 files) | DATA/RESULT | move | results/v2/dev_eval2/ | v2 evaluation output (untracked). |
| results/dev_report.json | DATA/RESULT | move | results/v2/dev_report.json | v2 result file at the top of results/. |
| results/dev_report.md | DATA/RESULT | move | results/v2/dev_report.md | v2 result file at the top of results/. |
| results/dev_speed.json | DATA/RESULT | move | results/v2/dev_speed.json | v2 result file at the top of results/. |
| results/dev_speed.md | DATA/RESULT | move | results/v2/dev_speed.md | v2 result file at the top of results/. |
| results/heldout/dataset_summary.json | DATA/RESULT | move | results/v2/datasets/heldout/dataset_summary.json | Summary of the v2 held-out dataset build. |
| results/heldout_eval.sha256 | DATA/RESULT | move | results/v2/heldout_eval.sha256 | v2 result file at the top of results/. |
| results/heldout_eval/ (65 files) | DATA/RESULT | move | results/v2/heldout_eval/ | v2 evaluation output (untracked). |
| results/heldout_report.json | DATA/RESULT | move | results/v2/heldout_report.json | v2 result file at the top of results/. |
| results/heldout_report.md | DATA/RESULT | move | results/v2/heldout_report.md | v2 result file at the top of results/. |
| results/heldout_speed.json | DATA/RESULT | move | results/v2/heldout_speed.json | v2 result file at the top of results/. |
| results/heldout_speed.md | DATA/RESULT | move | results/v2/heldout_speed.md | v2 result file at the top of results/. |
| results/v3/ (12 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/dev/ (250 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/dev_superseded/S13__depthcost__20261007.npz | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/dev_superseded/S13__depthcost__20261008.npz | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/dev_superseded/S13__depthcost__20261009.npz | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/dev_superseded/S13__depthcost__20261010.npz | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/dev_superseded/S13__depthcost__20261011.npz | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/dev_superseded/run1/ (250 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/dev_superseded/run2/ (250 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3/heldout/ (250 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v3_devL/dataset_summary.json | DATA/RESULT | move | results/v3/datasets/v3_devL/dataset_summary.json | Summary of a v3 dataset build. |
| results/v3_ho_L/dataset_summary.json | DATA/RESULT | move | results/v3/datasets/v3_ho_L/dataset_summary.json | Summary of a v3 dataset build. |
| results/v3_ho_core/dataset_summary.json | DATA/RESULT | move | results/v3/datasets/v3_ho_core/dataset_summary.json | Summary of a v3 dataset build. |
| results/v4/ (47 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/eval_dev/ (18 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/eval_dev_d54/ (10 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/eval_ho/ (18 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/o2_dev/seed_20261007.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/o2_dev/seed_20261008.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/o2_dev/seed_20261009.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/o2_dev/seed_20261010.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/o2_dev/seed_20261011.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t1_dev/seed_20261007.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t1_dev/seed_20261008.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t1_dev/seed_20261009.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t1_dev/seed_20261010.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t1_dev/seed_20261011.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_dev/ (20 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_dev_d48/ (10 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_dev_d54/ (10 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_dev_prim/seed_20261007.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_dev_prim/seed_20261008.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_dev_prim/seed_20261009.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_dev_prim/seed_20261010.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_dev_prim/seed_20261011.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t2_ho/ (30 files) | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t4_dev/seed_20261007.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t4_dev/seed_20261008.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t4_dev/seed_20261009.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t4_dev/seed_20261010.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t4_dev/seed_20261011.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t5_dev/seed_20261007.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t5_dev/seed_20261008.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t5_dev/seed_20261009.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t5_dev/seed_20261010.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4/t5_dev/seed_20261011.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v4_c4dev/dataset_summary.json | DATA/RESULT | move | results/v4/datasets/v4_c4dev/dataset_summary.json | Summary of a v4 dataset build. |
| results/v4_ho_c4/dataset_summary.json | DATA/RESULT | move | results/v4/datasets/v4_ho_c4/dataset_summary.json | Summary of a v4 dataset build. |
| results/v4_ho_core/dataset_summary.json | DATA/RESULT | move | results/v4/datasets/v4_ho_core/dataset_summary.json | Summary of a v4 dataset build. |
| results/v5/eval_dev.log | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v5/probe_p7_n4.log | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v5/sec_dev_n4.log | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v5/sec_dev_n5.log | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v5_smoke/dataset_summary.json | DATA/RESULT | move | results/v5/smoke/dataset_summary.json | v5 driver smoke-test output. |
| results/v6/dryrun_dev/verdicts.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v6/dryrun_dev/verdicts.md | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v6/eval_ho/eval_ho.log | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v6/eval_ho/verdicts.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v6/eval_ho/verdicts.md | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v7/dev.log | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v7/dev/v7_dev.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v7/dev/v7_dev.md | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v7/dryrun_dev/verdicts.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v7/dryrun_dev/verdicts.md | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v7/eval_ho.log | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v7/eval_ho/verdicts.json | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| results/v7/eval_ho/verdicts.md | DATA/RESULT | keep |  | Result, log or figure of this version; already in results/vN/. |
| scripts/build_dataset.py | CORE-V7 | keep |  | v7 entry point or library (dataset build, augmentation, sector SDP, loaders, dev frame, held-out evaluation). |
| scripts/gate.sh | PROJECT | keep |  | Orchestration tooling (gate checks, self test, event report, dashboard). |
| scripts/install_dashboard.sh | PROJECT | keep |  | Orchestration tooling (gate checks, self test, event report, dashboard). |
| scripts/report.py | PROJECT | keep |  | Orchestration tooling (gate checks, self test, event report, dashboard). |
| scripts/selftest.sh | PROJECT | keep |  | Orchestration tooling (gate checks, self test, event report, dashboard). |
| scripts/v4_augment_job.py | CORE-V7 | keep |  | v7 entry point or library (dataset build, augmentation, sector SDP, loaders, dev frame, held-out evaluation). |
| scripts/v4_build_ho.sh | NEGATIVE-RESULT | move | versions/v4/scripts/v4_build_ho.sh | v4 job, gate or build script. |
| scripts/v4_eval_job.py | NEGATIVE-RESULT | move | versions/v4/scripts/v4_eval_job.py | v4 job, gate or build script. |
| scripts/v4_gates_w1.py | NEGATIVE-RESULT | move | versions/v4/scripts/v4_gates_w1.py | v4 job, gate or build script. |
| scripts/v4_guard.sh | NEGATIVE-RESULT | move | versions/v4/scripts/v4_guard.sh | v4 job, gate or build script. |
| scripts/v4_heldout_eval.sh | NEGATIVE-RESULT | move | versions/v4/scripts/v4_heldout_eval.sh | v4 job, gate or build script. |
| scripts/v4_o10_gate.py | NEGATIVE-RESULT | move | versions/v4/scripts/v4_o10_gate.py | v4 job, gate or build script. |
| scripts/v4_o8_gate_job.py | DEAD-EXPERIMENT | move | archive/scripts/v4_o8_gate_job.py | Gate job for v4 option O8 (approximate span program); O8 dropped (D39). |
| scripts/v4_proto_nonml.py | NEGATIVE-RESULT | move | versions/v4/scripts/v4_proto_nonml.py | v4 job, gate or build script. |
| scripts/v4_sdp_sample.py | NEGATIVE-RESULT | move | versions/v4/scripts/v4_sdp_sample.py | v4 job, gate or build script. |
| scripts/v4_t1_dev_job.py | NEGATIVE-RESULT | move | versions/v4/scripts/v4_t1_dev_job.py | v4 job, gate or build script. |
| scripts/v4_t2_dev_job.py | NEGATIVE-RESULT | move | versions/v4/scripts/v4_t2_dev_job.py | v4 job, gate or build script. |
| scripts/v4_t5_dev_job.py | NEGATIVE-RESULT | move | versions/v4/scripts/v4_t5_dev_job.py | v4 job, gate or build script. |
| scripts/v5_build_ho.sh | NEGATIVE-RESULT | move | versions/v5/scripts/v5_build_ho.sh | v5 held-out build script (v5 closed on dev). |
| scripts/v5_eval.py | CORE-V7 | keep |  | v7 entry point or library (dataset build, augmentation, sector SDP, loaders, dev frame, held-out evaluation). |
| scripts/v5_sdp_sector.py | CORE-V7 | keep |  | v7 entry point or library (dataset build, augmentation, sector SDP, loaders, dev frame, held-out evaluation). |
| scripts/v6_eval.py | NEGATIVE-RESULT | move | versions/v6/scripts/v6_eval.py | v6 held-out evaluation driver (WIT LOSS, AND TIE). |
| scripts/v7_build_dev.py | CORE-V7 | keep |  | v7 entry point or library (dataset build, augmentation, sector SDP, loaders, dev frame, held-out evaluation). |
| scripts/v7_build_ho.sh | CORE-V7 | keep |  | v7 entry point or library (dataset build, augmentation, sector SDP, loaders, dev frame, held-out evaluation). |
| scripts/v7_eval.py | CORE-V7 | keep |  | v7 entry point or library (dataset build, augmentation, sector SDP, loaders, dev frame, held-out evaluation). |
| spec/ACCEPTANCE.md | NEGATIVE-RESULT | move | versions/v2/spec/ACCEPTANCE.md | v2 goal / pre-registered acceptance. |
| spec/ACCEPTANCE_V3.md | NEGATIVE-RESULT | move | versions/v3/spec/ACCEPTANCE_V3.md | v3 goal, acceptance, feasibility or candidates. |
| spec/ACCEPTANCE_V4.md | NEGATIVE-RESULT | move | versions/v4/spec/ACCEPTANCE_V4.md | v4 goal, acceptance, feasibility or candidates. |
| spec/ACCEPTANCE_V5.md | NEGATIVE-RESULT | move | versions/v5/spec/ACCEPTANCE_V5.md | v5 draft acceptance (v5 closed on dev). |
| spec/ACCEPTANCE_V6.md | NEGATIVE-RESULT | move | versions/v6/spec/ACCEPTANCE_V6.md | v6 frozen acceptance (v6 lost on HO5-new). |
| spec/ACCEPTANCE_V7.md | CORE-V7 | keep |  | v7 report / pre-registered acceptance spec. |
| spec/AIRO_Q_FOLDER_ANALYSIS.md | NEGATIVE-RESULT | move | versions/v1/docs/AIRO_Q_FOLDER_ANALYSIS.md | Description or analysis of v1 (AIRO-QS), written at the v2 start. |
| spec/BENCHMARK_REPORT.md | NEGATIVE-RESULT | move | versions/v1/docs/BENCHMARK_REPORT.md | Description or analysis of v1 (AIRO-QS), written at the v2 start. |
| spec/DESIGN.md | NEGATIVE-RESULT | move | versions/v1/docs/DESIGN.md | Description or analysis of v1 (AIRO-QS), written at the v2 start. |
| spec/FEASIBILITY_V3.md | NEGATIVE-RESULT | move | versions/v3/spec/FEASIBILITY_V3.md | v3 goal, acceptance, feasibility or candidates. |
| spec/FEASIBILITY_V4.md | NEGATIVE-RESULT | move | versions/v4/spec/FEASIBILITY_V4.md | v4 goal, acceptance, feasibility or candidates. |
| spec/GOAL.md | NEGATIVE-RESULT | move | versions/v2/spec/GOAL.md | v2 goal / pre-registered acceptance. |
| spec/GOAL_V3.md | NEGATIVE-RESULT | move | versions/v3/spec/GOAL_V3.md | v3 goal, acceptance, feasibility or candidates. |
| spec/GOAL_V4.md | NEGATIVE-RESULT | move | versions/v4/spec/GOAL_V4.md | v4 goal, acceptance, feasibility or candidates. |
| spec/HOW_IT_WORKS.md | NEGATIVE-RESULT | move | versions/v1/docs/HOW_IT_WORKS.md | Description or analysis of v1 (AIRO-QS), written at the v2 start. |
| spec/MATH_SPEC.md | NEGATIVE-RESULT | move | versions/v1/docs/MATH_SPEC.md | Description or analysis of v1 (AIRO-QS), written at the v2 start. |
| spec/SPAN_PROGRAM_POSTMORTEM.md | NEGATIVE-RESULT | move | versions/v1/docs/SPAN_PROGRAM_POSTMORTEM.md | Description or analysis of v1 (AIRO-QS), written at the v2 start. |
| spec/V3_CANDIDATES.md | NEGATIVE-RESULT | move | versions/v3/spec/V3_CANDIDATES.md | v3 goal, acceptance, feasibility or candidates. |
| spec/V4_CANDIDATES.md | NEGATIVE-RESULT | move | versions/v4/spec/V4_CANDIDATES.md | v4 goal, acceptance, feasibility or candidates. |
| spec/evidence/pm2.py | NEGATIVE-RESULT | move | versions/v1/postmortem/pm2.py | v1 postmortem analysis script. |
| spec/evidence/pm2_out.json | DATA/RESULT | move | results/v1/postmortem/pm2_out.json | Output of the v1 postmortem analysis. |
| spec/evidence/pm_analysis.py | NEGATIVE-RESULT | move | versions/v1/postmortem/pm_analysis.py | v1 postmortem analysis script. |
| spec/evidence/pm_out.json | DATA/RESULT | move | results/v1/postmortem/pm_out.json | Output of the v1 postmortem analysis. |
| src/.gitkeep | PROJECT | delete |  | Empty placeholder; the folder is not empty. |
| src/airo_qs/__init__.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/config.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/data/__init__.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/data/dataset.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/data/elements.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/data/fragments.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/data/structures.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/evaluation/__init__.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/evaluation/metrics.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/evaluation/protocol.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/features/__init__.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/features/descriptors.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/models/__init__.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/models/ml.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/routing/__init__.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/routing/resource_aware.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/routing/routers.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/simulation/__init__.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/simulation/exact.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/simulation/mean_field.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/simulation/model.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/span_program/__init__.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/span_program/adversary.py | CORE-V7 | keep |  | Part of the airo_qs package (byte-identical to v1); not imported by the v7 pipeline (see uncertain list). |
| src/airo_qs/span_program/classical.py | CORE-V7 | keep |  | Part of the airo_qs package (byte-identical to v1); not imported by the v7 pipeline (see uncertain list). |
| src/airo_qs/span_program/core.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/span_program/formula.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/span_program/routing_function.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/span_program/threshold.py | CORE-V7 | keep |  | airo_qs base library (data generation, simulation, features, metrics, routers); byte-identical to the v1 copy. |
| src/airo_qs/span_program/weights.py | CORE-V7 | keep |  | Part of the airo_qs package (byte-identical to v1); not imported by the v7 pipeline (see uncertain list). |
| src/airoq/__init__.py | PROJECT | delete |  | Empty __init__.py. Removed so that airoq becomes a namespace package across src/, versions/ and archive/ (no import change in moved code). |
| src/airoq/bits/__init__.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/bits/__init__.py | v3 conformal bit; imported by v3 evalx3/prep. |
| src/airoq/bits/anderson.py | FRAGMENT | merge | src/airoq/signals.py | Small v3 signal module; merge into the signal module. |
| src/airoq/bits/conformal.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/bits/conformal.py | v3 conformal bit; imported by v3 evalx3/prep. |
| src/airoq/bits/hva_np.py | FRAGMENT | merge | src/airoq/signals.py | Small v3 signal module; merge into the signal module. |
| src/airoq/bits/mp2.py | FRAGMENT | merge | src/airoq/signals.py | Small v3 signal module; merge into the signal module. |
| src/airoq/bits/signals.py | FRAGMENT | merge | src/airoq/signals.py | Small v3 signal module; merge into the signal module. |
| src/airoq/bits/uhfmult.py | FRAGMENT | merge | src/airoq/signals.py | Small v3 signal module; merge into the signal module. |
| src/airoq/bits/vqe1.py | FRAGMENT | merge | src/airoq/signals.py | Small v3 signal module; merge into the signal module. |
| src/airoq/bits4/__init__.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/bits4/__init__.py | v4 option O11 feedback-evidence signal; imported by v4 gates4a. |
| src/airoq/bits4/feedback_ev.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/bits4/feedback_ev.py | v4 option O11 feedback-evidence signal; imported by v4 gates4a. |
| src/airoq/bits4/krylov.py | FRAGMENT | merge | src/airoq/signals.py | Small v4 signal module (Krylov bound K, graph, spectral); merge into the signal module. |
| src/airoq/bits4/laplacian.py | FRAGMENT | merge | src/airoq/signals.py | Small v4 signal module (Krylov bound K, graph, spectral); merge into the signal module. |
| src/airoq/bits4/sdp_block.py | FRAGMENT | merge | src/airoq/sdp.py | Small SDP bound module; merge into the SDP certificate module. |
| src/airoq/bits4/sdp_maps.py | FRAGMENT | merge | src/airoq/sdp.py | Small SDP bound module; merge into the SDP certificate module. |
| src/airoq/bits4/sdp_rdm.py | FRAGMENT | merge | src/airoq/sdp.py | Small SDP bound module; merge into the SDP certificate module. |
| src/airoq/bits4/spectral.py | FRAGMENT | merge | src/airoq/signals.py | Small v4 signal module (Krylov bound K, graph, spectral); merge into the signal module. |
| src/airoq/evalx/__init__.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/evalx/__init__.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/evalx/ablation.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/evalx/ablation.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/evalx/build.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/evalx/build.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/evalx/criteria.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/evalx/criteria.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/evalx/decide.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/evalx/decide.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/evalx/matched.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/evalx/matched.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/evalx/speed.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/evalx/speed.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/evalx3/__init__.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/__init__.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/area_eval.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/area_eval.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/cells_core.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/cells_core.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/cells_hw.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/cells_hw.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/cells_mod.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/cells_mod.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/extras.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/extras.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/leakage.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/leakage.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/plus.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/plus.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/prep.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/prep.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/risk.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/risk.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/routers.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/routers.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/run_cell.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/run_cell.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/stats_area.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/stats_area.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/evalx3/stats_points.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/evalx3/stats_points.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/experiments/__init__.py | PROJECT | delete |  | Empty __init__.py. Removed so that airoq becomes a namespace package across src/, versions/ and archive/ (no import change in moved code). |
| src/airoq/experiments/audit_v3.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/experiments/audit_v3.py | v3 experiment driver. |
| src/airoq/experiments/augment.py | CORE-V7 | move | src/airoq/augment.py | v3 signal augmentation (own command-line main, so not merged). |
| src/airoq/experiments/augment4.py | CORE-V7 | move | src/airoq/augment4.py | v4 signal augmentation (own command-line main, so not merged). |
| src/airoq/experiments/dev_baseline.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/experiments/dev_baseline.py | v2 experiment driver. |
| src/airoq/experiments/final_report.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/experiments/final_report.py | v2 experiment driver. |
| src/airoq/experiments/gates4a.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/experiments/gates4a.py | v4 experiment driver (gates or dev tests). |
| src/airoq/experiments/gates4b.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/experiments/gates4b.py | v4 experiment driver (gates or dev tests). |
| src/airoq/experiments/o2_dev.py | DEAD-EXPERIMENT | move | archive/src/airoq/experiments/o2_dev.py | Dev gate of v4 option O2 (learned geometry) / O8 (approximate span program); both dropped. |
| src/airoq/experiments/o8_gate.py | DEAD-EXPERIMENT | move | archive/src/airoq/experiments/o8_gate.py | Dev gate of v4 option O2 (learned geometry) / O8 (approximate span program); both dropped. |
| src/airoq/experiments/report_v3.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/experiments/report_v3.py | v3 experiment driver. |
| src/airoq/experiments/run_eval.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/experiments/run_eval.py | v2 experiment driver. |
| src/airoq/experiments/run_v3.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/experiments/run_v3.py | v3 experiment driver. |
| src/airoq/experiments/scorecard_v3.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/experiments/scorecard_v3.py | v3 experiment driver. |
| src/airoq/experiments/speed_report.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/experiments/speed_report.py | v2 experiment driver. |
| src/airoq/experiments/t1_dev.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/experiments/t1_dev.py | v4 experiment driver (gates or dev tests). |
| src/airoq/experiments/t4_dev.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/experiments/t4_dev.py | v4 experiment driver (gates or dev tests). |
| src/airoq/experiments/t5_dev.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/experiments/t5_dev.py | v4 experiment driver (gates or dev tests). |
| src/airoq/feedback/__init__.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/feedback/__init__.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/feedback/stream.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/feedback/stream.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/hw/__init__.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/hw/__init__.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/hw/hw_model.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/hw/hw_model.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/hw/noise_model.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/hw/noise_model.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/spstar/__init__.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/spstar/__init__.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/spstar/function.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/spstar/function.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/spstar/tune.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/spstar/tune.py | v2 module (evaluation, SP* router or feedback stream). |
| src/airoq/spv3/__init__.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/spv3/__init__.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/spv3/formula.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/spv3/formula.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/spv3/lazy.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/spv3/lazy.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/spv3/tune.py | NEGATIVE-RESULT | move | versions/v3/src/airoq/spv3/tune.py | v3 module (area evaluation, span program v3 or hardware model copy used by v3). |
| src/airoq/spv4/__init__.py | PROJECT | delete |  | Empty __init__.py. Removed so that airoq becomes a namespace package across src/, versions/ and archive/ (no import change in moved code). |
| src/airoq/spv4/amplitude.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/spv4/amplitude.py | v4 span-program module; amplitude (O1, dropped) is still imported by v4/soft.py (T1). |
| src/airoq/spv4/learned.py | DEAD-EXPERIMENT | move | archive/src/airoq/spv4/learned.py | v4 option O2 learned geometry; dropped at the dev gate. |
| src/airoq/spv4/region_graph.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/spv4/region_graph.py | v4 span-program module; amplitude (O1, dropped) is still imported by v4/soft.py (T1). |
| src/airoq/suite/__init__.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/suite/__init__.py | v2 router suite module. |
| src/airoq/suite/direct.py | FRAGMENT | merge | src/airoq/certified.py | ML feature list and direct-energy models (25 lines); merge into certified.py, its main user. |
| src/airoq/suite/knapsack.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/suite/knapsack.py | v2 router suite module. |
| src/airoq/suite/scores.py | NEGATIVE-RESULT | move | versions/v2/src/airoq/suite/scores.py | v2 router suite module. |
| src/airoq/t4/__init__.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t4/__init__.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t4/acq4.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t4/acq4.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t4/charges.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t4/charges.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t5/__init__.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t5/__init__.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t5/greedy5.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t5/greedy5.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t5/nb4.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t5/nb4.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t5/objective.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t5/objective.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t5/pair_build.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t5/pair_build.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t5/pairs.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t5/pairs.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/t5/tune5.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/t5/tune5.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/__init__.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/__init__.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/agg4.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/agg4.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/cost4.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/cost4.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/delta_i.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/delta_i.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/ho_core.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/ho_core.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/ml4.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/ml4.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/mlk.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/mlk.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/mltree.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/mltree.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/report4.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/report4.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/soft.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/soft.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v4/verdict4.py | NEGATIVE-RESULT | move | versions/v4/src/airoq/v4/verdict4.py | v4 module (tests T1 to T5, cost, ML, verdict). |
| src/airoq/v5/__init__.py | PROJECT | delete |  | Empty __init__.py. Removed so that airoq becomes a namespace package across src/, versions/ and archive/ (no import change in moved code). |
| src/airoq/v5/certified.py | CORE-V7 | move | src/airoq/certified.py | Certificate span program, ML leaf calibration, costs and verdict; receives suite/direct.py. |
| src/airoq/v5/sdp_sector.py | FRAGMENT | merge | src/airoq/sdp.py | Spin-sector SDP bound (certificate C); merge into the SDP certificate module. |
| test_debug.py | DEAD-EXPERIMENT | move | archive/debug/test_debug.py | Untracked debug scratch script at the repo root; not imported, not collected by pytest. |
| test_function.py | DEAD-EXPERIMENT | move | archive/debug/test_function.py | Untracked debug scratch script at the repo root; not imported, not collected by pytest. |
| test_import.py | DEAD-EXPERIMENT | move | archive/debug/test_import.py | Untracked debug scratch script at the repo root; not imported, not collected by pytest. |
| test_t4_dev.py | DEAD-EXPERIMENT | move | archive/debug/test_t4_dev.py | Untracked debug scratch script at the repo root; not imported, not collected by pytest. |
| test_tree_is_clean.py | DEAD-EXPERIMENT | move | archive/debug/test_tree_is_clean.py | Untracked debug scratch script at the repo root; not imported, not collected by pytest. |
| tests/.gitkeep | PROJECT | delete |  | Empty placeholder; the folder is not empty. |
| tests/bits_util.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/proto_ui_smoke.js | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_ablation.py | NEGATIVE-RESULT | move | versions/v2/tests/test_ablation.py | Test of a v2 module. |
| tests/test_augment.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_bits_anderson.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_bits_conformal.py | NEGATIVE-RESULT | move | versions/v3/tests/test_bits_conformal.py | Test or fixture of a v3 module. |
| tests/test_bits_hva_np.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_bits_mp2.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_bits_signals.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_bits_uhfmult.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_bits_vqe1.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_build.py | NEGATIVE-RESULT | move | versions/v2/tests/test_build.py | Test of a v2 module. |
| tests/test_criteria.py | NEGATIVE-RESULT | move | versions/v2/tests/test_criteria.py | Test of a v2 module. |
| tests/test_data.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_decide.py | NEGATIVE-RESULT | move | versions/v2/tests/test_decide.py | Test of a v2 module. |
| tests/test_dev_baseline.py | NEGATIVE-RESULT | move | versions/v2/tests/test_dev_baseline.py | Test of a v2 module. |
| tests/test_direct.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_final_report.py | NEGATIVE-RESULT | move | versions/v2/tests/test_final_report.py | Test of a v2 module. |
| tests/test_knapsack.py | NEGATIVE-RESULT | move | versions/v2/tests/test_knapsack.py | Test of a v2 module. |
| tests/test_matched.py | NEGATIVE-RESULT | move | versions/v2/tests/test_matched.py | Test of a v2 module. |
| tests/test_proto_engine.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_proto_server.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_routing.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_run_eval.py | NEGATIVE-RESULT | move | versions/v2/tests/test_run_eval.py | Test of a v2 module. |
| tests/test_scores.py | NEGATIVE-RESULT | move | versions/v2/tests/test_scores.py | Test of a v2 module. |
| tests/test_simulation_core.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_span_program.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_speed.py | NEGATIVE-RESULT | move | versions/v2/tests/test_speed.py | Test of a v2 module. |
| tests/test_speed_report.py | NEGATIVE-RESULT | move | versions/v2/tests/test_speed_report.py | Test of a v2 module. |
| tests/test_spstar_function.py | NEGATIVE-RESULT | move | versions/v2/tests/test_spstar_function.py | Test of a v2 module. |
| tests/test_spstar_tune.py | NEGATIVE-RESULT | move | versions/v2/tests/test_spstar_tune.py | Test of a v2 module. |
| tests/test_stream.py | NEGATIVE-RESULT | move | versions/v2/tests/test_stream.py | Test of a v2 module. |
| tests/test_v3_area_eval.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_area_eval.py | Test or fixture of a v3 module. |
| tests/test_v3_audit.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_audit.py | Test or fixture of a v3 module. |
| tests/test_v3_cells_core.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_cells_core.py | Test or fixture of a v3 module. |
| tests/test_v3_cells_hw.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_cells_hw.py | Test or fixture of a v3 module. |
| tests/test_v3_cells_mod.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_cells_mod.py | Test or fixture of a v3 module. |
| tests/test_v3_extras.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_extras.py | Test or fixture of a v3 module. |
| tests/test_v3_formula.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_formula.py | Test or fixture of a v3 module. |
| tests/test_v3_lazy.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_lazy.py | Test or fixture of a v3 module. |
| tests/test_v3_leakage.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_leakage.py | Test or fixture of a v3 module. |
| tests/test_v3_plus.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_plus.py | Test or fixture of a v3 module. |
| tests/test_v3_prep.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_prep.py | Test or fixture of a v3 module. |
| tests/test_v3_report.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_report.py | Test or fixture of a v3 module. |
| tests/test_v3_risk.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_risk.py | Test or fixture of a v3 module. |
| tests/test_v3_routers.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_routers.py | Test or fixture of a v3 module. |
| tests/test_v3_run_cell.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_run_cell.py | Test or fixture of a v3 module. |
| tests/test_v3_run_v3.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_run_v3.py | Test or fixture of a v3 module. |
| tests/test_v3_scorecard.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_scorecard.py | Test or fixture of a v3 module. |
| tests/test_v3_stats_area.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_stats_area.py | Test or fixture of a v3 module. |
| tests/test_v3_stats_points.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_stats_points.py | Test or fixture of a v3 module. |
| tests/test_v3_tune.py | NEGATIVE-RESULT | move | versions/v3/tests/test_v3_tune.py | Test or fixture of a v3 module. |
| tests/test_v4_acq4.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_acq4.py | Test or fixture of a v4 module. |
| tests/test_v4_agg4.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_agg4.py | Test or fixture of a v4 module. |
| tests/test_v4_amplitude.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_amplitude.py | Test or fixture of a v4 module. |
| tests/test_v4_augment4.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_v4_cost4.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_cost4.py | Test or fixture of a v4 module. |
| tests/test_v4_delta_i.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_delta_i.py | Test or fixture of a v4 module. |
| tests/test_v4_eval_job.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_eval_job.py | Test or fixture of a v4 module. |
| tests/test_v4_feedback_ev.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_feedback_ev.py | Test or fixture of a v4 module. |
| tests/test_v4_gates4a.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_gates4a.py | Test or fixture of a v4 module. |
| tests/test_v4_gates4b.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_gates4b.py | Test or fixture of a v4 module. |
| tests/test_v4_greedy5.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_greedy5.py | Test or fixture of a v4 module. |
| tests/test_v4_ho_core.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_ho_core.py | Test or fixture of a v4 module. |
| tests/test_v4_krylov.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_v4_laplacian.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_v4_learned.py | DEAD-EXPERIMENT | move | archive/tests/test_v4_learned.py | Test of v4 option O2 learned geometry (dropped). |
| tests/test_v4_ml4.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_ml4.py | Test or fixture of a v4 module. |
| tests/test_v4_ml4_feats.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_ml4_feats.py | Test or fixture of a v4 module. |
| tests/test_v4_mlk.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_mlk.py | Test or fixture of a v4 module. |
| tests/test_v4_mltree.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_mltree.py | Test or fixture of a v4 module. |
| tests/test_v4_nb4.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_nb4.py | Test or fixture of a v4 module. |
| tests/test_v4_o2_dev.py | DEAD-EXPERIMENT | move | archive/tests/test_v4_o2_dev.py | Test of v4 option O2 dev gate (learned geometry, dropped). |
| tests/test_v4_o8.py | DEAD-EXPERIMENT | move | archive/tests/test_v4_o8.py | Test of v4 option O8 (approximate span program, dropped D39). |
| tests/test_v4_pair_build.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_pair_build.py | Test or fixture of a v4 module. |
| tests/test_v4_pairs.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_pairs.py | Test or fixture of a v4 module. |
| tests/test_v4_region_graph.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_region_graph.py | Test or fixture of a v4 module. |
| tests/test_v4_report4.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_report4.py | Test or fixture of a v4 module. |
| tests/test_v4_return_z.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_return_z.py | Test or fixture of a v4 module. |
| tests/test_v4_sdp_block.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_v4_sdp_maps.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_v4_sdp_rdm.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_v4_soft.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_soft.py | Test or fixture of a v4 module. |
| tests/test_v4_spectral.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_v4_t1_dev.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_t1_dev.py | Test or fixture of a v4 module. |
| tests/test_v4_t4_charges.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_t4_charges.py | Test or fixture of a v4 module. |
| tests/test_v4_t4_dev.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_t4_dev.py | Test or fixture of a v4 module. |
| tests/test_v4_t4_load.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_t4_load.py | Test or fixture of a v4 module. |
| tests/test_v4_t5_dev.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_t5_dev.py | Test or fixture of a v4 module. |
| tests/test_v4_t5_objective.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_t5_objective.py | Test or fixture of a v4 module. |
| tests/test_v4_tune5.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_tune5.py | Test or fixture of a v4 module. |
| tests/test_v4_verdict4.py | NEGATIVE-RESULT | move | versions/v4/tests/test_v4_verdict4.py | Test or fixture of a v4 module. |
| tests/test_v5_certified.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/test_v5_eval.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/v3_fixture.py | NEGATIVE-RESULT | move | versions/v3/tests/v3_fixture.py | Test or fixture of a v3 module. |
| tests/v4_fock.py | CORE-V7 | keep |  | Test or test helper of a v7 core module or of the prototype. |
| tests/v4_small.py | NEGATIVE-RESULT | move | versions/v4/tests/v4_small.py | Test or fixture of a v4 module. |
| website/README.md | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/build.py | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/demo/app.css | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/demo/app.js | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/demo/data/datasets.json | DATA/RESULT | keep |  | Bundled demo data exported by website/build.py; served by the static demo. |
| website/demo/data/dev-test-regions.json | DATA/RESULT | keep |  | Bundled demo data exported by website/build.py; served by the static demo. |
| website/demo/data/dev-test-summary.json | DATA/RESULT | keep |  | Bundled demo data exported by website/build.py; served by the static demo. |
| website/demo/data/ho7-new-regions.json | DATA/RESULT | keep |  | Bundled demo data exported by website/build.py; served by the static demo. |
| website/demo/data/ho7-new-summary.json | DATA/RESULT | keep |  | Bundled demo data exported by website/build.py; served by the static demo. |
| website/demo/data/meta.json | DATA/RESULT | keep |  | Bundled demo data exported by website/build.py; served by the static demo. |
| website/demo/demo-extras.js | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/demo/fonts/plex-mono-400.woff2 | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/demo/fonts/plex-mono-600.woff2 | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/demo/fonts/plex-sans.woff2 | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/demo/index.html | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/demo/static-demo.js | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/index.html | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/interact.js | PROJECT | keep |  | QuAero Labs website and demo (untracked). |
| website/serve.py | PROJECT | keep (edit text) |  | QuAero Labs website server; update the HO7 default path in the help text. |
| website/style.css | PROJECT | keep |  | QuAero Labs website and demo (untracked). |

Rows above cover 40,458 files (all files in the copy).

<objective>Write the prototype routing engine prototype/engine.py (class Store, model fitting and caching, routing, summaries) and the dev-frame builder scripts/v7_build_dev.py, so that the prototype reproduces the frozen v7 held-out numbers exactly.</objective>

<context>
Read first: .orchestration/specs/proto-api.md (the binding data contract: Store methods and every JSON field), spec/ACCEPTANCE_V7.md sections 4 to 7, explore/v7/v7_dev.py, explore/v7/v7_lib.py, scripts/v7_eval.py, scripts/v5_eval.py (load_dev, load_ho, with_signals, relabel, KEYS), src/airoq/v5/certified.py (_fit, _score, thr_zero_miss, calibrate, features, add_v5_signals), explore/v6sp/probe5.py (fit_and, r_and), src/airoq/suite/direct.py (direct_features).

Import the project code the same way scripts/v7_eval.py does: insert the repo paths "src", "reference/airo-qs/src", "scripts", "explore/v7", "explore/v6sp" (resolved against the repo root, which is the parent of prototype/) at the front of sys.path, then `import v5_eval as E`, `import v7_dev as V`, `import v7_lib as L`, `from airoq.v5 import certified as C`. Reuse these functions; do not re-implement the models, thresholds, signals or the cost formula.

The routers and how the frozen code builds them (fit frame `dev` = the whole dev frame, as in v7_eval.py; per seed):
- IND (ind-pooled): HistGradientBoostingClassifier on direct_features(), fitted on dev rows with split == "train", sample_weight 10 on critical rows; threshold = C.thr_zero_miss(val scores, val critical) on split == "val" rows. Identical to V.ind_fit_score / V.ind_member("ind", "pooled", ...), but you must keep the fitted model object so that uploads can be scored later.
- M leaf (= full-clf-loso): fr = dev rows with split in (train, val); model = C._fit("clf", fr, seed); threshold = P.fit_and(fr, inner) where inner are the leave-one-system-out scores over fr exactly as in V.leaf. Score = C._score("clf", model, frame).
- full-clf-pooled: model = C._fit("clf", dev[split == "train"], seed); threshold = C.thr_zero_miss on the val rows (C.calibrate "pooled").
- AND = ~cert & (kcert | (m_score >= thr_m)) (P.r_and). SP-C = route_sp column. oracle = critical. all-quantum = all True.
- Total cost and SDP CPU-hours: use L.cost_vectors / L.sdp_seconds with the router names "AND", "ind-pooled", "full-clf-loso", "full-clf-pooled", "SP-C", "oracle", "all-quantum" (the names v7_lib expects) and map them to the display names AND, IND, full-clf-loso, full-clf-pooled, SP-C, oracle, all-quantum. Recall, precision, waste and misses as in L.metrics_table (read it); a miss is a critical region that is not routed.

Data:
- Dev frame: scripts/v7_build_dev.py, function build_dev_frame(root=".") -> pd.DataFrame, plus a main() that writes a pickle (usage `python3 scripts/v7_build_dev.py OUT.pkl`). Recipe (verified by the independent review): dev = E.load_dev(E.DEV_PATHS) with paths resolved against root; left-merge sec_time from data/v5/sec_dev.csv on KEYS (mat_id str, frag_id int, drop NaN keys and duplicate keys, validate "m:1"); set pqg_time = the sdp_time column of data/v4/sdp_dev_full.csv merged the same way (NOT the all-NaN sdp_time column of the base CSV); also overwrite the frame's sdp_time with that merged value; critical as bool. Expected: 12,118 rows, 4,125 critical.
- HO7-new: v7_eval.load_ho7(ho7_dir/"ho_new_aug4.csv.gz", ho7_dir/"sec_ho_new.csv") (import scripts/v7_eval.py as a module; it is safe to import). ho7_dir: the constructor argument, else env AIROQ_HO7_DIR, else <root>/data/v7. If those two files are missing, ho7-new is not listed.
- dev-test: the dev rows with split == "test" (no model above is fitted on them: IND and full-clf-pooled use train rows, M uses train and val).
- Upload: parse CSV (gzip if the file name ends in .gz or the bytes start with 1f 8b). Check REQUIRED_COLUMNS (a module constant list: KEYS, system, base_id, n_sites, quantum_cost, split is NOT required, plus every raw column that E.with_signals and direct_features() need, plus e_sec, sec_status; sec_time and pqg_time are optional and default to 0.0). On missing columns raise ValueError("missing columns: a, b, ...") naming them. Do not relabel uploads. Labels: has_labels when column critical or E_c_site exists (critical = E_c_site > 0.07 if only E_c_site exists). Run E.with_signals on the raw upload.
- export_csv: REQUIRED_COLUMNS plus label columns that exist (E_ed, E_c_site, critical) and sec_time, for the chosen ids, from the stored raw frame of that dataset; for builtin datasets store the raw merged frame (before with_signals) so the export can be uploaded again and gives the same bits.

Model cache: Store fits all five seeds once (joblib Parallel over seeds, n_jobs from env AIROQ_JOBS, default 4) and saves {"sklearn": sklearn.__version__, "seeds": SEEDS, per seed: models and thresholds} with joblib.dump to models_path (default <root>/prototype/models/models.joblib). Next start loads it; refit if the file is missing or the sklearn version differs. Also provide `python3 -m prototype.engine --build` (or `python3 prototype/engine.py --build`) that fits and saves and prints the thresholds. Datasets are computed lazily on first request and cached in memory.
</context>

<files>prototype/__init__.py (empty), prototype/engine.py, scripts/v7_build_dev.py, prototype/requirements.txt (the pins from reference/airo-qs/requirements.txt that the engine needs: numpy, scipy, scikit-learn, pandas, joblib, PyYAML, networkx, ase, mendeleev; nothing for the web part), and add the line `prototype/models/` to .gitignore. Nothing else.</files>

<interface>
prototype/engine.py: REQUIRED_COLUMNS: list[str]; TAU = 0.07; SEEDS; ROUTERS = ["AND", "IND", "full-clf-loso", "full-clf-pooled", "SP-C", "oracle", "all-quantum"]; class Store exactly as in proto-api.md (all JSON fields as listed there). Helper functions are free, but keep the module under about 400 lines.
scripts/v7_build_dev.py: build_dev_frame(root=".") -> pd.DataFrame; main().
</interface>

<tests>tests/test_proto_engine.py (do not edit). Acceptance command:
`AIROQ_HO7_DIR=/mnt/project-files/airo-q-v2/data/v7_heldout_spent/ OMP_NUM_THREADS=1 python3 -m pytest -q tests/test_proto_engine.py 2>&1 | tail -20`
The test checks the frozen held-out numbers to 1e-7 (AND 0.24415315, IND 0.69032208 with misses [0, 1, 2, 0, 1], full-clf-loso 0.24697135, full-clf-pooled 0.24734396, SP-C 0.25385350), the dev frame, the export and upload round trip, unlabeled uploads and the missing-column error.</tests>

<constraints>No new dependencies. No refactors of existing files. Do not edit the tests or any file outside the list. The data under /mnt/project-files is read-only: never write there. Code style: CLAUDE.md "Code style".</constraints>

<stop_conditions>If a number does not reproduce, or the contract is ambiguous, stop and report the difference and what you tried; do not change a threshold rule to make a number match.</stop_conditions>

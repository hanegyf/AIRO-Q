<objective>Write the v5 evaluation driver scripts/v5_eval.py (development expectation and the one held-out run) and its test.</objective>
<context>
Pre-registration: spec/ACCEPTANCE_V5.md (read sections 3 to 7; they are binding). The module src/airoq/v5/certified.py (task v5eval, merged on branch v5) provides:
TAU, KINDS = ("reg", "q95", "clf"), add_v5_signals(df), features(), fit_score(kind, train, parts, seed), thr_zero_miss(score, critical),
calibrate(kind, dev, seed, mode) -> (thr, f) with mode "pooled" | "loso" and f(parts) -> list of score arrays,
outcome(routed, df) -> {cost, miss, max_miss, miss_energy}, hindsight_cost(score, df), matched_cost(score, df, eps),
boot_cost_diff(routed_a, routed_b, df, n_boot, seed) -> {mean, lo, hi}, verdict(sp, ml) -> {status, safe, reason}.
Read certified.py for the exact behaviour.
Data files:
 dev: data/v4/dataset_default_aug4_t4in.csv.gz, merged on (mat_id, frag_id) with data/v4/sdp_dev_full.csv (columns e_sdp, sdp_status) and data/v5/sec_dev.csv (columns e_sec, sec_status; it covers only some regions, left merge, drop duplicate keys keeping the first).
 held-out (tag ho): --ho-new data/v5/ho_new_aug4.csv.gz with --ho-new-sec data/v5/sec_ho_new.csv, and --ho-core data/v5/ho_core_aug4.csv.gz with --ho-core-sec data/v5/sec_ho_core.csv (no e_sdp columns there).
All frames keep only rows with n_sites <= 5. The held-out frames are relabelled: mat_id = "h" + mat_id, base_id = base_id + 10**6; assert that dev and held-out mat_id and base_id sets are disjoint, and that every column of features() exists in the held-out frame after add_v5_signals.
</context>
<files>scripts/v5_eval.py and tests/test_v5_eval.py (create both). No other file.</files>
<interface>
CLI: PYTHONPATH=src python3 scripts/v5_eval.py --tag dev|ho [--seeds S ...] [--jobs J] [--n-boot N] [--out DIR] [--ho-new F --ho-new-sec F --ho-core F --ho-core-sec F]
 defaults: seeds 20261007 20261008 20261009 20261010 20261011, jobs 3, n-boot 10000, out results/v5/eval_<tag>. Bootstrap seed 778.
Functions (importable, used by the test):
 load_dev(paths) -> DataFrame (signals added, n <= 5); load_ho(core_path, sec_path) -> DataFrame (signals added, relabelled, n <= 5).
 run_test(dev, test, seeds, jobs) -> dict: for each kind in KINDS, mode in ("pooled", "loso"), seed: (thr, f) = calibrate(kind, dev, seed, mode); score = f([test])[0]; routed = score >= thr; store outcome(routed, test), hindsight_cost(score, test) and the routed bool array. Member name f"{kind}-{mode}". Also SP-C: routed = test["route_sp"]. Parallelise over (kind, mode, seed) with joblib (n_jobs=jobs).
 summarise(res, test, n_boot) -> dict with: per member: mean cost over seeds, total misses over seeds ("miss_all_seeds"), max_miss, mean hindsight cost; boot_cost_diff of the member against SP-C where the member's routed array for the bootstrap is the per-seed routing averaged as cost: compute the bootstrap on each seed's routed array and average mean, lo and hi over seeds (state this in a comment); SP-C outcome; oracle hindsight (route the critical rows only); context matched_cost at eps 0.010 for SP-C ranked by test["ub"] and for "reg-pooled" seed 1 ranked by its E_c_site score times n_sites / quantum_cost; and verdict(sp, ml).
 Modes:
  tag dev, test T6-dev: outer leave-one-system-out over the 10 dev systems: dev' = rows of the other 9 systems (all splits), test = rows of the held-out system; concatenate the routed arrays and scores of the 10 outer folds in the order of the full dev frame, then summarise once on the full dev frame. Use only the first seed for T6-dev (compute limit; write "seeds_used" in the output).
  tag dev, test T7-dev: dev' = rows with split in {"train", "val"}, test = rows with split == "test"; all seeds.
  tag ho: T6 = HO5-new, T7 = HO5-core, dev' = all dev rows with split in {"train", "val"} (the calibrate function already uses the split column for "pooled"), all seeds. Holm over the WIN claims: for each test with status WIN and at least one safe member, p = max over safe members of the bootstrap fraction of replicates with diff <= 0 (compute it with the same weights as boot_cost_diff); Holm at 0.05; a WIN with no safe member is "safety WIN" and not in the family.
 Output: out/verdicts.json (all numbers) and out/verdicts.md (one table per test: member, cost, misses over seeds, max missed E_c/n, hindsight cost, diff vs SP-C with 95% interval; then the status line). Resumable is not required.
</interface>
<tests>tests/test_v5_eval.py: build two small synthetic frames with the columns that add_v5_signals and features() need (copy the frame() helper idea from tests/test_v5_certified.py, with at least 3 systems and enough rows for HistGradientBoosting), call run_test with one seed and jobs 1, summarise with n_boot 50, and check: keys present, SP-C miss == 0 when the bounds are valid, costs in [0, 1], verdict status in {"WIN", "TIE", "LOSS"}; and that the relabel in load_ho-style code makes ids disjoint (test the relabel helper). Keep the test under 60 s with OMP_NUM_THREADS=1.
Acceptance command: PYTHONPATH=src OMP_NUM_THREADS=1 python3 -m pytest -q tests/test_v5_eval.py tests/test_v5_certified.py</tests>
<constraints>No new dependencies. Do not edit certified.py or any existing test. No scratch files. Code style of CLAUDE.md.</constraints>
<stop_conditions>If spec/ACCEPTANCE_V5.md and this spec disagree, follow ACCEPTANCE_V5.md and report it.</stop_conditions>

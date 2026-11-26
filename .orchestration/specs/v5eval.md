<objective>Implement the v5 certified-routing evaluation module src/airoq/v5/certified.py so that tests/test_v5_certified.py passes.</objective>
<context>
v5 tests a certificate span-program router SP-C against ML routers at safe routing (spec/ACCEPTANCE_V5.md). A region is critical when E_c_site = E_c / n_sites > TAU = 0.07. The sector SDP gives e_sec <= E_0 (src/airoq/v5/sdp_sector.py); the older PQG SDP gives e_sdp <= E_0. Both are lower bounds, so the larger one is the tighter: e_best = max over the finite values with status in {"optimal"} (a missing or non-optimal bound is ignored; if none is valid, e_best = -inf, the region never certifies). Krylov two-step energy e_k >= E_0 (so E_uhf - e_k is a lower bound on E_c).
Reuse: airo_qs.evaluation.metrics.cluster_bootstrap_weights(groups, n_boot, seed) -> float32 (n_boot, N) multiplicity matrix (resamples base_id clusters).
Feature columns for ML come from airoq.suite.direct.direct_features() (list of column names) plus V5_EXTRA below.
</context>
<files>src/airoq/v5/certified.py only (create). Do not edit tests or any other file. No scratch files.</files>
<interface>
TAU = 0.07; MARGIN = 1e-4  (per-site numerical margin of the SDP value)
V5_EXTRA = ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2", "m_mp2", "g_count", "g_spread", "t_ub", "ub_site", "lb_site", "ub", "lb"]
KINDS = ("reg", "q95", "clf")
def add_v5_signals(df) -> DataFrame: copy of df with columns
  e_best (as context), ub_site = (E_uhf - e_best + MARGIN * n) / n (+inf when e_best is -inf), lb_site = max(E_uhf - e_k, 0) / n,
  ub = max(E_uhf - e_best, 0) / quantum_cost (+inf when no bound), lb = max(E_uhf - e_k, 0) / quantum_cost,
  gap_clip = max(gap_sec, 0.07 * n), k_gain = E_uhf - e_k,
  cert = ub_site <= TAU (safe-skip certificate), kcert = lb_site > TAU (must-route certificate),
  route_sp = kcert | ~cert  (SP-C: the 2-bit span program OR(K, NOT C)).
  Inputs e_sec/sec_status and e_sdp/sdp_status may be absent (treat absent as no bound). Optional columns m_mp2, g_count, g_spread, t_ub: if absent, fill with 0.0.
def features() -> list: direct_features() + V5_EXTRA (no duplicates, order kept).
def fit_score(kind, train, parts, seed) -> list[np.ndarray]: fit on train, return one score array per DataFrame in parts.
  "reg": HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_features=0.8, random_state=seed) on target E_c_site; score = prediction.
  "q95": same with loss="quantile", quantile=0.95.
  "clf": HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_features=0.8, random_state=seed) on target critical, sample_weight 10 for critical rows, 1 otherwise; score = predict_proba[:, 1].
  Features: features(); X built with .to_numpy(float).
def thr_zero_miss(score, critical) -> float: min of score over critical rows (+inf if there are none). A region routes when score >= thr.
def calibrate(kind, dev, seed, mode) -> tuple(thr, model_scores_fn):
  mode "pooled": fit on dev rows with split=="train", thr = thr_zero_miss on dev rows with split=="val".
  mode "loso": for each system j in dev: fit on dev rows of the other systems with split in {"train","val"}, score the rows of j; thr = min over j of thr_zero_miss(score_j, critical_j).
  Returns thr and a function f(parts) -> list of score arrays from the final model: for "pooled" the model fitted on split=="train", for "loso" a model fitted on all dev rows with split in {"train","val"}.
def outcome(routed, df) -> dict: {"cost": routed quantum_cost / total quantum_cost, "miss": int number of critical rows not routed, "max_miss": max E_c_site of missed rows (0.0 if none), "miss_energy": sum E_c of missed rows / sum n_sites}.
def hindsight_cost(score, df) -> float: cost fraction of routing every row whose score >= min score over critical rows of df (unrealisable reference).
def matched_cost(score, df, eps) -> float: sort rows by score descending (stable, np.argsort(-score, kind="stable")), route a prefix; error(prefix) = sum E_c of unrouted rows / sum n_sites; return the cost fraction of the shortest prefix (possibly empty) with error <= eps.
def boot_cost_diff(routed_a, routed_b, df, n_boot, seed) -> dict: W = cluster_bootstrap_weights(df["base_id"], n_boot, seed); c = quantum_cost; diff_b = (W @ (c * a)) / (W @ c) - (W @ (c * b)) / (W @ c); return {"mean": point estimate on the full data, "lo": 2.5th percentile, "hi": 97.5th percentile}.
def verdict(sp, ml) -> dict: sp = {"miss": int}; ml = {name: {"miss_all_seeds": int (total misses over seeds), "lo": float, "hi": float}} where lo/hi bound C_ml - C_sp (positive = ML costs more).
  If sp["miss"] > 0: status "LOSS" (reason "SP missed a critical region").
  safe = ML members with miss_all_seeds == 0. If any safe member has hi < 0: "LOSS". Else if every safe member has lo > 0 (true when safe is empty): "WIN". Else "TIE".
  Return {"status": ..., "safe": sorted list of safe member names, "reason": short string}.
</interface>
<tests>tests/test_v5_certified.py. Acceptance command: PYTHONPATH=src OMP_NUM_THREADS=1 python3 -m pytest -q tests/test_v5_certified.py</tests>
<constraints>No new dependencies (numpy, pandas, scikit-learn only). No refactors elsewhere. Do not edit the tests. Code style: no section-header comments, no long dashed lines, short inline comments, spaces around operators, one blank line after a function ends, none after def.</constraints>
<stop_conditions>If the spec and the tests disagree, stop and report the disagreement; do not improvise an interface.</stop_conditions>

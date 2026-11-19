<objective>Create src/airoq/experiments/t4_dev.py: the T4 development runner (decisions of the suite, CA5H+4, CA6+4, CA-ALL4, CA-ACQ4 and the T4 span programs; total cost with tier charges at three price pairs).</objective>
<context>
Model it on src/airoq/experiments/t1_dev.py (read it first; copy its imports and the CA5H+4 and CA6+4 blocks). Additional functions you call:
```python
from airoq.t4.acq4 import acq_select, reads_of, t4_signals
# t4_signals(df) -> df with columns k6, ub7, sdp_time added
# reads_of(name) -> list of tiers the router reads
# acq_select(train, val, test, seed, charges_val, n_jobs=1, cache=None) -> (tiers list, val score ndarray, test score ndarray)
from airoq.t4.charges import tier_charges   # tier_charges(df, price) -> dict tier -> per-region charge ndarray
from airoq.v4.ml4 import V4_FEATS, add_v4, fit_predict_plus4   # fit_predict_plus4(train, val, test, seed, n_jobs=1, feats4=None)
```
</context>
<files>src/airoq/experiments/t4_dev.py (new). Nothing else.</files>
<interface>
```python
TARGETS4 = [0.010, 0.020]
PRICES = ["P_lo", "P_mid", "P_hi"]

def run_seed4(dev, cfg, cands, seed, n_jobs=1, return_z=False) -> dict:
```
Steps:
1. dev = add_v4(t4_signals(dev)); tr, va, te = the train, val, test splits with reset_index(drop=True) (as t1_dev).
2. prep = prepare3(tr, va, te, cfg, seed, n_jobs); V, T = prep["val"], prep["test"]; for P, d in ((V, va), (T, te)): P["sig"]["k6"] = d["k6"].to_numpy(float); P["sig"]["ub7"] = d["ub7"].to_numpy(float).
3. eps, order, tts and out = run_routers(...) exactly as t1_dev; the same add() helper; add "CA5H+4" and "CA6+4" exactly as t1_dev (no O1 routers).
4. pa = fit_predict_plus4(tr, va, te, seed, n_jobs, feats4=V4_FEATS + ["k6", "ub7"]); add("CA-ALL4", pa["val"] / V["cost"], pa["test"] / T["cost"]).
5. route = {name: cost_at_targets(*curve(Z, T["e_c"], T["n_sites"], T["cost"]), TARGETS4).tolist() for name, (Z, extra) in out.items()}.
6. tot = te["quantum_cost"].sum(); cache = {}; costs, acq, reads, zacq = {}, {}, {}, {}. For price in PRICES:
   tiers, sv, st = acq_select(tr, va, te, seed, tier_charges(va, price), n_jobs, cache);
   thr = tune_score_router(sv, V["err_w"], V["cost"], eps); Za = decisions_from_thresholds(st, thr);
   r = dict(route); r["CA-ACQ4"] = cost_at_targets(*curve(Za, T["e_c"], T["n_sites"], T["cost"]), TARGETS4).tolist();
   rd = {name: reads_of(name) for name in r}; rd["CA-ACQ4"] = ["uhf", "mp2"] + tiers; ch = tier_charges(te, price);
   costs[price] = {name: [v + sum(ch[t].sum() for t in rd[name]) / tot for v in r[name]] for name in r};
   acq[price], reads[price], zacq[price] = tiers, rd, np.asarray(Za, dtype=bool).
7. res = {"seed": seed, "targets": TARGETS4, "prices": PRICES, "route_costs": route, "costs": costs, "acq": acq, "reads": reads};
   if return_z: res["Z"] = {name: np.asarray(Z, dtype=bool) for name, (Z, extra) in out.items()}; res["Z_acq"] = zacq. Return res.
Also a main() with argparse: --data (default data/v4/dataset_default_aug4.csv.gz), --sdp (default data/v4/sdp_dev_full.csv), --seeds (int list, default 20261007 to 20261011), --outdir (default results/v4/t4_dev), --cands (default configs/v4_candidates.yaml), --jobs (int, default 1). It merges the sdp file's e_sdp column on ["mat_id", "frag_id"] (left merge), raises RuntimeError if any e_sdp is missing, then where sdp_status != "optimal" sets e_sdp = E_uhf - 70000 * n_sites (D47: such rows never certify), uses cands T4a, T4b, T4c, load_config("configs/v3.yaml"), skips seeds whose seed_<s>.json exists, and writes each seed's result (without Z) through a .tmp file and os.replace, like t1_dev.
</interface>
<tests>tests/test_v4_t4_dev.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t4_dev.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Style: spaces around operators and after commas; no section-header comments.</constraints>
<paths>Create the file at the RELATIVE path src/airoq/experiments/t4_dev.py inside your current directory. Never use a path that starts with /home: a file written to the main tree is invisible to the tests and fails the task. Create NO other file, not even a temporary script.</paths>
<attempt2>Attempt 1 failed with KeyError: 'v4' at `cfg["v4"]["eta"]`. The config has no "v4" section: use `cfg["v3"]["eta"]` and `cfg["experiments"]["eps_grid"]`, exactly as t1_dev.py does. Everything else in attempt 1 ran; fix only that and write the file at the relative path.</attempt2>
<stop_conditions>If t1_dev.py differs from the description, stop and explain; do not improvise.</stop_conditions>

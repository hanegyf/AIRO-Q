<objective>Create src/airoq/experiments/t5_dev.py: one development seed of test T5 (coupled regions) on Dev-C4: the cost at matched coupled error of CA5H+, CA-NB4, the two O4 region-graph span-program routers and the oracle order.</objective>
<context>
Existing functions to import (do not reimplement them):
```python
from airo_qs.evaluation.protocol import interp_cost_at_error         # interp_cost_at_error(err, cost, target) -> float or NaN
from airoq.evalx3.plus import fit_reg, oof_predict, predict_reg      # fit_reg(df, feats, "hgb", seed); predict_reg(model, df, feats); oof_predict(df, feats, "hgb", seed)
from airoq.experiments.gates4a import ml_star_predict                # ml_star_predict(train, part, seed) -> CA5H+ E_c prediction for part
from airoq.suite.direct import direct_features
from airoq.spv4.region_graph import cluster_route, region_graph_route   # route_fn(s, nb, theta_a, theta_b) -> bool (N,)
from airoq.t5.objective import coupled_curve, neighbours, pair_index, pair_kappa   # coupled_curve(Z, e_c, n_sites, cost, ii, jj, kappa) -> (err, cost_frac)
from airoq.t5.tune5 import apply_two5, tune_score5, tune_two5
# tune_score5(s, e_c, n_sites, cost, ii, jj, kappa, eps_grid) -> thresholds (K,); tune_two5(route_fn, s, nb, e_c, n_sites, cost, ii, jj, kappa, eps_grid) -> (K, 2); apply_two5(route_fn, s, nb, params) -> Z (K, N)
from airoq.t5.greedy5 import greedy_order, prefix_decisions, tune_prefix
# greedy_order(gain, cost, ii, jj, kappa) -> order; prefix_decisions(order, cost, fracs) -> Z (len(fracs), N); tune_prefix(err, fracs, eps_grid) -> fracs (K,)
from airoq.t5.nb4 import fit_kappa, nb_gain_model, nb_gain_predict, pair_features, predict_kappa
# nb_gain_model(train, nb, p, seed); nb_gain_predict(model, part, nb, p); pair_features(part, p, ii, jj) -> Xp; fit_kappa(Xp, kappa, seed); predict_kappa(model, Xp)
```
regions: the Dev-C4 region table (columns split, mat_id, frag_id, E_c, n_sites, quantum_cost and the features). pairs: mat_id, fi, fj, E_c_pair.
</context>
<files>src/airoq/experiments/t5_dev.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

REL_EPS = [0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
FRACS = np.linspace(0.0, 1.0, 201)

def part_graph(part, pairs) -> dict:
    # pp = pairs[pairs["mat_id"].isin(set(part["mat_id"]))].reset_index(drop=True); ii, jj = pair_index(part, pp)
    # return {"ii": ii, "jj": jj, "kappa": pair_kappa(part, pp), "nb": neighbours(len(part), ii, jj)}

def run_seed5(regions, pairs, seed, rels=(0.10, 0.20, 0.40)) -> dict:
    # tr, va, te = (regions[regions["split"] == s].reset_index(drop=True) for s in ("train", "val", "test")); G = {k: part_graph(d, pairs) for k, d in (("tr", tr), ("va", va), ("te", te))}
    # arrays per part d with graph g: e = d["E_c"], n = d["n_sites"], c = d["quantum_cost"] (float numpy)
    # def curve(Z, d, g): return coupled_curve(Z, e(d), n(d), c(d), g["ii"], g["jj"], g["kappa"])
    # e0v = curve(np.zeros((1, len(va)), bool), va, G["va"])[0][0]; e0t likewise for te; eps = [f * e0v for f in REL_EPS]; targets = [r * e0t for r in rels]
    # pv, pt = ml_star_predict(tr, va, seed), ml_star_predict(tr, te, seed); sv, st = pv / c(va), pt / c(te)
    # Zs = {}
    # thr = tune_score5(sv, e(va), n(va), c(va), G["va"]["ii"], G["va"]["jj"], G["va"]["kappa"], eps); Zs["CA5H+"] = st[None, :] >= thr[:, None]
    # for name, fn in (("O4-nb", region_graph_route), ("O4-cl", cluster_route)):
    #     P = tune_two5(fn, sv, G["va"]["nb"], e(va), n(va), c(va), G["va"]["ii"], G["va"]["jj"], G["va"]["kappa"], eps); Zs[name] = apply_two5(fn, st, G["te"]["nb"], P)
    # feats = direct_features(); base = fit_reg(tr, feats, "hgb", seed); p_tr = oof_predict(tr, feats, "hgb", seed); p_va, p_te = predict_reg(base, va, feats), predict_reg(base, te, feats)
    # gm = nb_gain_model(tr, G["tr"]["nb"], p_tr, seed); km = fit_kappa(pair_features(tr, p_tr, G["tr"]["ii"], G["tr"]["jj"]), G["tr"]["kappa"], seed)
    # def nb_order(d, g, p): return greedy_order(nb_gain_predict(gm, d, g["nb"], p), c(d), g["ii"], g["jj"], predict_kappa(km, pair_features(d, p, g["ii"], g["jj"])))
    # ov = nb_order(va, G["va"], p_va); err_v = curve(prefix_decisions(ov, c(va), FRACS), va, G["va"])[0]; picked = tune_prefix(err_v, FRACS, eps)
    # Zs["CA-NB4"] = prefix_decisions(nb_order(te, G["te"], p_te), c(te), picked)
    # Zs["Oracle"] = prefix_decisions(greedy_order(e(te), c(te), G["te"]["ii"], G["te"]["jj"], G["te"]["kappa"]), c(te), FRACS)
    # costs = {}; for name, Z in Zs.items(): err, cf = curve(Z, te, G["te"]); costs[name] = [1.0 if np.isnan(v) else float(v) for v in (interp_cost_at_error(err, cf, t) for t in targets)]
    # return {"seed": seed, "targets": targets, "costs": costs}

def main():
    # argparse: --regions (csv), --pairs (csv), --seeds (ints, default 20261007 20261008 20261009 20261010 20261011), --out (json)
    # res = [run_seed5(pd.read_csv(args.regions), pd.read_csv(args.pairs), s) for s in args.seeds]; json.dump(res, open(args.out, "w"))
    # print one line per router: name and the 5-seed mean cost at each target
```
End the file with `if __name__ == "__main__": main()`.
</interface>
<attempt_1_failure>
Attempt 1 never created the file: "ModuleNotFoundError: No module named 'airoq.experiments.t5_dev'". Create src/airoq/experiments/t5_dev.py with the Write tool first, then run the acceptance command. It must start with exactly these imports:
import argparse
import json
import numpy as np
import pandas as pd
from airo_qs.evaluation.protocol import interp_cost_at_error
from airoq.evalx3.plus import fit_reg, oof_predict, predict_reg
from airoq.experiments.gates4a import ml_star_predict
from airoq.spv4.region_graph import cluster_route, region_graph_route
from airoq.suite.direct import direct_features
from airoq.t5.greedy5 import greedy_order, prefix_decisions, tune_prefix
from airoq.t5.nb4 import fit_kappa, nb_gain_model, nb_gain_predict, pair_features, predict_kappa
from airoq.t5.objective import coupled_curve, neighbours, pair_index, pair_kappa
from airoq.t5.tune5 import apply_two5, tune_score5, tune_two5
</attempt_1_failure>
<tests>tests/test_v4_t5_dev.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t5_dev.py -q</tests>
<constraints>numpy, pandas, json, argparse plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/experiments/t5_dev.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>

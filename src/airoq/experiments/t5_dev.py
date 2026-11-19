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

REL_EPS = [0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
FRACS = np.linspace(0.0, 1.0, 201)


def part_graph(part, pairs):
    pp = pairs[pairs["mat_id"].isin(set(part["mat_id"]))].reset_index(drop=True)
    ii, jj = pair_index(part, pp)
    return {"ii": ii, "jj": jj, "kappa": pair_kappa(part, pp), "nb": neighbours(len(part), ii, jj)}


def run_seed5(regions, pairs, seed, rels=(0.10, 0.20, 0.40), return_z=False):
    tr, va, te = (regions[regions["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    G = {k: part_graph(d, pairs) for k, d in (("tr", tr), ("va", va), ("te", te))}
    e = lambda d: d["E_c"].to_numpy(float)
    n = lambda d: d["n_sites"].to_numpy(float)
    c = lambda d: d["quantum_cost"].to_numpy(float)

    def curve(Z, d, g):
        return coupled_curve(Z, e(d), n(d), c(d), g["ii"], g["jj"], g["kappa"])

    e0v = curve(np.zeros((1, len(va)), bool), va, G["va"])[0][0]
    e0t = curve(np.zeros((1, len(te)), bool), te, G["te"])[0][0]
    eps = [f * e0v for f in REL_EPS]
    targets = [r * e0t for r in rels]
    sv, st = ml_star_predict(tr, va, seed) / c(va), ml_star_predict(tr, te, seed) / c(te)
    gv, gt = G["va"], G["te"]
    Zs = {}
    thr = tune_score5(sv, e(va), n(va), c(va), gv["ii"], gv["jj"], gv["kappa"], eps)
    Zs["CA5H+"] = st[None, :] >= thr[:, None]
    for name, fn in (("O4-nb", region_graph_route), ("O4-cl", cluster_route)):
        P = tune_two5(fn, sv, gv["nb"], e(va), n(va), c(va), gv["ii"], gv["jj"], gv["kappa"], eps)
        Zs[name] = apply_two5(fn, st, gt["nb"], P)
    feats = direct_features()
    base = fit_reg(tr, feats, "hgb", seed)
    p_tr = oof_predict(tr, feats, "hgb", seed)
    p_va, p_te = predict_reg(base, va, feats), predict_reg(base, te, feats)
    gm = nb_gain_model(tr, G["tr"]["nb"], p_tr, seed)
    km = fit_kappa(pair_features(tr, p_tr, G["tr"]["ii"], G["tr"]["jj"]), G["tr"]["kappa"], seed)

    def nb_order(d, g, p):
        return greedy_order(nb_gain_predict(gm, d, g["nb"], p), c(d), g["ii"], g["jj"], predict_kappa(km, pair_features(d, p, g["ii"], g["jj"])))

    ov = nb_order(va, gv, p_va)
    err_v = curve(prefix_decisions(ov, c(va), FRACS), va, gv)[0]  # validation error along the prefix path
    picked = tune_prefix(err_v, FRACS, eps)
    Zs["CA-NB4"] = prefix_decisions(nb_order(te, gt, p_te), c(te), picked)
    Zs["Oracle"] = prefix_decisions(greedy_order(e(te), c(te), gt["ii"], gt["jj"], gt["kappa"]), c(te), FRACS)
    costs = {}
    for name, Z in Zs.items():
        err, cf = curve(Z, te, gt)
        costs[name] = [1.0 if np.isnan(v) else float(v) for v in (interp_cost_at_error(err, cf, t) for t in targets)]
    res = {"seed": seed, "targets": targets, "costs": costs}
    if return_z:
        res["Z"] = {name: np.asarray(Z, dtype=bool) for name, Z in Zs.items()}
        res["test_pairs"] = {k: G["te"][k] for k in ("ii", "jj", "kappa")}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--regions", required=True)
    ap.add_argument("--pairs", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[20261007, 20261008, 20261009, 20261010, 20261011])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    regions, pairs = pd.read_csv(args.regions), pd.read_csv(args.pairs)
    res = [run_seed5(regions, pairs, s) for s in args.seeds]
    with open(args.out, "w") as f:
        json.dump(res, f)
    for name in res[0]["costs"]:
        print(name, np.round(np.mean([r["costs"][name] for r in res], axis=0), 4))


if __name__ == "__main__":
    main()

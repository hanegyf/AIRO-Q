# v7 shared code: span-program routes, the total-cost model, lazy SDP accounting, metrics and the verdict.
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path[:0] = ["src", "versions/v1/airo-qs/src", "explore/v6sp"]
from airoq.v5 import certified as C
from airo_qs.evaluation.metrics import cluster_bootstrap_weights
import probe5 as P

TAU = 0.07
# Total-cost model (prices pre-registered in spec/ACCEPTANCE_V7.md): one circuit execution = SHOT_S QPU-seconds at
# QPU_USD_S (IBM pay-as-you-go list price, $96 per minute); classical work at CPU_USD_S per core-second.
SHOT_S = 2.5e-4
QPU_USD_S = 96.0 / 60.0
CPU_USD_S = 0.05 / 3600.0
NBOOT = 10000
BOOT_SEED = 778
NO_SDP_LEAF = ("AND-IND", "OR-IND")  # programs whose leaf reads no SDP input, so the SDP is solved lazily


def fit_and(fr, inner):
    return P.fit_and(fr, inner)


def _thr_min(fr, col):
    v = fr[col].to_numpy(float)[fr["critical"].to_numpy(bool)]
    return float(np.min(v))


def sp_routes(fr, inner, test, s, seed, ind, fullp):
    cert, k = test["cert"].to_numpy(bool), test["kcert"].to_numpy(bool)
    out = {}
    out["AND"] = P.r_and(test, s, fit_and(fr, inner))
    out["SIZE"] = P.r_size(test, s, P.fit_size(fr, inner))
    p = P.best_rule(fr, inner, P.r_wit, P.grid_wit(fr, inner))
    out["WIT"] = P.r_wit(test, s, p) if p else out["AND"]
    pb = P.best_rule(fr, inner, P.r_wit, [g for g in P.grid_wit(fr, inner) if np.isinf(g[2])])
    out["WIT-bool"] = P.r_wit(test, s, pb) if pb else out["AND"]
    pl = P.best_rule(fr, inner, P.r_lin, P.grid_lin(fr, inner))
    out["LIN"] = P.r_lin(test, s, pl) if pl else out["AND"]
    out["FB"] = P.feedback(test, s, fit_and(fr, inner), seed)
    out["AND-IND"] = ~cert & (k | ind)  # the certificate veto on the industry router itself
    out["OR-IND"] = k | ind  # attribution: Krylov bit only, no veto
    out["AND-FULLP"] = ~cert & (k | fullp)
    mid = lambda d: (d["lb_site"].to_numpy(float) + d["ub_site"].to_numpy(float)) / 2
    fr2 = fr.assign(mid_site=mid(fr), mp2_site=fr["m_mp2"].to_numpy(float))
    out["SP-MID"] = ~cert & (k | (mid(test) >= _thr_min(fr2, "mid_site")))
    out["SP-MP2"] = ~cert & (k | (test["m_mp2"].to_numpy(float) >= _thr_min(fr2, "mp2_site")))
    return out


def sdp_seconds(name, routed, test):
    # classical certificate cost of one router (CPU-s per region): PQG SDP, then the sector SDP only where PQG fails
    t = test["pqg_time"].fillna(0).to_numpy(float) + test["sec_time"].fillna(0).to_numpy(float)
    k = test["kcert"].to_numpy(bool)
    if name.startswith("ind") or name in ("oracle", "all-quantum"):
        return np.zeros(len(test))
    if name == "SP-C" or name.startswith("SP-"):
        return np.where(k, 0.0, t)  # K is read first; C only when K = 0
    if name in NO_SDP_LEAF:
        if name == "OR-IND":
            return np.zeros(len(test))
        return np.where(~k & routed, t, 0.0)  # AND(NOT C, OR(K, X)): C is needed only when K = 0 and X = 1
    return t  # every other router reads ub_site as an input on every region


def cost_vectors(name, routed, test):
    q = test["quantum_cost"].to_numpy(float) * SHOT_S * QPU_USD_S
    return q * routed + sdp_seconds(name, routed, test) * CPU_USD_S, q


def _brier_ece(p, y):
    p = np.clip(np.asarray(p, float), 0, 1)
    bins = np.minimum((p * 10).astype(int), 9)
    ece = sum(abs(p[bins == b].mean() - y[bins == b].mean()) * (bins == b).mean() for b in range(10) if (bins == b).any())
    return {"brier": float(np.mean((p - y) ** 2)), "ece": float(ece), "auroc": float(roc_auc_score(y, p))}


def one(name, rs, test, W, qall_boot):
    crit = test["critical"].to_numpy(bool)
    ec = test["E_c_site"].to_numpy(float)
    q = test["quantum_cost"].to_numpy(float)
    outs = [C.outcome(r, test) for r in rs]
    tot = [cost_vectors(name, r, test) for r in rs]
    vec = np.mean([v for v, _ in tot], axis=0)
    qd = tot[0][1]
    rec = [float((r & crit).sum() / crit.sum()) for r in rs]
    prec = [float((r & crit).sum() / max(r.sum(), 1)) for r in rs]
    near_c = crit & (ec <= 0.08)
    near_n = ~crit & (ec >= 0.06)
    a = np.mean([r.astype(float) for r in rs], axis=0)
    per_sys = {}
    for j in sorted(test["system"].unique()):
        m = (test["system"] == j).to_numpy()
        per_sys[j] = {"cost": float((q[m] * a[m]).sum() / q[m].sum()), "miss": int(sum((crit[m] & ~r[m]).sum() for r in rs))}
    sdp = np.mean([sdp_seconds(name, r, test).sum() for r in rs])
    return {"cost": float(np.mean([o["cost"] for o in outs])), "total": float(vec.sum() / qd.sum()),
            "classical_share": float(sdp * CPU_USD_S / vec.sum()) if vec.sum() > 0 else 0.0, "sdp_cpu_s": float(sdp),
            "miss_seeds": [o["miss"] for o in outs], "miss": int(sum(o["miss"] for o in outs)),
            "max_miss": float(max(o["max_miss"] for o in outs)), "miss_energy": float(np.mean([o["miss_energy"] for o in outs])),
            "routed_frac": float(a.mean()), "recall": float(np.mean(rec)), "precision": float(np.mean(prec)),
            "f1": float(np.mean([2 * p * r / (p + r) if p + r else 0 for p, r in zip(prec, rec)])),
            "waste": float((q * a * ~crit).sum() / q.sum()), "near_crit_miss": int(sum((near_c & ~r).sum() for r in rs)),
            "near_crit_n": int(near_c.sum()), "near_noncrit_routed": float(a[near_n].mean()) if near_n.any() else 0.0,
            "cost_n5": float((q * a)[test["n_sites"].to_numpy() == 5].sum() / q[test["n_sites"].to_numpy() == 5].sum()),
            "per_system": per_sys, "_vec": vec, "_boot": (W @ vec) / qall_boot,
            "sensitivity": {f"shot{sh:g}_cpux{m:g}": float(np.mean([o["cost"] for o in outs]) + sdp * CPU_USD_S * m / (q.sum() * sh * QPU_USD_S))
                            for sh in (5e-5, 2.5e-4, 1e-3) for m in (1, 100)}}


def verdict(r, comps):
    # v5/v6 rule on total cost: LOSS if the router misses, or if a safe comparator is significantly cheaper;
    # WIN if it misses none and every safe comparator is significantly costlier; TIE otherwise
    safe = [k for k, v in comps.items() if v["miss"] == 0]
    if r["miss"] > 0:
        return {"status": "LOSS", "safe": safe, "reason": "router missed a critical region"}
    if any(comps[k]["hi"] < 0 for k in safe):
        return {"status": "LOSS", "safe": safe, "reason": "a safe comparator is significantly cheaper"}
    if all(comps[k]["lo"] > 0 for k in safe):
        return {"status": "WIN", "safe": safe, "reason": "no comparator is safe" if not safe else "every safe comparator is significantly costlier"}
    return {"status": "TIE", "safe": safe, "reason": "difference not significant"}


def metrics_table(test, routes, scores, primary="ind-pooled", nboot=NBOOT):
    W = cluster_bootstrap_weights(test["base_id"].to_numpy(), nboot, BOOT_SEED).astype(np.float32)
    q = test["quantum_cost"].to_numpy(float) * SHOT_S * QPU_USD_S
    qall_boot = W @ q
    res = {k: one(k, v, test, W, qall_boot) for k, v in routes.items()}
    ml = [k for k in res if k.startswith("ind") or k.startswith("full-")]
    ind = [k for k in res if k.startswith("ind")]
    for k, r in res.items():
        if k in ml or k in ("oracle", "all-quantum"):
            continue
        diffs = {}
        for m in ml:
            d = res[m]["_boot"] - r["_boot"]
            diffs[m] = {"mean": float(res[m]["total"] - r["total"]), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "miss": res[m]["miss"]}
        r["vs"] = diffs
        r["verdict_primary"] = verdict(r, {primary: diffs[primary]})
        r["verdict_ind_family"] = verdict(r, {m: diffs[m] for m in ind})
        r["verdict_all_ml"] = verdict(r, diffs)
    y = test["critical"].to_numpy(int)
    cal = {k: _brier_ece(np.mean(v, axis=0), y) for k, v in scores.items() if k != "ind-reg-pooled"}
    for r in res.values():
        r.pop("_vec"), r.pop("_boot")
    return {"n": len(test), "n_critical": int(y.sum()), "n_bases": int(test["base_id"].nunique()),
            "systems": sorted(test["system"].unique().tolist()), "routers": res, "calibration": cal}


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, np.ndarray):
        return clean(x.tolist())
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if np.isfinite(x) else str(float(x))
    return x


def markdown(report, primary="ind-pooled"):
    lines = []
    for name, t in report.items():
        lines += [f"## {name}", "", f"{t['n']} regions, {t['n_critical']} critical, {t['n_bases']} bases, systems {t['systems']}.", "",
                  "| router | total cost | quantum cost | SDP CPU-h | misses (seeds) | max missed | recall | precision | waste | near-crit miss | n=5 cost | vs IND [95%] | primary | IND family | all ML |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for k, r in sorted(t["routers"].items(), key=lambda kv: kv[1]["total"]):
            v = r.get("vs", {}).get(primary)
            vs = f"{v['mean']:+.4f} [{v['lo']:+.4f}, {v['hi']:+.4f}]" if v else "-"
            st = [r[x]["status"] if x in r else "-" for x in ("verdict_primary", "verdict_ind_family", "verdict_all_ml")]
            lines.append(f"| {k} | {r['total']:.4f} | {r['cost']:.4f} | {r['sdp_cpu_s'] / 3600:.2f} | {r['miss_seeds']} | {r['max_miss']:.4f} | "
                         f"{r['recall']:.4f} | {r['precision']:.3f} | {r['waste']:.4f} | {r['near_crit_miss']}/{r['near_crit_n']} | {r['cost_n5']:.4f} | {vs} | {st[0]} | {st[1]} | {st[2]} |")
        lines += ["", "Calibration (seed-mean score): " + "; ".join(f"{k} Brier {v['brier']:.4f} ECE {v['ece']:.4f} AUROC {v['auroc']:.4f}" for k, v in t["calibration"].items()), ""]
    return "\n".join(lines)

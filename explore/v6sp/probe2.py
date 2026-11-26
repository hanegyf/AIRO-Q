# v6 probe 2 (development data only): span-program witness size against the Boolean formula of the same leaves.
# Formula span program (Reichardt): an OR gate composes positive witness sizes in parallel, 1 / W = sum 1 / w_i,
# and an AND gate in series, W = sum w_i. A soft leaf has witness size w_i = exp(-beta (z_i - theta_i)); as beta -> inf
# each leaf is 0 or inf and W reproduces the Boolean formula. Route when W <= 1 (the program accepts with unit witness).
# Calibration: zero misses on the training systems, largest skipped cost (the same rule as the Boolean candidate).
import itertools
import json
import sys

import numpy as np
import pandas as pd

TAU = 0.07
DEV, OUT = sys.argv[1], sys.argv[2]
THA = np.round(TAU + np.arange(0.0, 0.0405, 0.0025), 4)
THB = np.round(np.arange(0.0, 0.0705, 0.0025), 4)
BETAS = [np.inf, 400.0, 200.0, 100.0, 50.0]


def leaf(z, th, beta):
    if np.isinf(beta):
        return np.where(z > th, 0.0, np.inf)
    return np.exp(np.clip(-beta * (z - th), -50, 50))


def w_or(*ws):
    inv = sum(np.where(np.isinf(w), 0.0, 1.0 / np.maximum(w, 1e-300)) for w in ws)
    return np.where(inv > 0, 1.0 / np.maximum(inv, 1e-300), np.inf)


def w_and(*ws):
    return sum(ws)


def route_or2(df, ta, tb, beta):
    # route = NOT C AND OR(ub > ta, lb > tb), evaluated by witness size
    w = w_or(leaf(df["ub_site"].to_numpy(), ta, beta), leaf(df["lb_site"].to_numpy(), tb, beta))
    return ~df["cert"].to_numpy() & (w <= 1.0)


def route_and2(df, ta, tb, beta):
    # route = NOT C AND AND(ub > ta, lb > tb): stricter; kcert regions are always routed
    w = w_and(leaf(df["ub_site"].to_numpy(), ta, beta), leaf(df["lb_site"].to_numpy(), tb, beta))
    return df["kcert"].to_numpy() | (~df["cert"].to_numpy() & (w <= 1.0))


def fit(train, fn, betas):
    crit = train["critical"].to_numpy(bool)
    c = train["quantum_cost"].to_numpy(float)
    best = None
    for beta in betas:
        for ta, tb in itertools.product(THA, THB):
            r = fn(train, ta, tb, beta)
            if (crit & ~r).any():
                continue
            v = c[~r].sum()
            if best is None or v > best[0] + 1e-12:
                best = (v, ta, tb, beta)
    return best[1:] if best else (np.inf, np.inf, np.inf)


def outcome(r, df):
    c = df["quantum_cost"].to_numpy(float)
    m = df["critical"].to_numpy(bool) & ~r
    return {"cost": float(c[r].sum() / c.sum()), "miss": int(m.sum())}


def main():
    dev = pd.read_pickle(DEV).reset_index(drop=True)
    dev["critical"] = dev["critical"].astype(bool)
    systems = list(pd.unique(dev["system"]))
    res = {}
    for name, fn in [("or2", route_or2), ("and2", route_and2)]:
        for label, betas in [("bool", [np.inf]), ("witness", BETAS)]:
            r = np.zeros(len(dev), bool)
            par = {}
            for j in systems:
                tr, te = dev[dev["system"] != j], dev[dev["system"] == j]
                p = fit(tr, fn, betas)
                r[te.index] = fn(te, *p)
                par[j] = list(map(float, p))
            o = outcome(r, dev)
            o["params"] = par
            o["miss_by_system"] = {j: int((dev["critical"] & ~r & (dev["system"] == j)).sum()) for j in systems}
            res[f"T6dev_{name}_{label}"] = o
            print(f"T6dev {name} {label}: cost {o['cost']:.4f} miss {o['miss']}", flush=True)
            fitp = dev[dev["split"].isin(["train", "val"])]
            te = dev[dev["split"] == "test"]
            p = fit(fitp, fn, betas)
            o = outcome(fn(te, *p), te)
            o["params"] = list(map(float, p))
            res[f"T7dev_{name}_{label}"] = o
            print(f"T7dev {name} {label}: cost {o['cost']:.4f} miss {o['miss']} params {o['params']}", flush=True)
    te = dev[dev["split"] == "test"]
    res["T7dev_sp_c"] = outcome(te["route_sp"].to_numpy(bool), te)
    res["T7dev_oracle"] = outcome(te["critical"].to_numpy(bool), te)
    print("T7dev sp_c", res["T7dev_sp_c"], "oracle", res["T7dev_oracle"])
    json.dump(res, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()

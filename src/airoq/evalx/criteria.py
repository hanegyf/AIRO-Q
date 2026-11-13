import numpy as np
from airoq.evalx.matched import curve, cost_at_targets, paired_bootstrap, summarize

TARGETS = (0.005, 0.010, 0.020, 0.030)
REL_TARGETS = (0.10, 0.20, 0.40)

def abs_targets(run, rel=None):
    if rel is None:
        return np.array(TARGETS)
    else:
        return np.array(rel) * run["e_c"].sum() / run["n_sites"].sum()

def point_costs(run, targets):
    return {name: cost_at_targets(*curve(Z, run["e_c"], run["n_sites"], run["cost"]), targets)
            for name, Z in run["Z"].items()}

def mean_costs(runs, rel=None):
    costs = [point_costs(run, abs_targets(run, rel)) for run in runs]
    names = costs[0].keys()
    return {name: np.mean([c[name] for c in costs], axis=0) for name in names}

def strongest(costs, prefix):
    names = [name for name in costs if name.startswith(prefix)]
    return min(names, key=lambda name: np.mean(costs[name]))

def paired_rel(runs, a, b, rel=None, n_boot=1000, seed=777):
    rels = []
    for run in runs:
        result = paired_bootstrap(run["Z"][a], run["Z"][b], run["e_c"], run["n_sites"], run["cost"],
                                run["base_id"], abs_targets(run, rel), n_boot, seed)
        rels.append(result["rel"])
    return np.mean(rels, axis=0)

def criterion_1(cost_sp, cost_ml):
    d = cost_sp - cost_ml
    wins = int((d < 0).sum())
    passed = wins == len(d) or (wins == len(d) - 1 and float(d.max()) <= 0.010 + 1e-12)
    return {"pass": bool(passed), "wins": wins, "diff": d.tolist()}

def criterion_2(rel):
    s = summarize(rel)
    sig_sp = int((s["hi"] < 0).sum())
    sig_ml = int((s["lo"] > 0).sum())
    return {"pass": bool(sig_sp >= 2 and sig_ml == 0), "sig_sp": sig_sp, "sig_ml": sig_ml,
            "mean": s["mean"].tolist(), "lo": s["lo"].tolist(), "hi": s["hi"].tolist()}

def criterion_3(cells_sp, cells_ml, rel):
    wins = int((cells_sp < cells_ml).sum())
    losses = int((cells_sp > cells_ml).sum())
    s = summarize(rel)
    return {"pass": bool(wins >= losses and not (s["lo"] > 0).any()), "wins": wins, "losses": losses,
            "mean": s["mean"].tolist(), "lo": s["lo"].tolist(), "hi": s["hi"].tolist()}
# v5 evaluation driver (ACCEPTANCE_V5 sections 3 to 7): SP-C against the six ML members (3 kinds x 2 calibrations).
# tag dev: T6-dev (outer leave-one-system-out over the 10 dev systems, first seed only) and T7-dev (train+val -> test).
# tag ho: T6 = HO5-new and T7 = HO5-core, both calibrated on the dev train+val rows; Holm over the WIN claims.
# usage: PYTHONPATH=src OMP_NUM_THREADS=1 python3 scripts/v5_eval.py --tag dev|ho [--seeds S ...] [--jobs J] [--n-boot N] [--out DIR] [--only T6|T7]
import argparse
import json
import os
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from airo_qs.evaluation.metrics import cluster_bootstrap_weights
from airoq.v5 import certified as C

SEEDS = [20261007, 20261008, 20261009, 20261010, 20261011]
BOOT_SEED = 778
MODES = ("pooled", "loso")
MAX_N = 5
KEYS = ["mat_id", "frag_id"]
EPS_CONTEXT = 0.010
ALPHA = 0.05
DEV_PATHS = ("data/v4/dataset_default_aug4_t4in.csv.gz", "data/v4/sdp_dev_full.csv", "data/v5/sec_dev.csv")
HO_PATHS = {"ho_new": "data/v5/ho_new_aug4.csv.gz", "ho_new_sec": "data/v5/sec_ho_new.csv",
            "ho_core": "data/v5/ho_core_aug4.csv.gz", "ho_core_sec": "data/v5/sec_ho_core.csv"}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def _join(df, path, cols):
    # left merge of a bound file; a file still being appended may end in a partial row, whose keys are dropped
    side = pd.read_csv(path, usecols=KEYS + cols).dropna(subset=KEYS).drop_duplicates(KEYS, keep="first")
    side["mat_id"] = side["mat_id"].astype(str)
    side["frag_id"] = side["frag_id"].astype(int)
    out = df.merge(side, on=KEYS, how="left", validate="m:1")
    assert len(out) == len(df)
    return out


def with_signals(raw, name):
    # certified.add_v5_signals fills absent optional inputs with 0.0 and certified._matrix fills absent features
    # with 0.0; on real data every feature must be stored or derived here, so a missing column fails loudly
    d = C.add_v5_signals(raw)
    derived = set(d.columns) - set(raw.columns) - set(C.OPTIONAL)
    missing = [c for c in C.features() if c not in raw.columns and c not in derived]
    assert not missing, f"{name}: feature columns missing: {missing}"
    assert all(c in d.columns for c in C.features())
    return d


def relabel(df):
    d = df.copy()
    d["mat_id"] = "h" + d["mat_id"].astype(str)
    d["base_id"] = d["base_id"] + 10 ** 6
    return d


def assert_disjoint(dev, ho):
    assert not set(dev["mat_id"]) & set(ho["mat_id"]), "dev and held-out mat_id overlap"
    assert not set(dev["base_id"]) & set(ho["base_id"]), "dev and held-out base_id overlap"


def load_dev(paths) -> pd.DataFrame:
    data, sdp, sec = paths
    df = pd.read_csv(data)
    df = df[df["n_sites"] <= MAX_N].reset_index(drop=True)
    df["mat_id"] = df["mat_id"].astype(str)
    df = _join(_join(df, sdp, ["e_sdp", "sdp_status"]), sec, ["e_sec", "sec_status"])
    return with_signals(df, "dev")


def load_ho(core_path, sec_path) -> pd.DataFrame:
    df = pd.read_csv(core_path)
    df = df[df["n_sites"] <= MAX_N].reset_index(drop=True)
    df["mat_id"] = df["mat_id"].astype(str)
    df = relabel(_join(df, sec_path, ["e_sec", "sec_status"]))  # relabel after the join: the bound file has the raw ids
    return with_signals(df, os.path.basename(core_path))


def _member(kind, mode, seed, dev, test):
    thr, f = C.calibrate(kind, dev, seed, mode)
    (score,) = f([test])
    return float(thr), np.asarray(score, float)


def _raw(pairs, seeds, jobs):
    # one joblib pool over (pair, kind, mode, seed); loso tasks (one fit per inner system) are dispatched first
    tasks = [(i, k, m, s) for m in ("loso", "pooled") for i in range(len(pairs)) for k in C.KINDS for s in seeds]
    out = Parallel(n_jobs=jobs)(delayed(_member)(k, m, s, pairs[i][0], pairs[i][1]) for i, k, m, s in tasks)
    return dict(zip(tasks, out))


def _assemble(members, test, seeds):
    res = {"seeds": list(seeds), "members": {}}
    for name, m in members.items():
        m["outcome"] = [C.outcome(r, test) for r in m["routed"]]
        m["hindsight"] = [C.hindsight_cost(s, test) for s in m["score"]]
        res["members"][name] = m
    sp = test["route_sp"].to_numpy(bool)
    res["sp"] = {"routed": sp, "outcome": C.outcome(sp, test)}
    return res


def run_test(dev, test, seeds, jobs) -> dict:
    raw = _raw([(dev, test)], seeds, jobs)
    members = {}
    for kind in C.KINDS:
        for mode in MODES:
            got = [raw[(0, kind, mode, s)] for s in seeds]
            members[f"{kind}-{mode}"] = {"thr": [t for t, _ in got], "score": [s for _, s in got], "routed": [s >= t for t, s in got]}
    return _assemble(members, test, seeds)


def run_t6_dev(dev, seed, jobs) -> dict:
    # outer leave-one-system-out: calibrate on the other systems (all splits), score the held-out system;
    # the routed arrays and scores of the folds are put back in the order of the full dev frame
    systems = list(pd.unique(dev["system"]))
    pos = [np.flatnonzero((dev["system"] == j).to_numpy()) for j in systems]
    pairs = [(dev[dev["system"] != j], dev.iloc[p]) for j, p in zip(systems, pos)]
    raw = _raw(pairs, [seed], jobs)
    members = {}
    for kind in C.KINDS:
        for mode in MODES:
            score = np.full(len(dev), np.nan)
            routed = np.zeros(len(dev), bool)
            thr = {}
            for i, (j, p) in enumerate(zip(systems, pos)):
                t, s = raw[(i, kind, mode, seed)]
                score[p], routed[p], thr[j] = s, s >= t, t
            members[f"{kind}-{mode}"] = {"thr": [thr], "score": [score], "routed": [routed]}
    return _assemble(members, dev, [seed])


def summarise(res, test, n_boot) -> dict:
    c = test["quantum_cost"].to_numpy(float)
    W = cluster_bootstrap_weights(test["base_id"].to_numpy(), n_boot, BOOT_SEED).astype(float)  # the weights of boot_cost_diff
    tot = W @ c
    sp_r = res["sp"]["routed"]
    sp_boot = (W @ (c * sp_r)) / tot
    members = {}
    for name, m in res["members"].items():
        outs = m["outcome"]
        # ACCEPTANCE_V5 s7 (binding): the bootstrap is of C_ML - C_SP with C_ML the mean over the seeds. Cost is linear
        # in the routing, so passing the seed-averaged routing to boot_cost_diff gives that mean in every replicate.
        # The spec variant (bootstrap per seed, then mean, lo and hi averaged over seeds) is kept as "seedavg".
        a = np.mean([np.asarray(r, float) for r in m["routed"]], axis=0)
        b = C.boot_cost_diff(a, sp_r, test, n_boot, BOOT_SEED)
        diff = (W @ (c * a)) / tot - sp_boot
        per = [(W @ (c * np.asarray(r, float))) / tot - sp_boot for r in m["routed"]]
        seedavg = {"mean": float(np.mean([(c * r).sum() / c.sum() - (c * sp_r).sum() / c.sum() for r in m["routed"]])),
                   "lo": float(np.mean([np.percentile(d, 2.5) for d in per])), "hi": float(np.mean([np.percentile(d, 97.5) for d in per]))}
        members[name] = {"cost": float(np.mean([o["cost"] for o in outs])), "cost_seeds": [o["cost"] for o in outs],
                         "miss_all_seeds": int(sum(o["miss"] for o in outs)), "miss_seeds": [o["miss"] for o in outs],
                         "max_miss": float(max(o["max_miss"] for o in outs)), "miss_energy": float(np.mean([o["miss_energy"] for o in outs])),
                         "hindsight": float(np.mean(m["hindsight"])), "hindsight_seeds": list(m["hindsight"]), "thr": m["thr"],
                         "mean": b["mean"], "lo": b["lo"], "hi": b["hi"], "p": float(np.mean(diff <= 0)), "seedavg": seedavg}
    sp = res["sp"]["outcome"]
    crit = test["critical"].to_numpy(bool)
    reg = res["members"]["reg-pooled"]["score"][0]
    context = {"eps": EPS_CONTEXT, "SP-C (ub)": C.matched_cost(test["ub"].to_numpy(float), test, EPS_CONTEXT),
               "reg-pooled seed 1": C.matched_cost(reg * test["n_sites"].to_numpy(float) / c, test, EPS_CONTEXT)}
    v = C.verdict(sp, members)
    win = v["status"] == "WIN"
    p_win = max(members[k]["p"] for k in v["safe"]) if win and v["safe"] else None
    label = "safety WIN" if win and not v["safe"] else v["status"]
    return {"n": len(test), "n_critical": int(crit.sum()), "n_bases": int(test["base_id"].nunique()), "seeds_used": res["seeds"],
            "n_boot": n_boot, "boot_seed": BOOT_SEED, "sp": sp, "sp_cert_frac": float(test["cert"].mean()), "members": members,
            "oracle": C.outcome(crit, test)["cost"], "context": context, "verdict": v, "label": label, "p_win": p_win}


def holm(summaries, alpha=ALPHA) -> dict:
    # family: the WIN claims with at least one safe member; a "safety WIN" is reported but not in the family
    fam = sorted((s["p_win"], k) for k, s in summaries.items() if s["p_win"] is not None)
    out = {k: {"in_family": False, "reject": False} for k in summaries}
    go = True
    for i, (p, k) in enumerate(fam):
        thr = alpha / (len(fam) - i)
        go = go and p <= thr
        out[k] = {"in_family": True, "p": p, "threshold": thr, "reject": go}
    return out


def _clean(x):
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, np.ndarray):
        return _clean(x.tolist())
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if np.isfinite(x) else str(float(x))
    return x


def markdown(summaries, holm_res, tag) -> str:
    lines = [f"# v5 verdicts, tag {tag}", ""]
    for k, s in summaries.items():
        sp = s["sp"]
        lines += [f"## {k}", "", f"{s['n']} regions, {s['n_critical']} critical, {s['n_bases']} bases, seeds used {s['seeds_used']}, "
                  f"{s['n_boot']} bootstrap replicates (seed {s['boot_seed']}), SP-C certifies {s['sp_cert_frac']:.3f} of the regions.", "",
                  "| member | cost | misses over seeds | max missed E_c/n | hindsight cost | diff vs SP-C [95%] |", "|---|---|---|---|---|---|",
                  f"| SP-C | {sp['cost']:.4f} | {sp['miss']} | {sp['max_miss']:.4f} | - | - |", f"| oracle | {s['oracle']:.4f} | 0 | 0 | - | - |"]
        for name, m in s["members"].items():
            lines.append(f"| {name} | {m['cost']:.4f} | {m['miss_all_seeds']} | {m['max_miss']:.4f} | {m['hindsight']:.4f} | "
                         f"{m['mean']:+.4f} [{m['lo']:+.4f}, {m['hi']:+.4f}] |")
        ctx = s["context"]
        h = holm_res[k]
        hl = f"Holm: p = {h['p']:.4f}, threshold {h['threshold']:.4f}, {'rejected' if h['reject'] else 'not rejected'}" if h["in_family"] else "Holm: not in the family"
        lines += ["", f"Context (matched error {ctx['eps']}): SP-C ranked by ub {ctx['SP-C (ub)']:.4f}, reg-pooled seed 1 {ctx['reg-pooled seed 1']:.4f}.", "",
                  f"Status: {s['label']} ({s['verdict']['reason']}); safe members: {', '.join(s['verdict']['safe']) or 'none'}; {hl}.", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", choices=["dev", "ho"], required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--out", default=None)
    ap.add_argument("--only", choices=["T6", "T7"], default=None)
    ap.add_argument("--dev", default=DEV_PATHS[0])
    ap.add_argument("--dev-sdp", default=DEV_PATHS[1])
    ap.add_argument("--dev-sec", default=DEV_PATHS[2])
    for k, v in HO_PATHS.items():
        ap.add_argument("--" + k.replace("_", "-"), default=v)
    a = ap.parse_args()
    out = a.out or f"results/v5/eval_{a.tag}"
    os.makedirs(out, exist_ok=True)
    dev = load_dev((a.dev, a.dev_sdp, a.dev_sec))
    log(f"dev: {len(dev)} regions, {int(dev['critical'].sum())} critical, e_sec on {int(dev['e_sec'].notna().sum())}")
    fitp = dev[dev["split"].isin(["train", "val"])]
    tests = {}
    if a.tag == "dev":
        if a.only in (None, "T6"):
            tests["T6-dev"] = (None, dev)
        if a.only in (None, "T7"):
            tests["T7-dev"] = (fitp, dev[dev["split"] == "test"].reset_index(drop=True))
    else:
        if a.only in (None, "T6"):
            tests["T6"] = (fitp, load_ho(a.ho_new, a.ho_new_sec))
        if a.only in (None, "T7"):
            tests["T7"] = (fitp, load_ho(a.ho_core, a.ho_core_sec))
        for _, ho in tests.values():
            assert_disjoint(dev, ho)
    summaries = {}
    for k in sorted(tests, key=lambda t: t != "T7-dev"):  # T7-dev first: it is the cheaper dev run
        fit, test = tests[k]
        log(f"{k}: {len(test)} test regions")
        res = run_t6_dev(dev, a.seeds[0], a.jobs) if fit is None else run_test(fit, test, a.seeds, a.jobs)
        summaries[k] = summarise(res, test, a.n_boot)
        log(f"{k}: {summaries[k]['label']}")
    summaries = {k: summaries[k] for k in tests}
    h = holm(summaries)
    report = {"tag": a.tag, "tests": summaries, "holm": h, "positive": any(v["reject"] for v in h.values())}
    with open(os.path.join(out, "verdicts.json"), "w") as fh:
        json.dump(_clean(report), fh, indent=1)
    with open(os.path.join(out, "verdicts.md"), "w") as fh:
        fh.write(markdown(summaries, h, a.tag))
    print(markdown(summaries, h, a.tag))


if __name__ == "__main__":
    main()

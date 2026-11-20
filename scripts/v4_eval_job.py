# v4 evaluation driver (D51): the same code runs on development data (champions, development expectation) and, after the freeze, on held-out data.
# run:    PYTHONPATH=src python scripts/v4_eval_job.py run --tag dev --seed 20261007 [--core DATA --sdp SDP --c4 DATA --pairs PAIRS]
# report: PYTHONPATH=src python scripts/v4_eval_job.py report --tag dev [--n-boot 10000]
# One pickle per seed and part (resumable). The T2 member decisions come from scripts/v4_t2_dev_job.py (<t2dir>/seed_<s>_z.npz).
import argparse
import glob
import json
import os
import pickle

import numpy as np
import pandas as pd
import yaml

from airo_qs.config import load_config
from airo_qs.span_program.adversary import adversary_bound
from airoq.evalx3.stats_points import cell_table
from airoq.experiments.t4_dev import load_dev4, run_seed4
from airoq.experiments.t5_dev import run_seed5
from airoq.spv3.formula import truth_table
from airoq.v4.agg4 import to_result
from airoq.v4.ho_core import A4, core_results, test_frame

CANDS = yaml.safe_load(open("configs/v4_candidates.yaml"))["candidates"]
SEEDS = [20261007, 20261008, 20261009, 20261010, 20261011]
T1_CANDS = ["V1", "V2", "V3", "V4", "T4a", "T4b", "T4c", "F14"]  # every catalogue SP router whose oracles passed (D51)
T3_CANDS = ["V1", "V2", "V3", "V4", "F14"]  # exhaustively checkable: <= 6 bits, no ML score bit
T4_CANDS = ["T4a", "T4b", "T4c"]
T5_CANDS = ["O4-nb", "O4-cl"]
T2_CANDS = ["V1", "V2", "V3", "V4", "F14"]
DEFAULTS = {"dev": {"core": "data/v4/dataset_default_aug4_t4in.csv.gz", "sdp": "data/v4/sdp_dev_full.csv", "c4": "data/processed/dataset_v4_c4dev.csv.gz",
                    "pairs": "data/v4/pairs_v4_c4dev.csv.gz", "t2": "results/v4/t2_dev"}}


def w_p(name):
    # quantum count of a Boolean SP router: Adv± of its formula (equal to W(P) of the composed read-once program, D48)
    c = CANDS[name]
    return float(adversary_bound(truth_table(c["tree"], c["names"]), len(c["names"])))


def run(a, paths):
    out = f"results/v4/eval_{a.tag}"
    os.makedirs(out, exist_ok=True)
    f = f"{out}/core_{a.seed}.pkl"
    if not os.path.exists(f):
        dev = load_dev4(paths["core"], paths["sdp"])
        res4 = run_seed4(dev, load_config("configs/v3.yaml"), {k: CANDS[k] for k in T1_CANDS}, a.seed, a.jobs, return_z=True)
        te = test_frame(dev)
        part = core_results(res4, te, a.seed)
        part["Z_t2"] = {n: res4["Z"][n] for n in T2_CANDS + ["CA5H+4"]}
        part["base_id"] = te["base_id"].to_numpy()
        pickle.dump(part, open(f + ".tmp", "wb"))
        os.replace(f + ".tmp", f)
        print("saved", f, flush=True)
    f5 = f"{out}/t5_{a.seed}.pkl"
    if not os.path.exists(f5):
        r = pd.read_csv(paths["c4"])
        p = pd.read_csv(paths["pairs"])
        res5 = run_seed5(r, p, a.seed, return_z=True)
        te5 = r[r["split"] == "test"].reset_index(drop=True)
        t5 = to_result(res5["Z"], {}, te5, res5["targets"], "T5", a.seed, pairs=res5["test_pairs"])
        pickle.dump(t5, open(f5 + ".tmp", "wb"))
        os.replace(f5 + ".tmp", f5)
        print("saved", f5, flush=True)


def t2_cells(out, paths, seeds):
    rs, Q = [], {n: [w_p(n)] * 4 for n in T2_CANDS}
    for s in seeds:
        part = pickle.load(open(f"{out}/core_{s}.pkl", "rb"))
        js = json.load(open(f"{paths['t2']}/seed_{s}.json"))
        z = np.load(f"{paths['t2']}/seed_{s}_z.npz", allow_pickle=True)
        assert np.array_equal(z["base_id"], part["base_id"]), "T2 and core test rows differ"
        Z = dict(part["Z_t2"])
        Z.update({k: z[k] for k in z.files if k != "base_id"})
        rs.append((Z, s))
        for m in js["mlk"]:
            Q.setdefault("ML-k%d" % len(m["feats"]), []).append([float(len(m["feats"]))] * 4)
        for b, m in enumerate(js["mltree"], start=1):
            Q.setdefault("ML-tree-b%d" % b, []).append([float(x) for x in m["adv"]])
        Q.setdefault("CA5H+4", []).append([float(js["n_candidates"])] * 4)  # ML* counted with all its primitive inputs
    Q = {n: (v if n in T2_CANDS else np.mean(v, axis=0).tolist()) for n, v in Q.items()}
    return rs, Q


def report(a, paths):
    from airoq.v4.report4 import markdown, verdicts  # imported here so that the run phase does not need it
    out = f"results/v4/eval_{a.tag}"
    seeds = sorted(int(f.split("_")[-1][:-4]) for f in glob.glob(f"{out}/core_*.pkl"))
    parts = [pickle.load(open(f"{out}/core_{s}.pkl", "rb")) for s in seeds]
    data = {"T1": {"core": [p["T1"] for p in parts]}, "T4": {}}
    for pr in parts[0]["T4"]:
        data["T4"][pr] = [p["T4"][pr] for p in parts]
    t5 = [pickle.load(open(f"{out}/t5_{s}.pkl", "rb")) for s in seeds if os.path.exists(f"{out}/t5_{s}.pkl")]
    if len(t5) == len(seeds):
        data["T5"] = {"core": t5}
    dev = load_dev4(paths["core"], paths["sdp"])
    te = test_frame(dev)
    t2 = []
    if all(os.path.exists(f"{paths['t2']}/seed_{s}_z.npz") for s in seeds):
        rs, Q = t2_cells(out, paths, seeds)
        t2 = [to_result(Z, {}, te, A4, "T2", s) for Z, s in rs]
        data["T2"] = {"core": t2}
    champs_f = f"results/v4/eval_dev/champions.json"
    if a.tag == "dev":
        champs = pick(data, Q if t2 else {})
        json.dump(champs, open(champs_f, "w"), indent=1)
    else:
        champs = json.load(open(champs_f))  # frozen at the FREEZE v4 commit
    members = [n for n in (Q if t2 else {}) if n not in T2_CANDS]
    rep = verdicts(data, champs, CANDS, Q if t2 else {}, members, a.n_boot, 778)
    rep["champions"], rep["seeds"], rep["t2_Q"] = champs, seeds, (Q if t2 else {})
    json.dump(rep, open(f"{out}/verdicts.json", "w"), indent=1)
    open(f"{out}/verdicts.md", "w").write(markdown({k: v for k, v in rep.items() if k.startswith("T") or k == "holm"}))
    print(open(f"{out}/verdicts.md").read())


def pick(data, Q):
    # champion rule (ACCEPTANCE_V4 section 4) on development test rows; ties within 0.0005: fewer parameters, then catalogue order
    def lowest(cells, names):
        tabs = [cell_table(cells[c]) for c in sorted(cells)]
        m = {n: float(np.mean(np.hstack([t["metric"][t["routers"].index(n)] for t in tabs]))) for n in names}
        lo = min(m.values())
        close = [n for n in names if m[n] <= lo + 0.0005]
        return min(close, key=lambda n: (len(CANDS[n]["names"]) if n in CANDS else 1, names.index(n))), m
    champs, info = {}, {}
    champs["T1"], info["T1"] = lowest(data["T1"], T1_CANDS)
    champs["T4"], info["T4"] = lowest(data["T4"], T4_CANDS)
    if "T5" in data:
        champs["T5"], info["T5"] = lowest(data["T5"], T5_CANDS)
    tab = cell_table(data["T1"]["core"])
    at = {n: float(tab["metric"][tab["routers"].index(n)][1]) for n in T3_CANDS}  # cost fraction at error 0.010
    champs["T3"] = min(T3_CANDS, key=lambda n: (at[n], T3_CANDS.index(n)))
    info["T3"] = at
    if "T2" in data:
        from airoq.v4.verdict4 import t2_points
        members = [n for n in Q if n not in T2_CANDS]
        won = {n: t2_points(data["T2"], n, members, Q, 200, 778)["wins"] for n in T2_CANDS}
        champs["T2"] = max(T2_CANDS, key=lambda n: (won[n], -np.mean(Q[n]), -T2_CANDS.index(n)))
        info["T2"] = {n: {"wins": won[n], "Q": Q[n][0]} for n in T2_CANDS}
    print("champion metrics", json.dumps(info), flush=True)
    return champs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "report"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--n-boot", type=int, default=10000)
    for k in ("core", "sdp", "c4", "pairs", "t2"):
        ap.add_argument("--" + k)
    a = ap.parse_args()
    paths = dict(DEFAULTS.get(a.tag, {}))
    paths.update({k: getattr(a, k) for k in ("core", "sdp", "c4", "pairs", "t2") if getattr(a, k)})
    run(a, paths) if a.mode == "run" else report(a, paths)


if __name__ == "__main__":
    main()

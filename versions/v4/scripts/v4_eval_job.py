# v4 evaluation driver (D51, D52): the same code runs on development data (champions, development expectation) and, after the freeze, on held-out data.
# run:    PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_eval_job.py run --tag dev --seed 20261007
#         PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_eval_job.py run --tag ho --seed 20261007 --ho-core HO --ho-sdp HOSDP --ho-c4 HOC --ho-pairs HOP
# report: PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_eval_job.py report --tag dev|ho [--t2 DIR] [--n-boot 10000]
# Held-out mode: models are fitted and tuned on the Dev train and val rows only; every held-out row is a test row (section 2).
# One pickle per seed and part (resumable). The T2 member decisions come from versions/v4/scripts/v4_t2_dev_job.py (<t2dir>/seed_<s>_z.npz).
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
from airoq.evalx3.stats_area import score
from airoq.evalx3.stats_points import cell_table
from airoq.experiments.t4_dev import load_dev4, run_seed4
from airoq.experiments.t5_dev import run_seed5
from airoq.spv3.formula import truth_table
from airoq.certified import direct_features
from airoq.t4.acq4 import t4_signals
from airoq.v4.agg4 import to_result
from airoq.v4.ho_core import A4, core_results, test_frame
from airoq.v4.ml4 import V4_FEATS
from airoq.v4.verdict4 import tables4

CANDS = yaml.safe_load(open("versions/v4/configs/v4_candidates.yaml"))["candidates"]
RUN_CANDS = ["V1", "V2", "V3", "V4", "T4a", "T4b", "T4c", "F14", "B0", "B1", "B2", "B6", "B7"]
T1_CANDS = ["B0", "B1", "B2", "B6", "B7"]  # no ML score bit; bound signals from O6 and O7, which passed (D54)
T3_CANDS = ["V1", "V2", "V3", "V4", "F14", "B0", "B1", "B2", "B6", "B7"]  # exhaustively checkable: <= 6 bits, no ML score bit
T4_CANDS = ["B0", "B1", "B2", "B6", "B7"]  # T4a to T4c read the ML score: context only (D54)
T5_CANDS = ["O4-nb", "O4-cl"]
T2_CANDS = ["V1", "V2", "V3", "V4", "F14", "B0", "B1", "B2"]
SIG_INPUTS = {"m": 2, "i": 2, "g": 2, "c": 2, "tn": 2, "lb": 3, "ub": 3, "mid": 4}  # stored columns a bit reads (D52, D54)
DEV = {"core": "data/v4/dataset_default_aug4_t4in.csv.gz", "sdp": "data/v4/sdp_dev_full.csv", "c4": "data/processed/dataset_v4_c4dev.csv.gz",
       "pairs": "data/v4/pairs_v4_c4dev.csv.gz"}
KEYS = ["core", "sdp", "c4", "pairs", "ho_core", "ho_sdp", "ho_c4", "ho_pairs", "t2"]


def relabel_ho(df):
    # dev and held-out builds both count materials and bases from 0 (b0000v0, base 0): give held-out rows their own ids (review, D57)
    df = df.assign(mat_id="h" + df["mat_id"].astype(str))
    return df.assign(base_id=df["base_id"] + 10 ** 6) if "base_id" in df.columns else df


def join_ho(dev, ho):
    dev = dev[dev["split"].isin(["train", "val"])]
    ho = relabel_ho(ho)
    assert not set(dev["mat_id"]) & set(ho["mat_id"]), "held-out materials overlap development"
    assert not set(dev["base_id"]) & set(ho["base_id"]), "held-out bases overlap development"
    assert set(dev.columns) - {"split"} <= set(ho.columns), "held-out rows lack a development column"
    return pd.concat([dev, ho.assign(split="test")[list(dev.columns)]], ignore_index=True)


def core_frame(paths):
    dev = load_dev4(paths["core"], paths["sdp"])
    if paths.get("ho_core"):
        dev = join_ho(dev, load_dev4(paths["ho_core"], paths["ho_sdp"]))
    assert not dev.duplicated(["mat_id", "frag_id"]).any(), "duplicate regions"
    assert np.isfinite(t4_signals(dev)["sdp_time"]).all(), "region size outside the t_SDP table"
    return dev


def c4_frames(paths):
    r, p = pd.read_csv(paths["c4"]), pd.read_csv(paths["pairs"])
    if paths.get("ho_c4"):
        r = join_ho(r, pd.read_csv(paths["ho_c4"]))
        p = pd.concat([p, relabel_ho(pd.read_csv(paths["ho_pairs"]))], ignore_index=True)
    return r, p


def q_mult(name):
    return max(SIG_INPUTS.get(b["signal"], 1) for b in CANDS[name]["bits"].values())


def w_p(name):
    # quantum count of a Boolean SP router: Adv± of its formula (= W(P) of the composed read-once program) × its largest per-bit input count (D52)
    c = CANDS[name]
    return float(adversary_bound(truth_table(c["tree"], c["names"]), len(c["names"]))) * q_mult(name)


def pad(Z, K):
    # repeat the last operating point: duplicate points leave the interpolated metric unchanged (D52)
    Z = np.asarray(Z, bool)
    return np.vstack([Z, np.repeat(Z[-1:], K - len(Z), axis=0)]) if len(Z) < K else Z


def run(a, paths):
    out = f"results/v4/eval_{a.tag}"
    os.makedirs(out, exist_ok=True)
    f = f"{out}/core_{a.seed}.pkl"
    if not os.path.exists(f):
        dev = core_frame(paths)
        res4 = run_seed4(dev, load_config("versions/v3/configs/v3.yaml"), {k: CANDS[k] for k in RUN_CANDS}, a.seed, a.jobs, return_z=True)
        te = test_frame(dev)
        part = core_results(res4, te, a.seed)
        part["Z_t2"] = {n: res4["Z"][n] for n in T2_CANDS + ["CA5H+4"]}
        part["ids"] = te[["base_id", "mat_id", "frag_id"]].to_numpy()
        pickle.dump(part, open(f + ".tmp", "wb"))
        os.replace(f + ".tmp", f)
        print("saved", f, flush=True)
    f5 = f"{out}/t5_{a.seed}.pkl"
    if not os.path.exists(f5):
        r, p = c4_frames(paths)
        res5 = run_seed5(r, p, a.seed, return_z=True)
        te5 = r[r["split"] == "test"].reset_index(drop=True)
        K = max(len(z) for z in res5["Z"].values())
        t5 = to_result({n: pad(z, K) for n, z in res5["Z"].items()}, {}, te5, res5["targets"], "T5", a.seed, pairs=res5["test_pairs"])
        pickle.dump(t5, open(f5 + ".tmp", "wb"))
        os.replace(f5 + ".tmp", f5)
        print("saved", f5, flush=True)


def t2_cells(out, t2dir, seeds, te):
    rs, Q = [], {n: [w_p(n)] * 4 for n in T2_CANDS}
    acc = {}
    for s in seeds:
        part = pickle.load(open(f"{out}/core_{s}.pkl", "rb"))
        js = json.load(open(f"{t2dir}/seed_{s}.json"))
        z = np.load(f"{t2dir}/seed_{s}_z.npz", allow_pickle=True)
        ids = np.column_stack([z["base_id"], z["mat_id"], z["frag_id"]])
        assert (ids.astype(str) == part["ids"].astype(str)).all(), "T2 and core test rows differ"
        Z = dict(part["Z_t2"])
        Z.update({k: z[k] for k in z.files if k not in ("base_id", "mat_id", "frag_id")})
        z1 = np.load(f"{t2dir}/seed_{s}_single_z.npz", allow_pickle=True)  # ML-1:f family (D56)
        assert (np.column_stack([z1["base_id"], z1["mat_id"], z1["frag_id"]]).astype(str) == part["ids"].astype(str)).all(), "ML-1 rows differ"
        Z.update({k: z1[k] for k in z1.files if k not in ("base_id", "mat_id", "frag_id")})
        for m in json.load(open(f"{t2dir}/seed_{s}_single.json"))["ml1"]:
            acc.setdefault("ML-1:" + m["f"], []).append([float(m["q"])] * 4)
        rs.append(to_result(Z, {}, te, A4, "T2", s))
        for m in js["mlk"]:
            acc.setdefault("ML-k%d" % len(m["feats"]), []).append([float(m["q"])] * 4)
        for b, m in enumerate(js["mltree"], start=1):
            acc.setdefault("ML-tree-b%d" % b, []).append([float(x) * m["q_mult"] for x in m["adv"]])
    Q.update({n: np.mean(v, axis=0).tolist() for n, v in acc.items()})
    Q["CA5H+4"] = [float(len(direct_features()) + len(V4_FEATS))] * 4  # ML* counted with all its primitive inputs
    return rs, Q


def report(a, paths):
    from airoq.v4.report4 import markdown, verdicts  # imported here so that the run phase does not need it
    out = f"results/v4/eval_{a.tag}"
    seeds = sorted(int(f.split("_")[-1][:-4]) for f in glob.glob(f"{out}/core_*.pkl"))
    parts = [pickle.load(open(f"{out}/core_{s}.pkl", "rb")) for s in seeds]
    data = {"T1": {"core": [p["T1"] for p in parts]}, "T4": {pr: [p["T4"][pr] for p in parts] for pr in parts[0]["T4"]}}
    if all(os.path.exists(f"{out}/t5_{s}.pkl") for s in seeds):
        data["T5"] = {"core": [pickle.load(open(f"{out}/t5_{s}.pkl", "rb")) for s in seeds]}
    if a.tag != "dev":  # held-out: no test may drop out of the report silently (review, D57)
        assert "T5" in data, "T5 pickles missing"
        assert paths.get("t2") and paths.get("ho_core"), "held-out report needs --t2 and --ho-core/--ho-sdp"
    Q = {}
    t2dir = paths.get("t2") or ("results/v4/t2_dev" if a.tag == "dev" else None)
    if t2dir and all(os.path.exists(f"{t2dir}/seed_{s}_z.npz") and os.path.exists(f"{t2dir}/seed_{s}_single_z.npz") for s in seeds):
        te = test_frame(core_frame(paths))
        assert (te[["base_id", "mat_id", "frag_id"]].to_numpy().astype(str) == parts[0]["ids"].astype(str)).all(), "report test rows differ from the run"
        rs, Q = t2_cells(out, t2dir, seeds, te)
        data["T2"] = {"core": rs}
    elif a.tag != "dev":
        raise RuntimeError("T2 inputs missing for the held-out report")
    champs_f = "results/v4/eval_dev/champions.json"
    frozen = any(l.startswith("## FREEZE v4") for l in open("DECISIONS.md"))  # the freeze record is a heading
    if a.tag == "dev" and not frozen:
        champs = pick(data, Q)
        json.dump(champs, open(champs_f, "w"), indent=1)
    else:
        champs = json.load(open(champs_f))  # frozen at the FREEZE v4 commit; never re-picked after it
    # only members with Q_m <= Q_SP at some point can be rivals; the others never enter the T2 rule (speed only, same result)
    members = [n for n in Q if n not in T2_CANDS and "T2" in champs and min(np.array(Q[n]) - np.array(Q[champs["T2"]])) <= 1e-6]
    rep = verdicts(data, champs, CANDS, Q, members, a.n_boot, 778)
    rep["champions"], rep["seeds"], rep["t2_Q"] = champs, seeds, Q
    json.dump(rep, open(f"{out}/verdicts.json", "w"), indent=1)
    open(f"{out}/verdicts.md", "w").write(markdown({k: v for k, v in rep.items() if k.startswith("T") or k == "holm"}))
    print(open(f"{out}/verdicts.md").read())


def pick(data, Q):
    # champion rule (ACCEPTANCE_V4 section 4) on development test rows: mean over non-void points; ties within 0.0005: fewer parameters, then catalogue order
    def lowest(cells, cand):
        names, metric, void = tables4(cells)
        s = score(metric, void)
        m = {n: float(s[names.index(n)]) for n in cand}
        close = [n for n in cand if m[n] <= min(m.values()) + 0.0005]
        return min(close, key=lambda n: (len(CANDS[n]["names"]) if n in CANDS else 1, cand.index(n))), m
    champs, info = {}, {}
    champs["T1"], info["T1"] = lowest(data["T1"], T1_CANDS)
    champs["T4"], info["T4"] = lowest(data["T4"], T4_CANDS)
    if "T5" in data:
        champs["T5"], info["T5"] = lowest(data["T5"], T5_CANDS)
    tab = cell_table(data["T1"]["core"])
    at = {n: float(tab["metric"][tab["routers"].index(n)][1]) for n in T3_CANDS}  # cost fraction at error 0.010
    close = [n for n in T3_CANDS if at[n] <= min(at.values()) + 0.0005]  # section 4 tie rule, as in lowest()
    champs["T3"] = min(close, key=lambda n: (len(CANDS[n]["names"]), T3_CANDS.index(n)))
    info["T3"] = at
    if "T2" in data:
        from airoq.v4.verdict4 import t2_points
        members = [n for n in Q if n not in T2_CANDS]
        won = {n: t2_points(data["T2"], n, members, Q, 200, 778)["wins"] for n in T2_CANDS}
        champs["T2"] = max(T2_CANDS, key=lambda n: (won[n], -np.mean(Q[n]), -T2_CANDS.index(n)))
        info["T2"] = {n: {"wins": won[n], "Q": Q[n][0]} for n in T2_CANDS}
    print("champion metrics", json.dumps(info), flush=True)
    json.dump(info, open("results/v4/eval_dev/champion_metrics.json", "w"), indent=1)
    return champs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "report"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--n-boot", type=int, default=10000)
    for k in KEYS:
        ap.add_argument("--" + k.replace("_", "-"))
    a = ap.parse_args()
    paths = dict(DEV)
    paths.update({k: getattr(a, k) for k in KEYS if getattr(a, k)})
    run(a, paths) if a.mode == "run" else report(a, paths)


if __name__ == "__main__":
    main()

import argparse
import json
from pathlib import Path

import numpy as np
import yaml
from joblib import Parallel, delayed

from airoq.evalx3.area_eval import evaluate, pick_champion, tables
from airoq.evalx3.stats_area import final, holm
from airoq.experiments.run_v3 import load_result

COMBINE = {"S3": "mean", "S4": "mean"}
LOW = ("frac0.01", "frac0.03", "frac0.1")
SUITE = ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A", "CA5H", "CA5R", "CA5H+", "CA5R+", "CAS", "CA-CONF", "CA6+", "CA6", "CA-MAT", "Oracle")

def load_dir(path):
    data = {}
    for f in sorted(Path(path).glob("*.npz")):
        r = load_result(f)
        data.setdefault(str(r["area"]), {}).setdefault(str(r["name"]), []).append(r)
    for cells in data.values():
        for rs in cells.values():
            rs.sort(key=lambda r: int(r["seed"]))
    if "S2" in data:
        data["S2-low"] = {c: data["S2"][c] for c in LOW if c in data["S2"]}
    return data

def mode_of(area):
    return COMBINE.get(area, "concat")

def select(data, cands):
    out = {}
    for area in data:
        names, metric, void = tables(data[area], mode_of(area))
        out[area] = {role: pick_champion(names, metric, void, cands, role) for role in ("sp", "hybrid")}
    return out

def plain(x):
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return plain(x.tolist())
    if isinstance(x, np.generic):
        return x.item()
    return x

def missing_suite(data):
    out = []
    for area in sorted(data):
        if area == "S2-low":
            continue
        required = SUITE + (("CA-ACQ",) if area == "X" else ("CA4",) + tuple(n + "-F" for n in SUITE if n.startswith("CA") and n != "CA-CONF"))
        for cell in sorted(data[area]):
            for r in data[area][cell]:
                out.extend((area, cell, int(r["seed"]), n) for n in required if n not in r["routers"])
    return out

def incomplete(data, champs, n_seeds=5) -> list:
    # list of strings: f"area {a} has no result files" for every a in champs that is not in data;
    # f"area {a} has no champions" for every a in data that is not in champs;
    # f"{a}/{c} has {len(rs)} seeds" for every area a, cell c of data whose list of results rs does not have n_seeds entries. Skip the area "S2-low" in the last rule.
    out = []
    for a in champs:
        if a not in data:
            out.append(f"area {a} has no result files")
    for a in data:
        if a == "S2-low":
            continue
        if a not in champs:
            out.append(f"area {a} has no champions")
        for c, rs in data[a].items():
            if len(rs) != n_seeds:
                out.append(f"{a}/{c} has {len(rs)} seeds")
    return out

def final_report(data, champs, cands, n_boot, boot_seed, n_jobs=1, require_suite=False):
    if require_suite:
        miss = missing_suite(data)
        if miss:
            raise RuntimeError(f"result set is missing a suite member: area {miss[0][0]}, cell {miss[0][1]}, seed {miss[0][2]}, router {miss[0][3]}")
        incomp = incomplete(data, champs)
        if incomp:
            raise RuntimeError(incomp[0])
    metas = {(r["commit"], r["data_sha"]) for cells in data.values() for rs in cells.values() for r in rs}
    if len(metas) != 1:
        raise RuntimeError(f"result files come from {len(metas)} different commits or datasets")
    keys = [(a, r) for a in sorted(data) for r in ("sp", "hybrid") if champs[a][r] is not None]
    evals = Parallel(n_jobs=n_jobs)(delayed(evaluate)(data[a], mode_of(a), champs[a][r], cands, n_boot, boot_seed) for a, r in keys)
    es = dict(zip(keys, evals))
    for e in es.values():
        e["verdict"]["point_lo"] = list(e["verdict"]["point_lo"])
        e["verdict"]["point_hi"] = list(e["verdict"]["point_hi"])
    adj = holm({k: e["verdict"]["p"] for k, e in es.items() if e["verdict"]["claim"]})
    areas = {}
    for (a, r), e in es.items():
        e["p_holm"] = adj.get((a, r))
        e["status"] = final(e["verdict"], e["p_holm"] if (a, r) in adj else 1.0)
        areas.setdefault(a, {})[r] = e
    first = next(iter(next(iter(data.values())).values()))[0]
    return plain({"commit": first["commit"], "data_sha": first["data_sha"], "n_boot": n_boot, "areas": areas})

def to_markdown(rep):
    fmt = lambda xs: " ".join(f"{x:.4f}" for x in xs)
    lines = [f"commit {rep['commit']}, data {rep['data_sha']}, {rep['n_boot']} bootstrap replicates", "",
             "| area | role | champion | ML* | CU* | status | points won | mean rel. diff [95% CI] | p (Holm) | champion | ML* | CU* | oracle |",
             "|" + "---|" * 13]
    for area, roles in rep["areas"].items():
        for role, e in roles.items():
            v = e["verdict"]
            p = "-" if e["p_holm"] is None else f"{e['p_holm']:.4f}"
            diff = f"{100 * v['stat']:.2f}% [{100 * v['lo']:.2f}%, {100 * v['hi']:.2f}%]"
            lines.append(f"| {area} | {role} | {e['champion']} | {e['ml_star']} | {e['cu_star']} | {e['status']} | {v['wins']}/{v['points']} | {diff} | {p} | "
                         f"{fmt(e['champion_metric'])} | {fmt(e['ml_metric'])} | {fmt(e['cu_metric'])} | {fmt(e['oracle_metric'])} |")
    return "\n".join(lines) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--mode", required=True, choices=["select", "final"])
    ap.add_argument("--champions")
    ap.add_argument("--cands", default="versions/v3/configs/v3_candidates.yaml")
    ap.add_argument("--config", default="versions/v3/configs/v3.yaml")
    ap.add_argument("--out-json")
    ap.add_argument("--out-md")
    ap.add_argument("--jobs", type=int, default=1)
    args = ap.parse_args()
    cands = yaml.safe_load(open(args.cands))["candidates"]
    cfg = yaml.safe_load(open(args.config))
    data = load_dir(args.dir)
    if args.mode == "select":
        json.dump(select(data, cands), open(args.champions, "w"), indent=1)
        return
    rep = final_report(data, json.load(open(args.champions)), cands, cfg["experiments"]["n_boot"], cfg["v3"]["boot_seed"], args.jobs, require_suite=True)
    md = to_markdown(rep)
    if args.out_json:
        json.dump(rep, open(args.out_json, "w"), indent=1)
    if args.out_md:
        Path(args.out_md).write_text(md)
    print(md)

if __name__ == "__main__":
    main()

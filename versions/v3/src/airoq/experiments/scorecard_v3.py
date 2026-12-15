import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from airoq.evalx3.extras import gap_closed, pareto_svg, quantum_reads
from airoq.evalx3.risk import boot_risk, risk_metric
from airoq.evalx3.stats_area import final, holm, is_ml, n_params, verdict
from airoq.evalx3.stats_points import cell_table, curves
from airoq.experiments.report_v3 import load_dir

RISK_AREAS = ("S1", "S3", "S6")


def _plain(x):
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return _plain(x.tolist())
    if isinstance(x, np.generic):
        return x.item()
    return x


def _nonvoid(entry):
    nv = ~np.asarray(entry["void"], dtype=bool)
    return nv if nv.any() else np.ones(len(nv), dtype=bool)


def area_extras(entry, cells) -> dict:
    nv = _nonvoid(entry)
    champ, ml, cu, orc = (np.asarray(entry[k], dtype=float)[nv] for k in ("champion_metric", "ml_metric", "cu_metric", "oracle_metric"))
    sds = {"champion": [], "ml": []}
    for name in sorted(cells):
        t = cell_table(cells[name])
        for role, router in (("champion", entry["champion"]), ("ml", entry["ml_star"])):
            i = list(t["routers"]).index(router)
            sds[role].append(t["per_seed"][:, i, :].std(axis=0).mean())
    return {"gap_closed_champion": float(np.nanmean([gap_closed(x, c, o) for x, c, o in zip(champ, cu, orc)])),
            "gap_closed_ml": float(np.nanmean([gap_closed(x, c, o) for x, c, o in zip(ml, cu, orc)])),
            "regret_champion": float(np.mean(champ - orc)), "regret_ml": float(np.mean(ml - orc)),
            "seed_sd_champion": float(np.mean(sds["champion"])), "seed_sd_ml": float(np.mean(sds["ml"]))}


def risk_area(cells, champion, ml_pool, v3, exec_price, n_boot, seed, void=None) -> list:
    names = sorted(cells)
    targets = {c: list(cells[c][0]["targets"]) for c in names}
    unit = exec_price * np.mean([np.mean(res["bcost_tot"]) for results in cells.values() for res in results])
    factor = v3["miss_factor"]
    out = []
    for penalty in v3["penalties"]:
        lam = penalty / unit

        def risk(name):
            return np.array([risk_metric(cells[c], name, targets[c], lam, factor) for c in names])

        ml = min(ml_pool, key=lambda n: risk(n).mean())
        rc, rm = risk(champion), risk(ml)
        d = (rc - rm).mean(axis=0)
        boot = np.mean(np.stack([boot_risk(cells[c], champion, ml, targets[c], lam, factor, n_boot, seed) for c in names]), axis=0)
        v = verdict(d, rm.mean(axis=0), boot, np.zeros(len(d), dtype=bool) if void is None else np.asarray(void, dtype=bool))
        v["point_lo"], v["point_hi"] = list(v["point_lo"]), list(v["point_hi"])
        out.append({"penalty": penalty, "lam": lam, "ml_star": ml, "champion_risk": rc.mean(axis=0).tolist(), "ml_risk": rm.mean(axis=0).tolist(), "verdict": v})
    return out


def query_table(fracs, n_signals) -> list:
    rows = []
    for f in fracs:
        single, champ = quantum_reads(f, 2.0), quantum_reads(f, 2.0 * n_signals)
        rows.append({"routed_fraction": f, "classical_ml": 1.0, "classical_champion_read_all": float(n_signals), "quantum_single_score": single,
                     "quantum_champion": champ, "verdict": "lower" if champ < 1.0 else "higher"})
    return rows


def recommend(entry) -> tuple:
    status = entry["status"]
    if status == "WIN":
        return entry["champion"], "cheaper than the strongest ML router at matched error, significant after correction"
    if status == "LOSS":
        return entry["ml_star"], "the ML router is significantly cheaper"
    if status == "VOID":
        return entry["ml_star"], "targets not reachable; no evidence for the span-program router"
    return entry["ml_star"], "no significant difference; the ML router needs no extra bits"


def mean_curve(results, router) -> tuple:
    r = list(results[0]["routers"]).index(router)
    cs = [curves(res) for res in results]
    return np.mean([c[0][r] for c in cs], axis=0), np.mean([c[1][r] for c in cs], axis=0)


def business(entry, cells, v3) -> dict:
    allres = [res for results in cells.values() for res in results]
    per_region = float(np.mean([np.sum(res["cost_tot"]) / np.sum(res["nreg"]) for res in allres]))
    nv = _nonvoid(entry)
    cf = float(np.mean(np.asarray(entry["champion_metric"], dtype=float)[nv]))
    mf = float(np.mean(np.asarray(entry["ml_metric"], dtype=float)[nv]))
    rows = []
    for p in v3["exec_price"]:
        all_ = per_region * 1e6 * p
        rows.append({"exec_price": p, "route_all_per_1e6_regions": all_, "champion_per_1e6_regions": cf * all_, "ml_per_1e6_regions": mf * all_,
                     "saving_vs_route_all_per_1e6_regions": (1 - cf) * all_, "saving_vs_ml_per_1e6_regions": (mf - cf) * all_})
    return {"executions_per_region": per_region, "champion_cost_fraction": cf, "ml_cost_fraction": mf, "rows": rows}


def to_markdown(card) -> str:
    lines = ["Dollar figures below are a projection from a cost model, not a measurement. In this benchmark exact diagonalisation is cheaper than UHF, so no real saving is claimed.", "",
             "Table 1: technical summary", "",
             "| area | role | champion | ML* | status | gap closed (champion) | gap closed (ML*) | regret (champion) | regret (ML*) | seed SD (champion) | seed SD (ML*) | recommended | reason |",
             "|" + "---|" * 13]
    for area, roles in card["areas"].items():
        for role, a in roles.items():
            e, x, rec = a["entry"], a["extras"], a["recommend"]
            lines.append(f"| {area} | {role} | {e['champion']} | {e['ml_star']} | {e['status']} | {x['gap_closed_champion']:.3f} | {x['gap_closed_ml']:.3f} | "
                         f"{x['regret_champion']:.4f} | {x['regret_ml']:.4f} | {x['seed_sd_champion']:.4f} | {x['seed_sd_ml']:.4f} | {rec[0]} | {rec[1]} |")
    lines += ["", "Table 2: risk-weighted cost (cost fraction plus penalty times miss rate)", "",
              "| area | role | penalty | ML* | champion risk | ML* risk | mean relative difference [95% interval] | points won | status |", "|" + "---|" * 9]
    for area, roles in card["risk"].items():
        for role, rows in roles.items():
            for r in rows:
                v = r["verdict"]
                diff = f"{100 * v['stat']:.2f}% [{100 * v['lo']:.2f}%, {100 * v['hi']:.2f}%]"
                lines.append(f"| {area} | {role} | {r['penalty']} | {r['ml_star']} | {np.mean(r['champion_risk']):.4f} | {np.mean(r['ml_risk']):.4f} | {diff} | "
                             f"{v['wins']}/{v['points']} | {r.get('status', '-')} |")
    lines += ["", "Table 3: query model. Coherent quantum access to the scores is an assumption, and the same search applies to an ML threshold.", "",
              "| routed fraction | classical ML reads | classical champion reads | quantum single score | quantum champion | quantum champion vs classical ML |", "|" + "---|" * 6]
    for q in card["query"]:
        lines.append(f"| {q['routed_fraction']} | {q['classical_ml']:.1f} | {q['classical_champion_read_all']:.1f} | {q['quantum_single_score']:.3f} | {q['quantum_champion']:.3f} | {q['verdict']} |")
    lines += ["", "Table 4: business projection, dollars per 1e6 regions", "",
              "| area | role | price per execution | route everything | champion | ML* | saving against ML* |", "|" + "---|" * 7]
    for area, roles in card["business"].items():
        for role, b in roles.items():
            for r in b["rows"]:
                lines.append(f"| {area} | {role} | {r['exec_price']:g} | {r['route_all_per_1e6_regions']:.2f} | {r['champion_per_1e6_regions']:.2f} | "
                             f"{r['ml_per_1e6_regions']:.2f} | {r['saving_vs_ml_per_1e6_regions']:.2f} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--config", default="versions/v3/configs/v3.yaml")
    ap.add_argument("--cands", default="versions/v3/configs/v3_candidates.yaml")
    ap.add_argument("--out-json")
    ap.add_argument("--out-md")
    ap.add_argument("--out-svg")
    args = ap.parse_args()
    data = load_dir(args.dir)
    rep = json.load(open(args.report))
    cands = yaml.safe_load(open(args.cands))["candidates"]
    cfg = yaml.safe_load(open(args.config))
    v3, n_boot = cfg["v3"], cfg["experiments"]["n_boot"]
    card = {"areas": {}, "risk": {}, "business": {}}
    claims = {}
    for area, roles in rep["areas"].items():
        for role, entry in roles.items():
            cells = data[area]
            if entry["verdict"]["claim"]:
                claims[("main", area, role)] = entry["verdict"]["p"]
            if area in RISK_AREAS:
                names = list(cells[next(iter(sorted(cells)))][0]["routers"])
                pool = [n for n in names if (is_ml(n, cands) or n.startswith("CU")) and n_params(n, cands) <= entry["k"]]
                rows = risk_area(cells, entry["champion"], pool, v3, v3["exec_price"][1], n_boot, v3["boot_seed"], entry["void"])
                card["risk"].setdefault(area, {})[role] = rows
                for r in rows:
                    if r["verdict"]["claim"]:
                        claims[("risk", area, role, r["penalty"])] = r["verdict"]["p"]
    adj = holm(claims)
    for area, roles in rep["areas"].items():
        for role, entry in roles.items():
            key = ("main", area, role)
            entry["p_holm"] = adj.get(key)
            entry["status"] = final(entry["verdict"], adj.get(key, 1.0))
            card["areas"].setdefault(area, {})[role] = {"entry": entry, "extras": area_extras(entry, data[area]), "recommend": recommend(entry)}
            card["business"].setdefault(area, {})[role] = business(entry, data[area], v3)
    for area, roles in card["risk"].items():
        for role, rows in roles.items():
            for r in rows:
                key = ("risk", area, role, r["penalty"])
                r["p_holm"] = adj.get(key)
                r["status"] = final(r["verdict"], adj.get(key, 1.0))
    sp7 = rep["areas"].get("S7", {}).get("sp")
    base = sp7["champion"][:-2] if sp7 and sp7["champion"].endswith("-F") else (sp7["champion"] if sp7 else None)
    n_signals = len({b["signal"] for b in cands[base]["bits"].values()}) if base in cands else 1
    card["query"] = query_table(v3["routed_fractions"], n_signals)
    if args.out_json:
        Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
        json.dump(_plain(card), open(args.out_json, "w"), indent=1)
    if args.out_md:
        Path(args.out_md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_md).write_text(to_markdown(card))
    if args.out_svg and "S1" in data and "core" in data["S1"]:
        names = []
        for role in ("sp", "hybrid"):
            e = rep["areas"]["S1"].get(role)
            if e:
                names += [e["champion"], e["ml_star"], e["cu_star"]]
        names = [n for n in dict.fromkeys(names + ["Oracle"])]
        svg = pareto_svg({n: mean_curve(data["S1"]["core"], n) for n in names}, "S1 core: cost against error")
        Path(args.out_svg).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_svg).write_text(svg)


if __name__ == "__main__":
    main()

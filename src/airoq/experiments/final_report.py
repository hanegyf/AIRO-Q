import argparse
import json
from pathlib import Path

import numpy as np

from airoq.evalx.criteria import REL_TARGETS, TARGETS, mean_costs, strongest, paired_rel, criterion_1, criterion_2, criterion_3
from airoq.experiments.run_eval import load_run

SP = "SP-F"
ABLATION = ("ABL-mono", "CA6", "CA6-F", "SP")


def load_all(folder) -> dict:
    result = {}
    for path in sorted(Path(folder).glob("*.npz")):
        result.setdefault(path.stem.split("__")[0], []).append(load_run(path))
    return result


def evaluate(results, n_boot=1000) -> dict:
    ind = results["indist"]
    mc = mean_costs(ind)
    ml = strongest(mc, "CA")
    cu = strongest(mc, "CU")
    loso = sorted(k for k in results if k.startswith("loso_"))
    shifts = ["shift_temperature", "shift_vacancy"]
    lc = {k: mean_costs(results[k], REL_TARGETS) for k in loso + shifts}
    c3 = {"loso": criterion_3(np.array([lc[k][SP] for k in loso]), np.array([lc[k][ml] for k in loso]),
                              np.mean([paired_rel(results[k], SP, ml, REL_TARGETS, n_boot) for k in loso], axis=0))}
    for k in shifts:
        c3[k] = criterion_3(lc[k][SP][None, :], lc[k][ml][None, :], paired_rel(results[k], SP, ml, REL_TARGETS, n_boot))
    c3["pass"] = bool(c3["loso"]["pass"] and c3["shift_temperature"]["pass"] and c3["shift_vacancy"]["pass"])
    pair = lambda other: {"criterion_1": criterion_1(mc[SP], mc[other]), "criterion_2": criterion_2(paired_rel(ind, SP, other, None, n_boot))}
    main_pair = pair(ml)  # the slow bootstrap runs once
    return {
        "sp": SP, "ml_star": ml, "cu_star": cu, "n_seeds": len(ind), "targets": list(TARGETS), "rel_targets": list(REL_TARGETS),
        "table_indist": {name: v.tolist() for name, v in mc.items()},
        "table_loso": {name: np.mean([lc[k][name] for k in loso], axis=0).tolist() for name in mc},
        "table_shift": {k: {name: lc[k][name].tolist() for name in mc} for k in shifts},
        "criterion_1": main_pair["criterion_1"], "criterion_2": main_pair["criterion_2"], "criterion_3": c3,
        "sp_vs_cu": pair(cu),
        "ablation": {name: {"cost": mc[name].tolist(), **pair(name)} for name in ABLATION},
    }


def fmt(xs) -> str:
    return ", ".join(f"{x:.4f}" for x in xs)


def pct(xs) -> str:
    return ", ".join(f"{100 * x:+.1f}%" for x in xs)


def verdict(ok) -> str:
    return "PASS" if ok else "FAIL"


def table(rows, targets) -> list:
    lines = ["| router | " + " | ".join(f"{t:.3f}" if t < 0.1 else f"{t:.2f}" for t in targets) + " |",
             "|---|" + "---|" * len(targets)]
    for name, row in sorted(rows.items(), key=lambda kv: float(np.mean(kv[1]))):
        lines.append(f"| {name} | " + " | ".join(f"{x:.4f}" for x in row) + " |")
    return lines


def crit1_lines(c, label="Criterion 1") -> list:
    return [f"{label}: {verdict(c['pass'])}. The candidate is cheaper at {c['wins']} of {len(c['diff'])} error targets. "
            f"Cost difference (candidate minus rival, negative is better) per target: {fmt(c['diff'])}."]


def crit2_lines(c, label="Criterion 2") -> list:
    return [f"{label}: {verdict(c['pass'])}. Relative cost difference per target (negative means the candidate is cheaper), "
            f"mean: {pct(c['mean'])}; 95% interval low: {pct(c['lo'])}, high: {pct(c['hi'])}."]


def crit3_lines(c, label) -> list:
    return [f"- {label}: {verdict(c['pass'])}. Wins {c['wins']}, losses {c['losses']}. Relative difference, mean: {pct(c['mean'])}; "
            f"95% interval low: {pct(c['lo'])}, high: {pct(c['hi'])}."]


def to_markdown(report) -> str:
    sp, ml, cu = report["sp"], report["ml_star"], report["cu_star"]
    c3 = report["criterion_3"]
    out = ["# Final evaluation report", "",
           f"Candidate (SP*): {sp}. Strongest cost-aware machine learning router (ML*): {ml}. Strongest cost-unaware router: {cu}.",
           f"Seeds in the in-distribution test: {report['n_seeds']}. Tables show mean compute cost, lower is better.", "",
           "## In-distribution, cost at absolute error targets", ""]
    out += table(report["table_indist"], report["targets"])
    out += ["", "## Leave-one-system-out, cost at relative error targets (mean over held-out systems)", ""]
    out += table(report["table_loso"], report["rel_targets"])
    for k, rows in report["table_shift"].items():
        out += ["", f"## {k}, cost at relative error targets", ""] + table(rows, report["rel_targets"])
    out += ["", f"## Criteria for {sp} against {ml}", ""]
    out += crit1_lines(report["criterion_1"]) + [""] + crit2_lines(report["criterion_2"]) + [""]
    out += [f"Criterion 3: {verdict(c3['pass'])}. Overall result over leave-one-system-out and the two shift tests."]
    out += crit3_lines(c3["loso"], "Leave-one-system-out")
    out += crit3_lines(c3["shift_temperature"], "Temperature shift") + crit3_lines(c3["shift_vacancy"], "Vacancy shift")
    out += ["", f"## {sp} against the strongest cost-unaware router ({cu})", ""]
    out += crit1_lines(report["sp_vs_cu"]["criterion_1"], "Criterion 1 (vs cost-unaware)") + [""]
    out += crit2_lines(report["sp_vs_cu"]["criterion_2"], "Criterion 2 (vs cost-unaware)")
    out += ["", f"## Ablation: {sp} against each variant", ""]
    for name, v in report["ablation"].items():
        out += [f"### {name}", "", f"Mean cost at the absolute targets: {fmt(v['cost'])}.", ""]
        out += crit1_lines(v["criterion_1"], f"Criterion 1 vs {name}") + [""] + crit2_lines(v["criterion_2"], f"Criterion 2 vs {name}") + [""]
    return "\n".join(out) + "\n"


def main(argv=None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    parser.add_argument("--n-boot", type=int, default=1000)
    args = parser.parse_args(argv)
    report = evaluate(load_all(args.dir), args.n_boot)
    text = to_markdown(report)
    with open(args.out_json, "w") as f:
        json.dump(report, f, indent=2)
    with open(args.out_md, "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()

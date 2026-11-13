"""Build the eight figures (and the numeric tables behind them) from the saved results.

    python experiments/make_figures.py [--config configs/default.yaml]

Colour follows the entity (router) in every figure; text never wears a data colour; marks are thin; grid is a recessive hairline;
every figure has direct labels + a legend and a CSV twin in results/<tag>/tables/ (the 'table view').
"""
from __future__ import annotations

import argparse
import json

import joblib
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.ticker  # noqa: E402
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.lines import Line2D                   # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon   # noqa: E402

from airo_qs.config import load_config, paths        # noqa: E402

INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
# categorical slots 1-6 (validated order, light surface); neutral grays for references
COL = {"D": "#2a78d6", "C": "#eb6834", "C+": "#1baf7a", "B2": "#eda100", "D-noML": "#e87ba4", "D-RA": "#6250d6",
       "A": MUTED, "B1": "#c3c2b7", "Oracle": INK2, "C-grid": "#eb6834", "D-coarse": "#2a78d6", "RA-nogate": "#a99ee8"}
MARK = {"D": "o", "C": "s", "C+": "^", "B2": "D", "D-noML": "v", "D-RA": "P", "A": "x", "B1": "x", "Oracle": "None", "C-grid": "s", "D-coarse": "o", "RA-nogate": "X"}
LABEL = {"A": "A classical-only", "B1": "B1 naive fixed rule", "B2": "B2 naive tuned", "C": "C ML-only", "C+": "C+ ML-only, all features",
         "D": "D AIRO-QS", "D-noML": "D without ML bits", "D-RA": "D-RA resource-aware", "Oracle": "Oracle (true E_c)",
         "C-grid": "C on D's grid", "D-coarse": "D, coarse grid", "RA-nogate": "knapsack, no span-program gate", "D-vote": "D, 2-of-6 vote"}


def style():
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "font.family": "DejaVu Sans", "font.size": 8.5, "text.color": INK, "axes.labelcolor": INK2,
        "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7,
        "grid.linestyle": "-", "axes.axisbelow": True, "lines.linewidth": 1.6, "lines.solid_capstyle": "round",
        "legend.frameon": False, "axes.titlesize": 9.5, "axes.titleweight": "semibold", "axes.titlecolor": INK,
        "axes.titlelocation": "left", "savefig.dpi": 200,
    })


def line_markers(ax, x, y, key, label=None, ms=5.5, **kw):
    ax.plot(x, y, color=COL[key], marker=MARK[key], ms=ms, mfc=COL[key], mec=SURFACE, mew=1.2, label=label or LABEL[key], **kw)


def save(fig, P, name, table: pd.DataFrame | None = None):
    out = P["figures"]
    fig.savefig(out / f"{name}.png", bbox_inches="tight")
    plt.close(fig)
    if table is not None:
        (P["results"] / "tables").mkdir(exist_ok=True)
        table.to_csv(P["results"] / "tables" / f"{name}.csv", index=False)
    print("saved", name)


# ------------------------------------------------------------------------------------------------ Figure 1
def fig1_architecture(P):
    fig, ax = plt.subplots(figsize=(11.2, 5.3))
    ax.set_xlim(0, 112)
    ax.set_ylim(0, 58)
    ax.axis("off")
    ax.grid(False)

    def box(x, y, w, h, title, body, status):
        face = {"implemented": "#eef3fb", "simulated": "#e9f6f0", "theory": "#faf6ea", "baseline": "#f1f0ed"}[status]
        edge = {"implemented": COL["D"], "simulated": COL["C+"], "theory": COL["B2"], "baseline": MUTED}[status]
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", fc=face, ec=edge, lw=1.0))
        ax.text(x + w / 2, y + h - 2.0, title, ha="center", va="top", fontsize=8.6, fontweight="semibold", color=INK)
        ax.text(x + w / 2, y + h - 5.4, body, ha="center", va="top", fontsize=7.2, color=INK2, linespacing=1.35)

    def arrow(x0, y0, x1, y1, ls="-"):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=9, color=INK2, lw=1.0, linestyle=ls))

    y = 40
    box(1, y, 17, 16, "1  Structure", "crystal prototype\n+ vacancies, strain,\nthermal disorder,\nantisites\n(or user CIF/POSCAR)", "implemented")
    box(21, y, 17, 16, "2  Regions", "bond graph →\ndisjoint fragments\nof 3–6 atoms\n(partition of atoms)", "implemented")
    box(41, y, 20, 16, "3  Cheap classical pass", "geometry, one-body\ndescriptors (U/W),\nUHF mean-field run:\nenergy + spin\ncontamination", "implemented")
    box(64, y, 20, 16, "4  ML + uncertainty", "random forest:\ncalibrated P(critical),\ntree-disagreement U,\nenergy head ê", "implemented")
    box(87, y, 24, 16, "5  Span-program router", "6 threshold bits\nI P C S D U\nf = I∨P∨(C∧(S∨D∨U))\naccept ⇒ quantum", "implemented")
    for x0, x1 in ((18.4, 20.6), (38.4, 40.6), (61.4, 63.6), (84.4, 86.6)):
        arrow(x0, y + 8, x1, y + 8)

    yb = 19
    box(1, yb, 35, 14, "Resource-aware layer (optional)", "knapsack over regions: value = ê·n,\ncost = shots; limits Q_max, D_max;\nspan-program gate decides eligibility", "implemented")
    box(41, yb, 24, 14, "6a  Quantum solver", "UHF-initialised HVA/VQE\n(Qiskit circuits;\nnoiseless statevector sim;\nno hardware run)", "simulated")
    box(68, yb, 20, 14, "6b  Classical solver", "keep the UHF energy\n(cheap; the error E_c\nis missed)", "baseline")
    box(91, yb, 20, 14, "7  Combine", "sum fragment energies\n→ material energy,\nerror = Σ E_c over\nclassical regions", "implemented")
    arrow(99, y - 0.4, 53, yb + 14.5)               # router -> quantum solver
    arrow(101, y - 0.4, 78, yb + 14.5)              # router -> classical solver
    arrow(36.5, yb + 7, 40.6, yb + 7, ls=(0, (3, 2)))   # resource layer -> quantum solver (budget / eligibility)
    # both solvers feed the combine step through a lane below the boxes
    ax.plot([53, 53, 101], [yb - 0.4, 14, 14], color=INK2, lw=1.0)
    ax.plot([78, 78], [yb - 0.4, 14], color=INK2, lw=1.0)
    arrow(101, 14, 101, yb - 0.5)
    ax.text(1, 7.6, "Span-program quantum evaluation of f itself (phase estimation, black-box oracle) is simulated for 6 bits and for OR_M∘f, outside this data path.",
            fontsize=7.2, color=INK2)
    ax.text(1, 4.6, "Not done: hardware execution; efficient (poly-log) reflection about the kernel for large formulas (theory only).", fontsize=7.2, color=INK2)
    handles = [Line2D([0], [0], marker="s", ls="", mfc="#eef3fb", mec=COL["D"], ms=9, label="implemented (classical)"),
               Line2D([0], [0], marker="s", ls="", mfc="#e9f6f0", mec=COL["C+"], ms=9, label="implemented + simulated"),
               Line2D([0], [0], marker="s", ls="", mfc="#f1f0ed", mec=MUTED, ms=9, label="baseline")]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.045), ncol=3, fontsize=7.5)
    ax.set_title("AIRO-QS pipeline: structure → regions → cheap pass → ML → span-program routing → solver → combine", loc="left", pad=20)
    save(fig, P, "fig1_architecture")


# ------------------------------------------------------------------------------------------------ Figure 2
def fig2_graph(cfg, P, df):
    from airo_qs.data.dataset import fragment_layout
    from airo_qs.evaluation.protocol import build_routers, make_split
    from ase.geometry import find_mic

    cache = P["results"] / "cache" / "fig2_decisions.joblib"
    seed = cfg["seed"]
    te = df[df.split == "test"].reset_index(drop=True)
    if cache.exists():
        z_all = joblib.load(cache)
    else:
        m = joblib.load(P["results"] / "cache" / f"ml_seed{seed}.joblib")
        tr = df[df.split == "train"].reset_index(drop=True)
        va = df[df.split == "val"].reset_index(drop=True)
        STR, SV, ST = make_split(tr, *m), make_split(va, *m), make_split(te, *m)
        R = build_routers(SV, STR.signals, include_knapsack=False)
        i = R["D"].choose("eps", 0.01)
        z_all = R["D"].route(i, ST)
        joblib.dump(z_all, cache)
    te = te.assign(z=z_all, fn=(te.critical == 1) & (~z_all))
    g = te.groupby("mat_id").agg(n=("frag_id", "count"), crit=("critical", "mean"), atoms=("n_atoms_material", "first"),
                                 system=("system", "first"), proto=("prototype", "first"), base=("base_id", "first"), route=("z", "mean"),
                                 n_fn=("fn", "sum"))
    cand = g[(g.atoms >= 24) & (g.atoms <= 40) & (g.crit.between(0.25, 0.7)) & (g.route.between(0.3, 0.85)) & (g.n_fn >= 1)].sort_values("n", ascending=False)
    if cand.empty:
        cand = g[(g.atoms >= 24) & (g.atoms <= 48) & (g.crit.between(0.25, 0.7))].sort_values("n", ascending=False)
    mat = cand.index[0]
    r = g.loc[mat]
    atoms, bonds, frags = fragment_layout(cfg, int(r.base), r.system, r.proto, int(mat[-1]))
    rows = te[te.mat_id == mat].set_index("frag_id")
    pos = atoms.get_positions()
    cell = atoms.cell.array
    OBL = np.array([[1.0, 0.0, 0.38], [0.0, 1.0, 0.26]])            # oblique projection: separates atoms that lie behind one another
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    ax.grid(False)
    ax.set_aspect("equal")
    ax.axis("off")
    xy_of = {}
    for fi, members in enumerate(frags):                             # unwrap each fragment around its first atom (minimum image)
        ref = pos[members[0]]
        vec, _ = find_mic(pos[members] - ref, cell, atoms.pbc)
        for m_, q in zip(members, ref + vec):
            xy_of[m_] = OBL @ q
    from scipy.spatial import ConvexHull
    for fi, members in enumerate(frags):
        pts = np.array([xy_of[m_] for m_ in members])
        rw = rows.loc[fi]
        routed, crit = bool(rw.z), bool(rw.critical)
        fc = COL["D"] if routed else MUTED
        c0 = pts.mean(axis=0)
        grow = pts + 0.45 * (pts - c0) / (np.linalg.norm(pts - c0, axis=1, keepdims=True) + 1e-9)
        allp = np.vstack([pts, grow])
        hull = allp[ConvexHull(allp).vertices] if len(allp) >= 3 else allp
        miss = crit and not routed
        ax.add_patch(Polygon(hull, closed=True, fc=fc, alpha=0.18, ec="none", zorder=1))
        ax.add_patch(Polygon(hull, closed=True, fc="none", ec=("#e34948" if miss else INK), lw=(1.8 if crit else 0), zorder=2))
        for a, b, rr in bonds:                                       # only bonds inside this fragment (those are the bonds the solver sees)
            if a in members and b in members:
                ax.plot(*zip(xy_of[a], xy_of[b]), color=AXIS, lw=1.0, zorder=3)
    syms = np.array(atoms.get_chemical_symbols())
    uniq = sorted(set(syms))
    for m_, q in xy_of.items():
        ax.scatter(*q, s=40, color=[COL["D"], COL["C"]][uniq.index(syms[m_]) % 2] if len(uniq) <= 2 else COL["D"], ec=SURFACE, lw=1.2, zorder=4)
    allxy = np.array(list(xy_of.values()))
    pad = 1.0
    ax.set_xlim(allxy[:, 0].min() - pad, allxy[:, 0].max() + pad)
    ax.set_ylim(allxy[:, 1].min() - pad, allxy[:, 1].max() + pad)
    handles = [Line2D([0], [0], marker="s", ls="", mfc=COL["D"], mec="none", alpha=0.45, ms=11, label="routed to quantum solver"),
               Line2D([0], [0], marker="s", ls="", mfc=MUTED, mec="none", alpha=0.45, ms=11, label="kept classical"),
               Line2D([0], [0], marker="s", ls="", mfc="none", mec=INK, mew=1.6, ms=11, label="truly critical (E_c per atom > 0.07)"),
               Line2D([0], [0], marker="s", ls="", mfc="none", mec="#e34948", mew=1.6, ms=11, label="critical but missed (false negative)"),
               Line2D([0], [0], marker="o", ls="", mfc=COL["D"], mec=SURFACE, ms=6, label=f"{uniq[0]} atom"),
               Line2D([0], [0], marker="o", ls="", mfc=COL["C"], mec=SURFACE, ms=6, label=f"{uniq[-1]} atom")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=7.8)
    s = rows.z.sum()
    ax.set_title(f"Routing decisions of AIRO-QS on one held-out structure\n({mat}: {r.system}, {r.proto} cell, {int(r.atoms)} atoms, oblique projection; {int(s)} of {len(rows)} regions routed;\nvalidation-tuned operating point eps = 0.01 model-eV/atom)",
                 fontsize=8.6, loc="left")
    tab = rows.reset_index()[["mat_id", "frag_id", "n_sites", "E_c", "critical", "z"]].rename(columns={"z": "routed_to_quantum"})
    save(fig, P, "fig2_routing_graph", tab)


# ------------------------------------------------------------------------------------------------ helpers
def load_points(P):
    return pd.read_csv(P["results"] / "exp2_operating_points.csv")


def test_route_all(df):
    return float(df[df.split == "test"].quantum_cost.sum())


# ------------------------------------------------------------------------------------------------ Figure 3
def fig3_routing_accuracy(P, df):
    pts = load_points(P)
    sc = pd.read_csv(P["results"] / "exp2_scores.csv")
    routers = ["B2", "C", "C+", "D", "D-noML"]
    fig, axes = plt.subplots(1, 4, figsize=(12.6, 3.6), gridspec_kw={"width_ratios": [1, 1, 1, 1.5]})
    e = pts[(pts["mode"] == "eps") & (np.isclose(pts.value, 0.010))]
    rows = []
    for ax, (met, ttl) in zip(axes[:2], (("fnr", "FNR (lower is better)"), ("precision", "Precision"))):
        for j, r in enumerate(routers[::-1]):
            v = e[e.router == r][met]
            ax.errorbar(v.mean(), j, xerr=v.std(), fmt=MARK[r], color=COL[r], ms=6.5, mec=SURFACE, mew=1.2, elinewidth=1.2, capsize=0)
            ax.text(v.mean(), j + 0.28, f"{v.mean():.3f}", ha="center", fontsize=7.2, color=INK2)
            rows.append({"metric": met, "router": r, "mean": v.mean(), "sd": v.std()})
        ax.set_yticks(range(len(routers)))
        ax.set_yticklabels([LABEL[r] for r in routers[::-1]] if ax is axes[0] else [""] * len(routers), color=INK2)
        ax.set_title(ttl, fontsize=8.6)
        ax.grid(axis="y", visible=False)
        ax.set_ylim(-0.6, len(routers) - 0.3)
    ax = axes[2]
    for j, r in enumerate(routers[::-1]):
        v = e[e.router == r]["accuracy"]
        ax.errorbar(v.mean(), j, xerr=v.std(), fmt=MARK[r], color=COL[r], ms=6.5, mec=SURFACE, mew=1.2, elinewidth=1.2)
        ax.text(v.mean(), j + 0.28, f"{v.mean():.3f}", ha="center", fontsize=7.2, color=INK2)
        rows.append({"metric": "accuracy", "router": r, "mean": v.mean(), "sd": v.std()})
    ax.set_yticks(range(len(routers)))
    ax.set_yticklabels([""] * len(routers))
    ax.set_title("Accuracy", fontsize=8.6)
    ax.grid(axis="y", visible=False)
    ax.set_ylim(-0.6, len(routers) - 0.3)
    ax = axes[3]
    b = pts[pts["mode"] == "budget"]
    ends = []
    for r in routers:
        g = b[b.router == r].groupby("value").fnr.mean()
        line_markers(ax, g.index * 100, g.values, r)
        rows += [{"metric": f"fnr_at_budget_{k}", "router": r, "mean": v, "sd": np.nan} for k, v in g.items()]
        ends.append((r, g.index[-1] * 100, g.values[-1]))
    ends.sort(key=lambda t: t[2])                                    # direct labels with a minimum vertical spacing (no collisions)
    ypos, gap = [], 0.04
    for _, _, y in ends:
        ypos.append(y if not ypos else max(y, ypos[-1] + gap))
    for (r, x, y), yp in zip(ends, ypos):
        ax.annotate(r, (x, y), xytext=(x + 1.2, yp), textcoords="data", fontsize=7.2, color=INK2, va="center",
                    arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.6) if abs(yp - y) > 0.01 else None)
    ax.set_xlabel("quantum budget (% of cost of routing everything)")
    ax.set_ylabel("FNR on test data")
    ax.set_title("FNR at equal quantum budget", fontsize=8.6)
    ax.set_xlim(12, 58)
    ax.legend(loc="upper right", fontsize=7.2)
    fig.suptitle("Routing accuracy on test data: classification metrics at target error 0.01 model-eV/atom (left) and false-negative rate at equal quantum budget (right); mean of 5 seeds",
                 x=0.01, ha="left", fontsize=9.3, y=1.03, fontweight="semibold")
    # (c) AUROC of indicators as an inset table on the first panel's right is dropped; shown in a table
    save(fig, P, "fig3_routing_accuracy", pd.DataFrame(rows))
    a = sc[~sc.score.str.contains("ECE|Brier|predicts")].groupby("score").auroc.mean().sort_values()
    fig, ax = plt.subplots(figsize=(5.4, 2.8))
    ax.barh(a.index, a.values, height=0.5, color=MUTED, ec="none")
    for i, v in enumerate(a.values):
        ax.text(v + 0.008, i, f"{v:.3f}", va="center", fontsize=7.6, color=INK2)
    ax.axvline(0.5, color=AXIS, lw=0.8)
    ax.set_xlim(0.45, 1.02)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("AUROC for 'critical' on test data (0.5 = chance)")
    ax.set_title("Ranking power of each routing indicator on its own")
    save(fig, P, "fig3b_indicator_auroc", a.reset_index())


# ------------------------------------------------------------------------------------------------ Figure 4
def fig4_resources(P, df):
    pts = load_points(P)
    rall = test_route_all(df)
    te = df[df.split == "test"]
    all_q, all_cx = te.q.sum(), te.n_cx.sum() if "n_cx" in te else np.nan
    routers = ["B1", "B2", "C", "C+", "D", "D-RA"]
    mets = [("fraction_routed", "Regions sent to quantum\n(% of all regions)", 100),
            ("qubits_total", "Qubits allocated\n(% of routing everything)", 100 / all_q),
            ("cx_total", "Two-qubit gates, modelled\n(% of routing everything)", 100 / all_cx),
            ("cost", "Circuit executions, modelled\n(% of routing everything)", 100 / rall)]
    fig, axes = plt.subplots(1, 4, figsize=(13.6, 3.6), sharey=True)
    rows = []
    for ax, (m, ttl, k) in zip(axes, mets):
        for j, r in enumerate(routers[::-1]):
            for eps, alpha, dy in ((0.01, 1.0, 0.16), (0.02, 0.45, -0.16)):
                e = pts[(pts.router == r) & (((pts["mode"] == "eps") & np.isclose(pts.value, eps)) | ((pts["mode"] == "fixed") & (r == "B1")))]
                if m not in e or e[m].isna().all():
                    continue
                v = e[m] * k
                ax.barh(j + dy, v.mean(), height=0.28, color=COL[r], alpha=alpha, ec="none")
                if eps == 0.01:
                    ax.text(v.mean() + 1.2, j + dy, f"{v.mean():.0f}", va="center", fontsize=7, color=INK2)
                rows.append({"metric": m, "router": r, "eps": (np.nan if r == "B1" else eps), "mean_pct": v.mean(), "sd_pct": v.std()})
        ax.set_title(ttl, fontsize=8.1)
        ax.set_xlim(0, 112)
        ax.grid(axis="y", visible=False)
    axes[0].set_yticks(range(len(routers)))
    axes[0].set_yticklabels([LABEL[r] for r in routers[::-1]], color=INK2)
    h = [Line2D([0], [0], color=INK2, lw=6, alpha=1.0, label="target error 0.01 model-eV/atom"),
         Line2D([0], [0], color=INK2, lw=6, alpha=0.45, label="target error 0.02 (looser)")]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, -0.07), ncol=2, fontsize=7.8)
    fig.suptitle("Quantum-resource usage on test data when each router must keep the simulation error below its target (mean of 5 seeds; B1 has no target)",
                 x=0.01, ha="left", fontsize=9.3, y=1.04, fontweight="semibold")
    save(fig, P, "fig4_quantum_resources", pd.DataFrame(rows))


# ------------------------------------------------------------------------------------------------ Figure 5
def fig5_error_vs_resource(P, df):
    pts = load_points(P)
    rall = test_route_all(df)
    fig, ax = plt.subplots(figsize=(7.4, 4.9))
    rows = []
    order = ["B2", "C", "C+", "D", "D-RA", "Oracle"]
    for r in order:
        g = pts[(pts.router == r) & (pts["mode"] == "eps")].groupby("value").agg(err=("error", "mean"), cost=("cost", "mean"), err_sd=("error", "std"), cost_sd=("cost", "std"))
        g = g.sort_values("cost")
        x, y = g.cost.values / rall, g.err.values
        if r == "Oracle":
            ax.plot(x, y, color=INK2, lw=1.0, ls=(0, (1, 2)), label=LABEL[r])
        else:
            line_markers(ax, x, y, r, ms=4.8, lw=1.6)
        rows += [{"router": r, "eps": k, "cost_frac": c / rall, "error": e} for k, c, e in zip(g.index, g.cost, g.err)]
    for r in ("A", "B1"):
        e = pts[pts.router == r]
        x, y = e.cost.mean() / rall, e.error.mean()
        ax.scatter([x], [y], marker="x", s=46, color=INK2, lw=1.6, zorder=5)
        ax.annotate(LABEL[r], (x, y), xytext=(7, 4), textcoords="offset points", fontsize=7.6, color=INK2)
        rows.append({"router": r, "eps": np.nan, "cost_frac": x, "error": y})
    ax.set_xlabel("quantum cost, fraction of the cost of routing every region (test data, mean of 5 seeds)")
    ax.set_ylabel("simulation error, model-eV per atom")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.002, 0.058)
    ax.legend(loc="upper right", fontsize=7.6)
    ax.set_title("Simulation error versus quantum cost on held-out test data (mean of 5 seeds; each marker is one validation-tuned target error);\nthe dotted line is an unattainable oracle that knows each region's true correlation energy", fontsize=8.8)
    save(fig, P, "fig5_error_vs_resource", pd.DataFrame(rows))


# ------------------------------------------------------------------------------------------------ Figure 6
def fig6_ablation(P):
    d = json.loads((P["results"] / "exp4_bootstrap.json").read_text())
    cm = d["cost_at_matched_error"]
    routers = ["B2", "C", "D-noML", "D"]
    targets = d["targets"]
    fig, axes = plt.subplots(1, 4, figsize=(12.4, 3.2), sharey=True)
    rows = []
    for ax, t in zip(axes, targets):
        for j, r in enumerate(routers[::-1]):
            m = cm[r][str(t)]
            ax.plot(m["ci"], [j, j], color=COL[r], lw=2.0, solid_capstyle="round")
            ax.plot([m["mean"]], [j], marker=MARK[r], ms=7, color=COL[r], mec=SURFACE, mew=1.3)
            ax.text(m["mean"], j + 0.3, f"{m['mean']:.3f}", ha="center", fontsize=7.2, color=INK2)
            rows.append({"target_error": t, "router": r, "cost_frac": m["mean"], "ci_lo": m["ci"][0], "ci_hi": m["ci"][1]})
        ax.set_title(f"target error {t} model-eV/atom", fontsize=8.4)
        ax.set_xlabel("quantum cost (fraction of routing all)")
        ax.grid(axis="y", visible=False)
        ax.set_ylim(-0.6, len(routers) - 0.2)
    axes[0].set_yticks(range(len(routers)))
    axes[0].set_yticklabels(["B2  physics descriptor only", "C   + ML", "D-noML  + span program, no ML", "D   + ML + span program"][::-1][::-1][::-1][::-1], color=INK2)
    axes[0].set_yticklabels(["D   ML + span program", "D-noML   span program, no ML", "C   ML only", "B2   physics only (tuned)"], color=INK2)
    fig.suptitle("Ablation: quantum cost at matched test error (95% bootstrap CI over base structures). Classical-only costs nothing but leaves the error at 0.054 model-eV/atom",
                 x=0.01, ha="left", fontsize=9.0, y=1.12, fontweight="semibold")
    save(fig, P, "fig6_ablation", pd.DataFrame(rows))


# ------------------------------------------------------------------------------------------------ Figure 7
def fig7_generalisation(P):
    lo = pd.read_csv(P["results"] / "exp5_loso.csv") if (P["results"] / "exp5_loso.csv").exists() else None
    sh = pd.read_csv(P["results"] / "exp5_shift.csv") if (P["results"] / "exp5_shift.csv").exists() else None
    if lo is None and sh is None:
        return
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.4), gridspec_kw={"width_ratios": [1.25, 1]})
    rows = []
    ax = axes[0]
    if lo is not None:
        rt = 0.2
        p = lo[np.isclose(lo.rel_target, rt)].assign(system=lambda d: d.setting.str.split(":").str[1]).pivot(index="system", columns="router", values="cost_frac")
        rel = pd.DataFrame({k: (p["D"] - p[k]) / p[k] * 100 for k in ("C", "C+", "B2")})
        rel = rel.sort_values("C")
        for j, s in enumerate(rel.index):
            for k, dy in (("C", -0.2), ("C+", 0.0), ("B2", 0.2)):
                ax.plot([rel.loc[s, k]], [j + dy], marker=MARK[k], ms=5.6, color=COL[k], mec=SURFACE, mew=1.0, ls="")
            rows += [{"system": s, "vs": k, "rel_cost_diff_pct": rel.loc[s, k]} for k in ("C", "C+", "B2")]
        ax.axvline(0, color=INK2, lw=0.9)
        ax.set_yticks(range(len(rel)))
        ax.set_yticklabels(rel.index, color=INK2)
        ax.set_xlabel("AIRO-QS cost relative to the other router, % (left of 0 = AIRO-QS cheaper)")
        ax.set_title("Leave-one-chemical-system-out: cost at 20% of the all-classical error\n(each marker: the system is absent from training and validation)", fontsize=8.4)
        ax.grid(axis="y", visible=False)
        h = [Line2D([0], [0], marker=MARK[k], ls="", color=COL[k], mec=SURFACE, ms=6, label=f"vs {LABEL[k]}") for k in ("C", "C+", "B2")]
        ax.legend(handles=h, loc="upper left", fontsize=7.4)
    ax = axes[1]
    if sh is not None:
        rt = 0.2
        routers = ["B2", "C", "C+", "D", "D-noML"]
        names = {"temperature": "temperature", "vacancy": "vacancy density"}
        pos = 0
        ticks, labs = [], []
        for nm in ("temperature", "vacancy"):
            for kind, a in (("indist", 0.45), ("shift", 1.0)):
                g = sh[(sh.setting == f"{kind}:{nm}") & np.isclose(sh.rel_target, rt)].set_index("router").cost_frac
                for i, r in enumerate(routers):
                    ax.bar(pos + i * 0.14, g[r], width=0.11, color=COL[r], alpha=a, ec="none")
                    rows.append({"setting": f"{kind}:{nm}", "router": r, "cost_frac": g[r]})
                ticks.append(pos + 0.28)
                labs.append(f"{'temp.' if nm == 'temperature' else 'vacancy'}\n{'seen' if kind == 'indist' else 'unseen'}")
                pos += 1.0
            pos += 0.3
        ax.set_xticks(ticks)
        ax.set_xticklabels(labs, fontsize=7.4)
        ax.set_ylabel("quantum cost (fraction of routing all)")
        ax.set_title("Condition shift: trained on low temperature / vacancy density\n(pale bars = test rows from the training condition, solid = unseen high)", fontsize=8.4)
        ax.grid(axis="x", visible=False)
        h = [Line2D([0], [0], color=COL[r], lw=6, label=LABEL[r]) for r in routers]
        ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.18), fontsize=7.2, ncol=3)
    ax.set_ylim(0, 0.8)
    fig.suptitle("Generalisation to unseen chemistry and conditions (cost needed to reach a target error; lower is better)", x=0.01, ha="left", fontsize=9.3, y=1.0, fontweight="semibold")
    save(fig, P, "fig7_generalisation", pd.DataFrame(rows))


# ------------------------------------------------------------------------------------------------ Figure 8
def fig8_hardware(P, df):
    hw = pd.read_csv(P["results"] / "exp6_hardware.csv") if (P["results"] / "exp6_hardware.csv").exists() else None
    qn = pd.read_csv(P["results"] / "exp6_quantum_noise.csv") if (P["results"] / "exp6_quantum_noise.csv").exists() else None
    be = json.loads((P["results"] / "exp6_break_even.json").read_text()) if (P["results"] / "exp6_break_even.json").exists() else None
    fig, axes = plt.subplots(1, 3, figsize=(14.6, 4.3), gridspec_kw={"wspace": 0.3})
    rows = []
    if hw is not None:
        ax = axes[0]
        b = hw[(hw["mode"] == "budget") & np.isclose(hw.value, 0.35)]
        settings = ["none"] + [s for s in b.setting.unique() if s.startswith("Q<=") and "&" not in s]
        for r in ["C", "C+", "D", "D-RA"]:
            g = b[b.router == r].set_index("setting").reindex(settings)
            line_markers(ax, range(len(settings)), g.error.values, r, ms=5.2)
            rows += [{"panel": "qubit_limit", "router": r, "setting": s, "error": e} for s, e in zip(settings, g.error.values)]
        u = b[b.router == "D"].set_index("setting").reindex(settings).unremovable_error.values
        ax.plot(range(len(settings)), u, color=INK2, lw=1.0, ls=(0, (1, 2)), label="error that cannot be fixed with these qubits")
        ax.set_xticks(range(len(settings)))
        ax.set_xticklabels(["no limit"] + [s.replace("Q<=", "≤ ") + " qubits" for s in settings[1:]], fontsize=7.4)
        ax.set_ylabel("simulation error, model-eV/atom")
        ax.set_title("Qubit limit\n(budget fixed at 35% of the unconstrained cost)", fontsize=8.5)
        ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, columnspacing=1.0)
    if qn is not None and be is not None:
        ax = axes[1]
        for r in ("C", "D"):
            g = qn[qn.router == r].sort_values("p2q")
            x = np.where(g.p2q.values == 0, 3e-7, g.p2q.values)
            line_markers(ax, x, g.error.values, r, ms=5.2)
            rows += [{"panel": "gate_noise", "router": r, "p2q": p, "error": e} for p, e in zip(g.p2q, g.error)]
        base = qn[qn.router == "D"].error_if_noiseless_exact.iloc[0]
        ax.axhline(df[df.split == 'test'].E_c.sum() / df[df.split == 'test'].n_sites.sum(), color=MUTED, lw=1.0)
        ax.text(3.3e-7, df[df.split == 'test'].E_c.sum() / df[df.split == 'test'].n_sites.sum() * 0.93, "all-classical error", fontsize=7.2, color=INK2, va="top")
        ax.axhline(base, color=AXIS, lw=0.9)
        ax.text(3.3e-7, base * 1.12, "exact (noise-free, infinite-depth) quantum solver", fontsize=7.2, color=INK2, va="bottom")
        ax.set_xscale("log")
        ax.set_xlabel("two-qubit gate error p\n(global depolarising model; leftmost point = noiseless)")
        ax.set_ylabel("test simulation error, model-eV/atom")
        ax.set_title("Noisy finite-depth quantum solver\n(L = 3 layers, recovers 47% of E_c when noiseless)", fontsize=8.5)
        ax.legend(fontsize=7.4, loc="upper left")
        ax = axes[2]
        pstar = be.get("break_even_p2q_critical_regions_quantiles", {})
        qs = [float(k) for k in pstar]
        vals = [pstar[k] for k in pstar]
        ax.plot(vals, [q * 100 for q in qs], color=COL["D"], marker="o", ms=5.5, mec=SURFACE, mew=1.2)
        for q, v in zip(qs, vals):
            ax.annotate(f"{v:.1e}", (v, q * 100), xytext=(5, -9), textcoords="offset points", fontsize=7.0, color=INK2)
        ax.set_xscale("log")
        ax.set_xlim(2.5e-5, 1.8e-3)
        ax.set_xticks([5e-5, 1e-4, 2e-4, 5e-4, 1e-3])
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0e}".replace("e-0", "e-")))
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlabel("break-even two-qubit error p*\n(below it the noisy quantum answer beats UHF)")
        ax.set_ylabel("percentile of critical regions")
        ax.set_title("How clean must the device be?\n(critical regions, 5th to 95th percentile)", fontsize=8.5)
        rows += [{"panel": "break_even", "percentile": q * 100, "p_star": v} for q, v in zip(qs, vals)]
    fig.suptitle("Hardware sensitivity (assumption-based models; no hardware run)", x=0.01, ha="left", fontsize=9.3, y=1.02, fontweight="semibold")
    save(fig, P, "fig8_hardware_sensitivity", pd.DataFrame(rows))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--only", default="1,2,3,4,5,6,7,8")
    a = ap.parse_args()
    cfg = load_config(a.config)
    P = paths(cfg)
    style()
    import json as _j
    from airo_qs.data.dataset import load_dataset
    from airo_qs.quantum.hw_model import attach_hw_columns
    df = load_dataset(P["dataset"])
    df = attach_hw_columns(df, _j.loads((P["results"] / "hw_fit.json").read_text()), cfg["quantum_cost"]["hva_layers"])
    todo = set(a.only.split(","))
    if "1" in todo:
        fig1_architecture(P)
    if "2" in todo:
        fig2_graph(cfg, P, df)
    if "3" in todo:
        fig3_routing_accuracy(P, df)
    if "4" in todo:
        fig4_resources(P, df)
    if "5" in todo:
        fig5_error_vs_resource(P, df)
    if "6" in todo:
        fig6_ablation(P)
    if "7" in todo:
        fig7_generalisation(P)
    if "8" in todo:
        fig8_hardware(P, df)


if __name__ == "__main__":
    main()

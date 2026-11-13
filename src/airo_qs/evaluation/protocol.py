"""Experiment protocol shared by all experiments.

Rules that keep the comparison fair (and leakage-free):

1. ML models are fitted on TRAIN rows only (isotonic calibration uses train out-of-bag predictions).
2. EVERY router (naive, ML-only, AIRO-QS, ...) is tuned on VALIDATION rows only, with the same objective:
      - "eps mode":    cheapest operating point whose validation simulation error is <= eps
      - "budget mode": lowest-error operating point whose validation quantum cost is <= B
3. TEST rows are used once, to evaluate the frozen operating points.
4. Boolean-router thresholds are found by exhaustive search over a quantile grid, i.e. the true validation optimum
   for that grid, so no router is handicapped by a weak optimiser.

Units: error = missed correlation energy per atom (model-eV / atom): sum of E_c over regions left to the cheap solver,
divided by the total number of atoms.  Cost = modelled quantum cost (circuit executions, see ``quantum_cost_columns``).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..features.descriptors import ONE_BODY_FEATURES, STRUCT_FEATURES, UHF_FEATURES
from ..models.ml import CriticalityModel
from ..routing.routers import (
    SIGNALS, BooleanRouter, candidate_levels, enumerate_boolean_router, fixed_rule_naive, make_signals,
)
from ..routing.resource_aware import solve_knapsack
from ..span_program import (
    boolean_f_array, boolean_f_noml_array, routing_span_program, routing_span_program_noml, threshold_span_program,
    threshold_truth_table, all_inputs,
)

FEATS_STRUCT = STRUCT_FEATURES + ONE_BODY_FEATURES            # everything available BEFORE any solver is run
FEATS_ALL = FEATS_STRUCT + UHF_FEATURES                       # plus the output of the cheap UHF solver


# ------------------------------------------------------------------------------------------------ data containers
@dataclass
class Split:
    """One data split with everything a router can look at."""
    df: pd.DataFrame
    ml_s: pd.DataFrame                    # ML trained on structural features only  (p, u, e_hat)
    ml_a: pd.DataFrame                    # ML trained on all features incl. UHF output
    signals: pd.DataFrame                 # I, P, C, S, D, U continuous indicators (P, U from ml_s)
    feasible: np.ndarray                  # hardware feasibility (q <= Q_max and depth <= D_max)
    err_w: np.ndarray = field(init=False)
    cost_w: np.ndarray = field(init=False)

    def __post_init__(self):
        n_atoms = float(self.df["n_sites"].sum())
        self.err_w = self.df["E_c"].to_numpy() / n_atoms          # error contribution (per atom) of leaving region i classical
        self.cost_w = self.df["quantum_cost"].to_numpy(dtype=float)

    @property
    def n_atoms(self) -> float:
        return float(self.df["n_sites"].sum())


def fit_ml(train: pd.DataFrame, cfg: dict, seed: int, n_jobs: int = 1):
    ml = cfg["ml"]
    m_s = CriticalityModel(FEATS_STRUCT, ml["n_estimators"], ml["min_samples_leaf"], seed=seed, n_jobs=n_jobs).fit(train)
    m_a = CriticalityModel(FEATS_ALL, ml["n_estimators"], ml["min_samples_leaf"], seed=seed + 5000, n_jobs=n_jobs).fit(train)
    return m_s, m_a


def make_split(df: pd.DataFrame, m_s: CriticalityModel, m_a: CriticalityModel, feasible: np.ndarray | None = None) -> Split:
    ml_s, ml_a = m_s.predict(df), m_a.predict(df)
    sig = make_signals(df, ml_s)
    if feasible is None:
        feasible = np.ones(len(df), dtype=bool)
    return Split(df=df, ml_s=ml_s, ml_a=ml_a, signals=sig, feasible=np.asarray(feasible, bool))


# ------------------------------------------------------------------------------------------------ evaluation
def evaluate(split: Split, z: np.ndarray, cost_col: str = "quantum_cost") -> dict:
    """Metrics of one routing decision z (bool per region) on one split."""
    from .metrics import classification_metrics

    z = np.asarray(z, bool)
    df = split.df
    out = classification_metrics(df["critical"].to_numpy(), z)
    out["error"] = float(df.loc[~z, "E_c"].sum() / split.n_atoms)
    out["cost"] = float(df.loc[z, cost_col].sum())
    out["qubits_total"] = int(df.loc[z, "q"].sum())
    out["qubits_max"] = int(df.loc[z, "q"].max()) if z.any() else 0
    out["qubits_mean"] = float(df.loc[z, "q"].mean()) if z.any() else 0.0
    if "n_cx" in df:                                             # modelled circuit size of the routed regions (see hw_model.py)
        out["cx_total"] = float(df.loc[z, "n_cx"].sum())
        out["depth_max"] = float(df.loc[z, "depth"].max()) if z.any() else 0.0
        out["depth_mean"] = float(df.loc[z, "depth"].mean()) if z.any() else 0.0
    return out


def bootstrap_curves(split: Split, Z: np.ndarray, W: np.ndarray):
    """Bootstrap replicates of (error, cost, FNR, fraction routed) for a stack of decisions.

    Z (K, N) bool, W (B, N) bootstrap multiplicities (cluster bootstrap over base structures).
    Returns four (B, K) arrays.
    """
    df = split.df
    Zf = Z.astype(np.float64).T                                           # (N, K)
    Wf = W.astype(np.float64)
    E = df["E_c"].to_numpy(float)[:, None]
    n_at = df["n_sites"].to_numpy(float)
    c = df["quantum_cost"].to_numpy(float)[:, None]
    y = df["critical"].to_numpy(float)[:, None]
    atoms = Wf @ n_at                                                     # (B,)
    err = (Wf @ (E * (1 - Zf))) / atoms[:, None]
    cost = Wf @ (c * Zf)
    crit = Wf @ y                                                         # (B, 1)
    tp = Wf @ (y * Zf)
    fnr = 1.0 - tp / np.maximum(crit, 1e-12)
    frac = (Wf @ Zf) / Wf.sum(axis=1, keepdims=True)
    return err, cost, fnr, frac


def interp_cost_at_error(err: np.ndarray, cost: np.ndarray, target: float) -> float:
    """Cost of a router at a target error, by linear interpolation along its (error, cost) frontier.
    NaN if the target lies outside the range the router can reach."""
    o = np.argsort(err)
    e, c = err[o], cost[o]
    # frontier: keep points where cost strictly decreases as error increases (lower envelope)
    keep = [0]
    for i in range(1, len(e)):
        if c[i] < c[keep[-1]]:
            keep.append(i)
    e, c = e[keep], c[keep]
    if target < e[0] or target > e[-1]:
        return float("nan")
    return float(np.interp(target, e, c))


# ------------------------------------------------------------------------------------------------ candidates
def score_curve(score: np.ndarray, err_w: np.ndarray, cost_w: np.ndarray, feasible: np.ndarray):
    """All 'route the top-k by score' operating points: (err, cost, threshold) arrays."""
    s = np.where(feasible, np.asarray(score, float), -np.inf)
    order = np.argsort(-s, kind="stable")
    ss = s[order]
    fixed = np.concatenate([[0.0], np.cumsum(err_w[order])])
    cost = np.concatenate([[0.0], np.cumsum(cost_w[order])])
    err = err_w.sum() - fixed
    N = len(ss)
    k = np.arange(N + 1)
    valid = np.ones(N + 1, bool)
    valid[1:] = np.isfinite(ss)                                             # never route infeasible regions
    valid[1:N] &= ss[:-1] > ss[1:]                                          # cut only between distinct scores
    thr = np.concatenate([[np.inf], ss])
    return err[valid], cost[valid], thr[valid]


def select(err: np.ndarray, cost: np.ndarray, mode: str, value: float) -> int:
    """eps mode: cheapest point with err <= value (else lowest err).  budget mode: lowest err with cost <= value."""
    if mode == "eps":
        ok = np.flatnonzero(err <= value + 1e-15)
        if ok.size == 0:
            return int(np.argmin(err))
        return int(ok[np.lexsort((err[ok], cost[ok]))[0]])
    ok = np.flatnonzero(cost <= value + 1e-9)
    if ok.size == 0:
        return int(np.argmin(cost))
    return int(ok[np.lexsort((cost[ok], err[ok]))[0]])


class Router:
    """A router = a set of validation operating points + a rule that turns a chosen point into decisions on any split."""
    name: str
    kind: str

    def fit(self, val: Split):
        raise NotImplementedError

    def choose(self, mode: str, value: float) -> int:
        return select(self.err, self.cost, mode, value)

    def route(self, idx: int, split: Split) -> np.ndarray:
        raise NotImplementedError


class ZeroRouter(Router):
    name, kind = "A classical-only", "zero"

    def fit(self, val):
        self.err, self.cost = np.array([val.err_w.sum()]), np.array([0.0])
        return self

    def route(self, idx, split):
        return np.zeros(len(split.df), bool)


class FixedRuleRouter(Router):
    """B (fixed): the practitioner rule of thumb from ``fixed_rule_naive`` -- one operating point, no tuning."""
    name, kind = "B1 naive fixed rule", "fixed"

    def fit(self, val):
        z = fixed_rule_naive(val.df) & val.feasible
        self.err = np.array([val.err_w[~z].sum()])
        self.cost = np.array([val.cost_w[z].sum()])
        return self

    def route(self, idx, split):
        return fixed_rule_naive(split.df) & split.feasible


class ScoreRouter(Router):
    """One threshold on one continuous score (ML probability, or one physical descriptor)."""
    kind = "score"

    def __init__(self, name: str, score_fn):
        self.name, self.score_fn = name, score_fn

    def fit(self, val):
        self.err, self.cost, self.thr = score_curve(self.score_fn(val), val.err_w, val.cost_w, val.feasible)
        return self

    def route(self, idx, split):
        return (self.score_fn(split) >= self.thr[idx]) & split.feasible


class BestSingleDescriptorRouter(Router):
    """B2 (naive tuned): the best single physical descriptor and threshold, chosen on validation data."""
    name, kind = "B2 naive tuned (best single descriptor)", "score"
    DESCRIPTORS = ("corr_index", "spin_contamination", "strain_absmax", "U_over_W")

    def fit(self, val):
        self.curves = {}
        for d in self.DESCRIPTORS:
            self.curves[d] = score_curve(val.df[d].to_numpy(), val.err_w, val.cost_w, val.feasible)
        self.err = self.cost = None
        return self

    def choose(self, mode, value):
        """Best (descriptor, threshold) pair on validation data under the same eps / budget rule as every other router."""
        best = None
        for d, (e, c, t) in self.curves.items():
            i = select(e, c, mode, value)
            if mode == "eps":
                key = (e[i] > value + 1e-15, c[i] if e[i] <= value + 1e-15 else e[i])
            else:
                key = (c[i] > value + 1e-9, e[i] if c[i] <= value + 1e-9 else c[i])
            if best is None or key < best[0]:
                best = (key, d, i)
        return (best[1], best[2])

    def route(self, idx, split):
        d, i = idx
        return (split.df[d].to_numpy() >= self.curves[d][2][i]) & split.feasible


class BooleanFunctionRouter(Router):
    """D family: six threshold bits fed to a Boolean function f (a truth table, itself the decision of a span program)."""
    kind = "bool"

    def __init__(self, name: str, table: np.ndarray, active, quantiles=(0.5, 0.65, 0.78, 0.88, 0.94, 0.98), per_signal=None):
        self.name, self.table, self.active, self.quantiles = name, np.asarray(table, bool), tuple(active), quantiles
        self.per_signal = per_signal

    def fit(self, val, train_signals: pd.DataFrame):
        levels = candidate_levels(train_signals, self.active, self.quantiles, per_signal=self.per_signal)
        self.br = BooleanRouter(self.name, self.table, self.active, levels)
        self.combos, self.err, self.cost = enumerate_boolean_router(self.br, val.signals, val.err_w, val.cost_w, feasible=val.feasible)
        return self

    def route(self, idx, split):
        th = {n: float(self.combos[idx, k]) for k, n in enumerate(self.br.active)}
        return self.br.route_with(split.signals, th) & split.feasible


class KnapsackRouter(Router):
    """AIRO-QS resource-aware: span-program gate  +  0-1 knapsack on predicted correlation energy per unit cost."""
    kind = "knapsack"

    def __init__(self, name: str, gate_router, gate_eps: float, n_budgets: int = 48):
        """``gate_router=None``: no span-program gate (every feasible region is a candidate)."""
        self.name, self.gate, self.gate_eps, self.n_budgets = name, gate_router, gate_eps, n_budgets

    def _gate(self, split):
        if self.gate is None:
            return np.ones(len(split.df), bool)
        i = self.gate.choose("eps", self.gate_eps)
        return self.gate.route(i, split)

    def _solve(self, split, budget_per_atom):
        gate = self._gate(split)
        v = split.ml_s["e_hat"].to_numpy() * split.df["n_sites"].to_numpy()       # predicted correlation energy of region (model-eV)
        return solve_knapsack(v, split.cost_w, budget_per_atom * split.n_atoms, gate & split.feasible)

    def fit(self, val):
        full = val.cost_w[self._gate(val) & val.feasible].sum() / val.n_atoms
        self.budgets = np.concatenate([[0.0], np.geomspace(full * 0.01, full, self.n_budgets)])
        errs, costs = [], []
        for b in self.budgets:
            z = self._solve(val, b)
            errs.append(val.err_w[~z].sum())
            costs.append(val.cost_w[z].sum())
        self.err, self.cost = np.array(errs), np.array(costs)
        return self

    def route(self, idx, split):
        return self._solve(split, self.budgets[idx])


class OracleRouter(Router):
    """Reference lower bound (NOT realisable): ranks regions by their TRUE correlation energy per unit cost."""
    name, kind = "Oracle (true E_c / cost)", "oracle"

    def fit(self, val):
        self.err, self.cost, self.thr = score_curve(val.df["E_c"].to_numpy() / val.cost_w, val.err_w, val.cost_w, val.feasible)
        return self

    def route(self, idx, split):
        return (split.df["E_c"].to_numpy() / split.cost_w >= self.thr[idx]) & split.feasible


# ------------------------------------------------------------------------------------------------ router suite
def truth_tables() -> dict:
    X = all_inputs(6)
    full = boolean_f_array(X)
    sp_full = np.array([routing_span_program().accepts(x) for x in X], bool)
    noml = boolean_f_noml_array(X)
    sp_noml = np.array([routing_span_program_noml().accepts(x) for x in X], bool)
    thr2 = threshold_truth_table(6, 2)
    sp_thr2 = np.array([threshold_span_program(6, 2).accepts(x) for x in X], bool)
    return {"full": (full, sp_full), "noml": (noml, sp_noml), "vote2": (thr2, sp_thr2)}


# Finer threshold grid for the ML probability bit.  Added AFTER the first full run showed that the coarse 6-level grid
# handicapped D against a router with a continuous threshold (see report, "post-hoc grid refinement").
FINE_P = tuple(np.round(np.concatenate([np.linspace(0.30, 0.90, 13), np.linspace(0.92, 0.99, 8)]), 4))


def build_routers(val: Split, train_signals: pd.DataFrame, include_knapsack: bool = True, gate_eps: float = 0.004) -> dict:
    """Fit every router on validation data.  D-family tables are those *computed by span-program acceptance*."""
    tt = truth_tables()
    R = {}
    R["A"] = ZeroRouter().fit(val)
    R["B1"] = FixedRuleRouter().fit(val)
    R["B2"] = BestSingleDescriptorRouter().fit(val)
    R["C"] = ScoreRouter("C ML-only (structure features)", lambda s: s.ml_s["p"].to_numpy()).fit(val)
    R["C+"] = ScoreRouter("C+ ML-only (all features incl. UHF)", lambda s: s.ml_a["p"].to_numpy()).fit(val)
    fine = {"P": FINE_P}
    p_only = np.array([(k >> SIGNALS.index("P")) & 1 for k in range(64)], bool)
    R["C-grid"] = BooleanFunctionRouter("C on the same P grid as D", p_only, ("P",), per_signal=fine).fit(val, train_signals)
    R["D"] = BooleanFunctionRouter("D AIRO-QS (span program, 6 bits)", tt["full"][1], SIGNALS, per_signal=fine).fit(val, train_signals)
    R["D-coarse"] = BooleanFunctionRouter("D, coarse 6-level grid for every bit", tt["full"][1], SIGNALS).fit(val, train_signals)
    R["D-noML"] = BooleanFunctionRouter("D without ML bits  (I, C, S, D)", tt["noml"][1], ("I", "C", "S", "D")).fit(val, train_signals)
    R["D-vote"] = BooleanFunctionRouter("D with 2-of-6 vote function", tt["vote2"][1], SIGNALS, per_signal=fine).fit(val, train_signals)
    R["Oracle"] = OracleRouter().fit(val)
    if include_knapsack:
        R["D-RA"] = KnapsackRouter("D-RA AIRO-QS resource-aware", R["D"], gate_eps).fit(val)
        R["RA-nogate"] = KnapsackRouter("Knapsack without span-program gate", None, gate_eps).fit(val)
    return R

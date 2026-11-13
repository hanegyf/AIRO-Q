"""Routers: how each system decides which regions get the high-fidelity (quantum) solver.

All routers are tuned the SAME way: on the validation set only, choose parameters that minimise the modelled quantum cost
subject to the validation simulation error being <= eps.  Test data is never used for tuning.

Systems
  A  classical-only          z = 0
  B  naive hybrid            fixed rule, or one tuned threshold on one physical descriptor
  C  ML-only                 one threshold on the calibrated ML probability
  D  AIRO-QS                 six threshold bits -> span program (accepts <=> route to quantum)
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..span_program import all_inputs, pattern_index

SIGNALS = ("I", "P", "C", "S", "D", "U")        # variable order of the routing function


def make_signals(df: pd.DataFrame, ml: pd.DataFrame) -> pd.DataFrame:
    """Continuous indicator behind each Boolean bit (larger = stronger evidence for escalation)."""
    s = pd.DataFrame(index=df.index)
    s["I"] = df["spin_contamination"].to_numpy()                       # mean-field instability
    s["P"] = ml["p"].to_numpy()                                        # ML probability of being critical
    s["C"] = df["corr_index"].to_numpy()                               # correlation index  (U/W) * half-filling weight
    s["S"] = df["strain_absmax"].to_numpy()                            # largest relative bond-length deviation
    s["D"] = (df["cn_deficit_sum"] / df["n_sites"] + df["unlike_frac"]).to_numpy()   # vacancy proximity + chemical disorder
    s["U"] = ml["u"].to_numpy()                                        # ML ensemble disagreement
    return s


# ------------------------------------------------------------------------------------ deciders
def decision_table_from_span_program(sp) -> np.ndarray:
    """Truth table of a span program obtained purely by span-program acceptance (linear algebra)."""
    return np.array([sp.accepts(x) for x in all_inputs(sp.n_vars)], dtype=bool)


def decide(bits: np.ndarray, table: np.ndarray) -> np.ndarray:
    return table[pattern_index(bits)]


# ------------------------------------------------------------------------- boolean-router tuning
@dataclass
class BooleanRouter:
    name: str
    table: np.ndarray                 # (64,) bool: decision for each bit pattern
    active: tuple                     # signal names that are inputs of the function
    levels: dict                      # signal -> candidate thresholds (inf = bit always 0, -inf = bit always 1)
    thresholds: dict = field(default_factory=dict)

    def bits(self, signals: pd.DataFrame, thresholds: dict | None = None) -> np.ndarray:
        th = self.thresholds if thresholds is None else thresholds
        B = np.zeros((len(signals), len(SIGNALS)), dtype=np.int8)
        for j, name in enumerate(SIGNALS):
            if name in th:
                B[:, j] = (signals[name].to_numpy() >= th[name])
        return B

    def route(self, signals: pd.DataFrame) -> np.ndarray:
        return decide(self.bits(signals), self.table)

    def route_with(self, signals: pd.DataFrame, thresholds: dict) -> np.ndarray:
        return decide(self.bits(signals, thresholds), self.table)


def candidate_levels(train_signals: pd.DataFrame, active, quantiles=(0.5, 0.65, 0.78, 0.88, 0.94, 0.98), on_levels=("C",), per_signal=None) -> dict:
    """Candidate thresholds per bit = training-set quantiles (+ 'always 0' = +inf, and 'always 1' = -inf for the C bit).
    ``per_signal`` overrides the quantile list for individual bits (e.g. a finer grid for the ML probability)."""
    lv = {}
    for name in active:
        qgrid = quantiles if per_signal is None or name not in per_signal else per_signal[name]
        qs = np.quantile(train_signals[name].to_numpy(), qgrid)
        qs = np.unique(qs)
        extra = [np.inf] + ([-np.inf] if name in on_levels else [])
        lv[name] = np.concatenate([qs, extra])
    return lv


def enumerate_boolean_router(router: BooleanRouter, signals: pd.DataFrame, err_w: np.ndarray, cost_w: np.ndarray, chunk: int = 384, feasible: np.ndarray | None = None):
    """Evaluate EVERY threshold combination on a (validation) set.

    Returns (combos, err, cost): combos (K, n_active) of thresholds, err = sum of missed E_c over regions left classical,
    cost = summed quantum cost of routed regions.  Exhaustive, so the selected operating point is the true optimum
    on the validation set for the stated objective.
    """
    names = list(router.active)
    grids = [router.levels[n] for n in names]
    combos = np.array(list(itertools.product(*grids)))
    N = len(signals)
    sig = {n: signals[n].to_numpy().astype(np.float64) for n in names}
    weights = np.stack([err_w, cost_w], axis=1).astype(np.float32)
    shifts = np.array([SIGNALS.index(n) for n in names])
    err_out = np.empty(len(combos))
    cost_out = np.empty(len(combos))
    total_err = float(err_w.sum())
    for s in range(0, len(combos), chunk):
        cb = combos[s : s + chunk]
        idx = np.zeros((len(cb), N), dtype=np.int16)
        for k, n in enumerate(names):
            idx += ((sig[n][None, :] >= cb[:, k][:, None]).astype(np.int16) << int(shifts[k]))
        z = router.table[idx]                                            # (chunk, N) bool
        if feasible is not None:
            z = z & feasible[None, :]                                    # hardware-infeasible regions stay classical
        zf = z.astype(np.float32)
        res = zf @ weights
        err_out[s : s + chunk] = total_err - res[:, 0]                  # error that remains = total - fixed-by-quantum
        cost_out[s : s + chunk] = res[:, 1]
    return combos, err_out, cost_out


def pick_operating_points(err: np.ndarray, cost: np.ndarray, eps_list) -> list[int]:
    """For each error target choose the cheapest combination meeting it (lowest error if none does)."""
    chosen = []
    for eps in eps_list:
        ok = np.flatnonzero(err <= eps)
        if ok.size:
            best = ok[np.lexsort((err[ok], cost[ok]))[0]]
        else:
            best = int(np.argmin(err))
        chosen.append(int(best))
    return chosen


# ------------------------------------------------------------------- one-parameter score routers
def tune_score_thresholds(score: np.ndarray, err_w: np.ndarray, cost_w: np.ndarray, eps_list):
    """Threshold routers (ML-only, naive tuned threshold): top-k by score; choose the smallest cost meeting each eps."""
    order = np.argsort(-score, kind="stable")
    fixed = np.cumsum(err_w[order])
    cost = np.cumsum(cost_w[order])
    err_after = err_w.sum() - fixed                                     # err after routing the top-k
    thresholds = []
    for eps in eps_list:
        ok = np.flatnonzero(err_after <= eps)
        k = int(ok[0]) + 1 if ok.size else len(score)
        k = min(k, len(score))
        thresholds.append(float(score[order[k - 1]]))
    return thresholds


def fixed_rule_naive(df: pd.DataFrame) -> np.ndarray:
    """B (fixed): practitioner rule of thumb - send any region next to a vacancy / coordination defect or with a bond
    strained by more than 5%.  No tuning at all."""
    return ((df["cn_deficit_sum"] >= 1) | (df["strain_absmax"] >= 0.05)).to_numpy()

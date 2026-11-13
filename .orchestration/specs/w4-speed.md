<objective>Create src/airoq/evalx/speed.py: read-count measures, quantum read-count formulas and hard-subset shares (ACCEPTANCE amendment 1, Parts B and C).</objective>
<context>
The routing function is f(A, B, Q, I) = A or (B and (Q or I)). Bit matrix X is bool (N, 4) with columns A, B, Q, I. Three signals produce the bits: signal "r" reveals A and B together, signal "q" reveals Q, signal "i" reveals I. A lazy policy reads signals in a fixed order and stops as soon as f is decided, that is, when f with every unknown bit set to 0 equals f with every unknown bit set to 1.
</context>
<files>src/airoq/evalx/speed.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
import itertools
import numpy as np

SIGNALS = ("r", "q", "i")
COLUMNS = {"r": (0, 1), "q": (2,), "i": (3,)}

def _f(X):
    return X[:, 0] | (X[:, 1] & (X[:, 2] | X[:, 3]))

def lazy_reads(X, order) -> float:
    # mean number of signals read per row. Implement exactly:
    #   X = np.asarray(X, dtype=bool); known = np.zeros(4, dtype=bool); reads = np.full(len(X), len(order), dtype=float)
    #   done = np.zeros(len(X), dtype=bool)
    #   for n, s in enumerate(order, start=1):
    #       known[list(COLUMNS[s])] = True
    #       lo = _f(X & known); hi = _f(X | ~known)          # unknown bits as 0, then as 1
    #       newly = (lo == hi) & ~done; reads[newly] = n; done |= newly
    #   return float(reads.mean())

def best_order(X) -> tuple:
    # the permutation of SIGNALS (itertools.permutations) with the lowest lazy_reads(X, order)

def quantum_reads(frac, reads_per_call) -> float:
    # reads per region to find all routed regions by amplitude-amplified search: (np.pi / 2) * np.sqrt(frac) * reads_per_call

def break_even_fraction(classical_reads, reads_per_call) -> float:
    # routed fraction at which quantum_reads equals classical_reads: (2 * classical_reads / (np.pi * reads_per_call)) ** 2

def verdict(sp, ml, tol=0.05) -> str:
    # "equal" if abs(sp - ml) <= tol * abs(ml); else "lower" if sp < ml else "higher"

def subset_masks(df, u) -> dict:
    # ordered dict of bool masks (N,), keys exactly in this order:
    #   "all": all True
    #   "C1 label boundary": abs(E_c_site - 0.07) <= 0.014
    #   "C2 instability onset": sc > 1e-6 and sc <= median of the sc values that are > 1e-6      (sc = spin_contamination)
    #   "C3 correlation crossover": corr_index between its 0.4 and 0.6 quantiles, inclusive
    #   "C4 hardest circuits": q == 12 and jw_span >= its 0.75 quantile
    #   "C5 ML-flat region": u <= its 0.2 quantile            (u is a float array (N,) passed in)
    # use df[col].to_numpy() and np.quantile / np.median

def subset_shares(z, e_c, cost, mask, w=None) -> tuple:
    # w: optional weights (N,), default ones. z: bool (N,) routed.
    # unrouted = sum(w * e_c over mask and not z) / sum(w * e_c over mask)
    # routed = sum(w * cost over mask and z) / sum(w * cost over mask)
    # returns (float(unrouted), float(routed))
```
</interface>
<tests>tests/test_speed.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_speed.py -q</tests>
<constraints>numpy and itertools only. Do not edit tests or any other file. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>

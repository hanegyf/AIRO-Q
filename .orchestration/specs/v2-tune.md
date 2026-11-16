<objective>Create src/airoq/spv3/tune.py: threshold grid, exhaustive validation tuning and decisions for a routing function given as a candidate dict and its acceptance table.</objective>
<context>
cand = {"names": [bit names in bit order], "bits": {name: spec}, "order": [...]}. A bit is 1 when its signal is >= its threshold. spec is one of
  {"signal": s, "kind": "primary"}                      exactly one bit has this kind
  {"signal": s, "kind": "ratio", "ratios": [..]}        threshold = primary threshold * ratio
  {"signal": s, "kind": "side", "q": [..], "off": x}    threshold from quantiles q of the signal, or x (inf or -inf)
sig is a dict signal name -> float array (N,). tt is a bool array (2**n,): tt[k] is the decision for bit pattern k = sum of bit_j << j.
Available, do not reimplement:
`from airo_qs.evaluation.protocol import select`   `select(err, cost, "eps", value) -> int`  # index of the cheapest candidate with err <= value
`from airoq.spv3.lazy import read_cost`            `read_cost(cand, tt, k, price) -> float array, same shape as k`  # price: dict key -> array (N,)
</context>
<files>src/airoq/spv3/tune.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airo_qs.evaluation.protocol import select
from airoq.spv3.lazy import read_cost

def grid(cand, sig, n_a=61) -> np.ndarray:
    # returns thresholds (m, n_bits), columns in the order of cand["names"].
    # names = cand["names"]; p = the name whose kind is "primary"; others = [b for b in names if b != p]   (in names order)
    # axes = [np.concatenate([np.quantile(sig[signal of p], np.linspace(0, 1, n_a)), [np.inf]])]
    # for b in others: ratio -> np.array(ratios, float); side -> np.concatenate([np.quantile(sig[signal of b], q), [off]])
    # M = np.meshgrid(*axes, indexing="ij"); flat = [x.ravel() for x in M]      (flat[0] is the primary level)
    # column of p = flat[0]; column of a ratio bit = flat[0] * its flat array; column of a side bit = its flat array
    # return np.stack(columns in names order, axis=1).astype(float)

def pattern(cand, sig, C, lam=1.0) -> np.ndarray:
    # C: (m, n_bits). Returns int64 (m, N): sum over j of ((sig[signal_j][None, :] >= C[:, j:j + 1] * s_j) << j)
    # with s_j = lam for kind primary and ratio, and s_j = 1.0 for kind side

def tune(cand, tt, sig, err_w, cost_w, eps_grid, price=None, n_a=61, chunk=500) -> np.ndarray:
    # C = grid(cand, sig, n_a); for chunks of rows of C: k = pattern(cand, sig, Cc); Z = tt[k]
    #   err = (~Z) @ err_w;  cost = Z @ cost_w;  if price is not None: cost = cost + read_cost(cand, tt, k, price).sum(axis=1)
    # return np.array([C[select(err, cost, "eps", e)] for e in eps_grid], dtype=float)      shape (len(eps_grid), n_bits)

def decide(cand, tt, sig, thr, lam=1.0) -> np.ndarray:
    # thr: (n_bits,). return tt[pattern(cand, sig, np.asarray(thr, float)[None, :], lam)[0]]     bool (N,)

def charge(cand, tt, sig, thr, price, lam=1.0) -> np.ndarray:
    # float (N,): read_cost(cand, tt, pattern(cand, sig, np.asarray(thr, float)[None, :], lam)[0], price)
```
</interface>
<tests>tests/test_v3_tune.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_tune.py -q</tests>
<constraints>Only the imports above. Convert tt with np.asarray(tt, bool), err_w and cost_w with np.asarray(..., float). Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 60 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed with `KeyError: 'A'` at `sig[p]`: it indexed the signal dict with a BIT NAME. sig is keyed by SIGNAL names. For a bit name b the array is `sig[cand["bits"][b]["signal"]]`. Define a helper `def _sig(cand, sig, b): return np.asarray(sig[cand["bits"][b]["signal"]], float)` and use it everywhere (grid quantiles, pattern). In pattern, N = len(_sig(cand, sig, names[0])). Create exactly one file.</retry_note>

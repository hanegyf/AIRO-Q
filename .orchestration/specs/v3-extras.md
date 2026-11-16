<objective>Create src/airoq/evalx3/extras.py: small statistics and business formulas for the v3 scorecard, and a dependency-free SVG chart of error-cost curves.</objective>
<context>
A result dict res has "routers" (list), "eps" (ascending, (K,)), "offset" (float), "berr" (R, K, B) unrouted error sums per stream block, "batoms" (B,). The operating point for an error target t is k = op_index(eps, t).
Available, do not reimplement: `from airoq.evalx3.risk import op_index`   op_index(eps, target) -> int
</context>
<files>src/airoq/evalx3/extras.py (create). Nothing else.</files>
<interface>
```python
import html
import numpy as np
from airoq.evalx3.risk import op_index

def auc(err, cost, e0) -> float:
    # normalised area under the error-cost curve on [0, e0]. Sort the points by err ascending; add the point (e0, 0.0) at the end if the largest err is below e0;
    # if the smallest err is above 0 add the point (0.0, 1.0) at the start. Trapezoid area of cost over err, divided by e0.

def realised(res, router, target) -> float:
    # realised error per atom at the operating point of the target: res["offset"] + berr[r, k].sum() / batoms.sum()

def block_stats(res, router, target, factor) -> dict:
    # blk = res["offset"] + berr[r, k] / batoms   (error per atom of each stream block at the operating point)
    # {"blocks": int number of blocks, "realised_over_target": blk.mean() / target, "miss_rate": mean of blk > factor * target, "worst": blk.max(),
    #  "p95": np.percentile(blk, 95), "p99": np.percentile(blk, 99), "cvar95": mean of the blk values >= p95}        all floats

def quantum_reads(frac, reads_per_call) -> float:
    # signal reads per region for amplitude-amplified search of the routed regions: (np.pi / 2) * np.sqrt(frac) * reads_per_call

def gap_closed(x, cu, oracle) -> float:
    # share of the gap between the cost-unaware router and the oracle that x closes: (cu - x) / (cu - oracle); float("nan") when cu == oracle

def dollars(cost_frac, ml_frac, executions, exec_price, miss_rate, penalty) -> dict:
    # all_ = executions * exec_price; router = cost_frac * all_
    # {"route_all": all_, "router": router, "saving_vs_all": all_ - router, "saving_vs_ml": ml_frac * all_ - router, "risk_weighted": router + penalty * miss_rate}

def pareto_svg(curves, title, width=640, height=420) -> str:
    # curves: dict label -> (err array, cost array). Returns one "<svg ...>...</svg>" string (xmlns="http://www.w3.org/2000/svg") with:
    # a <text> with the title; axis lines; a <text> "error per atom" under the x axis and a <text> "cost fraction" beside the y axis;
    # one <polyline fill="none" stroke=COLOR> per curve (points sorted by err; x scaled to the largest err over all curves, y scaled to 1.0, margins 50 px);
    # one legend <text> per curve in the same colour. Colours cycle through ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#7f7f7f"].
    # Every label and the title pass through html.escape. No other tags named polyline than the curves.
```
</interface>
<tests>tests/test_v3_extras.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_extras.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with the relative path src/airoq/evalx3/extras.py inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 75 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed one test with an IndexError: an array was indexed with the router NAME. In realised and block_stats use r = list(res["routers"]).index(router) and k = op_index(np.asarray(res["eps"], float), target), then np.asarray(res["berr"], float)[r, k]. Everything else passed; keep it. Create exactly one file inside the current directory; no scratch or test files.</retry_note>

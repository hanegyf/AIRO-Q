<objective>Create src/airoq/t5/greedy5.py: the pair-aware greedy routing order of the ML comparator CA-NB4 for test T5, prefix decisions at cost fractions, and validation tuning of the cost fraction.</objective>
<context>
gain (N,) predicted region error removed by routing a region; cost (N,) its cost; pairs ii, jj (index arrays) with predicted coupling kappa (one per pair). Routing a region also removes kappa_ij for every neighbour j that is already routed, so a region's priority is (gain_i + sum of kappa_ij over routed neighbours j) / cost_i. The order is built greedily with a max-heap and lazy updates (stale heap entries are skipped).
</context>
<files>src/airoq/t5/greedy5.py (create). Nothing else.</files>
<interface>
```python
import heapq
import numpy as np

def greedy_order(gain, cost, ii, jj, kappa) -> np.ndarray:
    # n = len(gain); nbk = [[] for _ in range(n)]; for a, b, k in zip(ii, jj, kappa): nbk[a].append((int(b), float(k))); nbk[b].append((int(a), float(k)))
    # bonus = np.zeros(n); done = np.zeros(n, bool); heap = [(-gain[i] / cost[i], i) for i in range(n)]; heapq.heapify(heap); order = []
    # while heap: p, i = heapq.heappop(heap)
    #     if done[i] or not np.isclose(-p, (gain[i] + bonus[i]) / cost[i]): continue      (stale entry)
    #     done[i] = True; order.append(i)
    #     for j, k in nbk[i]: if not done[j]: bonus[j] += k; heapq.heappush(heap, (-(gain[j] + bonus[j]) / cost[j], j))
    # return np.array(order, dtype=np.int64)
    # ties in priority are broken by the lower index (the heap tuples do this)

def prefix_decisions(order, cost, fracs) -> np.ndarray:
    # cum = np.cumsum(np.asarray(cost, float)[order]) / np.sum(cost); Z = np.zeros((len(fracs), len(order)), bool)
    # for r, f in enumerate(fracs): k = int(np.searchsorted(cum, f + 1e-12, side="right")); Z[r, order[:k]] = True
    # return Z         (route the longest prefix whose cost fraction is <= f)

def tune_prefix(err, fracs, eps_grid) -> np.ndarray:
    # err and fracs are aligned arrays (fracs increasing); for each eps: ok = np.flatnonzero(err <= eps + 1e-15)
    # pick fracs[ok[0]] if ok.size else fracs[-1]
    # return np.array of the picked fractions
```
</interface>
<tests>tests/test_v4_greedy5.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_greedy5.py -q</tests>
<constraints>numpy only plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 60 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/t5/greedy5.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>

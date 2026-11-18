<objective>Create src/airoq/spv4/region_graph.py: the O4 region-graph span-program routers of test T5 (neighbour rule and critical-cluster connectivity rule).</objective>
<context>
s: a float array of region scores; nb: a list of neighbour index lists (nb[i] = regions bonded to region i). Bits: A_i = s_i >= theta_a (strongly critical), B_i = s_i >= theta_b (moderately critical).
- Neighbour rule: f_i = A_i or (B_i and OR over j in nb[i] of A_j).
- Cluster rule: f_i = A_i or (B_i and the connected component of i in the subgraph induced by the B regions contains at least one A region).
</context>
<files>src/airoq/spv4/region_graph.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def neighbour_or(A, nb) -> np.ndarray:
    # return np.array([bool(np.any(A[nb[i]])) if len(nb[i]) else False for i in range(len(nb))])

def region_graph_route(s, nb, theta_a, theta_b) -> np.ndarray:
    # s = np.asarray(s, float); A = s >= theta_a; B = s >= theta_b
    # return A | (B & neighbour_or(A, nb))

def cluster_route(s, nb, theta_a, theta_b) -> np.ndarray:
    # s = np.asarray(s, float); A = s >= theta_a; B = s >= theta_b; out = A.copy(); seen = np.zeros(len(s), bool)
    # for each start with B[start] and not seen[start]: collect its component with a stack, visiting only neighbours j with B[j], marking seen
    #     if any A in the component: out[component] = True
    # return out
```
</interface>
<tests>tests/test_v4_region_graph.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_region_graph.py -q</tests>
<constraints>numpy only (pandas for the data frames). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 50 lines.</constraints>
<warning>Attempt 1 failed only because it left test_my_implementation.py. Use the Write and Edit tools ONLY on src/airoq/spv4/region_graph.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>

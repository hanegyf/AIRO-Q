<objective>Create src/airoq/bits4/sdp_maps.py: sparse linear maps that turn a pair-basis 2-RDM D and a 1-RDM g into the Q and G matrices of the PQG conditions, and the partial-trace map.</objective>
<context>
K spin orbitals. pair_list(K) = [(p, q) for p in range(K) for q in range(p + 1, K)], M = len(pair_list(K)), pid = {pair: index}.
D is M x M (D[I, J] = <a+_p a+_q a_s a_r> for I = (p, q), J = (r, s)); xD = D.reshape(-1) (row-major, index I * M + J). g is K x K; xg = g.reshape(-1) (index p * K + r).
General entry D_{ab,cd} for any a, b, c, d: zero if a == b or c == d; otherwise sign * D[pid[(min(a, b), max(a, b))], pid[(min(c, d), max(c, d))]] with sign = (1 if a < b else -1) * (1 if c < d else -1).
Formulas (verified against exact RDMs; d(i, j) = 1 if i == j else 0):
- Q (M x M, row I = (p, q), column J = (r, s), flat index I * M + J):
  Q_{pq,rs} = d(p,r) d(q,s) - d(p,s) d(q,r) - d(p,r) g[q,s] + d(q,r) g[p,s] + d(p,s) g[q,r] - d(q,s) g[p,r] + D[I, J]
- G (K^2 x K^2, row (p, q) -> p * K + q, column (r, s) -> r * K + s, flat index row * K * K + col):
  G_{pq,rs} = d(p,r) g[q,s] - D_{qr,sp}     (general entry with sign as above)
- partial trace: (N - 1) g[p, r] = sum over q of D_{pq,rq}   (general entry with sign)
</context>
<files>src/airoq/bits4/sdp_maps.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
import scipy.sparse as sp

def pair_list(K) -> list:          # list of tuples, order above

def d_entry(a, b, c, d, pid, M):   # -> None if a == b or c == d, else (sign, flat index into xD)

def q_map(K):                      # -> (Aq, Bq, cq): Aq csr (M*M, M*M), Bq csr (M*M, K*K), cq ndarray (M*M,); vec(Q) = Aq @ xD + Bq @ xg + cq

def g_map(K):                      # -> (Ag, Bg): Ag csr (K**4, M*M), Bg csr (K**4, K*K); vec(G) = Ag @ xD + Bg @ xg

def trace_map(K):                  # -> At csr (K*K, M*M) with At @ xD = (N - 1) * xg; row p * K + r
```
Build each map by looping over the index tuples and collecting (row, col, value) lists, then sp.csr_matrix((vals, (rows, cols)), shape=...). Duplicate (row, col) entries are summed by csr_matrix, which is what the formulas need.
In q_map: the g terms go into Bq at columns q*K+s (value -1 if p == r), p*K+s (+1 if q == r), q*K+r (+1 if p == s), p*K+r (-1 if q == s); the D term is Aq[I*M+J, I*M+J] = 1; cq = d(p,r) d(q,s) - d(p,s) d(q,r).
In g_map: Bg[row*K*K+col, q*K+s] = 1 if p == r; for e = d_entry(q, r, s, p, pid, M) not None: Ag[row*K*K+col, e[1]] = -e[0].
</interface>

<attempt_1_failure>
Attempt 1 failed with: "ValueError: axis 1 index 35 exceeds matrix dimension 16" (a map built with the wrong shape: Bq and Bg have K*K columns, Aq and Ag and At have M*M columns) and "KeyError: (0, 0)" in trace_map (it looked up pid[(p, q)] with p == q; always go through d_entry, which returns None for p == q).
Use exactly these loops (dl(i, j) = 1.0 if i == j else 0.0; pairs = pair_list(K); M = len(pairs); pid = {pr: i for i, pr in enumerate(pairs)}):
q_map:
    for I, (p, q) in enumerate(pairs):
        for J, (r, s) in enumerate(pairs):
            row = I * M + J
            cq[row] = dl(p, r) * dl(q, s) - dl(p, s) * dl(q, r)
            A entries: (row, row, 1.0)
            B entries: (row, q * K + s, -dl(p, r)), (row, p * K + s, dl(q, r)), (row, q * K + r, dl(p, s)), (row, p * K + r, -dl(q, s))   (skip zero values)
    Aq = sp.csr_matrix((va, (ra, ca)), shape=(M * M, M * M)); Bq = sp.csr_matrix((vb, (rb, cb)), shape=(M * M, K * K))
g_map:
    for p in range(K): for q in range(K): for r in range(K): for s in range(K):
        row = (p * K + q) * K * K + (r * K + s)
        if p == r: B entry (row, q * K + s, 1.0)
        e = d_entry(q, r, s, p, pid, M); if e is not None: A entry (row, e[1], -e[0])
    Ag shape (K ** 4, M * M); Bg shape (K ** 4, K * K)
trace_map:
    for p in range(K): for r in range(K): for q in range(K):
        e = d_entry(p, q, r, q, pid, M); if e is not None: entry (p * K + r, e[1], e[0])
    At shape (K * K, M * M)
d_entry(a, b, c, d, pid, M):
    if a == b or c == d: return None
    sign = (1.0 if a < b else -1.0) * (1.0 if c < d else -1.0)
    return sign, pid[(min(a, b), max(a, b))] * M + pid[(min(c, d), max(c, d))]
</attempt_1_failure>
<tests>tests/test_v4_sdp_maps.py (exists, do not edit; it imports the helpers tests/v4_fock.py and tests/bits_util.py). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_sdp_maps.py -q</tests>
<constraints>numpy and scipy only (plus the imports named above). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/bits4/sdp_maps.py fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>

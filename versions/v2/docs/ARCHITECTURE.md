# Architecture and wave plan

Status: APPROVED by the user on 2026-11-13.

## 1. What the evidence allows

- A span program equals its Boolean function, so SP* can only win through its bits, the form of f, and how they are tuned and updated.
- The cost-aware ML ranking already closes 68 to 81% of the gap between ML-only and the unrealisable oracle ranking. The room left in-distribution is about 0.012 to 0.018 cost fraction.
- Any function of bits can in principle be matched by a continuous score on the same signals, and the suite includes that score (CA6). An in-distribution win therefore has to come from tuning directly on the routing objective, from lower variance of a coarse function, or from feedback. The realistic chance of meeting criteria 1 and 2 is modest; robustness under shift is the most credible place for a win.

## 2. Search directions for SP*

A. Cost-aware thermometer bits: several thresholds on e_hat * n_sites / cost (levels T1 < T2 < T3) combined with physics bits, for example f = T3 OR (T2 AND I) OR (T1 AND I AND C). This contains the cost-aware ranking as a special case on validation and lets physics evidence lower the bar for a region.
B. Physics bits defined per unit cost (spin contamination * n_sites / cost) so that the non-ML clauses are cost-aware too.
C. Formula search: enumerate small monotone read-once formulas over a fixed bit pool, pick by grouped cross-validation on development train and validation rows, with a penalty per bit to avoid dead bits.
D. Runtime feedback: online threshold updates from the true E_c of routed regions (a per-system or per-material correction of the cost-aware thresholds), against comparators that recalibrate on the same labels.
E. Shift-robust form: clauses that fall back on model-free bits when ML uncertainty is high.
Lazy bit evaluation is not pursued unless bit cost is shown to matter.

## 3. Package layout (src/airoq/)

| path | content | source |
|---|---|---|
| `span_program/`, `simulation/`, `data/`, `features/`, `models/`, `routing/`, `evaluation/`, `config.py` | reference modules | copied unchanged from reference/airo-qs (REUSE_MANIFEST.md) |
| `suite/scores.py` | cost-unaware and cost-aware score functions CU1 to CA3 | new |
| `suite/direct.py` | CA5 direct E_c regressors | new |
| `suite/stack.py` | CA6 stacked score with a parameter cap | new |
| `spstar/bits.py` | bit pool: thermometer and per-cost bits from signals | new |
| `spstar/formula_search.py` | monotone read-once formula enumeration and selection | new |
| `spstar/router.py` | SP* router: bits, f, span-program build, exactness check | new |
| `feedback/stream.py` | streaming harness for the protocol in ACCEPTANCE section 5 | new |
| `feedback/updates.py` | threshold update rule for SP*, recalibration rule for comparators | new |
| `evalx/matched.py` | matched-error curves, NaN rule, paired cluster bootstrap | new, wraps reference functions |
| `evalx/shift.py` | leave-one-system-out and shift tests across two datasets | new |
| `evalx/ablation.py` | attribution ablations (a) and (b) | new |
| `experiments/*.py` | development runs, freeze, held-out run, report tables | new |

Shared interface fixed before any task is split: every router is a class with `fit(val: Split) -> None`, `choose(mode: str, value: float) -> int`, `route(idx: int, split: Split) -> np.ndarray[bool]` (the reference `Router` contract), and every feedback router adds `route_stream(idx: int, split: Split, order: np.ndarray) -> np.ndarray[bool]`.

## 4. Waves

| wave | content | exit check |
|---|---|---|
| 0 (this one) | ACCEPTANCE.md, this plan, oracle decision | user approval |
| 1 | environment; copy reference modules and tests; `suite/scores.py`, `evalx/matched.py`; reproduce the development numbers (C .581, cost-aware .533 at 0.010) | reference tests pass; reproduction within 0.003 |
| 2 | `suite/direct.py`, `suite/stack.py`, `spstar/bits.py`, `spstar/router.py`; first SP* (direction A, B) against the full static suite on development data | development table, 5 seeds |
| 3 | `feedback/stream.py`, `feedback/updates.py`; feedback versions of SP* and the suite | development table with feedback |
| 4 | `spstar/formula_search.py`, `evalx/shift.py`, `evalx/ablation.py`; iterate SP* (C, E) | development gate check |
| 5 | freeze: final SP*, suite, protocol; dry run of the held-out script on development data; review | APPROVE; freeze commit recorded; ask the user for the held-out build |
| 6 | held-out build (after the user's go-ahead), one evaluation, final report in docs/ | every criterion numbered pass or fail; APPROVE |

Each wave ends with the full test suite, one batched opus-reviewer review, STATE.md, DECISIONS.md and `python3 scripts/report.py`.

## 5. Risks

- No Python environment exists: the system Python 3.14 has no numpy, pandas or scikit-learn. Wave 1 needs a `.venv` with the reference requirements (no package beyond reference/airo-qs/requirements.txt).
- The comparator is deliberately as strong as the rules allow, so a negative result is a real possibility.
- Development data has been looked at many times; development numbers are optimistic for whichever design was tuned hardest. Only the held-out run counts.
- Local Qwen workers are slow and limited to one file per task; tasks are cut to that size.

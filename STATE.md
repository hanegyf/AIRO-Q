# State

Updated 2026-11-13, end of wave 0 (planning). No worker has been dispatched. No implementation code exists.

## Done
- Read spec/ and the reference signatures.
- `bash scripts/selftest.sh` prints ALL PASS.
- Wrote spec/ACCEPTANCE.md (draft), docs/ARCHITECTURE.md (draft), DECISIONS.md (D1 oracle frozen: exact diagonalisation).

## Waiting on the user
1. Approval of spec/ACCEPTANCE.md and docs/ARCHITECTURE.md.
2. Approval to create `.venv` with the pinned reference requirements (DECISIONS.md D5).

## Failing or missing
- No Python environment: system Python 3.14.10 lacks numpy, pandas, scikit-learn, ase, pytest.
- QWEN_SLOTS = 2 is recorded (DECISIONS.md D4); export it when dispatching.

## Next wave (1), after approval
Environment; copy reference modules and tests into src/airoq and tests/; Qwen tasks `suite/scores.py` and `evalx/matched.py`; reproduce development numbers (C .581 and cost-aware .533 at target 0.010).

## Risks
- The comparator is as strong as the rules allow; the in-distribution room is about 0.012 to 0.018 cost fraction, so a negative result is a real possibility.
- Development data is heavily reused; only the held-out run counts.

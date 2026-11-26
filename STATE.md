# State

Updated 2026-11-26 16:35 UTC. v1 to v6 are closed. v7 is complete: the pre-registered span program AND WINS on the fresh held-out set HO7-new (docs/FINAL_REPORT_V7.md).

## Done (v7, D69 to D72)
- User decisions: total cost metric, industry-practice ML comparator (IND), re-test of earlier span programs, prototype due 2026-12-06.
- Dev re-test of 12 span programs against 5 industry and 6 research-grade ML members (explore/v7/v7_dev.py, results/v7/dev).
- FREEZE v7 (dd56e8a): champion AND, spec/ACCEPTANCE_V7.md. HO7-new built (scripts/v7_build_ho.sh, seed 20261701, Al-Li, Ti-Zr, Ni-Nb, Ni-W, Ta-W, Nb-Hf).
- Held-out result: AND 0.2442, 0 misses; IND 0.6903, 4 misses: safety WIN (+0.446 [0.403, 0.489]). WIN against every safe ML member, research-grade included (full-clf-loso +0.0028 [0.0012, 0.0047]).

## Held-out data
- HO7-new is now spent. Files: data/v7/ (not in git; copy in the project folder).

## Next
- Independent review of explore/v7 and scripts/v7_eval.py; a prototype for 2026-12-06 (routing service around AND).
- Larger regions (6 sites and more), where the SDP and quantum hardware matter more.

## Risks and lessons
- Total cost equals quantum cost at real prices; SDP savings do not matter.
- The gain over IND is mostly the certificate information; the structural gain over the same-information ML is small.

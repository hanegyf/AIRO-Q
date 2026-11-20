# v4 checkpoint 2026-11-19 19:15:34 EST

battery 80% Not charging; reason: periodic

- O7 sample rows: 999 of 999
- O7 full Dev-core rows: 15816
- O2 seeds saved: 5
- T2 seeds saved: 5

## Running when written
```
17416 .venv/bin/python scripts/v4_t2_dev_job.py 20261007
17417 .venv/bin/python scripts/v4_t2_dev_job.py 20261008
17418 .venv/bin/python scripts/v4_t2_dev_job.py 20261009
17419 .venv/bin/python scripts/v4_t2_dev_job.py 20261010
17420 .venv/bin/python scripts/v4_t2_dev_job.py 20261011
16243 bash scripts/qwen-worker.sh v4w4-report4 .orchestration/specs/v4w4-report4.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -m p
16267 bash scripts/qwen-worker.sh v4w4-report4 .orchestration/specs/v4w4-report4.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -m p
57909 /usr/bin/zsh -c source /home/squid2010/.claude/shell-snapshots/snapshot-zsh-1795131923018-33mubg.sh 2>/dev/null || true && \builtin se
57911 bash scripts/qwen-worker.sh v4w4-hocore .orchestration/specs/v4w4-hocore.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pyt
57948 bash scripts/qwen-worker.sh v4w4-hocore .orchestration/specs/v4w4-hocore.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pyt
16269 claude -p <objective>Create src/airoq/v4/report4.py: the v4 held-out verdicts of T1 to T5 with the Holm correction, as a JSON-ready di
57950 claude -p <objective>Create src/airoq/v4/ho_core.py: turn the output of the T4 runner (run_seed4 with return_z=True) into v3-format re
```

## Resume (each job skips finished units: O7 per region, O2 and T2 per seed)
```
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 PYTHONPATH=src
nice -n 15 .venv/bin/python scripts/v4_sdp_sample.py --max-workers 18 --max-big 18 --reserve-gb 16 --scope all 2>&1 | grep --line-buffered -v Warn >> data/v4/sdp_dev_full.log
nice -n 15 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev 2>&1 | grep --line-buffered -v Warn >> results/v4/o2_dev.log
for s in 20261007 20261008 20261009 20261010 20261011; do OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python scripts/v4_t2_dev_job.py $s >> results/v4/t2_dev_$s.log 2>&1 & done
# Qwen tasks stopped mid-run: rerun scripts/qwen-worker.sh with the same QWEN_ATTEMPT (see STATE.md)
```

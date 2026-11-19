# v4 checkpoint 2026-11-19 04:13:24 EST

battery 80% Not charging; reason: periodic

- O7 sample rows: 999 of 999
- O7 full Dev-core rows: 7453
- O2 seeds saved: 2
- T2 seeds saved: 5

## Running when written
```
677605 /usr/bin/zsh -c source /home/squid2010/.claude/shell-snapshots/snapshot-zsh-1795058455354-9dgida.sh 2>/dev/null || true && \builtin s
684734 timeout 27000 nice -n 15 .venv/bin/python scripts/v4_sdp_sample.py --max-workers 18 --max-big 18 --reserve-gb 16 --scope all
684736 .venv/bin/python scripts/v4_sdp_sample.py --max-workers 18 --max-big 18 --reserve-gb 16 --scope all
684753 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684755 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684758 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684759 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684765 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684766 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684767 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684768 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684769 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684770 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684771 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684772 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684773 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684774 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684775 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684776 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684777 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684778 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
684779 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
735837 timeout 27000 nice -n 15 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/
735838 timeout 27000 nice -n 15 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/
735840 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev --seeds 20261010
735841 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev --seeds 20261011
735896 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev --seeds 20261009
735948 /usr/bin/zsh -c source /home/squid2010/.claude/shell-snapshots/snapshot-zsh-1795058455354-9dgida.sh 2>/dev/null || true && \builtin s
735949 bash scripts/qwen-worker.sh v4w3-acq4 .orchestration/specs/v4w3-acq4.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest
735972 bash scripts/qwen-worker.sh v4w3-acq4 .orchestration/specs/v4w3-acq4.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest
735974 claude -p <objective>Create src/airoq/t4/acq4.py: the T4 signals (k6, ub7, frozen SDP time), the tier read table for every router, an
```

## Resume (each job skips finished units: O7 per region, O2 and T2 per seed)
```
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 PYTHONPATH=src
nice -n 15 .venv/bin/python scripts/v4_sdp_sample.py --max-workers 18 --max-big 18 --reserve-gb 16 --scope all 2>&1 | grep --line-buffered -v Warn >> data/v4/sdp_dev_full.log
nice -n 15 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev 2>&1 | grep --line-buffered -v Warn >> results/v4/o2_dev.log
for s in 20261007 20261008 20261009 20261010 20261011; do OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python scripts/v4_t2_dev_job.py $s >> results/v4/t2_dev_$s.log 2>&1 & done
# Qwen tasks stopped mid-run: rerun scripts/qwen-worker.sh with the same QWEN_ATTEMPT (see STATE.md)
```

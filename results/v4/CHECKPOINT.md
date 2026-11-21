# v4 checkpoint 2026-11-21 02:47:56 EST

battery 80% Not charging; reason: periodic

- O7 sample rows: 999 of 999
- O7 full Dev-core rows: 15816
- O2 seeds saved: 5
- T2 seeds saved: 10

## Running when written
```
252761 .venv/bin/python scripts/v4_sdp_sample.py --scope all --config configs/v4_ho_core.yaml --data data/processed/dataset_v4_ho_core_aug.c
252785 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252795 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252798 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252799 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252800 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252801 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252802 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252803 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252804 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252805 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252806 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252808 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252809 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252810 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252811 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252812 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252813 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252814 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252815 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252817 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
252818 /home/squid2010/Projects/airo-q-v2/.venv/bin/python -c import sys; from multiprocessing.forkserver import main; main(11, 12, ['__main
```

## Resume (each job skips finished units: O7 per region, O2 and T2 per seed)
```
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 PYTHONPATH=src
nice -n 15 .venv/bin/python scripts/v4_sdp_sample.py --max-workers 18 --max-big 18 --reserve-gb 16 --scope all 2>&1 | grep --line-buffered -v Warn >> data/v4/sdp_dev_full.log
nice -n 15 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev 2>&1 | grep --line-buffered -v Warn >> results/v4/o2_dev.log
for s in 20261007 20261008 20261009 20261010 20261011; do OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python scripts/v4_t2_dev_job.py $s >> results/v4/t2_dev_$s.log 2>&1 & done
# Qwen tasks stopped mid-run: rerun scripts/qwen-worker.sh with the same QWEN_ATTEMPT (see STATE.md)
```

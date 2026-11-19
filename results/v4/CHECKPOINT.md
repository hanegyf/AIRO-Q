# v4 checkpoint 2026-11-19 02:13:20 EST

battery 80% Not charging; reason: periodic

- O7 sample rows: 999 of 999
- O7 full Dev-core rows: 3244
- O2 seeds saved: 1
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
634005 /usr/bin/zsh -c source /home/squid2010/.claude/shell-snapshots/snapshot-zsh-1795058455354-9dgida.sh 2>/dev/null || true && \builtin s
634006 timeout 21600 nice -n 15 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/
634008 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev
729858 /usr/bin/zsh -c source /home/squid2010/.claude/shell-snapshots/snapshot-zsh-1795058455354-9dgida.sh 2>/dev/null || true && \builtin s
729859 bash scripts/qwen-worker.sh v4w3-ml4f .orchestration/specs/v4w3-ml4f.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest
729884 bash scripts/qwen-worker.sh v4w3-ml4f .orchestration/specs/v4w3-ml4f.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest
730146 /usr/bin/zsh -c source /home/squid2010/.claude/shell-snapshots/snapshot-zsh-1795058455354-9dgida.sh 2>/dev/null || true && \builtin s
730147 bash scripts/qwen-worker.sh v4w3-verdict4 .orchestration/specs/v4w3-verdict4.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -
730169 bash scripts/qwen-worker.sh v4w3-verdict4 .orchestration/specs/v4w3-verdict4.md /home/squid2010/Projects/airo-q-v2/.venv/bin/python -
729885 timeout 3000 claude -p <objective>Edit src/airoq/v4/ml4.py so that the CA5H+4 model can be fitted with a chosen subset of the v4 feat
729886 claude -p <objective>Edit src/airoq/v4/ml4.py so that the CA5H+4 model can be fitted with a chosen subset of the v4 features (needed 
730171 claude -p <objective>Create src/airoq/v4/verdict4.py: the v4 verdict statistics (v3 rule with v4 parameter counting, the T2 point rul
```

## Resume (each job skips finished units: O7 per region, O2 and T2 per seed)
```
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 PYTHONPATH=src
nice -n 15 .venv/bin/python scripts/v4_sdp_sample.py --max-workers 18 --max-big 18 --reserve-gb 16 --scope all 2>&1 | grep --line-buffered -v Warn >> data/v4/sdp_dev_full.log
nice -n 15 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev 2>&1 | grep --line-buffered -v Warn >> results/v4/o2_dev.log
for s in 20261007 20261008 20261009 20261010 20261011; do OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python scripts/v4_t2_dev_job.py $s >> results/v4/t2_dev_$s.log 2>&1 & done
# Qwen tasks stopped mid-run: rerun scripts/qwen-worker.sh with the same QWEN_ATTEMPT (see STATE.md)
```

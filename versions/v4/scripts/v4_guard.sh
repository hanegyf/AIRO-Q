#!/usr/bin/env bash
# v4 session guard: commits a checkpoint of all resumable outputs every CK_EVERY seconds, and if the battery
# falls below LOW percent it checkpoints, stops every job (O7, O2, T2, Qwen workers), checkpoints again and exits.
# usage: bash versions/v4/scripts/v4_guard.sh [LOW=20] [CK_EVERY=1800]
cd "$(dirname "$0")/../../.." || exit 1
LOW=${1:-20}
CK_EVERY=${2:-1800}
BAT=$(ls -d /sys/class/power_supply/BAT* | head -1)
JOBS=("versions/v4/scripts/v4_sdp_sample.py" "airoq.experiments.o2_dev" "versions/v4/scripts/v4_t2_dev_job.py" "scripts/qwen-worker.sh" "^timeout 3000 claude -p" "^claude -p <objective>")
PATHS=(data/v4/sdp_sample_dev.csv data/v4/sdp_dev_full.csv data/v4/sdp_sample_dev.log data/v4/sdp_dev_full.log results/v4)

fix_tail() {
  # a job killed mid-write can leave a partial last row; cut the file back to its last newline
  for f in data/v4/sdp_sample_dev.csv data/v4/sdp_dev_full.csv; do
    [ -s "$f" ] && [ "$(tail -c 1 "$f" | od -An -c | tr -d ' ')" != '\n' ] && python3 -c "
import sys; p = sys.argv[1]; b = open(p, 'rb').read(); open(p, 'wb').write(b[:b.rfind(b'\n') + 1])" "$f"
  done
}

status_md() {
  {
    echo "# v4 checkpoint $(date '+%F %T %Z')"
    echo
    echo "battery $(cat "$BAT/capacity")% $(cat "$BAT/status"); reason: $1"
    echo
    echo "- O7 sample rows: $(($(wc -l < data/v4/sdp_sample_dev.csv) - 1)) of 999"
    [ -f data/v4/sdp_dev_full.csv ] && echo "- O7 full Dev-core rows: $(($(wc -l < data/v4/sdp_dev_full.csv) - 1))"
    echo "- O2 seeds saved: $(ls results/v4/o2_dev 2>/dev/null | grep -c 'json$')"
    echo "- T2 seeds saved: $(ls results/v4/t2_dev 2>/dev/null | grep -c 'json$')"
    echo
    echo "## Running when written"
    echo '```'
    for j in "${JOBS[@]}"; do pgrep -af -- "$j" | grep -v pgrep | cut -c1-140; done
    echo '```'
    echo
    echo "## Resume (each job skips finished units: O7 per region, O2 and T2 per seed)"
    echo '```'
    echo 'export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src'
    echo 'nice -n 15 .venv/bin/python versions/v4/scripts/v4_sdp_sample.py --max-workers 18 --max-big 18 --reserve-gb 16 --scope all 2>&1 | grep --line-buffered -v Warn >> data/v4/sdp_dev_full.log'
    echo 'nice -n 15 .venv/bin/python -m airoq.experiments.o2_dev --data data/v4/dataset_default_aug4.csv.gz --outdir results/v4/o2_dev 2>&1 | grep --line-buffered -v Warn >> results/v4/o2_dev.log'
    echo 'for s in 20261007 20261008 20261009 20261010 20261011; do OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python versions/v4/scripts/v4_t2_dev_job.py $s >> results/v4/t2_dev_$s.log 2>&1 & done'
    echo '# Qwen tasks stopped mid-run: rerun scripts/qwen-worker.sh with the same QWEN_ATTEMPT (see STATE.md)'
    echo '```'
  } > results/v4/CHECKPOINT.md
}

checkpoint() {
  for i in 1 2 3 4 5 6; do
    [ -e .git/index.lock ] || [ -e .git/MERGE_HEAD ] || break
    sleep 10
  done
  fix_tail
  status_md "$1"
  git add -- "${PATHS[@]}" 2>/dev/null
  git commit -q -m "v4 checkpoint: $1 (author: none)" -- "${PATHS[@]}" >/dev/null 2>&1 && echo "$(date +%T) checkpoint committed ($1)" || echo "$(date +%T) checkpoint: nothing new or git busy ($1)"
}

stop_all() {
  for sig in TERM KILL; do
    for j in "${JOBS[@]}"; do pkill -"$sig" -f -- "$j"; done
    [ "$sig" = TERM ] && sleep 20
  done
  command -v ollama >/dev/null && ollama stop qwen3-coder:30b >/dev/null 2>&1
}

last=$(date +%s)
checkpoint "guard start"
while true; do
  cap=$(cat "$BAT/capacity")
  if [ "$cap" -lt "$LOW" ]; then
    echo "$(date +%T) BATTERY $cap% < $LOW%: checkpoint, stop all jobs"
    checkpoint "battery $cap%, before stop"
    stop_all
    checkpoint "battery $cap%, all jobs stopped"
    echo "BATTERY STOP done at $(date +%T); resume commands in results/v4/CHECKPOINT.md"
    exit 0
  fi
  if [ $(( $(date +%s) - last )) -ge "$CK_EVERY" ]; then
    checkpoint "periodic"
    last=$(date +%s)
  fi
  sleep 60
done

#!/usr/bin/env bash
# The one-time v4 held-out evaluation (user approval Nov 20, D59). Waits for J5 and J6, then runs the frozen driver.
# usage: bash versions/v4/scripts/v4_heldout_eval.sh   (resumable: every step skips the seeds whose outputs exist)
cd "$(dirname "$0")/../../.." || exit 1
export PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
PY=.venv/bin/python
SEEDS="20261007 20261008 20261009 20261010 20261011"
HO_CORE=data/heldout/v4/dataset_v4_ho_core_aug4.csv.gz
HO_SDP=data/heldout/v4/sdp_ho_core.csv
HO_C4=data/heldout/v4/dataset_v4_ho_c4.csv.gz
HO_PAIRS=data/heldout/v4/pairs_v4_ho_c4.csv.gz
DEV_CORE=data/v4/dataset_default_aug4_t4in.csv.gz
DEV_SDP=data/v4/sdp_dev_full.csv
T2DIR=results/v4/t2_ho
step() { echo "$(date '+%F %T') $*"; }
step "waiting for J5 and J6"
until grep -q "J5 done" results/v4/build_ho_core.log 2>/dev/null && grep -q "J6 done" results/v4/build_ho_c4.log 2>/dev/null; do
  if ! pgrep -f "[v]4_build_ho.sh" >/dev/null; then
    grep -q "J5 done" results/v4/build_ho_core.log && grep -q "J6 done" results/v4/build_ho_c4.log && break
    step "a build stopped without finishing; see results/v4/build_ho_*.log"; exit 1
  fi
  sleep 60
done
for f in $HO_CORE $HO_SDP $HO_C4 $HO_PAIRS; do [ -f $f ] || { step "missing $f"; exit 1; }; done
step "builds finished; held-out rows: $(($(wc -l < $HO_SDP) - 1)) SDP bounds"
mkdir -p results/v4/eval_ho $T2DIR
pids=()
for s in $SEEDS; do  # core (T1, T3, T4) and T5, one process per seed
  OMP_NUM_THREADS=2 nice -n 10 $PY versions/v4/scripts/v4_eval_job.py run --tag ho --seed $s --ho-core $HO_CORE --ho-sdp $HO_SDP --ho-c4 $HO_C4 --ho-pairs $HO_PAIRS > results/v4/eval_ho/run_$s.log 2>&1 &
  pids+=($!)
done
for s in $SEEDS; do  # T2 members: forward selection and trees, then the ML-1 family
  ( OMP_NUM_THREADS=2 nice -n 10 $PY versions/v4/scripts/v4_t2_dev_job.py $s $DEV_CORE $T2DIR $HO_CORE $DEV_SDP $HO_SDP > $T2DIR/t2_$s.log 2>&1 &&
    T2_SINGLE=1 OMP_NUM_THREADS=2 nice -n 10 $PY versions/v4/scripts/v4_t2_dev_job.py $s $DEV_CORE $T2DIR $HO_CORE $DEV_SDP $HO_SDP > $T2DIR/t2_single_$s.log 2>&1 ) &
  pids+=($!)
done
fail=0
for p in "${pids[@]}"; do wait $p || fail=1; done
[ $fail = 0 ] || { step "a run failed; see results/v4/eval_ho/run_*.log and $T2DIR/*.log"; exit 1; }
step "runs finished; report"
OMP_NUM_THREADS=8 $PY versions/v4/scripts/v4_eval_job.py report --tag ho --n-boot 10000 --t2 $T2DIR --ho-core $HO_CORE --ho-sdp $HO_SDP > results/v4/eval_ho/report.log 2>&1 || { step "report failed; see results/v4/eval_ho/report.log"; exit 1; }
step "HELD-OUT EVALUATION DONE"
grep "^|" results/v4/eval_ho/report.log

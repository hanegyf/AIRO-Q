#!/usr/bin/env bash
# v4 held-out builds J5 (HO4-core, seed 20261301) and J6 (HO4-C, seed 20261302), after FREEZE v4 (D58).
# usage: bash versions/v4/scripts/v4_build_ho.sh core|c4 [JOBS]
# Each step is skipped when its output exists; the augmentation and SDP steps also resume inside a step.
# The steps repeat the development builds: Dev-core = build, v3 augmentation (VQE layers 1-3), v4 augmentation, SDP on all rows;
# Dev-C4 = build, v3 augmentation without VQE (t_ub, m_mp2, g_count, g_spread), pair solves (D29).
cd "$(dirname "$0")/../../.." || exit 1
set -e
export PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
PY=.venv/bin/python
JOBS=${2:-8}
step() { echo "$(date '+%F %T') $*"; }
if [ "$1" = core ]; then
  C=versions/v4/configs/v4_ho_core.yaml
  RAW=data/heldout/v4/dataset_v4_ho_core.csv.gz
  AUG=data/heldout/v4/dataset_v4_ho_core_aug.csv.gz
  AUG4=data/heldout/v4/dataset_v4_ho_core_aug4.csv.gz
  SDP=data/heldout/v4/sdp_ho_core.csv
  [ -f $RAW ] || { step "build $C"; $PY scripts/build_dataset.py --config $C --jobs $JOBS; }
  [ -f $AUG ] || { step "v3 augmentation"; $PY -m airoq.augment --config $C --data $RAW --out $AUG --jobs $JOBS --layers 1 2 3; }
  [ -f $AUG4 ] || { step "v4 augmentation"; $PY scripts/v4_augment_job.py --config $C --data $AUG --out $AUG4 --jobs $JOBS; }
  step "SDP bound, all rows"
  $PY versions/v4/scripts/v4_sdp_sample.py --scope all --config $C --data $AUG --out $SDP --max-workers ${SDP_WORKERS:-20} --max-big ${SDP_WORKERS:-20} --reserve-gb 12
  step "J5 done"
elif [ "$1" = c4 ]; then
  C=versions/v4/configs/v4_ho_c4.yaml
  RAW=data/heldout/v4/dataset_v4_ho_c4_raw.csv.gz
  OUT=data/heldout/v4/dataset_v4_ho_c4.csv.gz
  PAIRS=data/heldout/v4/pairs_v4_ho_c4.csv.gz
  if [ ! -f $OUT ]; then
    [ -f $RAW ] || { step "build $C"; $PY scripts/build_dataset.py --config $C --jobs $JOBS; mv $OUT $RAW; }
    step "v3 augmentation, no VQE"
    $PY -c "
import sys
from airo_qs.config import load_config
from airo_qs.data.dataset import load_dataset, save_dataset
from airoq.augment import augment_dataset
cfg = load_config('$C')
save_dataset(augment_dataset(load_dataset('$RAW'), cfg, $JOBS, vqe_layers=()), '$OUT')
"
  fi
  [ -f $PAIRS ] || { step "pair solves"; $PY -m airoq.t5.pair_build --config $C --data $OUT --out $PAIRS --jobs $JOBS; }
  step "J6 done"
fi

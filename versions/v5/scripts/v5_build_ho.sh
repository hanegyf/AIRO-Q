#!/usr/bin/env bash
# v5 held-out builds (after FREEZE v5): HO5-new (versions/v5/configs/v5_ho_new.yaml, seed 20261501, 6 new alloy systems) and
# HO5-core (versions/v5/configs/v5_ho_core.yaml, seed 20261502, the 10 development systems).
# usage: bash versions/v5/scripts/v5_build_ho.sh new|core [JOBS]
# Steps repeat the development pipeline: build (UHF + ED), v3 augmentation without VQE (t_ub, m_mp2, g_count, g_spread),
# v4 augmentation (Krylov, graph and probe signals), then the sector SDP on every region with 3 to 5 sites. Each step resumes.
cd "$(dirname "$0")/../../.." || exit 1
set -e
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
JOBS=${2:-4}
C=versions/v5/configs/v5_ho_$1.yaml
RAW=data/processed/dataset_v5_ho_$1.csv.gz
AUG=data/v5/ho_$1_aug.csv.gz
AUG4=data/v5/ho_$1_aug4.csv.gz
SEC=data/v5/sec_ho_$1.csv
step() { echo "$(date '+%F %T') $*"; }
[ -f $RAW ] || { step "build $C"; python3 -W ignore scripts/build_dataset.py --config $C --jobs $JOBS; }
[ -f $AUG ] || { step "v3 augmentation, no VQE"; python3 -W ignore -c "
from airo_qs.config import load_config
from airo_qs.data.dataset import load_dataset, save_dataset
from airoq.augment import augment_dataset
save_dataset(augment_dataset(load_dataset('$RAW'), load_config('$C'), $JOBS, vqe_layers=()), '$AUG')
"; }
[ -f $AUG4 ] || { step "v4 augmentation"; python3 -W ignore scripts/v4_augment_job.py --config $C --data $AUG --out $AUG4 --jobs $JOBS; }
step "sector SDP, regions with 3 to 5 sites"
python3 -W ignore scripts/v5_sdp_sector.py --data $AUG4 --config $C --out $SEC --max-n 5 --workers $JOBS
step "HO5-$1 done"

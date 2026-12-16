#!/usr/bin/env bash
# v7 held-out build: HO7-new (configs/v7_ho_new.yaml, seed 20261701, 6 new alloy systems). Outputs stay unread until FREEZE v7.
# usage: bash scripts/v7_build_ho.sh new [JOBS]
# Steps repeat the development pipeline: build (UHF + ED), v3 augmentation without VQE (t_ub, m_mp2, g_count, g_spread),
# v4 augmentation (Krylov, graph and probe signals), then the sector SDP on every region with 3 to 5 sites. Each step resumes.
cd "$(dirname "$0")/.." || exit 1
set -e
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
JOBS=${2:-4}
C=configs/v7_ho_$1.yaml
RAW=data/heldout/v7/dataset_v7_ho_$1.csv.gz
AUG=data/heldout/v7/ho_$1_aug.csv.gz
AUG4=data/heldout/v7/ho_$1_aug4.csv.gz
SEC=data/heldout/v7/sec_ho_$1.csv
mkdir -p data/heldout/v7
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
step "HO7-$1 done"

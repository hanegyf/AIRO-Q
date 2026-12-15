import copy
import functools

from airo_qs.config import load_config
from airo_qs.data.dataset import add_labels_and_splits, build_dataset
from airoq.augment import augment_dataset


@functools.lru_cache(maxsize=1)
def tiny_aug():
    # 24 base structures, about 750 regions, with labels, splits and the new signal columns
    cfg = copy.deepcopy(load_config("versions/v3/configs/v3.yaml"))
    cfg["seed"] = 515151
    cfg["data"]["n_base"] = 24
    df = add_labels_and_splits(build_dataset(cfg, n_jobs=4, verbose=False), cfg)
    return cfg, augment_dataset(df, cfg, n_jobs=4)


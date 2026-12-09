"""Patient-level, septic-status-stratified splits (train/val/cal/pool/test), deterministic given the seed."""
import numpy as np

NAMES = ["train", "val", "cal", "pool", "test"]


def make_split(septic, fractions, seed):
    """Return dict name -> sorted patient index array. Stratified by septic flag; all patients assigned exactly once."""
    rng = np.random.RandomState(seed)
    out = {k: [] for k in NAMES}
    for flag in (False, True):
        idx = np.where(septic == flag)[0]
        rng.shuffle(idx)
        n = len(idx)
        cuts = np.round(np.cumsum([fractions[k] for k in NAMES]) / sum(fractions[k] for k in NAMES) * n).astype(int)
        start = 0
        for k, c in zip(NAMES, cuts):
            out[k].append(idx[start:c]); start = c
    return {k: np.sort(np.concatenate(v)) for k, v in out.items()}

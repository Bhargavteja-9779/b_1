"""Loading PhysioNet/CinC Challenge 2019 training sets A and B into flat arrays (cached as .npz)."""
import glob, os
import numpy as np
import pandas as pd

VARS = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2", "BaseExcess", "HCO3", "FiO2", "pH", "PaCO2",
        "SaO2", "AST", "BUN", "Alkalinephos", "Calcium", "Chloride", "Creatinine", "Bilirubin_direct", "Glucose",
        "Lactate", "Magnesium", "Phosphate", "Potassium", "Bilirubin_total", "TroponinI", "Hct", "Hgb", "PTT", "WBC",
        "Fibrinogen", "Platelets"]
VITALS = VARS[:8]
STATIC = ["Age", "Gender", "Unit1", "Unit2", "HospAdmTime", "ICULOS"]
HOSPITALS = {"A": "training_setA", "B": "training_setB"}


class Raw:
    """Flat per-hospital container: X [R,34] (NaN=missing), S [R,6] static, y [R], offsets [N+1], pids [N]."""
    def __init__(self, X, S, y, offsets, pids):
        self.X, self.S, self.y, self.offsets, self.pids = X, S, y, offsets, pids

    @property
    def n_patients(self):
        return len(self.offsets) - 1

    @property
    def lengths(self):
        return np.diff(self.offsets)

    def septic(self):
        return np.array([self.y[self.offsets[i]:self.offsets[i + 1]].max() > 0 for i in range(self.n_patients)])

    def subset(self, idx):
        """New Raw containing only patients idx (in the given order)."""
        parts = [np.arange(self.offsets[i], self.offsets[i + 1]) for i in idx]
        rows = np.concatenate(parts)
        lens = np.array([len(p) for p in parts])
        off = np.concatenate([[0], np.cumsum(lens)])
        return Raw(self.X[rows], self.S[rows], self.y[rows], off, self.pids[idx])


def load_hospital(h, data_dir, cache_dir, fraction=1.0, seed=0):
    """Read all .psv files of hospital h. With fraction<1 a seeded stratified-free random subset of patients is kept."""
    os.makedirs(cache_dir, exist_ok=True)
    tag = f"raw_{h}_{fraction:.3f}_{seed}"
    cache = os.path.join(cache_dir, tag + ".npz")
    if os.path.exists(cache):
        z = np.load(cache, allow_pickle=True)
        return Raw(z["X"], z["S"], z["y"], z["offsets"], z["pids"])
    files = sorted(glob.glob(os.path.join(data_dir, HOSPITALS[h], "*.psv")))
    if not files:
        raise FileNotFoundError(f"No .psv files under {data_dir}/{HOSPITALS[h]}; run scripts/download_data.py")
    if fraction < 1.0:
        rng = np.random.RandomState(seed)
        keep = np.sort(rng.choice(len(files), int(round(fraction * len(files))), replace=False))
        files = [files[i] for i in keep]
    Xs, Ss, ys, lens, pids = [], [], [], [], []
    for f in files:
        df = pd.read_csv(f, sep="|")
        Xs.append(df[VARS].to_numpy(np.float32)); Ss.append(df[STATIC].to_numpy(np.float32))
        ys.append(df["SepsisLabel"].to_numpy(np.int8)); lens.append(len(df)); pids.append(os.path.basename(f)[:-4])
    raw = Raw(np.concatenate(Xs), np.concatenate(Ss), np.concatenate(ys), np.concatenate([[0], np.cumsum(lens)]).astype(np.int64),
              np.array(pids))
    np.savez_compressed(cache, X=raw.X, S=raw.S, y=raw.y, offsets=raw.offsets, pids=raw.pids)
    return raw

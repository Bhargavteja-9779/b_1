"""Strictly causal hourly feature construction.

Every feature at hour t of a stay uses only rows <= t of the same stay (forward fill, trailing windows).
No statistic is fitted here; imputation/scaling statistics are fitted on source-train only in the model code.
"""
import numpy as np
import pandas as pd
from src.data.loader import VARS, VITALS

LAB_GROUPS = {
    "gas": ["BaseExcess", "HCO3", "FiO2", "pH", "PaCO2", "SaO2"],
    "chem": ["AST", "BUN", "Alkalinephos", "Calcium", "Chloride", "Creatinine", "Bilirubin_direct", "Glucose", "Lactate",
             "Magnesium", "Phosphate", "Potassium", "Bilirubin_total", "TroponinI"],
    "heme": ["Hct", "Hgb", "PTT", "WBC", "Fibrinogen", "Platelets"],
}
STATIC_NAMES = ["Age", "Gender", "Unit1", "Unit2", "HospAdmTime", "ICULOS"]


def _grouped_roll(arr, pid, window, fn):
    df = pd.DataFrame(arr)
    r = getattr(df.groupby(pid).rolling(window, min_periods=1), fn)()
    return r.reset_index(level=0, drop=True).sort_index().to_numpy(np.float32)


def build_features(raw, featureset="full"):
    """Return (F float32 [R,D], names list, pid int [R], t int [R]). featureset in {'full','physio'}."""
    N = raw.n_patients
    R = len(raw.y)
    pid = np.repeat(np.arange(N), raw.lengths)
    t = np.arange(R) - raw.offsets[pid]
    X = raw.X
    obs = ~np.isnan(X)
    ff = pd.DataFrame(X).groupby(pid).ffill().to_numpy(np.float32)
    names, cols = [], []

    def add(name_list, arr):
        names.extend(name_list); cols.append(np.asarray(arr, np.float32).reshape(R, -1))

    add([f"{v}" for v in VARS], ff)
    if featureset == "full":
        idx = np.where(obs, t[:, None], -1)
        last = pd.DataFrame(idx).groupby(pid).cummax().to_numpy()
        stale = np.where(last >= 0, t[:, None] - last, t[:, None] + 1)
        add([f"stale_{v}" for v in VARS], stale)
    vit = ff[:, :len(VITALS)]
    add([f"{v}_min6" for v in VITALS], _grouped_roll(vit, pid, 6, "min"))
    add([f"{v}_max6" for v in VITALS], _grouped_roll(vit, pid, 6, "max"))
    add([f"{v}_mean6" for v in VITALS], _grouped_roll(vit, pid, 6, "mean"))
    lag = pd.DataFrame(vit).groupby(pid).shift(6).to_numpy(np.float32)
    add([f"{v}_d6" for v in VITALS], vit - lag)
    if featureset == "full":
        for g, vs in LAB_GROUPS.items():
            anyobs = obs[:, [VARS.index(v) for v in vs]].any(1).astype(np.float32)
            add([f"cnt12_{g}"], _grouped_roll(anyobs[:, None], pid, 12, "sum"))
    S = raw.S
    st_idx = [STATIC_NAMES.index(n) for n in (STATIC_NAMES if featureset == "full" else ["Age", "Gender", "Unit1", "Unit2"])]
    add([STATIC_NAMES[i] for i in st_idx], S[:, st_idx])
    hr, sbp, dbp = ff[:, VARS.index("HR")], ff[:, VARS.index("SBP")], ff[:, VARS.index("DBP")]
    temp, resp, wbc = ff[:, VARS.index("Temp")], ff[:, VARS.index("Resp")], ff[:, VARS.index("WBC")]
    with np.errstate(divide="ignore", invalid="ignore"):
        add(["shock_index"], hr / sbp)
    add(["pulse_pressure"], sbp - dbp)
    f1 = ((temp > 38) | (temp < 36)).astype(np.float32); f2 = (hr > 90).astype(np.float32)
    f3 = (resp > 20).astype(np.float32); f4 = ((wbc > 12) | (wbc < 4)).astype(np.float32)
    add(["sirs_temp", "sirs_hr", "sirs_resp", "sirs_wbc"], np.column_stack([f1, f2, f3, f4]))
    add(["sirs_count"], f1 + f2 + f3 + f4)
    F = np.concatenate(cols, 1)
    F[~np.isfinite(F)] = np.nan
    return F, names, pid, t

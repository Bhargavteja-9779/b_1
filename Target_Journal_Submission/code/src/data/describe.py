"""Dataset description tables (computed from the downloaded files only)."""
import os
import numpy as np
import pandas as pd
from src.data.loader import HOSPITALS, VARS


def describe(raws, results_dir):
    rows, miss, lens = [], {}, []
    for h, r in raws.items():
        sep = r.septic(); first = r.S[r.offsets[:-1]]
        L = r.lengths
        onset = np.array([np.argmax(r.y[r.offsets[i]:r.offsets[i + 1]] > 0) + 6 for i in np.where(sep)[0]])
        u1 = (first[:, 2] == 1); u2 = (first[:, 3] == 1)
        rows.append(dict(hospital=h, patients=r.n_patients, hourly_rows=len(r.y), septic=int(sep.sum()), septic_pct=100 * sep.mean(),
                         stay_hours_median=float(np.median(L)), stay_hours_q1=float(np.percentile(L, 25)), stay_hours_q3=float(np.percentile(L, 75)),
                         stay_hours_septic_median=float(np.median(L[sep])), stay_hours_nonseptic_median=float(np.median(L[~sep])),
                         age_median=float(np.median(first[:, 0])), male_pct=100 * float(np.mean(first[:, 1] == 1)),
                         unit_known_pct=100 * float(np.mean(~np.isnan(first[:, 2]))), micu_pct_of_known=100 * float(u1.sum() / max(1, (u1 | u2).sum())),
                         onset_hour_median=float(np.median(onset)), onset_hour_q1=float(np.percentile(onset, 25)), onset_hour_q3=float(np.percentile(onset, 75)),
                         label_rows_pct=100 * float(r.y.mean())))
        miss[h] = np.isfinite(r.X).mean(0)
        lens.append(pd.DataFrame(dict(hospital=h, length=L, septic=sep)))
    d = pd.DataFrame(rows); d.to_csv(os.path.join(results_dir, "dataset_stats.csv"), index=False)
    m = pd.DataFrame({"variable": VARS, **{f"observed_frac_{h}": miss[h] for h in miss}}); m.to_csv(os.path.join(results_dir, "observation_density.csv"), index=False)
    pd.concat(lens).to_csv(os.path.join(results_dir, "stay_lengths.csv"), index=False)
    return d

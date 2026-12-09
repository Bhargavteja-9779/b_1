"""Classical baseline: SIRS-criteria count (Temp, HR, Resp, WBC) at the current hour (no training)."""
import numpy as np


class SIRS:
    name = "sirs"
    n_params = 0

    def fit(self, F, y, offsets, tr_idx, va_idx, names, seed, cfg):
        self.col = names.index("sirs_count"); self.meta = dict(n_params=0)
        return self

    def predict(self, F, offsets, names):
        return F[:, names.index("sirs_count")].astype(np.float32)

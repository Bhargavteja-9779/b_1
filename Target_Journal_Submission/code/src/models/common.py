"""Shared model utilities."""
import numpy as np


def rows_of(offsets, idx):
    """Row indices of the patients in idx (sorted order of idx preserved)."""
    if len(idx) == 0:
        return np.array([], dtype=np.int64)
    return np.concatenate([np.arange(offsets[i], offsets[i + 1]) for i in idx])


class MedianScaler:
    """Median imputation + standardisation, fitted on source-train rows only (no target statistics)."""
    def fit(self, F):
        self.med = np.nanmedian(F, axis=0)
        self.med = np.where(np.isfinite(self.med), self.med, 0.0)
        Fi = np.where(np.isnan(F), self.med, F)
        self.mu = Fi.mean(0)
        self.sd = Fi.std(0)
        self.sd = np.where(self.sd < 1e-6, 1.0, self.sd)
        return self

    def transform(self, F):
        Fi = np.where(np.isnan(F), self.med, F)
        return ((Fi - self.mu) / self.sd).astype(np.float32)

    def state(self):
        return dict(med=self.med, mu=self.mu, sd=self.sd)

    @classmethod
    def from_state(cls, s):
        o = cls(); o.med, o.mu, o.sd = s["med"], s["mu"], s["sd"]; return o

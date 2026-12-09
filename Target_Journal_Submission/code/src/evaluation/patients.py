"""Patient-level view of hour-level scores: padded matrices and per-patient summaries."""
import numpy as np


class PatientSet:
    """Scores of a set of patients. Labels are carried for evaluation but label-free methods never read them."""

    def __init__(self, scores, offsets, y, idx, window=24):
        idx = np.asarray(idx)
        self.idx = idx
        self.lens = (offsets[idx + 1] - offsets[idx]).astype(np.int64)
        N, T = len(idx), int(self.lens.max())
        S = np.full((N, T), -np.inf, np.float32)
        Y = np.zeros((N, T), np.int8)
        for i, p in enumerate(idx):
            a, b = offsets[p], offsets[p + 1]
            S[i, :b - a] = scores[a:b]; Y[i, :b - a] = y[a:b]
        self.S, self.Y, self.N, self.T = S, Y, N, T
        self.mask = np.isfinite(S) | (np.arange(T)[None, :] < self.lens[:, None])
        self.septic = Y.max(1) > 0
        f = np.where(self.septic, Y.argmax(1), -1)
        self.ts = np.where(self.septic, f + 6, -1)          # official onset definition t_s = first label row + 6
        t = np.arange(T)[None, :]
        Sm = np.where(self.mask, S, -np.inf)
        self.maxfull = Sm.max(1)
        self.window = window
        self.set_window(window)
        pre = (t <= self.ts[:, None] - 1) & self.septic[:, None]
        self.maxpre = np.where(pre, Sm, -np.inf).max(1)
        self._pre = pre
        self.n_neg = int((~self.septic).sum()); self.n_pos = int(self.septic.sum())
        self._boot = {}

    def set_window(self, window):
        t = np.arange(self.T)[None, :]
        win = (t >= self.ts[:, None] - window) & (t <= self.ts[:, None] - 1) & self.septic[:, None]
        self.maxwin = np.where(win, np.where(self.mask, self.S, -np.inf), -np.inf).max(1)
        self.window = window

    def first_pre_exceed(self, tau):
        """Hour index of first pre-onset exceedance of tau for septic patients (nan otherwise)."""
        ex = (self.S >= tau) & self._pre
        has = ex.any(1)
        return np.where(has, ex.argmax(1), np.nan)

    # ---------------------------------------------------------------- policies
    def cooldown_counts(self, tau, R=12):
        above = (self.S >= tau) & self.mask
        last = np.full(self.N, -10 ** 6)
        cnt = np.zeros(self.N, np.int64)
        for t in range(self.T):
            fire = above[:, t] & (t - last >= R)
            last = np.where(fire, t, last); cnt += fire
        return cnt

    def boot_idx(self, B, seed=0):
        key = (B, seed)
        if key not in self._boot:
            rng = np.random.RandomState(seed)
            self._boot[key] = rng.randint(0, self.N, size=(B, self.N), dtype=np.int32)
        return self._boot[key]


def tau_from_count(max_asc, k):
    """Smallest tau such that count(max >= tau) <= k  (max_asc sorted ascending). np.inf if k < 0."""
    n = len(max_asc)
    if k < 0:
        return np.inf
    if k >= n:
        return -np.inf
    return float(np.nextafter(np.float32(max_asc[n - k - 1]), np.float32(np.inf)))

"""Causal GRU early-warning network (per-hour logit). CPU/CUDA/MPS aware."""
import copy, os, numpy as np
import torch, torch.nn as nn
from src.models.common import MedianScaler, rows_of
from src.utils import get_device


def _inputs(F, names):
    """Build the GRU input matrix from the feature matrix (values, observed-mask, log1p staleness, statics)."""
    from src.data.loader import VARS
    vi = [names.index(v) for v in VARS]
    cols = [F[:, vi]]
    if f"stale_{VARS[0]}" in names:
        si = [names.index(f"stale_{v}") for v in VARS]
        stale = F[:, si]
        cols += [(stale == 0).astype(np.float32), np.log1p(stale)]
    st = [n for n in ["Age", "Gender", "Unit1", "Unit2", "HospAdmTime", "ICULOS"] if n in names]
    cols.append(F[:, [names.index(n) for n in st]])
    return np.concatenate(cols, 1).astype(np.float32)


class Net(nn.Module):
    def __init__(self, d_in, hidden):
        super().__init__()
        self.gru = nn.GRU(d_in, hidden, batch_first=True)
        self.head = nn.Sequential(nn.Linear(hidden, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, x):
        h, _ = self.gru(x)
        return self.head(h).squeeze(-1)


def _batches(idx, lens, bs, rng):
    idx = rng.permutation(idx)
    chunks = [idx[i:i + bs * 20] for i in range(0, len(idx), bs * 20)]
    out = []
    for c in chunks:
        c = c[np.argsort(lens[c])]
        out += [c[i:i + bs] for i in range(0, len(c), bs)]
    rng.shuffle(out)
    return out


def _pad(X, offsets, pats, y=None):
    lens = offsets[pats + 1] - offsets[pats]
    T = lens.max()
    xb = np.zeros((len(pats), T, X.shape[1]), np.float32)
    mb = np.zeros((len(pats), T), np.float32)
    yb = np.zeros((len(pats), T), np.float32)
    for i, p in enumerate(pats):
        a, b = offsets[p], offsets[p + 1]
        xb[i, :b - a] = X[a:b]; mb[i, :b - a] = 1
        if y is not None: yb[i, :b - a] = y[a:b]
    return torch.from_numpy(xb), torch.from_numpy(mb), torch.from_numpy(yb)


class GRU:
    name = "gru"

    def fit(self, F, y, offsets, tr_idx, va_idx, names, seed, cfg):
        g = cfg["gru"]
        torch.set_num_threads(max(1, torch.get_num_threads()))
        self.dev = get_device() if str(get_device()) != "mps" else torch.device("cpu")
        tr_rows = rows_of(offsets, tr_idx)
        X = _inputs(F, names)
        # scaling statistics from source-train rows only; masks (0/1) are left to the scaler too (harmless)
        self.sc = MedianScaler().fit(X[tr_rows])
        Xs = self.sc.transform(X)
        torch.manual_seed(seed); rng = np.random.RandomState(seed)
        self.net = Net(Xs.shape[1], g["hidden"]).to(self.dev)
        opt = torch.optim.Adam(self.net.parameters(), lr=g["lr"])
        lens = np.diff(offsets)
        best, best_state, bad = np.inf, None, 0
        self.history = []
        lossf = nn.BCEWithLogitsLoss(reduction="none")
        for ep in range(g["epochs"]):
            self.net.train()
            trl = trn = 0.0
            for b in _batches(tr_idx, lens, g["batch_size"], rng):
                xb, mb, yb = _pad(Xs, offsets, b, y)
                xb, mb, yb = xb.to(self.dev), mb.to(self.dev), yb.to(self.dev)
                loss = (lossf(self.net(xb), yb) * mb).sum() / mb.sum()
                opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(self.net.parameters(), 1.0); opt.step()
                trl += float(loss) * float(mb.sum()); trn += float(mb.sum())
            self.net.eval(); tot = n = 0.0
            with torch.no_grad():
                for b in _batches(va_idx, lens, 256, rng):
                    xb, mb, yb = _pad(Xs, offsets, b, y)
                    xb, mb, yb = xb.to(self.dev), mb.to(self.dev), yb.to(self.dev)
                    tot += float((lossf(self.net(xb), yb) * mb).sum()); n += float(mb.sum())
            vl = tot / n
            self.history.append(dict(epoch=ep + 1, val_loss=float(vl), train_loss=float(trl / trn)))
            if vl < best - 1e-5:
                best, best_state, bad = vl, copy.deepcopy(self.net.state_dict()), 0
            else:
                bad += 1
                if bad >= g["patience"]: break
        self.net.load_state_dict(best_state)
        self.meta = dict(n_params=int(sum(p.numel() for p in self.net.parameters())), val_loss=float(best), epochs_run=ep + 1,
                         device=str(self.dev), history=self.history)
        return self

    def predict(self, F, offsets, names):
        torch.set_num_threads(int(os.environ.get("SMC_THREADS", "4")))
        X = self.sc.transform(_inputs(F, names))
        out = np.zeros(len(F), np.float32)
        lens = np.diff(offsets)
        order = np.argsort(lens)
        self.net.eval()
        with torch.no_grad():
            for i in range(0, len(order), 256):
                b = order[i:i + 256]
                xb, mb, _ = _pad(X, offsets, b)
                lo = self.net(xb.to(self.dev)).cpu().numpy()
                for j, p in enumerate(b):
                    a, e = offsets[p], offsets[p + 1]
                    out[a:e] = lo[j, :e - a]
        return out


REGISTRY = None

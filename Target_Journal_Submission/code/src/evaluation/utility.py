"""PhysioNet/CinC Challenge 2019 normalized utility score, re-implemented (vectorised) from the published definition
(Reyna et al., Crit Care Med 2020): u_tp max 1 at t_s-6, 0 at t_s-12 and t_s+3, u_fp=-0.05, u_fn=-2 at t_s+3, u_tn=0.
Not the official code; consistency is verified in tests/test_utility.py (optimal=1, inaction=0)."""
import numpy as np


def _total(pred, mask, septic, ts):
    N, T = pred.shape
    dt = np.arange(T)[None, :] - ts[:, None]
    tp = np.where(dt <= -6, np.maximum(dt / 6.0 + 2.0, -0.05), -dt / 9.0 + 1.0 / 3.0)
    fn = np.where(dt <= -6, 0.0, (-2.0 / 9.0) * dt - 4.0 / 3.0)
    within = dt <= 3
    u_sep = np.where(pred, tp, fn) * within
    u_non = np.where(pred, -0.05, 0.0)
    U = np.where(septic[:, None], u_sep, u_non) * mask
    return float(U.sum())


def normalized_utility(ps, tau):
    pred = (ps.S >= tau) & ps.mask
    dt = np.arange(ps.T)[None, :] - ps.ts[:, None]
    opt = (dt >= -12) & (dt <= 3) & ps.septic[:, None] & ps.mask
    u = _total(pred, ps.mask, ps.septic, ps.ts)
    u0 = _total(np.zeros_like(pred), ps.mask, ps.septic, ps.ts)
    uo = _total(opt, ps.mask, ps.septic, ps.ts)
    return (u - u0) / (uo - u0)

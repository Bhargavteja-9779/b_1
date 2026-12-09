"""Threshold-setting methods (pre-registered, section 9). All thresholds are on the patient-maximum score of the
first-alert policy unless stated. Label-free methods receive only unlabeled arrays."""
import numpy as np
from scipy import stats
from src.evaluation.patients import tau_from_count


def dkw_eps(n, delta):
    return float(np.sqrt(np.log(1.0 / delta) / (2.0 * n)))


def tau_src(src_cal, alpha):
    """SRC: smallest tau with FAI_S(tau) <= alpha on labeled source-cal negatives."""
    m = np.sort(src_cal.maxfull[~src_cal.septic]); return tau_from_count(m, int(np.floor(alpha * len(m) + 1e-9)))


def src_incidence(src_cal, tau):
    return float((src_cal.maxfull >= tau).mean())


def tau_uq(pool_max, target_incidence):
    """UQ: label-free quantile matching of total patient alert incidence."""
    m = np.sort(pool_max); return tau_from_count(m, int(np.floor(target_incidence * len(m) + 1e-9)))


def tau_pb(pool_max, alpha, pi_max, eps=0.0):
    """PB (eps=0) / PB-DKW (eps=DKW slack): a_hat(tau) + eps <= alpha (1 - pi_max)  =>  FAI <= alpha."""
    q = alpha * (1.0 - pi_max) - eps
    m = np.sort(pool_max)
    return tau_from_count(m, int(np.floor(q * len(m) + 1e-9))) if q >= 0 else np.inf


from functools import lru_cache


@lru_cache(maxsize=None)
def cp_max_k(n, alpha, delta):
    """Largest event count k with one-sided Clopper-Pearson upper bound (confidence 1-delta) <= alpha, out of n."""
    if n == 0: return -1
    ub = lambda k: 1.0 if k == n else stats.beta.ppf(1 - delta, k + 1, n - k)
    if ub(0) > alpha: return -1
    lo, hi = 0, n
    while lo < hi:                       # ub is monotone increasing in k
        mid = (lo + hi + 1) // 2
        if ub(mid) <= alpha: lo = mid
        else: hi = mid - 1
    return lo


def tau_local(neg_max, alpha, delta=None):
    """LOCAL-n: plug-in (delta=None) or one-sided Clopper-Pearson upper bound <= alpha, on n labeled non-septic maxima."""
    m = np.sort(neg_max); n = len(m)
    if n == 0:
        return np.inf
    k = int(np.floor(alpha * n + 1e-9)) if delta is None else cp_max_k(n, float(alpha), float(delta))
    return tau_from_count(m, k)


def tau_iw(src_neg_max, weights, alpha):
    """IW: weighted FAI on source-cal negatives <= alpha."""
    o = np.argsort(src_neg_max); m = src_neg_max[o]; w = weights[o]
    tot = w.sum(); tail = np.cumsum(w[::-1])[::-1]       # tail[i] = sum_{j>=i} w_j
    # count(M>=tau) tail mass for tau just above m[i-1]: choose smallest i with tail[i]/tot <= alpha
    ok = np.where(tail / tot <= alpha)[0]
    if len(ok) == 0:
        return np.inf
    i = ok[0]
    return float(np.nextafter(np.float32(m[i - 1]), np.float32(np.inf))) if i > 0 else -np.inf


def tau_oracle(test, alpha):
    m = np.sort(test.maxfull[~test.septic]); return tau_from_count(m, int(np.floor(alpha * len(m) + 1e-9)))


def tau_uq_rate(pool, src_cal, tau_s, R=12, iters=40):
    """UQ for the cooldown policy: match alerts per 100 patient-days on the unlabeled pool to the source-cal rate at tau_s."""
    target = src_cal.cooldown_counts(tau_s, R).sum() / src_cal.lens.sum()
    finite = pool.S[np.isfinite(pool.S)]
    lo, hi = float(finite.min()), float(finite.max()) + 1e-3
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        rate = pool.cooldown_counts(mid, R).sum() / pool.lens.sum()
        if rate > target: lo = mid
        else: hi = mid
    return hi


def density_ratio_weights(src_feats, tgt_feats, clip=20.0, seed=0):
    """Covariate-shift importance weights w(x)=p_T(x)/p_S(x) for source rows via a logistic domain classifier."""
    from sklearn.linear_model import LogisticRegression
    X = np.vstack([src_feats, tgt_feats]); d = np.r_[np.zeros(len(src_feats)), np.ones(len(tgt_feats))]
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Xs = (X - mu) / sd
    clf = LogisticRegression(max_iter=300, C=1.0, random_state=seed).fit(Xs, d)
    p = clf.predict_proba(Xs[:len(src_feats)])[:, 1]
    w = (p / (1 - p + 1e-9)) * (len(src_feats) / len(tgt_feats))
    w = np.clip(w, 0, clip)
    return w / w.mean()

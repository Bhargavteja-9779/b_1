"""Statistical helpers: Clopper-Pearson, Wilcoxon, Holm, rank-biserial, paired bootstrap."""
import numpy as np
from scipy import stats


def clopper_pearson(k, n, conf=0.95):
    if n == 0: return (np.nan, np.nan)
    a = (1 - conf) / 2
    lo = 0.0 if k == 0 else stats.beta.ppf(a, k, n - k + 1)
    hi = 1.0 if k == n else stats.beta.ppf(1 - a, k + 1, n - k)
    return float(lo), float(hi)


def holm(pvals):
    p = np.asarray(pvals, float); order = np.argsort(p); m = len(p); adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, (m - r) * p[i]); adj[i] = min(1.0, run)
    return adj.tolist()


def wilcoxon_paired(x, y, alternative="two-sided"):
    """Wilcoxon signed-rank on paired seed-level values; returns statistic, p, rank-biserial effect size, mean diff."""
    x, y = np.asarray(x, float), np.asarray(y, float); d = x - y
    if np.allclose(d, 0): return dict(stat=0.0, p=1.0, rbc=0.0, mean_diff=0.0, n=len(d))
    res = stats.wilcoxon(x, y, alternative=alternative, method="exact" if len(d) <= 25 else "approx")
    pos = stats.rankdata(np.abs(d[d != 0]))[d[d != 0] > 0].sum(); tot = stats.rankdata(np.abs(d[d != 0])).sum()
    rbc = (2 * pos / tot) - 1 if tot > 0 else 0.0
    return dict(stat=float(res.statistic), p=float(res.pvalue), rbc=float(rbc), mean_diff=float(d.mean()), n=int(len(d)))


def paired_boot_ci(d, B=10000, seed=0):
    d = np.asarray(d, float); rng = np.random.RandomState(seed)
    m = rng.choice(d, size=(B, len(d)), replace=True).mean(1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def binom_one_sided(k, n, p0):
    """P(X <= k) ... H0: coverage <= p0 vs H1: coverage > p0 -> p = P(X >= k | p0)."""
    return float(stats.binomtest(k, n, p0, alternative="greater").pvalue)

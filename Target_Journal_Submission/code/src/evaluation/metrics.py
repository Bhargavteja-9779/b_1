"""Operating-point metrics at a threshold, hour-level discrimination, calibration and cluster-bootstrap CIs."""
import warnings
import numpy as np
warnings.filterwarnings("ignore", message="All-NaN slice encountered")
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from src.evaluation.utility import normalized_utility


def operating_point(ps, tau, R=12):
    pos, neg = ps.septic, ~ps.septic
    inc = ps.maxfull >= tau
    fai = float(inc[neg].mean()) if neg.any() else np.nan
    sens = float((ps.maxwin[pos] >= tau).mean()) if pos.any() else np.nan
    cnt = ps.cooldown_counts(tau, R)
    rate = float(100.0 * 24 * cnt.sum() / ps.lens.sum())
    pre_alert = (ps.maxpre >= tau) & pos
    tp, fp = int(pre_alert.sum()), int(inc[neg].sum())
    first = ps.first_pre_exceed(tau)
    lead = ps.ts - first
    return dict(tau=float(tau), fai=fai, sens=sens, rate=rate, incidence=float(inc.mean()),
                ppv=float(tp / (tp + fp)) if tp + fp > 0 else np.nan,
                lead_med=float(np.nanmedian(lead)) if np.isfinite(lead).any() else np.nan,
                util=float(normalized_utility(ps, tau)))


def boot_operating_point(ps, tau, B, R=12, seed=0):
    """Percentile cluster-bootstrap (patients as clusters) 95% CIs for FAI, sensitivity and alert rate."""
    ix = ps.boot_idx(B, seed)
    if not hasattr(ps, "_bc") or ps._bc[0] != (B, seed):
        neg = ~ps.septic
        ps._bc = ((B, seed), neg[ix].sum(1).astype(np.float64), ps.septic[ix].sum(1).astype(np.float64),
                  ps.lens[ix].sum(1).astype(np.float64))
    _, nneg_b, npos_b, len_b = ps._bc
    fa = ((ps.maxfull >= tau) & ~ps.septic)
    se = ((ps.maxwin >= tau) & ps.septic)
    cnt = ps.cooldown_counts(tau, R)
    fai = fa[ix].sum(1) / np.maximum(nneg_b, 1)
    sens = se[ix].sum(1) / np.maximum(npos_b, 1)
    rate = 2400.0 * cnt[ix].sum(1) / len_b
    q = lambda a: (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5)))
    return dict(fai_ci=q(fai), sens_ci=q(sens), rate_ci=q(rate))


def ece(y, p, bins=10):
    edges = np.quantile(p, np.linspace(0, 1, bins + 1)); edges[-1] += 1e-9
    tot = 0.0
    for i in range(bins):
        m = (p >= edges[i]) & (p < edges[i + 1])
        if m.sum(): tot += m.sum() * abs(y[m].mean() - p[m].mean())
    return float(tot / len(p))


def hour_level(ps_scores, ps_y):
    """Hour-level AUROC / AUPRC for flat arrays (scores are log-odds or counts)."""
    out = dict(auroc=float(roc_auc_score(ps_y, ps_scores)), auprc=float(average_precision_score(ps_y, ps_scores)))
    return out

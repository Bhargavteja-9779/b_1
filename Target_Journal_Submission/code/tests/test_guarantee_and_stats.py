"""Monte-Carlo check that the PB-DKW rule delivers its stated guarantee on synthetic data where the identity assumptions hold,
and unit tests for the statistics helpers and the coverage engine."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.evaluation.calibration import tau_pb, dkw_eps, cp_max_k, tau_local
from src.statistics.stats import clopper_pearson, holm, wilcoxon_paired, binom_one_sided


def _population(rng, n, pi, shift):
    sep = rng.rand(n) < pi
    mx = np.where(sep, rng.normal(1.2 + shift, 1, n), rng.normal(shift, 1, n))
    return mx, sep


def test_pbdkw_coverage_synthetic():
    """Population FAI(tau) is computed from a very large reference sample; the rule must achieve FAI <= alpha in >= 95% of draws
    when the true prevalence is below pi_max (the guarantee is one-sided and conservative)."""
    rng = np.random.RandomState(1); alpha, pi_max = 0.10, 0.15
    ref, ref_s = _population(rng, 400000, 0.08, 0.3)
    neg_ref = np.sort(ref[~ref_s]); fai = lambda t: (len(neg_ref) - np.searchsorted(neg_ref, t, "left")) / len(neg_ref)
    ok = []
    for _ in range(300):
        mx, s = _population(rng, 1000, 0.08, 0.3)
        t = tau_pb(mx, alpha, pi_max, dkw_eps(1000, 0.05))
        ok.append(fai(t) <= alpha if np.isfinite(t) else True)
    assert np.mean(ok) >= 0.95


def test_pb_degrades_gracefully_when_prevalence_exceeds_bound():
    """Worst case S_full = 0 (septic stays never alert): FAI = a/(1-pi) = alpha*(1-pi_max)/(1-pi) > alpha iff pi > pi_max.
    With S_full > 0 the same rule is protected (identity bound is sufficient, not necessary)."""
    rng = np.random.RandomState(2); alpha, pi_max, pi = 0.10, 0.06, 0.30
    def draw(n, adversarial):
        sep = rng.rand(n) < pi
        mx = np.where(sep, rng.normal(-6 if adversarial else 1.2, 1, n), rng.normal(0, 1, n))
        return mx, sep
    for adversarial in (True, False):
        ref, ref_s = draw(400000, adversarial)
        neg_ref = np.sort(ref[~ref_s]); fai = lambda t: (len(neg_ref) - np.searchsorted(neg_ref, t, "left")) / len(neg_ref)
        mx, s = draw(20000, adversarial)
        f = fai(tau_pb(mx, alpha, pi_max))
        if adversarial:
            assert abs(f - alpha * (1 - pi_max) / (1 - pi)) < 0.006 and f > alpha
        else:
            assert f < alpha


def test_cp_max_k_matches_definition():
    from scipy import stats
    n, a, d = 300, 0.1, 0.05
    k = cp_max_k(n, a, d)
    assert stats.beta.ppf(1 - d, k + 1, n - k) <= a < stats.beta.ppf(1 - d, k + 2, n - k - 1)


def test_clopper_pearson_known_values():
    lo, hi = clopper_pearson(0, 10); assert lo == 0.0 and abs(hi - 0.3084) < 5e-4
    lo, hi = clopper_pearson(5, 10); assert abs(lo - 0.1871) < 5e-4 and abs(hi - 0.8129) < 5e-4


def test_holm_monotone_and_bounded():
    p = [0.01, 0.04, 0.03, 0.5]; q = holm(p)
    assert all(qi >= pi for qi, pi in zip(q, p)) and max(q) <= 1.0
    assert abs(q[0] - 0.04) < 1e-12                                   # 4 * 0.01


def test_wilcoxon_direction():
    x = np.arange(1, 11) + 5.0; y = np.arange(1, 11) * 1.0
    r = wilcoxon_paired(x, y, "greater"); assert r["p"] < 0.01 and r["mean_diff"] == 5.0 and r["rbc"] == 1.0
    assert wilcoxon_paired(y, x, "greater")["p"] > 0.9


def test_binomial_helper():
    assert binom_one_sided(95, 100, 0.95) > 0.4 and binom_one_sided(100, 100, 0.95) < 0.01

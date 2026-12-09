import numpy as np, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.evaluation.patients import tau_from_count
from src.evaluation.calibration import tau_pb, dkw_eps, tau_local, tau_iw


def test_tau_from_count_exact():
    m = np.sort(np.array([1., 2., 3., 4., 5.], np.float32))
    for k in range(0, 5):
        t = tau_from_count(m, k); assert (m >= t).sum() <= k
    assert tau_from_count(m, 5) == -np.inf and tau_from_count(m, -1) == np.inf


def test_ties_respected():
    m = np.sort(np.array([1., 2., 2., 2., 5.], np.float32))
    t = tau_from_count(m, 2); assert (m >= t).sum() <= 2     # cannot split the tie of three 2's


def test_pb_bound_identity():
    rng = np.random.RandomState(0); n = 20000; pi = 0.07
    sep = rng.rand(n) < pi
    mx = np.where(sep, rng.normal(1.0, 1, n), rng.normal(0, 1, n))
    tau = tau_pb(mx, alpha=0.10, pi_max=0.15)
    fai = (mx[~sep] >= tau).mean()
    assert fai <= 0.10 + 0.01 and (mx >= tau).mean() <= 0.10 * 0.85 + 1e-3


def test_dkw_and_local():
    assert abs(dkw_eps(1000, 0.05) - np.sqrt(np.log(20) / 2000)) < 1e-12
    m = np.random.RandomState(1).normal(size=500)
    assert tau_local(m, 0.1, delta=0.05) >= tau_local(m, 0.1, None)   # CP variant is more conservative


def test_iw_uniform_weights_equals_plugin():
    m = np.random.RandomState(2).normal(size=1000).astype(np.float32)
    assert abs(tau_iw(m, np.ones(1000), 0.1) - tau_local(m, 0.1)) < 1e-6

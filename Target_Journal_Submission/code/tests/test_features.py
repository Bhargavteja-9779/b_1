import numpy as np, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.data.loader import Raw, VARS
from src.preprocessing.features import build_features


def _raw(n=3, seed=0):
    rng = np.random.RandomState(seed); lens = rng.randint(10, 25, n); R = lens.sum()
    X = rng.normal(size=(R, 34)).astype(np.float32); X[rng.rand(R, 34) < 0.6] = np.nan
    S = np.column_stack([rng.randint(30, 90, R), rng.randint(0, 2, R), rng.randint(0, 2, R), rng.randint(0, 2, R), -rng.rand(R),
                         np.concatenate([np.arange(1, l + 1) for l in lens])]).astype(np.float32)
    y = np.zeros(R, np.int8); off = np.concatenate([[0], np.cumsum(lens)]); return Raw(X, S, y, off, np.array([f"p{i}" for i in range(n)]))


def test_causality_future_rows_do_not_change_past_features():
    raw = _raw()
    F, names, _, _ = build_features(raw, "full")
    # truncate every patient to its first 8 rows
    rows = np.concatenate([np.arange(raw.offsets[i], raw.offsets[i] + 8) for i in range(raw.n_patients)])
    tr = Raw(raw.X[rows], raw.S[rows], raw.y[rows], np.arange(raw.n_patients + 1) * 8, raw.pids)
    Ft, _, _, _ = build_features(tr, "full")
    for i in range(raw.n_patients):
        a = raw.offsets[i]
        assert np.allclose(np.nan_to_num(F[a:a + 8], nan=-7), np.nan_to_num(Ft[i * 8:(i + 1) * 8], nan=-7), atol=1e-4)


def test_physio_has_no_measurement_process_features():
    raw = _raw(); _, names, _, _ = build_features(raw, "physio")
    assert not any(n.startswith("stale_") or n.startswith("cnt12_") or n in ("ICULOS", "HospAdmTime") for n in names)

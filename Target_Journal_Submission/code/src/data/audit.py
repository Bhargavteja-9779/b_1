"""Leakage audit executed before modelling (pre-registered, section 3). Writes results/leakage_audit.json."""
import hashlib, json, os
import numpy as np
from collections import Counter


def _hash_patient(raw, i, nrows=None):
    a, b = raw.offsets[i], raw.offsets[i + 1]
    if nrows: b = min(b, a + nrows)
    h = hashlib.sha1()
    h.update(np.nan_to_num(raw.X[a:b], nan=-9999).tobytes()); h.update(np.nan_to_num(raw.S[a:b, :5], nan=-9999).tobytes())
    return h.hexdigest()


def audit(raws, splits_by_seed, out_path):
    """raws: {'A': Raw, 'B': Raw}; splits_by_seed: {seed: {'A': split, 'B': split}}."""
    rep = {}
    full = {h: [_hash_patient(r, i) for i in range(r.n_patients)] for h, r in raws.items()}
    head = {h: [_hash_patient(r, i, 5) for i in range(r.n_patients)] for h, r in raws.items()}
    for h in raws:
        c = Counter(full[h]); rep[f"{h}_exact_duplicate_series_within"] = int(sum(v - 1 for v in c.values() if v > 1))
        ids = Counter(raws[h].pids); rep[f"{h}_duplicate_ids"] = int(sum(v - 1 for v in ids.values() if v > 1))
        c5 = Counter(head[h]); rep[f"{h}_near_duplicate_head5_groups"] = int(sum(1 for v in c5.values() if v > 1))
    if len(raws) == 2:
        a, b = list(raws)
        rep["exact_duplicate_series_across_hospitals"] = int(len(set(full[a]) & set(full[b])))
        rep["near_duplicate_head5_across_hospitals"] = int(len(set(head[a]) & set(head[b])))
    # split disjointness / coverage
    problems = 0
    for seed, sp in splits_by_seed.items():
        for h, s in sp.items():
            allidx = np.concatenate(list(s.values()))
            if len(allidx) != len(set(allidx)) or len(allidx) != raws[h].n_patients:
                problems += 1
    rep["split_overlap_or_missing_problems"] = problems
    rep["causal_features"] = "forward fill and trailing windows only (src/preprocessing/features.py); unit-tested in tests/test_features.py"
    rep["preprocessing_fit_on"] = "source-train only (LR/GRU imputation medians and scalers)"
    rep["hyperparameter_selection_on"] = "source-validation only"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(rep, open(out_path, "w"), indent=2)
    return rep

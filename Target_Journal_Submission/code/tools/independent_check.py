"""Independent re-computation of headline quantities for a few (direction, seed) cells.

Purpose: guard against a bug in the pipeline's vectorised evaluation code (src/evaluation/patients.py, calibration.py).
Only the *inputs* are shared with the pipeline (hourly scores written by the trained models, hourly labels, the patient
split). Everything else - patient maxima, the first-alert policy, FAI, timely sensitivity, the SRC and PB-DKW thresholds -
is re-implemented here with plain Python loops from the definitions in the manuscript, without calling the pipeline's
evaluation functions.

Usage:  python tools/independent_check.py [--cfg config/default.yaml] [--model gbdt] [--seeds 11 23]
Writes results/independent_check_<model>.csv and prints the maximum absolute difference to results/raw_results.csv.
"""
import argparse, math, os, sys
import numpy as np, pandas as pd, yaml

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from src.data.loader import load_hospital, HOSPITALS          # inputs only
from src.data.splits import make_split                        # inputs only (patient assignment)
from src.training.pipeline import load_scores                 # inputs only (model scores)


def patients(raw, scores, idx):
    """list of (score_list, label_list) for the given patient indices; plain python."""
    out = []
    for p in idx:
        a, b = int(raw.offsets[p]), int(raw.offsets[p + 1])
        out.append((list(map(float, scores[a:b])), list(map(int, raw.y[a:b]))))
    return out


def is_septic(lab):
    return any(v > 0 for v in lab)


def onset(lab):
    """t_s = first label row + 6 (official definition)"""
    return next(i for i, v in enumerate(lab) if v > 0) + 6


def pmax(sc):
    return max(sc)


def fai_at(P, tau):
    neg = [p for p in P if not is_septic(p[1])]
    return sum(1 for sc, _ in neg if pmax(sc) >= tau) / len(neg)


def sens_at(P, tau, window=24):
    pos = [p for p in P if is_septic(p[1])]
    hit = 0
    for sc, lab in pos:
        ts = onset(lab)
        lo, hi = max(0, ts - window), min(len(sc) - 1, ts - 1)
        if any(sc[t] >= tau for t in range(lo, hi + 1)):
            hit += 1
    return hit / len(pos)


def succ32(v):
    """next representable single-precision value above v (scores are stored as float32)"""
    return float(np.nextafter(np.float32(v), np.float32(np.inf)))


def candidate_taus(values):
    """every threshold that can change the alert set: each observed value and the single-precision value just above it.
    Convention (manuscript, Threshold-setting methods): tau is the *smallest* such threshold that satisfies the constraint."""
    v = sorted(set(values))
    return sorted(set(v) | {succ32(x) for x in v})


def tau_src(Pcal, alpha):
    neg_max = [pmax(sc) for sc, lab in Pcal if not is_septic(lab)]
    n = len(neg_max)
    for tau in candidate_taus(neg_max):                       # ascending: first (smallest) feasible threshold
        if sum(1 for m in neg_max if m >= tau) / n <= alpha + 1e-12:
            return tau


def tau_pbdkw(Ppool, alpha, pi_max, delta):
    mx = [pmax(sc) for sc, _ in Ppool]                        # labels are never read
    n = len(mx); eps = math.sqrt(math.log(1 / delta) / (2 * n))
    for tau in candidate_taus(mx):
        if sum(1 for m in mx if m >= tau) / n + eps <= alpha * (1 - pi_max) + 1e-12:
            return tau
    return math.inf


def run(cfg, model, seeds, say=print):
    """Compare the independent implementation with results/raw_results.csv; writes results/independent_check_<model>.csv."""
    alpha, pi_max, delta = 0.10, cfg["pi_max"], cfg["delta"]
    raws = {h: load_hospital(h, cfg["data_dir"], cfg["processed_dir"], cfg["patient_fraction"], 0) for h in HOSPITALS}
    raw_res = pd.read_csv(os.path.join(cfg["results_dir"], "raw_results.csv"))
    rows = []
    for seed in seeds:
        sp = {h: make_split(raws[h].septic(), cfg["split"], seed) for h in HOSPITALS}
        for s, t in (("A", "B"), ("B", "A"), ("A", "A"), ("B", "B")):
            sc_s = load_scores(cfg, "full", model, s, seed)[s]; sc_t = load_scores(cfg, "full", model, s, seed)[t]
            Pcal = patients(raws[s], sc_s, sp[s]["cal"]); Ppool = patients(raws[t], sc_t, sp[t]["pool"]); Ptest = patients(raws[t], sc_t, sp[t]["test"])
            for name, tau in (("SRC", tau_src(Pcal, alpha)), ("PB-DKW", tau_pbdkw(Ppool, alpha, pi_max, delta))):
                f, se = (fai_at(Ptest, tau), sens_at(Ptest, tau)) if math.isfinite(tau) else (0.0, 0.0)
                ref = raw_res[(raw_res.exp == "E1") & (raw_res.model == model) & (raw_res.featureset == "full") & (raw_res.seed == seed) & (raw_res.source == s)
                              & (raw_res.target == t) & (raw_res.perturb == "none") & (raw_res.alpha.round(4) == alpha) & (raw_res.cooldown == 12)
                              & (raw_res.window == 24) & (raw_res.method == name)]
                assert len(ref) == 1, (seed, s, t, name, len(ref))
                rows.append(dict(model=model, seed=seed, source=s, target=t, method=name, fai_indep=f, fai_pipeline=float(ref.fai.iloc[0]),
                                 sens_indep=se, sens_pipeline=float(ref.sens.iloc[0])))
    d = pd.DataFrame(rows); d["abs_diff_fai"] = (d.fai_indep - d.fai_pipeline).abs(); d["abs_diff_sens"] = (d.sens_indep - d.sens_pipeline).abs()
    d.to_csv(os.path.join(cfg["results_dir"], f"independent_check_{model}.csv"), index=False)
    say(f"independent check [{model}]: cells compared {len(d)}; max |FAI diff| {d.abs_diff_fai.max():.2e}; max |sens diff| {d.abs_diff_sens.max():.2e}")
    return d


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cfg", default="config/default.yaml"); ap.add_argument("--model", default="gbdt")
    ap.add_argument("--seeds", type=int, nargs="+", default=None); a = ap.parse_args()
    cfg = yaml.safe_load(open(a.cfg)); run(cfg, a.model, a.seeds or cfg["seeds"])


if __name__ == "__main__":
    main()

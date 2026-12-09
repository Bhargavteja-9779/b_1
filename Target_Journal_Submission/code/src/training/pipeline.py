"""Data preparation and model training/scoring (one job = one model x feature set x source hospital x seed)."""
import json, os, pickle, resource, time
import numpy as np
from src.data.loader import load_hospital, HOSPITALS
from src.data.splits import make_split
from src.preprocessing.features import build_features
from src.models import REGISTRY
from src.utils import set_seed


class Data:
    pass


def prepare_data(cfg, log, featuresets=None):
    """Load raw data, build causal features (for `featuresets`, default: all in cfg) and the per-seed splits."""
    d = Data()
    d.raws = {h: load_hospital(h, cfg["data_dir"], cfg["processed_dir"], cfg["patient_fraction"], 0) for h in HOSPITALS}
    d.septic = {h: r.septic() for h, r in d.raws.items()}
    d.feats = {}
    for fs in (cfg["featuresets"] if featuresets is None else featuresets):
        d.feats[fs] = {}
        for h, r in d.raws.items():
            F, names, pid, t = build_features(r, fs)
            d.feats[fs][h] = dict(F=F, names=names, pid=pid)
        log.info(f"features[{fs}] built: " + ", ".join(f"{h}:{d.feats[fs][h]['F'].shape}" for h in HOSPITALS))
    seeds = sorted(set(cfg["seeds"]) | set(cfg.get("physio_seeds", [])) | set(cfg.get("robustness_seeds", [])))
    d.splits = {s: {h: make_split(d.septic[h], cfg["split"], s) for h in HOSPITALS} for s in seeds}
    return d


def score_path(cfg, fs, model, source, seed):
    return os.path.join(cfg["processed_dir"], "scores", f"{fs}_{model}_{source}_{seed}")


def train_and_score(cfg, data, fs, model, source, seed, log):
    base = score_path(cfg, fs, model, source, seed)
    if os.path.exists(base + ".npz"):
        return
    os.makedirs(os.path.dirname(base), exist_ok=True)
    set_seed(seed)
    src = data.feats[fs][source]
    raw = data.raws[source]; sp = data.splits[seed][source]
    rss0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    t0 = time.perf_counter()
    m = REGISTRY[model]().fit(src["F"], raw.y, raw.offsets, sp["train"], sp["val"], src["names"], seed, cfg)
    train_s = time.perf_counter() - t0
    out, lat = {}, {}
    for h in HOSPITALS:
        t1 = time.perf_counter()
        out[h] = m.predict(data.feats[fs][h]["F"], data.raws[h].offsets, data.feats[fs][h]["names"])
        lat[h] = (time.perf_counter() - t1) / len(out[h]) * 1000.0           # seconds per 1000 patient-hours
    meta = dict(m.meta); meta.update(train_seconds=train_s, infer_s_per_1k_rows=float(np.mean(list(lat.values()))),
                                      peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0,
                                      rss_increase_mb=(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - rss0) / 1024.0,
                                      model=model, featureset=fs, source=source, seed=seed)
    np.savez_compressed(base + ".npz", A=out["A"], B=out["B"])
    json.dump(meta, open(base + ".json", "w"), default=float)
    with open(base + ".model.pkl", "wb") as f:
        pickle.dump(m, f)
    log.info(f"trained {fs}/{model} src={source} seed={seed} in {train_s:.1f}s meta={ {k: meta[k] for k in meta if k in ('n_params','n_trees','C','epochs_run')} }")


def load_scores(cfg, fs, model, source, seed):
    z = np.load(score_path(cfg, fs, model, source, seed) + ".npz")
    return {"A": z["A"], "B": z["B"]}


def run_training(cfg, data, log):
    jobs = []
    for fs in cfg["featuresets"]:
        seeds = cfg["seeds"] if fs == "full" else cfg["physio_seeds"]
        for model in cfg["featureset_models"][fs]:
            for seed in seeds:
                for source in HOSPITALS:
                    jobs.append((fs, model, source, seed))
    log.info(f"{len(jobs)} training jobs")
    for fs, model, source, seed in jobs:
        train_and_score(cfg, data, fs, model, source, seed, log)

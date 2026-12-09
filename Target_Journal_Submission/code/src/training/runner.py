"""Parallel orchestration of all experiments (spawn-based worker pool; each worker loads data once)."""
import json, multiprocessing as mp, os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from src.data.loader import HOSPITALS
from src.training import pipeline as P
from src.evaluation import experiments as X
from src.utils import load_config, get_logger

_G = {}


def _cov_path(cfg):
    return os.path.join(cfg["processed_dir"], "patient_covariates.npz")


def _init(cfg_path):
    """Workers load raw data + splits only (no feature matrices: keeps each worker at ~1 GB); covariates come from a cache."""
    os.environ["SMC_THREADS"] = "1"
    cfg = load_config(cfg_path); log = get_logger("worker")
    z = np.load(_cov_path(cfg))
    _G["cfg"] = cfg; _G["data"] = P.prepare_data(cfg, log, featuresets=[]); _G["cov"] = {h: z[h] for h in HOSPITALS}


def _task_main(args):
    fs, model, source, target, seed, cell_id = args
    cfg, data, cov = _G["cfg"], _G["data"], _G["cov"]
    rows, (cal, pool, test) = X.eval_combo(cfg, data, cov, fs, model, source, target, seed)
    cov_rows = X.run_coverage(cfg, data, fs, model, source, target, seed, cal, pool, test, cell_id) if fs == "full" else []
    mm = X.model_level_metrics(cfg, data, fs, model, source, target, seed)
    return rows, cov_rows, mm


def _task_perturb(args):
    target, kind, level = args
    cfg, data, cov = _G["cfg"], _G["data"], _G["cov"]
    F, names = X.perturbed_target_features(data, target, kind, level)
    import pickle
    rows = []
    for model in cfg["models"]:
        for source in HOSPITALS:
            for seed in cfg["robustness_seeds"]:
                m = pickle.load(open(P.score_path(cfg, "full", model, source, seed) + ".model.pkl", "rb"))
                sc = dict(P.load_scores(cfg, "full", model, source, seed))
                sc[target] = m.predict(F, data.raws[target].offsets, names)
                r, _ = X.eval_combo(cfg, data, cov, "full", model, source, target, seed, exp="E4_" + kind, scores=sc,
                                    perturb=f"{kind}={level}", full_methods=False)
                rows += r
    return rows


def _task_subgroup(args):
    fs, model, seed = args
    return X.run_subgroup(_G["cfg"], _G["data"], fs, model, seed)


def _task_error(args):
    fs, model, seed, source, target = args
    return X.error_analysis(_G["cfg"], _G["data"], fs, model, seed, source, target)


def _map(cfg_path, fn, tasks, workers, log, label):
    if not tasks: return []
    ctx = mp.get_context("spawn"); out = []
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers, mp_context=ctx, initializer=_init, initargs=(cfg_path,)) as ex:
        for i, r in enumerate(ex.map(fn, tasks)):
            out.append(r)
            if (i + 1) % max(1, len(tasks) // 10) == 0:
                log.info(f"[{label}] {i + 1}/{len(tasks)} done ({time.time() - t0:.0f}s)")
    return out


def _stage(res, name, fn, log):
    """Run `fn` once and checkpoint its result (a crash or restart resumes from the last finished stage)."""
    import pickle
    p = os.path.join(res, f"_stage_{name}.pkl")
    if os.path.exists(p):
        log.info(f"stage {name}: loaded checkpoint"); return pickle.load(open(p, "rb"))
    v = fn(); pickle.dump(v, open(p, "wb")); return v


def run_experiments(cfg, cfg_path, log, workers=4):
    res = cfg["results_dir"]; os.makedirs(res, exist_ok=True)
    if not os.path.exists(_cov_path(cfg)):
        d0 = P.prepare_data(cfg, log, featuresets=["full"])
        cov = X.patient_covariates(d0); np.savez(_cov_path(cfg), **cov); del d0, cov
        import gc; gc.collect()
    tasks, cid = [], 0
    for fs in cfg["featuresets"]:
        seeds = cfg["seeds"] if fs == "full" else cfg["physio_seeds"]
        for model in cfg["featureset_models"][fs]:
            for source in HOSPITALS:
                for target in HOSPITALS:
                    for seed in seeds:
                        tasks.append((fs, model, source, target, seed, cid)); cid += 1
    out = _stage(res, "E1", lambda: _map(cfg_path, _task_main, tasks, workers, log, "E1-E3,E7"), log)
    raw_rows = [r for o in out for r in o[0]]
    cov_rows = [r for o in out for r in o[1]]
    mm = [o[2] for o in out]
    # perturbations
    ptasks = []
    for target in HOSPITALS:
        for kind, grid in (("thin", cfg["thin_grid"]), ("noise", cfg["noise_grid"])):
            for lv in grid:
                if (kind == "thin" and lv == 1.0) or (kind == "noise" and lv == 0.0): continue
                ptasks.append((target, kind, lv))
    for o in _stage(res, "E4", lambda: _map(cfg_path, _task_perturb, ptasks, workers, log, "E4 perturbations"), log): raw_rows += o
    # subgroup (unit) shift
    stasks = [("full", m, s) for m in cfg["models"] for s in cfg["seeds"]]
    sub_rows = [r for o in _stage(res, "E5", lambda: _map(cfg_path, _task_subgroup, stasks, workers, log, "E5 subgroup"), log) for r in o]
    # error analysis (GBDT, GRU)
    etasks = [("full", m, s, a, b) for m in ("gbdt", "lr") for s in cfg["seeds"] for a in HOSPITALS for b in HOSPITALS]
    err_rows = [r for o in _stage(res, "E8", lambda: _map(cfg_path, _task_error, etasks, workers, log, "E8 error analysis"), log) for r in o]
    pd.DataFrame(raw_rows).to_csv(os.path.join(res, "raw_results.csv"), index=False)
    pd.DataFrame(cov_rows).to_csv(os.path.join(res, "coverage.csv"), index=False)
    pd.DataFrame(mm).to_csv(os.path.join(res, "model_metrics.csv"), index=False)
    pd.DataFrame(sub_rows).to_csv(os.path.join(res, "subgroup.csv"), index=False)
    pd.DataFrame(err_rows).to_csv(os.path.join(res, "error_analysis.csv"), index=False)
    # efficiency table from training metadata
    eff = []
    for fs in cfg["featuresets"]:
        for model in cfg["featureset_models"][fs]:
            for source in HOSPITALS:
                for seed in (cfg["seeds"] if fs == "full" else cfg["physio_seeds"]):
                    meta = json.load(open(P.score_path(cfg, fs, model, source, seed) + ".json"))
                    meta.pop("history", None); eff.append(meta)
    pd.DataFrame(eff).to_csv(os.path.join(res, "efficiency.csv"), index=False)
    for f in os.listdir(res):                                   # checkpoints are only for crash recovery
        if f.startswith("_stage_"): os.remove(os.path.join(res, f))
    log.info("experiments finished")

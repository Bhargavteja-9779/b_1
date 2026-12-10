#!/usr/bin/env python3
"""One-command reproduction.

    python run_all.py --mode quick     # pipeline verification on a 15% subsample, 2 seeds (minutes)
    python run_all.py --mode full      # the complete pre-registered experiment (CPU, 4 cores: about 45 minutes)

Steps: download (if needed) -> leakage audit -> train & score -> experiments E1-E8 -> statistics -> tables -> figures.
Every number in tables/figures/manuscript is read from files written under results_dir.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.utils import load_config, get_logger, describe_hardware, set_seed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["quick", "full"], default="quick")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--skip-train", action="store_true"); ap.add_argument("--skip-experiments", action="store_true")
    a = ap.parse_args()
    cfg_path = f"config/{'quick' if a.mode == 'quick' else 'default'}.yaml"
    cfg = load_config(cfg_path)
    os.makedirs(cfg["results_dir"], exist_ok=True); os.makedirs("logs", exist_ok=True)
    log = get_logger("run_all", f"logs/run_all_{a.mode}.log")
    log.info(f"hardware: {describe_hardware()}")
    json.dump(describe_hardware(), open(os.path.join(cfg["results_dir"], "hardware.json"), "w"))
    if not os.path.isdir(cfg["data_dir"]) or not any(os.scandir(cfg["data_dir"])):
        log.info("raw data missing: downloading (open access, ~40k small files)")
        os.system(f"{sys.executable} scripts/download_data.py --out {cfg['data_dir']}")
    from src.training import pipeline as P
    from src.data.audit import audit
    t0 = time.time()
    data = P.prepare_data(cfg, log)
    rep = audit(data.raws, data.splits, os.path.join(cfg["results_dir"], "leakage_audit.json"))
    log.info(f"leakage audit: {rep}")
    from src.data.describe import describe
    describe(data.raws, cfg["results_dir"])
    if not a.skip_train:
        P.run_training(cfg, data, log)
    if not a.skip_experiments:
        del data; import gc; gc.collect()                     # free feature matrices before the worker pool starts
        from src.training.runner import run_experiments
        run_experiments(cfg, cfg_path, log, a.workers)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
    from independent_check import run as independent_check          # plain-loop re-implementation of FAI / sensitivity / SRC / PB-DKW
    for m in [m for m in cfg["models"] if m != "sirs"]:
        independent_check(cfg, m, cfg["seeds"], log.info)
    from src.statistics import analysis
    analysis.run(cfg, log)
    from src.visualization import make_all
    make_all.run(cfg, log)
    log.info(f"done in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()

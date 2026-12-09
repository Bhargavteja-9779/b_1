"""Collect headline numbers into results/metrics.json (the manuscript's single source of numbers)."""
import json, os
import numpy as np
import pandas as pd


def _rec(df):
    return json.loads(df.replace({np.nan: None}).to_json(orient="records"))


def build_metrics(cfg, e1, by_kind, covc, covs, rob, sg, ef, mm, pr, be, err, stat):
    res = cfg["results_dir"]; a = cfg["alpha_primary"]
    M = dict(mode=cfg["mode"], config=dict(alphas=cfg["alphas"], alpha_primary=a, pi_max=cfg["pi_max"], delta=cfg["delta"],
                                           seeds=cfg["seeds"], n_boot=cfg["n_boot"], n_resamples=cfg["n_resamples"]))
    M["main_by_kind"] = _rec(by_kind)
    M["coverage_by_kind"] = _rec(covs)
    M["robustness"] = _rec(rob)
    M["subgroup"] = _rec(sg) if len(sg) else []
    M["efficiency"] = _rec(ef)
    M["model_metrics"] = _rec(mm)
    M["pairwise_vs_SRC"] = _rec(pr)
    M["label_efficiency"] = _rec(be) if len(be) else []
    M["statistics"] = stat
    # confusion / error-analysis aggregation (primary alpha, first-alert policy)
    c = err[err.stratum == "confusion"].copy(); c["kind"] = np.where(c.source == c.target, "within", "cross")
    conf = c.groupby(["model", "kind", "method"])[["tp", "fp", "fn", "tn"]].sum().reset_index()
    M["confusion_counts"] = _rec(conf)
    s = err[err.stratum != "confusion"].copy(); s["kind"] = np.where(s.source == s.target, "within", "cross")
    es = s.groupby(["model", "kind", "method", "stratum", "level"]).agg(fai=("fai", "mean"), sens=("sens", "mean"), n=("n", "sum"),
                                                                         first_alert_hour_med=("first_alert_hour_med", "median")).reset_index()
    es.to_csv(os.path.join(res, "summary_error_analysis.csv"), index=False)
    M["error_analysis"] = _rec(es)
    json.dump(M, open(os.path.join(res, "metrics.json"), "w"), indent=1, default=float)

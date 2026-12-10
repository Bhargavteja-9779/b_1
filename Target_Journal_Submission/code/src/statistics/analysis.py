"""Aggregation + confirmatory/exploratory statistics. Reads results/*.csv, writes results/summary_*.csv,
results/statistics.json and results/metrics.json (the only source of numbers used in tables, figures, manuscript)."""
import json, os
import numpy as np
import pandas as pd
from src.statistics.stats import clopper_pearson, holm, wilcoxon_paired, paired_boot_ci, binom_one_sided

METHOD_ORDER = ["SRC", "UQ", "UQ-hour", "UQ-rate", "IW", "PB", "PB-DKW", "LOCAL-plugin", "LOCAL-CP", "ORACLE"]


def _kind(df):
    df["kind"] = np.where(df["source"] == df["target"], "within", "cross")
    return df


def _seed_mean_then_agg(df, keys, vals):
    """Average over directions inside each seed first (seed = replication unit), then mean/SD/n over seeds."""
    s = df.groupby(keys + ["seed"], dropna=False)[vals].mean().reset_index()
    g = s.groupby(keys, dropna=False)[vals]
    m, sd = g.mean(), g.std(ddof=1)
    out = m.add_suffix("_mean").join(sd.add_suffix("_sd")).join(g.size().rename("n_seeds")).reset_index()
    return out


def summarize_main(raw, cfg):
    e = raw[(raw.exp == "E1")].copy(); e = _kind(e)
    e["absdev"] = (e["fai"] - e["alpha"]).abs()
    e["meets"] = (e["fai"] <= e["alpha"] + 1e-12).astype(float)
    vals = ["fai", "sens", "rate", "util", "ppv", "lead_med", "tau", "incidence", "absdev", "meets", "fai_lo", "fai_hi", "sens_lo", "sens_hi", "calib_ms"]
    by_dir = _seed_mean_then_agg(e, ["featureset", "model", "kind", "source", "target", "method", "alpha"], vals)
    by_kind = _seed_mean_then_agg(e, ["featureset", "model", "kind", "method", "alpha"], vals)
    by_dir.to_csv(os.path.join(cfg["results_dir"], "summary_main_by_direction.csv"), index=False)
    by_kind.to_csv(os.path.join(cfg["results_dir"], "summary_main_by_kind.csv"), index=False)
    return e, by_dir, by_kind


def summarize_cov(cov, cfg):
    c = cov.copy(); c = _kind(c)
    c["n_req"] = c["n_req"].fillna(-1).astype(int)
    c["cell_ok"] = (c["coverage"] >= 0.95).astype(float)
    keys = ["featureset", "model", "kind", "exp", "method", "alpha", "n_req", "pi_max", "delta", "pi_prime"]
    c["cell_ok_bound"] = (c["coverage_bound"] >= 0.95).astype(float).where(c["coverage_bound"].notna())
    vals = ["coverage", "cell_ok", "coverage_bound", "cell_ok_bound", "bound", "mean_fai", "sd_fai", "mean_sens", "p_no_alert"]
    c = c[~((c["method"] == "SRC") & c.duplicated(["featureset", "model", "source", "target", "seed", "exp", "alpha", "n_req", "pi_prime"]))]
    out = _seed_mean_then_agg(c, keys, vals)
    out.to_csv(os.path.join(cfg["results_dir"], "summary_coverage.csv"), index=False)
    c.to_csv(os.path.join(cfg["results_dir"], "coverage_cells.csv"), index=False)
    return c, out


def summarize_robust(raw, cfg):
    r = raw[raw.exp.isin(["E4_thin", "E4_noise"])].copy(); r = _kind(r)
    base = raw[(raw.exp == "E1") & raw.featureset.isin(r.featureset.unique()) & raw.method.isin(r.method.unique()) & raw.seed.isin(r.seed.unique()) & (raw.alpha == cfg["alpha_primary"])].copy()
    base["perturb"] = "none"; base["exp"] = "E4_base"; base = _kind(base)
    both = pd.concat([base[r.columns.intersection(base.columns)], r], ignore_index=True)
    both = both[both.alpha == cfg["alpha_primary"]]
    out = _seed_mean_then_agg(both, ["model", "kind", "exp", "perturb", "method", "alpha"], ["fai", "sens", "rate", "util"])
    out.to_csv(os.path.join(cfg["results_dir"], "summary_robustness.csv"), index=False)
    return out


def summarize_sensitivity(raw, cfg):
    s = raw[raw.exp.isin(["E7_cooldown", "E7_window"])].copy(); s = _kind(s)
    s["key"] = np.where(s.exp == "E7_cooldown", s.cooldown, s.window)
    out = _seed_mean_then_agg(s, ["featureset", "model", "kind", "exp", "key", "method"], ["fai", "sens", "rate", "util"])
    out.to_csv(os.path.join(cfg["results_dir"], "summary_sensitivity.csv"), index=False)
    return out


def summarize_other(model_m, sub, err, eff, cfg):
    res = cfg["results_dir"]
    model_m = _kind(model_m)
    mm = _seed_mean_then_agg(model_m, ["featureset", "model", "kind", "source", "target"], [c for c in ["auroc", "auprc", "ece", "brier"] if c in model_m])
    mm.to_csv(os.path.join(res, "summary_model_metrics.csv"), index=False)
    if len(sub):
        sub = sub.copy()
        sg = _seed_mean_then_agg(sub, ["featureset", "model", "perturb", "method", "alpha"], ["fai", "sens", "rate", "util"])
        sg.to_csv(os.path.join(res, "summary_subgroup.csv"), index=False)
    else:
        sg = pd.DataFrame()
    ef = eff.groupby(["featureset", "model"]).agg(
        n_params=("n_params", "mean"), train_s_mean=("train_seconds", "mean"), train_s_sd=("train_seconds", "std"),
        infer_s_per_1k=("infer_s_per_1k_rows", "mean"), peak_rss_mb=("peak_rss_mb", "max"), n_runs=("seed", "size")).reset_index()
    ef.to_csv(os.path.join(res, "summary_efficiency.csv"), index=False)
    return mm, sg, ef


# --------------------------------------------------------------------------- statistics
def _wil(x, y, alternative):
    return wilcoxon_paired(x, y, alternative)


def confirmatory(cfg, e1, covc, cov_prev, log):
    a = cfg["alpha_primary"]; tests = []; detail = {}
    # H1 per model: cross > within on seed-level |FAI - alpha| (SRC)
    for m in ("lr", "gbdt", "gru"):
        d = e1[(e1.featureset == "full") & (e1.model == m) & (e1.method == "SRC") & (e1.alpha == a)]
        p = d.groupby(["seed", "kind"])["absdev"].mean().unstack()
        if {"cross", "within"} <= set(p.columns) and len(p) >= 5:
            w = _wil(p["cross"].values, p["within"].values, "greater")
            lo, hi = paired_boot_ci(p["cross"].values - p["within"].values)
            tests.append(dict(id=f"H1_{m}", desc=f"SRC |FAI-alpha| cross > within ({m})", p=w["p"], effect=w["mean_diff"], ci=[lo, hi], rbc=w["rbc"], n=w["n"],
                              cross_mean=float(p["cross"].mean()), within_mean=float(p["within"].mean())))
    # H2b: PB-DKW coverage for GBDT, n_req in {1000,2000,0}, pi_max 0.15, delta .05, alpha primary, prevalence <= pi_max
    ok = covc[(covc.featureset == "full") & (covc.model == "gbdt") & (covc.exp == "COV") & (covc.method == "PB-DKW") & (covc.alpha == a)
              & (covc.pi_max == cfg["pi_max"]) & (covc.delta == cfg["delta"]) & (covc.n_req.isin([1000, 2000, 0])) & (covc.prev_pool <= cfg["pi_max"])]
    if len(ok):
        k, n = int(ok.cell_ok.sum()), len(ok)
        tests.append(dict(id="H2b_gbdt", desc="PB-DKW cells with coverage>=0.95 (GBDT, n>=1000) vs 0.95", p=binom_one_sided(k, n, 0.95), k=k, n=n,
                          frac_cells=k / n, ci=list(clopper_pearson(k, n)), mean_coverage=float(ok.coverage.mean())))
    # H2c: sensitivity cost PB-DKW vs ORACLE, GBDT, whole pool
    d = e1[(e1.featureset == "full") & (e1.model == "gbdt") & (e1.alpha == a) & e1.method.isin(["PB-DKW", "ORACLE"])]
    p = d.groupby(["seed", "method"])["sens"].mean().unstack()
    if {"PB-DKW", "ORACLE"} <= set(p.columns) and len(p) >= 5:
        w = _wil(p["ORACLE"].values, p["PB-DKW"].values, "two-sided")
        lo, hi = paired_boot_ci(p["ORACLE"].values - p["PB-DKW"].values)
        tests.append(dict(id="H2c_gbdt", desc="timely sensitivity ORACLE - PB-DKW (GBDT, alpha=.10)", p=w["p"], effect=w["mean_diff"], ci=[lo, hi], rbc=w["rbc"], n=w["n"],
                          oracle_mean=float(p["ORACLE"].mean()), pbdkw_mean=float(p["PB-DKW"].mean())))
    # H4: PB-DKW coverage at pi'=0.25 vs 0.06 (GBDT, n=1000), paired by direction x seed
    if cov_prev is not None and len(cov_prev):
        d = cov_prev[(cov_prev.model == "gbdt") & (cov_prev.method == "PB-DKW") & (cov_prev.pi_max == cfg["pi_max"]) & (cov_prev.alpha == a)]
        p = d.pivot_table(index=["source", "target", "seed"], columns="pi_prime", values="coverage")
        if 0.06 in p.columns and 0.25 in p.columns:
            w = _wil(p[0.06].values, p[0.25].values, "greater")
            tests.append(dict(id="H4_gbdt", desc="PB-DKW coverage at pi'=6% > pi'=25% (pi_max=15%)", p=w["p"], effect=w["mean_diff"], rbc=w["rbc"], n=w["n"],
                              cov_06=float(p[0.06].mean()), cov_25=float(p[0.25].mean())))
    adj = holm([t["p"] for t in tests]) if tests else []
    for t, q in zip(tests, adj):
        t["p_holm"] = q; t["significant_holm_0.05"] = bool(q < 0.05)
    return tests


def exploratory(cfg, e1, covc, log):
    a = cfg["alpha_primary"]; out = {}
    # paired comparisons of |FAI - alpha| vs SRC and vs PB-DKW, by model, whole pool, cross-hospital only
    pair = []
    for fs in sorted(e1.featureset.unique()):
        for m in sorted(e1.model.unique()):
            d = e1[(e1.featureset == fs) & (e1.model == m) & (e1.alpha == a) & (e1.kind == "cross")]
            p = d.groupby(["seed", "method"])["absdev"].mean().unstack()
            q = d.groupby(["seed", "method"])["sens"].mean().unstack()
            for meth in [x for x in p.columns if x != "SRC"]:
                if len(p) < 5: continue
                diff = (p["SRC"] - p[meth]).values            # >0: method closer to nominal than SRC
                w = _wil(p["SRC"].values, p[meth].values, "two-sided")
                lo, hi = paired_boot_ci(diff)
                pair.append(dict(featureset=fs, model=m, method=meth, absdev_gain_vs_SRC=float(diff.mean()), ci_lo=lo, ci_hi=hi, p_wilcoxon=w["p"],
                                 sens_delta_vs_SRC=float((q[meth] - q["SRC"]).mean())))
    pr = pd.DataFrame(pair); pr["p_holm_within_exploratory_family"] = holm(pr.p_wilcoxon.values) if len(pr) else []
    pr.to_csv(os.path.join(cfg["results_dir"], "exploratory_pairwise_vs_SRC.csv"), index=False)
    out["pairwise_rows"] = len(pr)
    # label-efficiency break-even: smallest labeled n_L at which LOCAL-CP has mean cell coverage >= .95 AND mean sens >= PB-DKW(whole pool)
    be = []
    for m in sorted(covc.model.unique()):
        d = covc[(covc.model == m) & (covc.exp == "COV") & (covc.featureset == "full") & (covc.alpha == a)]
        pb = d[(d.method == "PB-DKW") & (d.pi_max == cfg["pi_max"]) & (d.delta == cfg["delta"]) & (d.n_req == 0)]
        if not len(pb): continue
        sens_pb = pb.mean_sens.mean()
        lc = d[(d.method == "LOCAL-CP") & (d.delta == cfg["delta"]) & (d.pi_max.isna())].groupby("n_req").agg(cov=("coverage", "mean"), sens=("mean_sens", "mean"), fai=("mean_fai", "mean")).reset_index()
        lc["n_label"] = lc.n_req.replace(0, np.nan)
        lc["model"] = m; lc["pbdkw_sens"] = sens_pb; lc["pbdkw_cov_mean"] = pb.coverage.mean()
        be.append(lc)
    be = pd.concat(be, ignore_index=True) if be else pd.DataFrame()
    be.to_csv(os.path.join(cfg["results_dir"], "label_efficiency.csv"), index=False)
    return pr, be


def run(cfg, log):
    res = cfg["results_dir"]
    raw = pd.read_csv(os.path.join(res, "raw_results.csv")); cov = pd.read_csv(os.path.join(res, "coverage.csv"))
    model_m = pd.read_csv(os.path.join(res, "model_metrics.csv")); sub = pd.read_csv(os.path.join(res, "subgroup.csv"))
    err = pd.read_csv(os.path.join(res, "error_analysis.csv")); eff = pd.read_csv(os.path.join(res, "efficiency.csv"))
    e1, by_dir, by_kind = summarize_main(raw, cfg)
    covc, covs = summarize_cov(cov, cfg)
    cov_prev = covc[covc.exp == "COV_prev"]
    rob = summarize_robust(raw, cfg); sens = summarize_sensitivity(raw, cfg)
    mm, sg, ef = summarize_other(model_m, sub, err, eff, cfg)
    tests = confirmatory(cfg, e1, covc, cov_prev, log)
    pr, be = exploratory(cfg, e1, covc, log)
    stat = dict(mode=cfg["mode"], alpha_primary=cfg["alpha_primary"], family_size=len(tests), correction="Holm", confirmatory=tests)
    json.dump(stat, open(os.path.join(res, "statistics.json"), "w"), indent=2, default=float)
    log.info("confirmatory tests: " + json.dumps([{k: t[k] for k in ("id", "p", "p_holm")} for t in tests]))
    from src.statistics.headline import build_metrics
    build_metrics(cfg, e1, by_kind, covc, covs, rob, sg, ef, mm, pr, be, err, stat)

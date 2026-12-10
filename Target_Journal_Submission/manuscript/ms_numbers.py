"""Accessors for every number quoted in the manuscript. Nothing is typed by hand: values come from results/*.csv and statistics.json."""
import json, os
import numpy as np
import pandas as pd


class R:
    def __init__(self, res_dir):
        self.res = res_dir
        rd = lambda n: pd.read_csv(os.path.join(res_dir, n)) if os.path.exists(os.path.join(res_dir, n)) else pd.DataFrame()
        self.main = rd("summary_main_by_kind.csv"); self.main_dir = rd("summary_main_by_direction.csv"); self.cov = rd("summary_coverage.csv")
        self.covcells = rd("coverage_cells.csv"); self.rob = rd("summary_robustness.csv"); self.sg = rd("summary_subgroup.csv")
        self.eff = rd("summary_efficiency.csv"); self.mm = rd("summary_model_metrics.csv"); self.pair = rd("exploratory_pairwise_vs_SRC.csv")
        self.le = rd("label_efficiency.csv"); self.err = rd("summary_error_analysis.csv"); self.ds = rd("dataset_stats.csv"); self.sens = rd("summary_sensitivity.csv")
        self.raw = rd("raw_results.csv")
        self.stats = {t["id"]: t for t in json.load(open(os.path.join(res_dir, "statistics.json")))["confirmatory"]}
        self.M = json.load(open(os.path.join(res_dir, "metrics.json")))
        self.cfg = self.M["config"]; self.alpha = self.cfg["alpha_primary"]

    # --------------------------------------------------------------- formatting
    @staticmethod
    def f(x, d=3):
        return "NA" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"

    @staticmethod
    def pct(x, d=1):
        return "NA" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{100 * x:.{d}f}"

    def p(self, p):
        return "<0.001" if p < 0.001 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


    def indep(self):
        """(cells compared, max |FAI diff|, max |sens diff|) of the independent re-implementation (tools/independent_check.py)."""
        import glob
        fs = sorted(glob.glob(os.path.join(self.res, "independent_check_*.csv")))
        if not fs: return None
        d = pd.concat([pd.read_csv(f) for f in fs])
        return len(d), float(d.abs_diff_fai.max()), float(d.abs_diff_sens.max()), sorted(d.model.unique()), int(d.seed.nunique())

    # --------------------------------------------------------------- lookups
    def m(self, model, kind, method, col, alpha=None, fs="full"):
        """(mean, sd) over seeds of column `col` (fai, sens, rate, util, absdev, meets, ppv, lead_med, tau, incidence)."""
        a = self.alpha if alpha is None else alpha
        r = self.main[(self.main.featureset == fs) & (self.main.model == model) & (self.main.kind == kind) & (self.main.method == method) & (np.isclose(self.main.alpha, a))]
        if r.empty: return (np.nan, np.nan)
        return float(r[col + "_mean"].iloc[0]), float(r[col + "_sd"].iloc[0])

    def ms(self, model, kind, method, col, alpha=None, d=3, fs="full"):
        m, s = self.m(model, kind, method, col, alpha, fs); return f"{self.f(m, d)} (SD {self.f(s, d)})"

    def d(self, model, source, target, method, col, alpha=None, fs="full"):
        a = self.alpha if alpha is None else alpha
        r = self.main_dir[(self.main_dir.featureset == fs) & (self.main_dir.model == model) & (self.main_dir.source == source) & (self.main_dir.target == target)
                          & (self.main_dir.method == method) & (np.isclose(self.main_dir.alpha, a))]
        return (np.nan, np.nan) if r.empty else (float(r[col + "_mean"].iloc[0]), float(r[col + "_sd"].iloc[0]))

    def c(self, model, kind, method, n_req, col="coverage", pi_max=None, delta=None, alpha=None, exp="COV", pi_prime=None, fs="full"):
        a = self.alpha if alpha is None else alpha
        d = self.cov[(self.cov.featureset == fs) & (self.cov.model == model) & (self.cov.kind == kind) & (self.cov.method == method) & (self.cov.exp == exp) & (np.isclose(self.cov.alpha, a))]
        if n_req is not None: d = d[d.n_req == n_req]
        for col_, v in (("pi_max", pi_max), ("delta", delta), ("pi_prime", pi_prime)):
            d = d[d[col_].isna()] if v is None else d[np.isclose(d[col_].astype(float), v)]
        return (np.nan, np.nan) if d.empty else (float(d[col + "_mean"].iloc[0]), float(d[col + "_sd"].iloc[0]))

    def m5(self, model, kind, method, col, seeds, alpha=None, fs="full"):
        """Mean over `seeds` of the seed-level value (directions of `kind` averaged within seed), from raw_results.csv."""
        a = self.alpha if alpha is None else alpha
        e = self.raw[(self.raw.exp == "E1") & (self.raw.featureset == fs) & (self.raw.model == model) & (self.raw.method == method) & np.isclose(self.raw.alpha, a) & self.raw.seed.isin(seeds)]
        e = e[(e.source == e.target) if kind == "within" else (e.source != e.target)]
        return float(e.groupby("seed")[col].mean().mean())

    def t(self, tid): return self.stats[tid]

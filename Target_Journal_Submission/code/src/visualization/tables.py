"""Paper-ready tables (CSV) generated from results/*.csv and statistics.json. Cells are 'mean (SD)' over seeds unless stated."""
import json, os
import numpy as np
import pandas as pd

MN = {"sirs": "SIRS rule", "lr": "Logistic regression", "gbdt": "LightGBM", "gru": "GRU"}
ORDER = ["SRC", "UQ", "UQ-hour", "UQ-rate", "IW", "PB", "PB-DKW", "LOCAL-plugin", "LOCAL-CP", "ORACLE"]


def ms(m, s, d=3):
    if pd.isna(m): return ""
    return f"{m:.{d}f}" if pd.isna(s) else f"{m:.{d}f} ({s:.{d}f})"


def _rd(res, n):
    p = os.path.join(res, n); return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()


def run(cfg, log):
    res = cfg["results_dir"]; tdir = os.path.join(res, "tables"); os.makedirs(tdir, exist_ok=True)
    a = cfg["alpha_primary"]; out = {}
    D = _rd(res, "dataset_stats.csv")
    if not D.empty:
        t = pd.DataFrame({"Characteristic": ["Patients (ICU stays)", "Hourly rows", "Septic stays, n (%)", "Stay length, hours: median (IQR)", "Age, years: median", "Male, %",
                                              "ICU type known, %", "Sepsis onset t_s, hour of stay: median (IQR)"]})
        for _, r in D.iterrows():
            t[f"Hospital {r.hospital}"] = [f"{int(r.patients):,}", f"{int(r.hourly_rows):,}", f"{int(r.septic):,} ({r.septic_pct:.1f})",
                                           f"{r.stay_hours_median:.0f} ({r.stay_hours_q1:.0f}-{r.stay_hours_q3:.0f})", f"{r.age_median:.1f}", f"{r.male_pct:.1f}",
                                           f"{r.unit_known_pct:.1f}", f"{r.onset_hour_median:.0f} ({r.onset_hour_q1:.0f}-{r.onset_hour_q3:.0f})"]
        out["table1_dataset"] = t
    mm = _rd(res, "summary_model_metrics.csv")
    if not mm.empty:
        m = mm[mm.featureset == "full"].copy(); m["Direction"] = m.source + "→" + m.target
        m["Model"] = m.model.map(MN)
        t = m.assign(AUROC=[ms(x, y) for x, y in zip(m.auroc_mean, m.auroc_sd)], AUPRC=[ms(x, y) for x, y in zip(m.auprc_mean, m.auprc_sd)])
        piv = t.pivot_table(index="Model", columns="Direction", values=["AUROC"], aggfunc="first")
        piv.columns = [f"AUROC {c[1]}" for c in piv.columns]
        piv2 = t.pivot_table(index="Model", columns="Direction", values=["AUPRC"], aggfunc="first"); piv2.columns = [f"AUPRC {c[1]}" for c in piv2.columns]
        out["table2_discrimination"] = piv.join(piv2).reset_index()
    mk = _rd(res, "summary_main_by_kind.csv")
    if not mk.empty:
        s = mk[(mk.featureset == "full") & (mk.method == "SRC") & (mk.alpha == a)].copy()
        t = pd.DataFrame({"Model": s.model.map(MN), "Deployment": s.kind, "FAI": [ms(x, y) for x, y in zip(s.fai_mean, s.fai_sd)],
                          "|FAI−α|": [ms(x, y) for x, y in zip(s.absdev_mean, s.absdev_sd)], "Timely sensitivity": [ms(x, y) for x, y in zip(s.sens_mean, s.sens_sd)],
                          "Alerts/100 pt-days": [ms(x, y, 2) for x, y in zip(s.rate_mean, s.rate_sd)], "Normalized utility": [ms(x, y) for x, y in zip(s.util_mean, s.util_sd)]})
        out["table3_transport_gap_SRC"] = t.sort_values(["Model", "Deployment"])
        for tag, model in (("table4_methods_gbdt_cross", "gbdt"), ("tableS_methods_lr_cross", "lr"), ("tableS_methods_gru_cross", "gru"), ("tableS_methods_sirs_cross", "sirs"),
                           ("tableS_methods_gbdt_within", "gbdt")):
            kind = "within" if tag.endswith("within") else "cross"
            q = mk[(mk.featureset == "full") & (mk.model == model) & (mk.kind == kind)].copy()
            if q.empty: continue
            q["m"] = pd.Categorical(q.method, ORDER, ordered=True); q = q.sort_values(["alpha", "m"])
            out[tag] = pd.DataFrame({"α": q.alpha, "Method": q.method, "FAI": [ms(x, y) for x, y in zip(q.fai_mean, q.fai_sd)],
                                     "Seeds with FAI ≤ α (%)": (100 * q.meets_mean).round(0).astype(int).astype(str), "Timely sensitivity": [ms(x, y) for x, y in zip(q.sens_mean, q.sens_sd)],
                                     "Alerts/100 pt-days": [ms(x, y, 2) for x, y in zip(q.rate_mean, q.rate_sd)], "Normalized utility": [ms(x, y) for x, y in zip(q.util_mean, q.util_sd)],
                                     "Lead time, h (median)": [f"{x:.1f}" if pd.notna(x) else "" for x in q.lead_med_mean]})
        p = mk[(mk.featureset == "physio") & (mk.kind == "cross") & (mk.alpha == a)].copy()
        if len(p):
            p["m"] = pd.Categorical(p.method, ORDER, ordered=True); p = p.sort_values(["model", "m"])
            out["tableS_physio_featureset_cross"] = pd.DataFrame({"Model": p.model.map(MN), "Method": p.method, "FAI": [ms(x, y) for x, y in zip(p.fai_mean, p.fai_sd)],
                                                                  "Timely sensitivity": [ms(x, y) for x, y in zip(p.sens_mean, p.sens_sd)]})
    cs = _rd(res, "summary_coverage.csv")
    if not cs.empty:
        c = cs[(cs.featureset == "full") & (cs.exp == "COV") & (cs.alpha == a) & (cs.model == "gbdt")].copy()
        c = c[(c.method.isin(["PB-DKW", "PB", "UQ", "LOCAL-plugin", "LOCAL-CP"]))]
        c = c[((c.method.isin(["PB", "PB-DKW"])) & (c.pi_max == cfg["pi_max"])) | (~c.method.isin(["PB", "PB-DKW"]))]
        c = c[(c.method != "PB-DKW") | (c.delta == cfg["delta"])]
        c = c[(c.method != "LOCAL-CP") | (c.delta == cfg["delta"])]
        c["n"] = c.n_req.map(lambda x: "all" if x == 0 else str(int(x)))
        t = pd.DataFrame({"Deployment": c.kind, "Method": c.method, "n": c.n, "Coverage P(FAI≤α)": [ms(x, y, 2) for x, y in zip(c.coverage_mean, c.coverage_sd)],
                          "Cells with coverage ≥ 0.95 (%)": (100 * c.cell_ok_mean).round(0).astype(int).astype(str), "Mean FAI": [ms(x, y) for x, y in zip(c.mean_fai_mean, c.mean_fai_sd)],
                          "Mean sensitivity": [ms(x, y) for x, y in zip(c.mean_sens_mean, c.mean_sens_sd)], "_o": c.n_req.replace(0, 10 ** 9)})
        out["table5_coverage_gbdt"] = t.sort_values(["Deployment", "Method", "_o"]).drop(columns="_o")
        c2 = cs[(cs.featureset == "full") & (cs.exp == "COV") & (cs.method == "PB-DKW") & (cs.alpha == a) & (cs.pi_max == cfg["pi_max"]) & (cs.delta == cfg["delta"]) & (cs.n_req == 0)].copy()
        out["tableS_coverage_pbdkw_by_model"] = pd.DataFrame({"Model": c2.model.map(MN), "Deployment": c2.kind, "Coverage": [ms(x, y, 2) for x, y in zip(c2.coverage_mean, c2.coverage_sd)],
                                                              "Mean FAI": [ms(x, y) for x, y in zip(c2.mean_fai_mean, c2.mean_fai_sd)], "Mean sensitivity": [ms(x, y) for x, y in zip(c2.mean_sens_mean, c2.mean_sens_sd)],
                                                              "P(no alert)": [f"{x:.2f}" for x in c2.p_no_alert_mean]})
        pv = cs[(cs.exp == "COV_prev") & (cs.model == "gbdt") & (cs.method == "PB-DKW") & (cs.alpha == a)].copy()
        pv["pi'"] = (100 * pv.pi_prime).round(0).astype(int)
        out["table6_prevalence_robustness"] = pv.pivot_table(index="pi'", columns="pi_max", values="coverage_mean").round(2).reset_index().rename(columns=lambda c: f"π_max={c}" if isinstance(c, float) else c)
    rob = _rd(res, "summary_robustness.csv")
    if not rob.empty:
        r = rob[(rob.kind == "cross")].copy(); r["Model"] = r.model.map(MN)
        out["table7_perturbation_cross"] = pd.DataFrame({"Model": r.Model, "Perturbation": r.perturb, "Method": r.method, "FAI": [ms(x, y) for x, y in zip(r.fai_mean, r.fai_sd)],
                                                         "Timely sensitivity": [ms(x, y) for x, y in zip(r.sens_mean, r.sens_sd)]}).sort_values(["Model", "Perturbation", "Method"])
    ef = _rd(res, "summary_efficiency.csv")
    if not ef.empty:
        out["table8_efficiency"] = pd.DataFrame({"Feature set": ef.featureset, "Model": ef.model.map(MN), "Parameters": ef.n_params.round(0).astype(int), "Training time, s": [ms(x, y, 1) for x, y in zip(ef.train_s_mean, ef.train_s_sd)],
                                                  "Inference, ms/1,000 pt-h": (ef.infer_s_per_1k * 1000).round(4), "Peak RSS, MB": ef.peak_rss_mb.round(0).astype(int), "Runs": ef.n_runs})
    sg = _rd(res, "summary_subgroup.csv")
    if not sg.empty:
        out["tableS_subgroup"] = pd.DataFrame({"Model": sg.model.map(MN), "Shift": sg.perturb, "Method": sg.method, "FAI": [ms(x, y) for x, y in zip(sg.fai_mean, sg.fai_sd)],
                                               "Timely sensitivity": [ms(x, y) for x, y in zip(sg.sens_mean, sg.sens_sd)]})
    se = _rd(res, "summary_sensitivity.csv")
    if not se.empty:
        s = se[(se.model == "gbdt") & (se.kind == "cross")]
        out["tableS_sensitivity_policy"] = pd.DataFrame({"Analysis": s.exp.map({"E7_cooldown": "cooldown R (h)", "E7_window": "detection window (h)"}), "Value": s.key, "Method": s.method,
                                                         "FAI": [ms(x, y) for x, y in zip(s.fai_mean, s.fai_sd)], "Timely sensitivity": [ms(x, y) for x, y in zip(s.sens_mean, s.sens_sd)],
                                                         "Alerts/100 pt-days": [ms(x, y, 2) for x, y in zip(s.rate_mean, s.rate_sd)]})
    M = os.path.join(res, "metrics.json")
    if os.path.exists(M):
        cf = pd.DataFrame(json.load(open(M))["confusion_counts"])
        if len(cf):
            g = cf[(cf.model == "gbdt") & (cf.kind == "cross")]
            out["table9_confusion_gbdt_cross"] = g.rename(columns={"method": "Threshold", "tp": "Alerted septic", "fn": "Not alerted septic", "fp": "Alerted non-septic", "tn": "Not alerted non-septic"}).drop(columns=["model", "kind"])
    sj = os.path.join(res, "statistics.json")
    if os.path.exists(sj):
        st = json.load(open(sj))["confirmatory"]
        rows = []
        for t in st:
            rows.append({"Test": t["id"], "Hypothesis": t["desc"], "n": t.get("n", ""), "Effect / estimate": f"{t['effect']:.4f}" if "effect" in t else (f"{t['frac_cells']:.3f} of cells ≥ 0.95" if "frac_cells" in t else ""),
                         "p (raw)": f"{t['p']:.3g}", "p (Holm)": f"{t['p_holm']:.3g}", "Significant (Holm, 0.05)": "yes" if t["significant_holm_0.05"] else "no"})
        out["table10_confirmatory"] = pd.DataFrame(rows)
    for k, v in out.items():
        v.to_csv(os.path.join(tdir, k + ".csv"), index=False)
    log.info(f"tables written: {len(out)}")

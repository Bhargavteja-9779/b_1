"""Claim-evidence audit. Each headline claim of the manuscript is re-derived here directly from the raw per-run result files
(raw_results.csv, coverage_cells.csv, subgroup.csv, error_analysis.csv, model_metrics.csv) with code that is independent of the
summary/table/number accessors used to write the text. Output: ../supplementary/claim_evidence_audit.csv (PASS/FAIL per claim)."""
import json, os, re, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "code", "results"); OUT = os.path.join(HERE, "..", "supplementary")
os.makedirs(OUT, exist_ok=True)
A = 0.10; PI_MAX = 0.15; DELTA = 0.05
raw = pd.read_csv(f"{RES}/raw_results.csv"); cov = pd.read_csv(f"{RES}/coverage_cells.csv"); sg = pd.read_csv(f"{RES}/subgroup.csv")
ea = pd.read_csv(f"{RES}/error_analysis.csv"); mm = pd.read_csv(f"{RES}/model_metrics.csv"); st = json.load(open(f"{RES}/statistics.json"))["confirmatory"]
le = pd.read_csv(f"{RES}/label_efficiency.csv")
rows = []


def add(cid, section, claim, value, criterion, ok):
    rows.append(dict(id=cid, section=section, claim=claim, recomputed=value, criterion=criterion, status="PASS" if ok else "FAIL"))


def e1(model, method, fs="full", alpha=A):
    d = raw[(raw.exp == "E1") & (raw.featureset == fs) & (raw.model == model) & (raw.method == method) & np.isclose(raw.alpha, alpha)]
    return d


def seedmean(d, kind, col):
    d = d[d.source != d.target] if kind == "cross" else d[d.source == d.target]
    return d.groupby("seed")[col].mean()


# ------------------------------------------------------------------ cohort
D = {}
base = os.path.join(HERE, "..", "code", "data", "raw", "physionet2019")
for h, sub in (("A", "training_setA"), ("B", "training_setB")):
    p = os.path.join(base, sub)
    D[h] = len([f for f in os.listdir(p) if f.endswith(".psv")]) if os.path.isdir(p) else None
add("C01", "Results/Cohort", "Hospital A has 20,336 and hospital B 20,000 stays", f"A={D['A']}, B={D['B']}", "file counts of the raw PSV files", D["A"] == 20336 and D["B"] == 20000)
# ------------------------------------------------------------------ RQ1
for mo in ("gbdt", "lr", "gru"):
    s = e1(mo, "SRC"); cr = seedmean(s.assign(dev=(s.fai - A).abs()), "cross", "dev"); wi = seedmean(s.assign(dev=(s.fai - A).abs()), "within", "dev")
    add(f"C02_{mo}", "Results/RQ1", f"SRC |FAI-alpha| larger cross- than within-hospital in all 10 seeds ({mo})", f"{int((cr > wi).sum())}/{len(cr)} seeds; mean diff {float((cr - wi).mean()):.3f}", "all seeds", bool((cr > wi).all()) and len(cr) == 10)
s = e1("gbdt", "SRC")
ab = s[(s.source == "A") & (s.target == "B")].fai.mean(); ba = s[(s.source == "B") & (s.target == "A")].fai.mean()
add("C03", "Results/RQ1", "LightGBM SRC FAI is below alpha for A->B (0.054) and above for B->A (0.367)", f"A->B {ab:.3f}; B->A {ba:.3f}", "A->B < 0.10 < B->A", ab < A < ba)
add("C04", "Results/RQ1", "Timely sensitivity of SRC did not fall across hospitals (0.524 vs 0.527)", f"cross {seedmean(s,'cross','sens').mean():.3f}; within {seedmean(s,'within','sens').mean():.3f}", "|difference| < 0.02", abs(seedmean(s, "cross", "sens").mean() - seedmean(s, "within", "sens").mean()) < 0.02)
add("C05", "Results/RQ1", "SRC alert burden under the 12-h cooldown is higher cross-hospital (33.2 vs 20.0 per 100 pt-days)", f"cross {seedmean(s,'cross','rate').mean():.1f}; within {seedmean(s,'within','rate').mean():.1f}", "cross > within", seedmean(s, "cross", "rate").mean() > seedmean(s, "within", "rate").mean())
mmf = mm[mm.featureset == "full"]
gb = lambda s_, t_: mmf[(mmf.model == "gbdt") & (mmf.source == s_) & (mmf.target == t_)].auroc.mean()
drop = 0.5 * (gb("A", "A") + gb("B", "B")) - 0.5 * (gb("A", "B") + gb("B", "A"))
add("C06", "Discussion", "Mean hour-level AUROC fell by 0.062 (LightGBM) when transported", f"{drop:.3f}", "0.055 <= drop <= 0.07", 0.055 <= drop <= 0.07)
# ------------------------------------------------------------------ RQ2
u = e1("gbdt", "UQ"); ucr = u[u.source != u.target]
add("C07", "Results/RQ2", "UQ mean FAI near nominal (0.108) but at/below alpha in only 25 % of seed x direction runs", f"mean {ucr.fai.mean():.3f}; {100*(ucr.fai <= A + 1e-12).mean():.0f} % <= alpha", "mean within 0.02 of 0.10 and share <= 0.5", abs(ucr.fai.mean() - A) < 0.02 and (ucr.fai <= A + 1e-12).mean() <= 0.5)
for m_ in ("PB", "PB-DKW"):
    d = e1("gbdt", m_); d = d[d.source != d.target]
    add(f"C08_{m_}", "Results/RQ2", f"{m_}: FAI <= alpha in all seed x direction runs (cross-hospital, LightGBM)", f"{100*(d.fai <= A + 1e-12).mean():.0f} %", "100 %", bool((d.fai <= A + 1e-12).all()))
allpb = raw[(raw.exp == "E1") & (raw.method == "PB-DKW") & np.isclose(raw.alpha, A) & (raw.featureset == "full")]
add("C09", "Results/RQ2", "PB-DKW FAI is below alpha in every E1 run of every model, direction and seed (incl. within hospital)", f"max FAI {allpb.fai.max():.3f} over {len(allpb)} runs", "max <= alpha", bool((allpb.fai <= A + 1e-12).all()))
c = cov[(cov.exp == "COV") & (cov.method == "PB-DKW") & (cov.model == "gbdt") & (cov.featureset == "full") & np.isclose(cov.alpha, A) & np.isclose(cov.pi_max, PI_MAX) & np.isclose(cov.delta, DELTA) & ((cov.n_req >= 1000) | (cov.n_req == 0))]
add("C10", "Results/RQ2 (H2b)", "PB-DKW coverage >= 0.95 in 120/120 (direction x seed x n>=1000) cells", f"{int((c.coverage >= .95).sum())}/{len(c)}", "all cells", bool((c.coverage >= .95).all()) and len(c) == 120)
nmin = int(np.ceil(np.log(1 / DELTA) / (2 * (A * (1 - PI_MAX)) ** 2)))
p = cov[(cov.exp == "COV") & (cov.method == "PB-DKW") & (cov.model == "gbdt") & (cov.featureset == "full") & np.isclose(cov.alpha, A) & np.isclose(cov.pi_max, PI_MAX) & np.isclose(cov.delta, DELTA)].groupby("n_req").p_no_alert.mean()
add("C11", "Results/RQ2", f"PB-DKW cannot issue an alert for n < {nmin}: no-alert probability 1 at n=200 and < 1 at n=250", f"p_no_alert(200)={p.get(200, np.nan):.2f}; p_no_alert(250)={p.get(250, np.nan):.2f}", "formula and data agree", p.get(200, 0) == 1.0 and p.get(250, 1) < 1.0 and nmin == 208)
o = e1("gbdt", "ORACLE"); pdk = e1("gbdt", "PB-DKW");
cost = (seedmean(o, "cross", "sens") * 0 + o.groupby("seed").sens.mean() - pdk.groupby("seed").sens.mean())
add("C12", "Results/RQ2 (H2c)", "Oracle minus PB-DKW timely sensitivity, averaged over four directions, is 0.132 (all seeds positive)", f"{cost.mean():.3f}; positive in {int((cost>0).sum())}/{len(cost)} seeds", "all seeds > 0", bool((cost > 0).all()) and abs(cost.mean() - 0.132) < 0.005)
iw = e1("gbdt", "IW"); iw_gain = (seedmean(s.assign(d=(s.fai - A).abs()), "cross", "d") - seedmean(iw.assign(d=(iw.fai - A).abs()), "cross", "d"))
add("C13", "Results/RQ2", "IW reduces |FAI-alpha| relative to SRC by only ~0.041 (cross-hospital, LightGBM), i.e. a minor part of the gap (0.156)", f"gain {iw_gain.mean():.3f}; SRC gap {seedmean(s.assign(d=(s.fai-A).abs()),'cross','d').mean():.3f}", "gain < 40 % of the gap", iw_gain.mean() < 0.4 * seedmean(s.assign(d=(s.fai - A).abs()), "cross", "d").mean())
# ------------------------------------------------------------------ RQ3
lo = le[(le.model == "gbdt") & (le.n_req > 0)].sort_values("n_req")
pbs = lo.pbdkw_sens.iloc[0]
add("C14", "Results/RQ3 (H3)", "LOCAL-CP overtakes PB-DKW (whole pool) between n = 50 and n = 100 labeled patients", f"PB-DKW {pbs:.3f}; n=50 {lo[lo.n_req==50].sens.iloc[0]:.3f}; n=100 {lo[lo.n_req==100].sens.iloc[0]:.3f}", "50: below; 100: above", lo[lo.n_req == 50].sens.iloc[0] < pbs <= lo[lo.n_req == 100].sens.iloc[0])
lc = cov[(cov.exp == "COV") & (cov.method == "LOCAL-CP") & (cov.model == "gbdt") & (cov.featureset == "full") & np.isclose(cov.alpha, A) & (cov.kind == "cross") & (cov.n_req == 100)]
lp = cov[(cov.exp == "COV") & (cov.method == "LOCAL-plugin") & (cov.model == "gbdt") & (cov.featureset == "full") & np.isclose(cov.alpha, A) & (cov.kind == "cross") & (cov.n_req == 1000)]
add("C15", "Results/RQ3", "LOCAL-CP coverage ~0.97 at n=100; plug-in covers about half of the time at n=1000", f"CP {lc.coverage.mean():.2f}; plug-in {lp.coverage.mean():.2f}", "CP >= 0.95; plug-in in [0.4, 0.6]", lc.coverage.mean() >= .95 and .4 <= lp.coverage.mean() <= .6)
# ------------------------------------------------------------------ RQ4
pp = cov[(cov.exp == "COV_prev") & (cov.method == "PB-DKW") & (cov.model == "gbdt") & np.isclose(cov.pi_max, PI_MAX) & np.isclose(cov.alpha, A) & (cov.kind == "cross")] if "COV_prev" in cov.exp.unique() else pd.DataFrame()
if len(pp):
    c6 = pp[np.isclose(pp.pi_prime, 0.06)].coverage.mean(); c25 = pp[np.isclose(pp.pi_prime, 0.25)].coverage.mean()
    add("C16", "Results/RQ4 (H4)", "PB-DKW coverage did not fall at pi'=25 % vs 6 % (H4 not supported)", f"6 %: {c6:.2f}; 25 %: {c25:.2f}", "coverage(25%) >= coverage(6%) - 0.01", c25 >= c6 - 0.01)
    add("C17", "Results/RQ4", "The general bound alpha(1-pi_max)/(1-pi') held (FAI <= bound in >= 95 % of resamples) in all cells", f"min cell coverage_bound {pp.coverage_bound.min():.2f}", "all >= 0.95", bool((pp.coverage_bound >= .95).all()))
    fa = pp.groupby("pi_prime").mean_fai.mean()
    add("C18", "Results/RQ4", "PB-DKW mean FAI falls as pool prevalence rises (0.029 at 6 % -> 0.007 at 25 %)", f"{fa.get(0.06, np.nan):.3f} -> {fa.get(0.25, np.nan):.3f}", "monotone non-increasing from 6 % to 25 %", fa.loc[0.06] >= fa.loc[0.25])
uq = cov[(cov.exp == "COV_prev") & (cov.method == "UQ") & (cov.model == "gbdt") & np.isclose(cov.alpha, A) & (cov.kind == "cross")]
if len(uq):
    u3 = uq[np.isclose(uq.pi_prime, 0.03)].mean_fai.mean(); u25 = uq[np.isclose(uq.pi_prime, 0.25)].mean_fai.mean()
    add("C19", "Results/RQ4", "UQ FAI is prevalence-sensitive (0.124 at 3 % vs 0.053 at 25 %)", f"{u3:.3f} vs {u25:.3f}", "difference > 0.03", u3 - u25 > 0.03)
ib = raw[(raw.exp.isin(["E4_thin", "E4_noise"])) & (raw.model == "gbdt") & (raw.method == "PB-DKW") & np.isclose(raw.alpha, A)]
add("C20", "Results/RQ4", "PB-DKW FAI stays below alpha under thinning and noise perturbations (LightGBM)", f"max {ib.fai.max():.3f} over {len(ib)} runs", "max <= alpha", bool((ib.fai <= A + 1e-12).all()))
sgs = sg[(sg.model == "gbdt") & np.isclose(sg.alpha, A)]
g = lambda pert, meth: sgs[(sgs.perturb == pert) & (sgs.method == meth)].fai.mean()
add("C21", "Results/RQ4", "SICU->MICU: SRC FAI 0.134 > alpha; PB-DKW with deploy-unit pool 0.028; with calibration-unit pool 0.122 > alpha", f"SRC {g('SICU->MICU','SRC'):.3f}; PB-DKW(deploy) {g('SICU->MICU','PB-DKW(deploy-unit pool)'):.3f}; PB-DKW(cal) {g('SICU->MICU','PB-DKW(cal-unit pool)'):.3f}", "as stated",
    g("SICU->MICU", "SRC") > A and g("SICU->MICU", "PB-DKW(deploy-unit pool)") < A and g("SICU->MICU", "PB-DKW(cal-unit pool)") > A) if all(m in sgs.method.unique() for m in ("PB-DKW(deploy-unit pool)", "PB-DKW(cal-unit pool)")) else add("C21", "Results/RQ4", "ICU-type method labels present", str(sorted(sgs.method.unique())), "labels", False)
# ------------------------------------------------------------------ RQ5
for mo in ("lr", "gru", "gbdt"):
    a_ = e1(mo, "SRC", fs="physio"); b_ = e1(mo, "SRC", fs="full"); b_ = b_[b_.seed.isin(a_.seed.unique())]
    ap, bp = seedmean(a_.assign(d=(a_.fai - A).abs()), "cross", "d").mean(), seedmean(b_.assign(d=(b_.fai - A).abs()), "cross", "d").mean()
    add(f"C22_{mo}", "Results/RQ5", f"Physio feature set: cross-hospital SRC |FAI-alpha| still exceeds the within-hospital value ({mo}) (gap not removed)",
        f"physio cross {ap:.3f}; full cross {bp:.3f}; physio within {seedmean(a_.assign(d=(a_.fai - A).abs()),'within','d').mean():.3f}", "physio cross > 2 x physio within", ap > 2 * seedmean(a_.assign(d=(a_.fai - A).abs()), "within", "d").mean())
a_ = e1("gbdt", "SRC", fs="physio"); b_ = e1("gbdt", "SRC", fs="full"); b_ = b_[b_.seed.isin(a_.seed.unique())]
add("C23", "Results/RQ5", "Physio set reduces LightGBM cross-hospital SRC FAI (0.141 vs 0.210 on the same five seeds)", f"{seedmean(a_,'cross','fai').mean():.3f} vs {seedmean(b_,'cross','fai').mean():.3f}", "physio lower", seedmean(a_, "cross", "fai").mean() < seedmean(b_, "cross", "fai").mean())
# ------------------------------------------------------------------ error analysis
es = ea[(ea.model == "gbdt") & (ea.stratum == "length_tertile") & (ea.source != ea.target)]
mono = all(es[es.method == m_].groupby("level").fai.mean().is_monotonic_increasing for m_ in ("ORACLE", "SRC", "PB-DKW"))
add("C24", "Results/Error analysis", "FAI increases with stay-length tertile for ORACLE, SRC and PB-DKW (LightGBM, cross-hospital)", str({m_: [round(v, 3) for v in es[es.method == m_].groupby('level').fai.mean()] for m_ in ("ORACLE", "SRC", "PB-DKW")}), "monotone increasing", bool(mono))
# ------------------------------------------------------------------ statistics
t = {x["id"]: x for x in st}
add("C25", "Methods/Statistics", "Six confirmatory tests, Holm-adjusted; smallest attainable exact Wilcoxon p with 10 pairs is 2/2^10 -> 0.00098 raw (one-sided: 1/2^10)", f"raw {t['H1_gbdt']['p']:.6f}; holm {t['H1_gbdt']['p_holm']:.5f}", "raw = 1/1024 and holm = 6 x raw", abs(t["H1_gbdt"]["p"] - 1 / 1024) < 1e-9 and abs(t["H1_gbdt"]["p_holm"] - 6 / 1024) < 1e-9)
add("C26", "Results/H1", "H1 met for all three trainable models after Holm", ", ".join(f"{k}:{t[k]['significant_holm_0.05']}" for k in ('H1_lr', 'H1_gbdt', 'H1_gru')), "all True", all(t[k]["significant_holm_0.05"] for k in ("H1_lr", "H1_gbdt", "H1_gru")))
add("C27", "Results/H4", "H4 not supported (Holm p = 1)", f"p_holm {t['H4_gbdt']['p_holm']:.2f}", "not significant", not t["H4_gbdt"]["significant_holm_0.05"])
rb = pd.read_csv(f"{RES}/summary_robustness.csv")
b0 = rb[(rb.model == "gbdt") & (rb.kind == "cross") & (rb.method == "SRC") & (rb.perturb == "none")].fai_mean.iloc[0]
e1v = seedmean(e1("gbdt", "SRC")[e1("gbdt", "SRC").seed.isin([11, 23, 37, 41, 59])], "cross", "fai").mean()
add("C28", "Results/RQ4 (post-result change P1)", "Unperturbed baseline of the robustness summary equals E1 (full feature set) on the same seeds", f"summary {b0:.4f}; E1 {e1v:.4f}", "difference < 1e-6", abs(b0 - e1v) < 1e-6)
# ------------------------------------------------------------------ leakage
for h in ("A", "B"):
    pass
out = pd.DataFrame(rows); out.to_csv(f"{OUT}/claim_evidence_audit.csv", index=False)
print(out[["id", "status", "recomputed"]].to_string(index=False, max_colwidth=90)); print(f"\n{(out.status=='PASS').sum()} PASS, {(out.status=='FAIL').sum()} FAIL")
sys.exit(0 if (out.status == "PASS").all() else 1)

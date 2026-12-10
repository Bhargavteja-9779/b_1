"""All figures. Every plotted value is read from files under results_dir (written by the pipeline). PNG (300 dpi) + PDF."""
import json, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D

# Method colours (fixed per entity, never by rank); palette = validated reference palette, light mode.
COL = {"SRC": "#f47230", "UQ": "#f2a600", "UQ-hour": "#d9b55b", "UQ-rate": "#c9a227", "IW": "#6a4ce2", "PB": "#00b894", "PB-DKW": "#257de0",
       "LOCAL-plugin": "#9fc5a2", "LOCAL-CP": "#008a17", "ORACLE": "#333333"}
MK = {"SRC": "o", "UQ": "s", "UQ-hour": "s", "UQ-rate": "s", "IW": "D", "PB": "^", "PB-DKW": "v", "LOCAL-plugin": "P", "LOCAL-CP": "X", "ORACLE": "*"}
MCOL = {"sirs": "#f47230", "lr": "#00b894", "gbdt": "#257de0", "gru": "#6a4ce2"}
MNAME = {"sirs": "SIRS rule", "lr": "Logistic regression", "gbdt": "LightGBM", "gru": "GRU"}
DNAME = {"A->B": "A→B", "B->A": "B→A", "A->A": "A→A", "B->B": "B→B"}
TXT, GRID = "#191919", "#e6e6e6"


def _style():
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                         "axes.edgecolor": "#8a8a8a", "axes.linewidth": 0.7, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True, "figure.dpi": 100,
                         "savefig.dpi": 300, "font.family": "DejaVu Sans", "text.color": TXT, "axes.labelcolor": TXT})


def _save(fig, fdir, name):
    fig.savefig(os.path.join(fdir, name + ".png"), bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(fdir, name + ".pdf"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _panel(ax, letter):
    ax.text(-0.14, 1.07, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", va="top")


def _rd(res, name):
    p = os.path.join(res, name)
    return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()


# ----------------------------------------------------------------------------- Fig 1: workflow
def fig_workflow(fdir):
    fig, ax = plt.subplots(figsize=(7.2, 3.4)); ax.set_xlim(0, 100); ax.set_ylim(0, 48); ax.axis("off")
    def box(x, y, w, h, text, fc="#f4f7fb", ec="#257de0", fs=7.3, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec=ec, lw=1.0))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", linespacing=1.25)
    def arr(x1, y1, x2, y2, c="#555555"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9, lw=1.0, color=c))
    ax.text(1, 46, "Source hospital S (labeled)", fontsize=8, fontweight="bold"); ax.text(46, 46, "Target hospital T (deployment)", fontsize=8, fontweight="bold")
    box(1, 32, 20, 10, "Train / validation\n(55 % of patients)", fc="#fff6ee", ec="#f47230"); box(1, 15, 20, 10, "Calibration split\n(labeled, 10 %)", fc="#fff6ee", ec="#f47230")
    box(25, 23, 17, 13, "Frozen model\nSIRS · LR\nLightGBM · GRU", fc="#fff6ee", ec="#f47230", bold=True, fs=6.8)
    arr(21, 37, 25, 33); arr(21, 20, 25, 26)
    box(46, 32, 33, 10, "Silent-mode pool (20 %):\nunlabeled scores only", fc="#eef9f6", ec="#00b894"); arr(42, 31, 46, 36)
    box(46, 13, 33, 13, "Threshold rules\nSRC · UQ · IW · PB · PB-DKW\nreferences: LOCAL-n, ORACLE", fc="#eef3fd", ec="#257de0", bold=True, fs=6.4)
    arr(62, 32, 62, 26); arr(21, 18, 46, 18, c="#f47230")
    box(83, 13, 16, 13, "Test split of T\n(15 %): labels used\nonly to evaluate", fc="#f4f4f4", ec="#555555", fs=6.4)
    arr(79, 19.5, 83, 19.5)
    ax.text(1, 6.5, r"Identity:  $a_T(\tau)=(1-\pi)\,\mathrm{FAI}_T(\tau)+\pi\,S_T(\tau)$  $\Rightarrow$  $\mathrm{FAI}_T(\tau)\leq a_T(\tau)/(1-\pi_{\max})$"
            "\n" r"PB-DKW:  choose smallest $\tau$ with $\hat a_T(\tau)+\sqrt{\ln(1/\delta)/2n}\leq\alpha\,(1-\pi_{\max})$", fontsize=7.6, ha="left", va="center", linespacing=1.6)
    _save(fig, fdir, "fig1_workflow")


# ----------------------------------------------------------------------------- Fig 2: dataset
def fig_dataset(res, fdir):
    L, O, D = _rd(res, "stay_lengths.csv"), _rd(res, "observation_density.csv"), _rd(res, "dataset_stats.csv")
    if L.empty: return
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 4.1), gridspec_kw=dict(width_ratios=[1.1, 1.5, 0.8]))
    ax = axs[0]
    bins = np.linspace(0, 200, 41)
    for h, c in (("A", "#257de0"), ("B", "#f47230")):
        ax.hist(np.clip(L[L.hospital == h].length, 0, 200), bins=bins, histtype="step", color=c, lw=1.3, density=True, label=f"Hospital {h}")
    ax.set_xlabel("ICU stay length (hours, clipped at 200)"); ax.set_ylabel("Density"); ax.legend(frameon=False); _panel(ax, "a")
    ax = axs[1]; o = O.sort_values("observed_frac_A", ascending=False)
    y = np.arange(len(o))
    ax.barh(y - 0.2, o.observed_frac_A, 0.4, color="#257de0", label="A"); ax.barh(y + 0.2, o.observed_frac_B, 0.4, color="#f47230", label="B")
    ax.set_yticks(y); ax.set_yticklabels(o.variable, fontsize=4.8); ax.invert_yaxis(); ax.set_xlabel("Fraction of hourly rows observed"); ax.legend(frameon=False, loc="lower right"); _panel(ax, "b")
    ax.tick_params(axis="y", length=0)
    ax = axs[2]
    if not D.empty:
        ax.bar(D.hospital, D.septic_pct, color=["#257de0", "#f47230"][:len(D)], width=0.55)
        for i, r in D.reset_index().iterrows(): ax.text(i, r.septic_pct + 0.2, f"{r.septic_pct:.1f} %\n(n={int(r.septic)})", ha="center", fontsize=7)
        ax.set_ylim(0, D.septic_pct.max() * 1.45)
    ax.set_ylabel("Septic stays (%)"); ax.set_xlabel("Hospital"); _panel(ax, "c")
    fig.tight_layout(); _save(fig, fdir, "fig2_dataset")


# ----------------------------------------------------------------------------- Fig 3: ROC/PR + GRU curves
def fig_discrimination(cfg, res, fdir, log):
    from sklearn.metrics import roc_curve, precision_recall_curve, roc_auc_score, average_precision_score
    from src.data.loader import load_hospital, HOSPITALS
    from src.data.splits import make_split
    from src.training.pipeline import load_scores, score_path
    seed = cfg["seeds"][0]
    raws = {h: load_hospital(h, cfg["data_dir"], cfg["processed_dir"], cfg["patient_fraction"], 0) for h in HOSPITALS}
    sp = {h: make_split(raws[h].septic(), cfg["split"], seed) for h in HOSPITALS}
    dirs = [("A", "B"), ("B", "A"), ("A", "A"), ("B", "B")]
    fig, axs = plt.subplots(2, 4, figsize=(7.4, 3.9))
    for j, (s, t) in enumerate(dirs):
        r = raws[t]; idx = sp[t]["test"]
        rows = np.concatenate([np.arange(r.offsets[i], r.offsets[i + 1]) for i in idx]); y = r.y[rows]
        for m in cfg["models"]:
            sc = load_scores(cfg, "full", m, s, seed)[t][rows]
            fpr, tpr, _ = roc_curve(y, sc); pr, rc, _ = precision_recall_curve(y, sc)
            a1, a2 = roc_auc_score(y, sc), average_precision_score(y, sc)
            axs[0, j].plot(fpr, tpr, color=MCOL[m], lw=1.1, label=f"{MNAME[m].replace('Logistic regression', 'LR').replace('SIRS rule', 'SIRS')} {a1:.3f}")
            axs[1, j].plot(rc, pr, color=MCOL[m], lw=1.1, label=f"{a2:.3f}")
        axs[0, j].plot([0, 1], [0, 1], color="#bbbbbb", lw=0.7, ls="--"); axs[0, j].set_title(f"{s}→{t} ({'transport' if s != t else 'within'})", fontsize=8)
        axs[0, j].set_xlabel("False-positive rate"); axs[1, j].set_xlabel("Recall")
        axs[0, j].legend(frameon=False, loc="lower right", fontsize=5.6, title="AUROC", title_fontsize=5.8, handlelength=1.1, borderaxespad=0.2, labelspacing=0.25); axs[1, j].legend(frameon=False, loc="upper right", fontsize=5.6, title="AUPRC", title_fontsize=5.8)
        axs[1, j].set_ylim(0, 0.25)
    axs[0, 0].set_ylabel("True-positive rate"); axs[1, 0].set_ylabel("Precision")
    fig.suptitle(f"Hour-level discrimination on the held-out test split (seed {seed})", fontsize=8.5, y=1.0)
    fig.tight_layout(); _save(fig, fdir, "fig3_roc_pr")
    # GRU training curves
    fig, axs = plt.subplots(1, 2, figsize=(5.2, 2.2), sharey=True)
    for k, s in enumerate(["A", "B"]):
        p = score_path(cfg, "full", "gru", s, seed) + ".json"
        if not os.path.exists(p): continue
        h = json.load(open(p)).get("history")
        if not h: continue
        tr, va = [x["train_loss"] for x in h], [x["val_loss"] for x in h]
        ep = np.array([x["epoch"] for x in h])
        axs[k].plot(ep, tr, color="#6a4ce2", marker="o", ms=3, lw=1.1, label="train"); axs[k].plot(ep, va, color="#ec4647", marker="s", ms=3, lw=1.1, label="validation")
        axs[k].set_title(f"GRU trained on hospital {s}"); axs[k].set_xlabel("Epoch"); axs[k].legend(frameon=False)
    axs[0].set_ylabel("Binary cross-entropy"); fig.tight_layout(); _save(fig, fdir, "fig3b_gru_training")


# ----------------------------------------------------------------------------- Fig 4: transport gap of the source-calibrated threshold
def fig_transport_gap(cfg, res, fdir):
    raw = _rd(res, "raw_results.csv")
    if raw.empty: return
    a = cfg["alpha_primary"]
    e = raw[(raw.exp == "E1") & (raw.featureset == "full") & (raw.method == "SRC") & (raw.alpha == a)].copy()
    e["kind"] = np.where(e.source == e.target, "within", "cross")
    models = [m for m in cfg["models"] if m in set(e.model)]
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.7))
    rng = np.random.RandomState(0)
    for ax, (col, lab) in zip(axs, (("fai", "False-alert incidence (non-septic stays)"), ("sens", "Timely sensitivity (septic stays)"), ("rate", "Alerts per 100 patient-days (12-h cooldown)"))):
        for i, m in enumerate(models):
            for k, kind in enumerate(("within", "cross")):
                d = e[(e.model == m) & (e.kind == kind)].groupby("seed")[col].mean().values
                x = i + (-0.17 if kind == "within" else 0.17)
                ax.scatter(x + rng.uniform(-0.06, 0.06, len(d)), d, s=9, color=MCOL[m], alpha=0.55 if kind == "within" else 0.95, marker="o" if kind == "within" else "D", lw=0)
                ax.hlines(d.mean(), x - 0.13, x + 0.13, color="#222222", lw=1.3)
        if col == "fai": ax.axhline(a, color="#ec4647", lw=0.9, ls="--"); ax.text(len(models) - 0.45, a, "nominal α", color="#ec4647", fontsize=6.5, va="bottom", ha="right")
        ax.set_xticks(range(len(models))); ax.set_xticklabels([MNAME[m].replace("Logistic regression", "LR").replace("LightGBM", "GBDT").replace(" rule", "") for m in models]); ax.set_ylabel(lab, fontsize=7)
    axs[0].legend(handles=[Line2D([], [], marker="o", color="#888", ls="", alpha=0.55, label="within-hospital (A→A, B→B)"), Line2D([], [], marker="D", color="#444", ls="", label="cross-hospital (A→B, B→A)")], frameon=False, loc="upper left", fontsize=6)
    for ax, l in zip(axs, "abc"): _panel(ax, l)
    fig.tight_layout(); _save(fig, fdir, "fig4_transport_gap")


# ----------------------------------------------------------------------------- Fig 5: methods compared (primary alpha)
def fig_methods(cfg, res, fdir):
    mk = _rd(res, "summary_main_by_kind.csv")
    if mk.empty: return
    a = cfg["alpha_primary"]; d = mk[(mk.featureset == "full") & (mk.alpha == a) & (mk.kind == "cross")]
    methods = [m for m in ["SRC", "UQ", "IW", "PB", "PB-DKW", "LOCAL-CP", "ORACLE"] if m in set(d.method)]
    models = [m for m in ["lr", "gbdt", "gru", "sirs"] if m in set(d.model)]
    fig, axs = plt.subplots(2, len(models), figsize=(7.4, 4.1), sharex=True, squeeze=False)
    for j, m in enumerate(models):
        for i, (col, lab) in enumerate((("fai", "False-alert incidence"), ("sens", "Timely sensitivity"))):
            ax = axs[i, j]
            for k, meth in enumerate(methods):
                r = d[(d.model == m) & (d.method == meth)]
                if r.empty: continue
                ax.errorbar(k, r[col + "_mean"].iloc[0], yerr=r[col + "_sd"].iloc[0], fmt=MK[meth], color=COL[meth], ms=5.5 if meth != "ORACLE" else 8, capsize=2, lw=1)
            if col == "fai": ax.axhline(a, color="#ec4647", lw=0.8, ls="--")
            ax.set_xticks(range(len(methods))); ax.set_xticklabels(methods, rotation=60, ha="right", fontsize=6.5) if i == 1 else ax.set_xticklabels([])
            if j == 0: ax.set_ylabel(lab)
            if i == 0: ax.set_title(MNAME[m], fontsize=8)
    fig.suptitle(f"Cross-hospital deployment, nominal FAI α = {a:.2f} (mean ± SD over seeds; dashed = α)", fontsize=8.5, y=1.0)
    fig.tight_layout(); _save(fig, fdir, "fig5_methods")


# ----------------------------------------------------------------------------- Fig 6: coverage vs silent-pool size + guarantee
def fig_coverage(cfg, res, fdir):
    cs = _rd(res, "summary_coverage.csv")
    if cs.empty: return
    a = cfg["alpha_primary"]
    d = cs[(cs.featureset == "full") & (cs.exp == "COV") & (cs.alpha == a)]
    order = sorted(x for x in d.n_req.unique() if x > 0) + ([0] if (d.n_req == 0).any() else [])
    pos = {n: i for i, n in enumerate(order)}; labels = ["all" if n == 0 else str(int(n)) for n in order]
    spec = [("PB-DKW", cfg["pi_max"], cfg["delta"]), ("PB", cfg["pi_max"], np.nan), ("UQ", np.nan, np.nan), ("LOCAL-plugin", np.nan, np.nan), ("LOCAL-CP", np.nan, cfg["delta"])]
    def pick(model, kind, meth, pm, dl):
        q = d[(d.model == model) & (d.kind == kind) & (d.method == meth)]
        q = q[np.isclose(q.pi_max, pm)] if not np.isnan(pm) else q[q.pi_max.isna()]
        q = q[np.isclose(q.delta, dl)] if not np.isnan(dl) else q[q.delta.isna()]
        return q.assign(x=q.n_req.map(pos)).sort_values("x")
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.8))
    for ax, (model, kind) in zip(axs[:2], (("gbdt", "cross"), ("gbdt", "within"))):
        for meth, pm, dl in spec:
            q = pick(model, kind, meth, pm, dl)
            if q.empty: continue
            ax.errorbar(q.x, q.coverage_mean, yerr=[np.minimum(q.coverage_sd, q.coverage_mean), np.minimum(q.coverage_sd, 1 - q.coverage_mean)], color=COL[meth], marker=MK[meth], ms=4.5, lw=1, capsize=1.5, label=meth)   # SD clipped to the [0, 1] range
        ax.axhline(0.95, color="#333333", lw=0.8, ls=":"); ax.set_ylim(-0.03, 1.08)
        ax.set_xticks(range(len(order))); ax.set_xticklabels(labels, fontsize=6.5); ax.set_xlabel("Sample size n (patients)"); ax.set_title(f"{MNAME[model]}, {kind}-hospital", fontsize=8)
    axs[0].set_ylabel("Coverage  P(FAI ≤ α)"); axs[0].legend(frameon=False, fontsize=6, loc="lower left")
    ax = axs[2]
    for meth, pm, dl in spec[:2] + spec[4:]:
        q = pick("gbdt", "cross", meth, pm, dl)
        if q.empty: continue
        ax.errorbar(q.x, q.mean_sens_mean, yerr=q.mean_sens_sd, color=COL[meth], marker=MK[meth], ms=4.5, lw=1, capsize=1.5, label=meth)
    mk = _rd(res, "summary_main_by_kind.csv")
    if not mk.empty:
        o = mk[(mk.featureset == "full") & (mk.model == "gbdt") & (mk.kind == "cross") & (mk.alpha == a) & (mk.method == "ORACLE")]
        if len(o): ax.axhline(o.sens_mean.iloc[0], color=COL["ORACLE"], lw=0.9, ls="--"); ax.text(0, o.sens_mean.iloc[0] + 0.008, "ORACLE", fontsize=6.5, color=COL["ORACLE"])
    ax.set_xticks(range(len(order))); ax.set_xticklabels(labels, fontsize=6.5); ax.set_xlabel("Sample size n (patients)"); ax.set_ylabel("Timely sensitivity"); ax.set_title("Cost in sensitivity (GBDT, cross)", fontsize=8)
    for ax, l in zip(axs, "abc"): _panel(ax, l)
    fig.tight_layout(); _save(fig, fdir, "fig6_coverage")


# ----------------------------------------------------------------------------- Fig 7: efficiency frontier and label efficiency
def fig_frontier(cfg, res, fdir):
    mk = _rd(res, "summary_main_by_kind.csv"); le = _rd(res, "label_efficiency.csv")
    if mk.empty: return
    d = mk[(mk.featureset == "full") & (mk.kind == "cross") & (mk.model == "gbdt")]
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.9))
    ax = axs[0]
    for meth in ["SRC", "UQ", "IW", "PB", "PB-DKW", "LOCAL-CP", "ORACLE"]:
        q = d[d.method == meth].sort_values("alpha")
        if q.empty: continue
        ax.plot(q.fai_mean, q.sens_mean, color=COL[meth], marker=MK[meth], ms=5, lw=1, label=meth)
    ax.plot([0, 0.25], [0, 0], alpha=0)
    for al in cfg["alphas"]: ax.axvline(al, color="#bbbbbb", lw=0.6, ls=":")
    ax.set_xlabel("Achieved false-alert incidence (FAI)"); ax.set_ylabel("Timely sensitivity"); ax.legend(frameon=False, fontsize=6, ncol=2); ax.set_title("GBDT, cross-hospital: α ∈ {0.05, 0.10, 0.20}", fontsize=8); _panel(ax, "a")
    ax = axs[1]
    if not le.empty:
        q = le[(le.model == "gbdt") & (le.n_req > 0)].sort_values("n_req")
        ax.plot(q.n_req, q.sens, color=COL["LOCAL-CP"], marker="X", ms=5, lw=1, label="LOCAL-CP (labeled n)")
        if len(q): ax.axhline(q.pbdkw_sens.iloc[0], color=COL["PB-DKW"], lw=1.2, label="PB-DKW (unlabeled, whole pool)")
        ax.set_xscale("log"); ax.set_xlabel("Labeled target patients n"); ax.set_ylabel("Mean timely sensitivity (α = 0.10)"); ax.legend(frameon=False, fontsize=6.5)
        ax.set_title("Label efficiency (GBDT, all four directions)", fontsize=8)
    _panel(ax, "b"); fig.tight_layout(); _save(fig, fdir, "fig7_frontier")


# ----------------------------------------------------------------------------- Fig 8: ablation
def fig_ablation(cfg, res, fdir):
    mk = _rd(res, "summary_main_by_kind.csv"); sens = _rd(res, "summary_sensitivity.csv")
    if mk.empty: return
    a = cfg["alpha_primary"]
    d = mk[(mk.featureset == "full") & (mk.kind == "cross") & (mk.alpha == a) & (mk.model == "gbdt")]
    steps = [("UQ-hour", "UQ\nhour"), ("UQ", "UQ\npatient"), ("PB", "+ bound\n(PB)"), ("PB-DKW", "+ DKW\n(PB-DKW)")]
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.7))
    for ax, (col, lab) in zip(axs[:2], (("fai", "False-alert incidence"), ("sens", "Timely sensitivity"))):
        for k, (m, name) in enumerate(steps):
            r = d[d.method == m]
            if r.empty: continue
            ax.bar(k, r[col + "_mean"].iloc[0], yerr=r[col + "_sd"].iloc[0], color=COL[m], width=0.62, capsize=2)
        if col == "fai": ax.axhline(a, color="#ec4647", lw=0.8, ls="--")
        ax.set_xticks(range(len(steps))); ax.set_xticklabels([s[1] for s in steps], fontsize=6.2); ax.set_ylabel(lab)
        ax.set_title("GBDT, cross-hospital, first-alert policy" if col == "fai" else "", fontsize=7.5)
    ax = axs[2]
    if not sens.empty:
        s = sens[(sens.featureset == "full") & (sens.model == "gbdt") & (sens.kind == "cross") & (sens.exp == "E7_cooldown")]
        for meth in ["SRC", "PB-DKW", "ORACLE"]:
            q = s[s.method == meth].sort_values("key")
            if len(q): ax.errorbar(q.key, q.rate_mean, yerr=q.rate_sd, color=COL[meth], marker=MK[meth], ms=5, lw=1, capsize=2, label=meth)
        ax.set_xlabel("Cooldown R (hours)"); ax.set_ylabel("Alerts per 100 patient-days"); ax.legend(frameon=False, fontsize=6.5)
        ax.set_title("Policy P2 (cooldown), same thresholds", fontsize=7.5)
    for ax, l in zip(axs, "abc"): _panel(ax, l)
    fig.tight_layout(); _save(fig, fdir, "fig8_ablation")


# ----------------------------------------------------------------------------- Fig 9: robustness
def fig_robustness(cfg, res, fdir):
    rob, cs = _rd(res, "summary_robustness.csv"), _rd(res, "summary_coverage.csv")
    al = cfg["alpha_primary"]
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 3.0))
    ax = axs[0]
    if not cs.empty:
        d = cs[(cs.exp == "COV_prev") & (cs.model == "gbdt") & (cs.kind == "cross") & (cs.alpha == al)]
        for meth, pm, dl, lab in (("UQ", np.nan, np.nan, "UQ"), ("PB", cfg["pi_max"], np.nan, "PB"), ("PB-DKW", cfg["pi_max"], cfg["delta"], "PB-DKW")):
            q = d[d.method == meth]
            q = q[np.isclose(q.pi_max, pm)] if not np.isnan(pm) else q[q.pi_max.isna()]
            if not np.isnan(dl): q = q[np.isclose(q.delta, dl)]
            q = q.sort_values("pi_prime")
            ax.errorbar(100 * q.pi_prime, q.mean_fai_mean, yerr=q.mean_fai_sd, color=COL[meth], marker=MK[meth], ms=4.5, lw=1, capsize=1.5, label=lab)
        xs = np.linspace(cfg["prevalence_grid"][0], cfg["prevalence_grid"][-1], 50)
        ax.plot(100 * xs, al * (1 - cfg["pi_max"]) / (1 - xs), color="#888888", lw=0.9, ls=":", label="bound α(1−π~max~)/(1−π′)".replace("~", ""))
        ax.axhline(al, color="#ec4647", lw=0.8, ls="--")
        ax.set_xlabel("True pool prevalence π′ (%)"); ax.set_ylabel("Mean false-alert incidence"); ax.legend(frameon=False, fontsize=5.8, loc="upper right")
        ax.set_title("Prevalence shift (π$_{max}$ = 15 %)", fontsize=7.8)
    handles = {}
    for ax, kind, xl in zip(axs[1:], ("thin", "noise"), ("Laboratory observations kept (fraction)", "Gaussian noise on vitals (× SD)")):
        if rob.empty: continue
        r = rob[(rob.model == "gbdt") & (rob.kind == "cross") & (rob.exp.isin(["E4_base", f"E4_{kind}"]))]
        for meth in ["SRC", "UQ", "PB", "PB-DKW", "ORACLE"]:
            q = r[r.method == meth].copy()
            if q.empty: continue
            q["lv"] = q.perturb.map(lambda s: 1.0 if (s == "none" and kind == "thin") else (0.0 if s == "none" else float(s.split("=")[1])))
            q = q[(q.exp == "E4_base") | q.perturb.str.startswith(kind)].sort_values("lv")
            h = ax.errorbar(q.lv, q.fai_mean, yerr=q.fai_sd, color=COL[meth], marker=MK[meth], ms=4.5, lw=1, capsize=1.5, label=meth); handles[meth] = h
        ax.axhline(al, color="#ec4647", lw=0.8, ls="--"); ax.set_xlabel(xl); ax.set_title(f"{'Lab thinning' if kind == 'thin' else 'Vital-sign noise'} (GBDT, cross)", fontsize=7.8)
        if kind == "thin": ax.invert_xaxis(); ax.set_ylabel("False-alert incidence")
    axs[2].legend(handles=[Line2D([], [], marker=MK[m_], color=COL[m_], ls="-", ms=4.5, lw=1, label=m_) for m_ in ["SRC", "UQ", "PB", "PB-DKW", "ORACLE"]], frameon=False, fontsize=6, loc="center right")
    for ax, l in zip(axs, "abc"): _panel(ax, l)
    fig.tight_layout(); _save(fig, fdir, "fig9_robustness")


# ----------------------------------------------------------------------------- Fig 10: ICU-type shift
def fig_subgroup(cfg, res, fdir):
    sg = _rd(res, "summary_subgroup.csv")
    if sg.empty: return
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.1)); methods = list(dict.fromkeys(sg.method))
    for ax, (col, lab) in zip(axs, (("fai", "False-alert incidence"), ("sens", "Timely sensitivity"))):
        for j, pert in enumerate(sorted(sg.perturb.unique())):
            for k, meth in enumerate(methods):
                r = sg[(sg.model == "gbdt") & (sg.perturb == pert) & (sg.method == meth)]
                if r.empty: continue
                base = meth.split("(")[0]
                ax.errorbar(j * (len(methods) + 1) + k, r[col + "_mean"].iloc[0], yerr=r[col + "_sd"].iloc[0], fmt=("^" if (base == "PB-DKW" and "cal-unit" in meth) else MK.get(base, "o")), color=COL.get(base, "#888"), ms=5, capsize=2, lw=1)
        ax.set_xticks([j * (len(methods) + 1) + (len(methods) - 1) / 2 for j in range(len(sg.perturb.unique()))]); ax.set_xticklabels(sorted(sg.perturb.unique())); ax.set_ylabel(lab)
        if col == "fai": ax.axhline(cfg["alpha_primary"], color="#ec4647", lw=0.8, ls="--")
    fig.legend(handles=[Line2D([], [], marker=("^" if (m.startswith("PB-DKW") and "cal-unit" in m) else MK.get(m.split("(")[0], "o")), color=COL.get(m.split("(")[0], "#888"), ls="", label=m) for m in methods], frameon=False, fontsize=5.6, loc="lower center", ncol=3)
    for ax, l in zip(axs, "ab"): _panel(ax, l)
    fig.tight_layout(rect=(0, 0.16, 1, 1)); _save(fig, fdir, "fig10_subgroup")


# ----------------------------------------------------------------------------- Fig 11: computational efficiency
def fig_efficiency(cfg, res, fdir):
    ef, raw = _rd(res, "summary_efficiency.csv"), _rd(res, "raw_results.csv")
    if ef.empty: return
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.5))
    e = ef[ef.featureset == "full"].set_index("model").reindex([m for m in cfg["models"]])
    x = np.arange(len(e)); names = [MNAME[m].replace("Logistic regression", "LR").replace("LightGBM", "GBDT").replace(" rule", "") for m in e.index]
    axs[0].bar(x, e.train_s_mean.clip(lower=1e-4), yerr=e.train_s_sd.fillna(0), color=[MCOL[m] for m in e.index], width=0.6, capsize=2); axs[0].set_yscale("log")
    axs[0].set_ylabel("Training time (s, log)"); axs[0].set_xticks(x); axs[0].set_xticklabels(names)
    axs[1].bar(x, e.infer_s_per_1k.clip(lower=1e-7) * 1000.0, color=[MCOL[m] for m in e.index], width=0.6); axs[1].set_yscale("log")
    axs[1].set_ylabel("Inference time\n(ms per 1,000 patient-hours, log)", fontsize=7.5); axs[1].set_xticks(x); axs[1].set_xticklabels(names)
    if not raw.empty:
        c = raw[(raw.exp == "E1") & raw.calib_ms.notna()].groupby("method").calib_ms.median().sort_values()
        c = c[c > 0]
        axs[2].barh(range(len(c)), c.values, color=[COL.get(m, "#888") for m in c.index], height=0.6); axs[2].set_yticks(range(len(c))); axs[2].set_yticklabels(c.index); axs[2].set_xscale("log")
        axs[2].set_xlabel("Threshold-setting time (ms, median, log)")
    for ax, l in zip(axs, "abc"): _panel(ax, l)
    fig.tight_layout(); _save(fig, fdir, "fig11_efficiency")


# ----------------------------------------------------------------------------- Fig 12: error analysis
def fig_error(cfg, res, fdir):
    es = _rd(res, "summary_error_analysis.csv")
    if es.empty: return
    d = es[(es.model == "gbdt") & (es.kind == "cross")]
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.6), sharey=True)
    labs = {"unit": {0: "unknown", 1: "MICU", 2: "SICU"}, "length_tertile": {0: "short", 1: "medium", 2: "long"}, "obs_density_tertile": {0: "sparse", 1: "medium", 2: "dense"}}
    ttl = {"unit": "ICU type", "length_tertile": "Stay length tertile", "obs_density_tertile": "Observation-density tertile"}
    for ax, st in zip(axs, ("unit", "length_tertile", "obs_density_tertile")):
        q = d[d.stratum == st]; lv = sorted(q.level.unique()); w = 0.26
        for k, meth in enumerate(["SRC", "PB-DKW", "ORACLE"]):
            r = q[q.method == meth].set_index("level").reindex(lv)
            ax.bar(np.arange(len(lv)) + (k - 1) * w, r.fai, w, color=COL[meth], label=meth)
        ax.set_xticks(range(len(lv))); ax.set_xticklabels([labs[st].get(int(l), str(l)) for l in lv]); ax.set_title(ttl[st], fontsize=7.8); ax.axhline(cfg["alpha_primary"], color="#ec4647", lw=0.8, ls="--")
    axs[0].set_ylabel("False-alert incidence (GBDT, cross)"); axs[0].legend(frameon=False, fontsize=6)
    for ax, l in zip(axs, "abc"): _panel(ax, l)
    fig.tight_layout(); _save(fig, fdir, "fig12_error_analysis")


# ----------------------------------------------------------------------------- Fig 13: forest plot of confirmatory + exploratory effects
def fig_forest(cfg, res, fdir):
    st = json.load(open(os.path.join(res, "statistics.json"))); pr = _rd(res, "exploratory_pairwise_vs_SRC.csv")
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw=dict(width_ratios=[1, 1.15]))
    ax = axs[0]; rows = [t for t in st["confirmatory"] if t["id"].startswith("H1") or t["id"].startswith("H2c")]
    for i, t in enumerate(rows):
        lo, hi = t.get("ci", [np.nan, np.nan]); ax.errorbar(t["effect"], i, xerr=[[t["effect"] - lo], [hi - t["effect"]]], fmt="o", color="#257de0", capsize=2, ms=4.5)
        ax.text(1.02, i, f"Holm p = {t['p_holm']:.4f}", transform=ax.get_yaxis_transform(), fontsize=6, va="center")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r["id"].replace("_", " ").replace("gbdt", "GBDT").replace("lr", "LR").replace("gru", "GRU") for r in rows], fontsize=7); ax.invert_yaxis(); ax.axvline(0, color="#555", lw=0.8)
    ax.set_xlabel("Paired mean difference (seed level)\nH1: cross − within |FAI−α|;  H2c: sensitivity ORACLE − PB-DKW", fontsize=6.5); ax.set_title("Confirmatory family", fontsize=8); _panel(ax, "a")
    ax = axs[1]
    if not pr.empty:
        q = pr[(pr.model == "gbdt") & (pr.featureset == "full")].sort_values("absdev_gain_vs_SRC")
        for i, (_, r) in enumerate(q.iterrows()):
            ax.errorbar(r.absdev_gain_vs_SRC, i, xerr=[[r.absdev_gain_vs_SRC - r.ci_lo], [r.ci_hi - r.absdev_gain_vs_SRC]], fmt=MK.get(r.method, "o"), color=COL.get(r.method, "#888"), capsize=2, ms=5)
        ax.set_yticks(range(len(q))); ax.set_yticklabels(q.method, fontsize=7); ax.axvline(0, color="#555", lw=0.8)
        ax.set_xlabel("Reduction in |FAI − α| relative to SRC (GBDT, cross)\n95 % bootstrap CI over seeds; exploratory", fontsize=6.5); ax.set_title("Exploratory comparisons", fontsize=8)
    _panel(ax, "b"); fig.tight_layout(); _save(fig, fdir, "fig13_forest")


def run(cfg, log):
    res = cfg["results_dir"]; fdir = os.path.join(res, "figures"); os.makedirs(fdir, exist_ok=True)
    _style()
    steps = [("workflow", lambda: fig_workflow(fdir)), ("dataset", lambda: fig_dataset(res, fdir)), ("discrimination", lambda: fig_discrimination(cfg, res, fdir, log)),
             ("transport_gap", lambda: fig_transport_gap(cfg, res, fdir)), ("methods", lambda: fig_methods(cfg, res, fdir)), ("coverage", lambda: fig_coverage(cfg, res, fdir)),
             ("frontier", lambda: fig_frontier(cfg, res, fdir)), ("ablation", lambda: fig_ablation(cfg, res, fdir)), ("robustness", lambda: fig_robustness(cfg, res, fdir)),
             ("subgroup", lambda: fig_subgroup(cfg, res, fdir)), ("efficiency", lambda: fig_efficiency(cfg, res, fdir)), ("error", lambda: fig_error(cfg, res, fdir)),
             ("forest", lambda: fig_forest(cfg, res, fdir))]
    for name, fn in steps:
        try:
            fn(); log.info(f"figure {name} done")
        except Exception as e:                       # a figure failure must be visible, never silent
            log.error(f"figure {name} FAILED: {type(e).__name__}: {e}"); raise
    from src.visualization.tables import run as tables_run
    tables_run(cfg, log)

"""Assemble the manuscript DOCX from machine-generated results. Usage: python3 build_manuscript.py  (run from this directory).
Every number in the text is read from ../code/results via ms_numbers.R; figures/tables are the generated files."""
import json, os, subprocess, sys
import pandas as pd
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
from docx_builder import Doc
from ms_numbers import R
from sec_background import background
from sec_methods import methods
from sec_results import results
from sec_discussion import abstract, discussion, conclusions, limitations_block
from sec_declarations import declarations, abbreviations

RES = os.path.join(HERE, "..", "code", "results"); FIG = os.path.join(RES, "figures"); TAB = os.path.join(RES, "tables")
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
cfg = yaml.safe_load(open(os.path.join(HERE, "..", "code", "config", "default.yaml")))
PREREG_COMMIT = "ff33d26"
TITLE = "Silent-mode threshold calibration for sepsis early-warning scores moved between hospitals: a pre-specified two-hospital evaluation of a finite-sample false-alert bound"
SHORT = "Silent-mode threshold calibration for sepsis alerts"

# --------------------------------------------------------------------- numbering in order of first citation in the text
FIG_ORDER = ["workflow", "dataset", "roc", "gap", "methods", "cov", "frontier", "ablation", "rob", "sub", "eff", "err"]
TAB_ORDER = ["t1", "t2", "t3", "t10", "t4", "t5", "t6", "t8", "t9"]
fig = {k: str(i + 1) for i, k in enumerate(FIG_ORDER)}
tab = {k: str(i + 1) for i, k in enumerate(TAB_ORDER)}
FIGFILE = {"workflow": "fig1_workflow", "dataset": "fig2_dataset", "roc": "fig3_roc_pr", "gap": "fig4_transport_gap", "methods": "fig5_methods", "cov": "fig6_coverage",
           "frontier": "fig7_frontier", "ablation": "fig8_ablation", "rob": "fig9_robustness", "sub": "fig10_subgroup", "eff": "fig11_efficiency", "err": "fig12_error_analysis"}
r = R(RES)
rd = lambda n: pd.read_csv(os.path.join(TAB, n), dtype=str, keep_default_na=False)
a = r.alpha


def table_frames():
    t4 = rd("table4_methods_gbdt_cross.csv"); t4 = t4[t4["α"].astype(float).round(3) == round(a, 3)].drop(columns=["α"])
    t5 = rd("table5_coverage_gbdt.csv")
    t5 = t5[(t5["Deployment"] == "cross") & (t5["Method"].isin(["UQ", "PB", "PB-DKW", "LOCAL-CP"])) & (t5["n"].astype(str).isin(["100", "500", "1000", "all"]))]
    t5 = t5.replace({"n": {"all": "whole pool"}})
    t6 = rd("table6_prevalence_robustness.csv"); t6.columns = ["True pool prevalence π′ (%)"] + [c.replace("π_max", "π~max~") for c in t6.columns[1:]]
    for c in t6.columns[1:]: t6[c] = t6[c].map(lambda x: f"{float(x):.2f}")
    t8 = rd("table8_efficiency.csv").drop(columns=[c for c in ["Peak RSS, MB"] if c in rd("table8_efficiency.csv").columns])
    t8["Parameters"] = t8["Parameters"].map(lambda x: f"{int(float(x)):,}")
    ic = [c for c in t8.columns if c.startswith("Inference")][0]; t8[ic] = t8[ic].map(lambda x: f"{float(x):.2f}")
    t10 = rd("table10_confirmatory.csv")
    nm = {"lr": "LR", "gbdt": "GBDT", "gru": "GRU"}
    def _lab(x):
        h, _, m = x.partition("_"); return f"{h} ({nm.get(m, m)})"
    t10["Test"] = t10["Test"].map(_lab)
    t10["Hypothesis"] = (t10["Hypothesis"].str.replace("|FAI-alpha|", "|FAI − α|", regex=False).str.replace("alpha=.10", "α = 0.10", regex=False)
                         .str.replace("pi'=6% > pi'=25% (pi_max=15%)", "π′ = 6 % > π′ = 25 % (π~max~ = 15 %)", regex=False).str.replace(">=", "≥", regex=False)
                         .str.replace("(lr)", "(LR)", regex=False).str.replace("(gbdt)", "(GBDT)", regex=False).str.replace("(gru)", "(GRU)", regex=False)
                         .str.replace("(GBDT, n≥1000)", "(GBDT, n ≥ 1,000)", regex=False).str.replace("coverage≥0.95", "coverage ≥ 0.95", regex=False))
    for c in ("p (raw)", "p (Holm)"): t10[c] = t10[c].map(lambda x: f"{float(x):.3g}" if float(x) < 1 else "1")
    t9 = rd("table9_confusion_gbdt_cross.csv")
    for c in t9.columns[1:]: t9[c] = t9[c].map(lambda x: f"{int(float(x)):,}")
    return {"t1": rd("table1_dataset.csv"), "t2": rd("table2_discrimination.csv"), "t3": rd("table3_transport_gap_SRC.csv"), "t4": t4, "t5": t5, "t6": t6, "t8": t8, "t9": t9, "t10": t10}


CAPTIONS = {
    "workflow": "Study workflow. A score generator is trained at the source hospital; the threshold is chosen by one of the rules from the source calibration split (SRC), the unlabeled target pool (UQ, IW, PB, PB-DKW), labeled target patients (LOCAL) or the labeled target test set (ORACLE); and all rules are evaluated on the same held-out target test patients.",
    "dataset": "(a) Distribution of ICU stay length (hours, clipped at 200) by hospital. (b) Observation density: fraction of hourly rows with an observed value, by variable and hospital (hospital-specific measurement processes). (c) Septic stays (percentage and number) in each hospital.",
    "roc": "Hour-level discrimination of the score generators within and across hospitals (ROC and precision–recall curves for the first seed, seed 11, on the held-out test split; AUROC and AUPRC are given in the legends and, as mean (SD) over ten seeds, in Table 2).",
    "gap": "Transport gap of the source-calibrated threshold (SRC). (a) False-alert incidence (FAI) within and across hospitals against the nominal level α. (b) Timely sensitivity and alert burden. Points are seed-level values, bars the mean.",
    "methods": "Threshold rules under cross-hospital deployment for the four score generators (columns), nominal α = 0.10 (dashed line): false-alert incidence (top) and timely sensitivity (bottom); mean ± SD over 10 seeds. LOCAL-CP uses the whole pool as labeled sample; ORACLE is not deployable.",
    "cov": "Coverage P(FAI ≤ α) over pool resamples as a function of the sample size n for (a) cross-hospital and (b) within-hospital deployment, and (c) the mean timely sensitivity of the rules (cross-hospital). LightGBM, α = 0.10, π~max~ = 0.15, δ = 0.05; mean ± SD over seeds and directions (SD clipped to [0, 1]). Dotted line: 1 − δ = 0.95. PB-DKW issues no alert for n < 208 (sensitivity 0).",
    "frontier": "(a) Sensitivity–FAI curves of the oracle thresholds with the operating points of the rules. (b) Timely sensitivity of labeled local calibration (LOCAL-CP) against the number of labeled target patients, with the sensitivity of PB-DKW using the entire silent pool.",
    "ablation": "Ablation of PB-DKW (LightGBM, cross-hospital, α = 0.10): (a) false-alert incidence and (b) timely sensitivity as components are added (UQ hour: hour-level quantile matching; UQ patient: patient-level quantile matching; PB: prevalence bound; PB-DKW: adds the DKW slack). (c) Alerts per 100 patient-days of the same thresholds replayed under policy P2 with cooldown R. Mean ± SD over 10 seeds.",
    "rob": "Robustness. (a) Mean FAI as a function of the true prevalence π′ of the silent pool (dotted line: general bound α(1 − π~max~)/(1 − π′)). (b) Target-hospital laboratory measurements thinned. (c) Gaussian sensor noise added to the target hospital vitals. Five seeds in (b) and (c).",
    "sub": "ICU-type shift within hospital (MICU→SICU and SICU→MICU, LightGBM): (a) false-alert incidence and (b) timely sensitivity by threshold rule; PB-DKW and LOCAL-CP use a pool from the deployment unit or from the calibration unit (upward triangle: calibration-unit pool). Mean ± SD over 10 seeds.",
    "eff": "Computational cost of the score generators and of the threshold rules (median over seeds).",
    "err": "False-alert incidence of the SRC, PB-DKW and oracle thresholds (LightGBM, cross-hospital) by (a) ICU type, (b) stay-length tertile and (c) observation-density tertile.",
}
TCAP = {
    "t1": "Cohort characteristics computed from the public PhysioNet/CinC 2019 training sets.",
    "t2": "Hour-level discrimination (AUROC, AUPRC) for training hospital → test hospital, mean (SD) over 10 seeds.",
    "t3": f"Source-calibrated threshold (SRC) within and across hospitals at α = {a:.2f}; mean (SD) over 10 seeds. FAI: false-alert incidence among non-septic stays; |FAI−α|: absolute deviation from the nominal level.",
    "t10": "Confirmatory tests (pre-specified family of six, Holm correction).",
    "t4": f"Threshold rules under cross-hospital deployment (LightGBM, α = {a:.2f}); mean (SD) over 10 seeds. Runs with FAI ≤ α: percentage of seed × direction runs (n = 20) with FAI at or below α.",
    "t5": f"Coverage P(FAI ≤ α) over silent/labeled pool resamples by pool size n (cross-hospital, α = {a:.2f}; π~max~ = {cfg['pi_max']:.2f}, δ = {cfg['delta']:.2f}; LightGBM); mean (SD) over seeds and directions. PB-DKW issues no alert below the minimum pool size (FAI and sensitivity are zero there by construction).",
    "t6": "Coverage of PB-DKW when the true prevalence π′ of the pool is varied (LightGBM, cross-hospital), by assumed bound π~max~.",
    "t8": "Computational cost: parameters, training time and inference time per 1,000 patient-hours (4 CPU cores; mean (SD) over runs). Peak memory is not reported because it could not be isolated per model (process-level measurement).",
    "t9": "Aggregated confusion counts of the stay-level alerts (any alert during the stay) for LightGBM, cross-hospital, summed over seeds and both directions.",
}


def place(doc, frames):
    def _place(*keys):
        for k in keys:
            if k in FIGFILE:
                doc.figure(os.path.join(FIG, FIGFILE[k] + ".png"), CAPTIONS[k], width_cm=16.0 if k not in ("eff",) else 14.0, label=fig[k])
            else:
                df = frames[k]
                doc.table(df, TCAP[k], font_size=7.5 if len(df.columns) > 6 else 8.5, label=tab[k])
    return _place


# --------------------------------------------------------------------- references (Vancouver, from Crossref/OpenAlex records fetched during the audit)
def _clean(s):
    import html, re as _re
    return _re.sub(r"\s+", " ", html.unescape(_re.sub(r"<[^>]+>", "", s or ""))).strip()


VENUE_FIX = {"neural information processing systems": "Advances in Neural Information Processing Systems"}


PARTICLES = {"van", "von", "de", "der", "den", "da", "di", "del", "la", "le"}
OA_AUTH = json.load(open("openalex_authors.json")) if os.path.exists("openalex_authors.json") else {}


def _split_name(n):
    """Return (family, given) from an OpenAlex display name ('Family, Given' or 'Given Family')."""
    n = n.replace("\u2010", "-").strip()
    if "," in n:
        fam, giv = [x.strip() for x in n.split(",", 1)]
        return fam, giv
    t = n.split()
    i = next((j for j, w in enumerate(t[1:], 1) if w.lower() in PARTICLES), len(t) - 1)
    return " ".join(t[i:]), " ".join(t[:i])


def _ini(g):
    return "".join(w[0].upper() for w in g.replace("-", " ").split() if w)


def _fix_case(t):
    return t.capitalize() if t and t.isupper() else t


def ref_text():
    v = json.load(open("literature_verify.json")); mx = pd.read_csv("literature_matrix.csv").set_index("key")
    out = {}
    for k, x in v.items():
        c = x.get("crossref") or {}
        doi = (x.get("doi") or "").replace("https://doi.org/", "")
        bib = x.get("biblio") or {}
        if c:
            au = [a for a in c.get("authors", [])]; n = c.get("n_authors", len(au))
            groups = [a for a in au if not a[1]]                      # collaborative/group names carry no given name
            people = [a for a in au if a[1]]
            def ini(g): return "".join(w[0].upper() for w in g.replace("-", " ").split() if w)
            names = [f"{(fam.title() if fam.isupper() or fam.islower() else fam)} {ini(g)}" for fam, g in people[:6]]
            trunc = n > len(au) or n > 6 or len(people) < n - len(groups)
            s = ", ".join(names) + (", et al" if trunc else "") + (f"; {_clean(groups[0][0])}" if groups else "") + ". "
            vol = c.get("volume") or ""; iss = c.get("issue") or ""; pg = c.get("page") or ""
            cont = c.get("container") or "medRxiv (preprint)"
            tail = f"{cont}. {c.get('year')}" + (f";{vol}" if vol else "") + (f"({iss})" if iss else "") + (f":{pg}" if pg else "") + "."
            out[k] = f"{s}{_fix_case(_clean(c['title']))}. {tail} doi:{doi}"
        else:
            row = mx.loc[k]; fa = row.first_author.split(); fam = fa[-1]; g = "".join(w[0] for w in fa[:-1])
            venue = VENUE_FIX.get(str(row.venue).lower(), row.venue)
            pg = f":{bib['first_page']}-{bib['last_page']}" if bib.get("first_page") and bib.get("last_page") else ""
            tail = f"{venue}. {int(row.year_openalex)}" + (f";{bib['volume']}" if bib.get("volume") else "") + pg + "." + (f" doi:{doi}" if doi else " (no DOI assigned)")
            if k in OA_AUTH:
                al = [_split_name(x) for x in OA_AUTH[k]]
                names = [f"{f_} {_ini(g_)}" for f_, g_ in al[:6]]
                auth = ", ".join(names) + (", et al" if len(al) > 6 else "")
                out[k] = f"{auth}. {row.title}. {tail}"
            else:
                out[k] = f"{fam} {g}, et al. {row.title}. {tail}"
    return out


def front_matter(doc):
    doc.p(f"**{TITLE}**", size=15)
    doc.p("[Author action: author names, affiliations, ORCID iDs and corresponding-author details to be completed by the human author(s).]", italic=True, size=10)
    doc.p(f"**Running title:** {SHORT}", size=10)
    doc.p("**Article type (proposed):** Research. [Unverified: the journal's current article types, abstract format and word limits could not be retrieved from the publisher website; the structure below follows the common BMC research-article layout and must be checked against the Instructions for Authors before submission.]", size=10)


def main(skip_pdf=False):
    frames = table_frames()
    doc = Doc(line_numbers=True)
    front_matter(doc)
    abstract(doc, r, cfg)
    pl = place(doc, frames)
    background(doc, cfg)
    methods_pl = lambda *k: None
    methods(doc, r, cfg)
    # workflow figure belongs to Methods; place after methods text
    pl("workflow")
    results(doc, r, cfg, fig, tab, place=pl)
    discussion(doc, r, cfg, fig, tab)
    limitations_block(doc, r, cfg)
    conclusions(doc, r, cfg)
    abbreviations(doc)
    declarations(doc, cfg, PREREG_COMMIT)
    doc.references(ref_text())
    doc.page_break()
    doc.h("Additional files", 1)
    doc.bullets(["**Additional file 1.** TRIPOD+AI crosswalk (item → section) and reporting statement.",
                 "**Additional file 2.** Supplementary tables and figures (other models, feature set, policy sensitivity, perturbations, ICU-type subgroup, GRU training curves, forest plot).",
                 "**Additional file 3.** Literature search record, reference audit and claim–evidence audit.",
                 "**Additional file 4.** Protocol (PREREGISTRATION.md) and deviations log (frozen at commit " + PREREG_COMMIT + ")."])
    path = os.path.join(OUT, "manuscript.docx"); doc.save(path); json.dump(doc.cite_order, open(os.path.join(OUT, "cite_order.json"), "w"))
    print("saved", path, "figures", doc.fig_n, "tables", doc.tab_n, "references", len(doc.cite_order))
    if doc.fig_n != len(FIG_ORDER) or doc.tab_n != len(TAB_ORDER):
        print("WARNING: placed", doc.fig_n, "figures,", doc.tab_n, "tables; expected", len(FIG_ORDER), len(TAB_ORDER))
    if not skip_pdf:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", OUT, path], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return doc


if __name__ == "__main__":
    main(skip_pdf="--no-pdf" in sys.argv)

"""Build the four Additional files (DOCX) from machine-generated tables, audits and the frozen protocol files."""
import os, subprocess, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
from docx_builder import Doc

RES = "../code/results"; TAB = f"{RES}/tables"; FIG = f"{RES}/figures"; SUP = "../supplementary"; os.makedirs(SUP, exist_ok=True)
rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)

# --------------------------------------------------------------------------------------------- Additional file 1: TRIPOD+AI crosswalk
TRIPOD = [
    ("Title", "Title page", "Identifies the study as a pre-specified evaluation of threshold calibration for sepsis early-warning scores. TRIPOD+AI is applied to an evaluation (model-transport) study of existing score generators, not to the development of a new clinical prediction model."),
    ("Abstract", "Abstract", "Structured abstract (Background, Methods, Results, Conclusions). The journal's exact abstract format could not be retrieved and is unverified."),
    ("Background and rationale", "Background", "Clinical problem (alert burden after transport), silent-mode setting, prior work."),
    ("Objectives", "Background (Objectives)", "RQ1–RQ5 and hypotheses H1–H4 (pre-specified)."),
    ("Source of data", "Methods: Data", "PhysioNet/CinC 2019 training sets A and B; retrospective; open access, CC BY 4.0."),
    ("Participants; eligibility; setting", "Methods: Data; Table 1", "All stays in the public sets; no exclusions; two US hospital systems; dates not available in the data."),
    ("Data preparation and quality", "Methods: Features; Additional file 4", "Leakage audit (duplicate series, split overlap); causal features with unit tests; forward-fill and missingness indicators."),
    ("Outcome definition", "Methods: Data, Alert policies", "Sepsis-3 label from the data set; onset time definition; patient-level false-alert incidence (primary), timely sensitivity (secondary)."),
    ("Predictors", "Methods: Features", "116 causal features (full) and 77 (physio); definitions in the code repository."),
    ("Sample size", "Methods: Splits", "No sample-size calculation; all available stays used. Replication over 10 seeds; coverage over 200 resamples per cell. Precision is reported as SD over seeds and cluster-bootstrap intervals."),
    ("Missing data", "Methods: Features", "Forward-fill, missingness indicators and staleness features; no imputation across patients."),
    ("Analytical methods: model building", "Methods: Features and models", "SIRS rule, logistic regression, LightGBM, GRU trained on source training data only; no tuning on target data."),
    ("Class imbalance", "Methods: Features and models", "No resampling or re-weighting for imbalance; thresholds are the object of study."),
    ("Fairness", "Limitations", "Not assessed (only ICU-type shift examined); reported as a limitation."),
    ("Model output and threshold", "Methods: Threshold-setting methods", "Scores are log-odds (or SIRS count); thresholds chosen by SRC, UQ, IW, PB, PB-DKW, LOCAL, ORACLE."),
    ("Training vs evaluation differences", "Methods: Splits and replication", "Disjoint patient-level splits; source and target hospitals differ in measurement process (Fig. 2)."),
    ("Performance measures", "Methods: Alert policies; Statistical analysis", "FAI, timely sensitivity, alert rate, PPV, lead time, normalized utility, AUROC, AUPRC, ECE, Brier."),
    ("Statistical analysis; hypotheses", "Methods: Statistical analysis; Additional file 4", "Six confirmatory tests with Holm correction; all others exploratory; deviations log."),
    ("Ethical approval", "Declarations", "Secondary analysis of public de-identified data; formal exemption statement to be confirmed by the author."),
    ("Open science: protocol, code, data", "Declarations; Additional file 4", "Internal time-stamped protocol (repository commit); code and results archive; public repository URL and DOI to be added by the author."),
    ("Patient and public involvement", "Declarations", "None."),
    ("Participant flow and data description", "Results: Cohort; Table 1; Fig. 2", "Counts computed from the files; they differ slightly from numbers quoted in the Challenge paper."),
    ("Model performance and uncertainty", "Results; Tables 2–9; Additional file 2", "Means (SD) over seeds; cluster-bootstrap intervals in result files."),
    ("Subgroup / shift analyses", "Results: RQ4–RQ5; Fig. 9–10", "Prevalence, measurement intensity, noise, ICU type, feature set."),
    ("Interpretation", "Discussion", "Principal findings, relation to prior work, implications."),
    ("Limitations", "Discussion: Limitations", "Two hospitals, rule-derived labels, retrospective completed stays, assumptions of the guarantee, conservativeness, no fairness analysis."),
    ("Usability and implementation", "Discussion: Implications", "Steps for a silent-mode deployment; no prospective use."),
]


def af1():
    d = Doc(line_numbers=False, spacing=1.15, size=10)
    d.p("**Additional file 1. TRIPOD+AI reporting crosswalk**", size=13)
    d.p("This table maps the topics of the TRIPOD+AI reporting guideline [@tripodai2024] to the places in the manuscript where they are addressed. "
        "[Unverified: item numbers and exact wording of the official checklist were not retrieved for this version; the author must transcribe the official numbered checklist and confirm each location before submission.] "
        "The study evaluates threshold-setting methods for existing score generators, not the development of a new clinical prediction model for use in patients, so some items are only partly applicable.")
    d.table(pd.DataFrame(TRIPOD, columns=["Topic", "Where reported", "Comment"]), "TRIPOD+AI crosswalk.", font_size=8.5, col_widths=[4.0, 4.0, 8.0])
    from build_manuscript import ref_text
    d.references(ref_text())
    d.save(f"{SUP}/Additional_file_1_TRIPOD_AI_crosswalk.docx")


# --------------------------------------------------------------------------------------------- Additional file 2: supplementary tables and figures
S_TABLES = [
    ("tableS_methods_lr_cross.csv", "Threshold rules under cross-hospital deployment, logistic regression (mean (SD) over 10 seeds)."),
    ("tableS_methods_gru_cross.csv", "Threshold rules under cross-hospital deployment, GRU (mean (SD) over 10 seeds)."),
    ("tableS_methods_sirs_cross.csv", "Threshold rules under cross-hospital deployment, SIRS rule (integer scores: nominal levels often unreachable)."),
    ("tableS_methods_gbdt_within.csv", "Threshold rules under within-hospital deployment, LightGBM (mean (SD) over 10 seeds)."),
    ("tableS_physio_featureset_cross.csv", "Feature set *physio* (without measurement-process features), cross-hospital, five seeds."),
    ("tableS_sensitivity_policy.csv", "Sensitivity analyses (LightGBM, cross-hospital): cooldown R and detection window."),
    ("tableS_coverage_pbdkw_by_model.csv", "Coverage of PB-DKW with the whole silent pool by model and deployment."),
    ("tableS_subgroup.csv", "ICU-type shift within hospital (MICU/SICU), by threshold rule and source of the silent pool."),
    ("table7_perturbation_cross.csv", "Measurement-intensity (thinning) and sensor-noise perturbations of the target hospital, cross-hospital, five seeds."),
]
S_FIGS = [("fig3b_gru_training.png", "GRU training and validation loss for the first seed (seed 11), by source hospital."), ("fig13_forest.png", "(a) Mean paired differences with 95 % bootstrap confidence intervals for the confirmatory tests that are mean differences (H1 for three models; H2c); the other two confirmatory tests, H2b (a proportion) and H4, are reported in the main text. Holm-adjusted p-values are printed beside each estimate. (b) Exploratory (not part of the confirmatory family): reduction in |FAI − α| relative to SRC for each threshold rule (LightGBM, cross-hospital; 95 % bootstrap confidence intervals over seeds).")]


def pi_delta_table():
    import yaml
    from ms_numbers import R
    r = R(RES); cfg = yaml.safe_load(open("../code/config/default.yaml")); rows = []
    for pm in cfg["pi_max_grid"]:
        rows.append(["π~max~", f"{pm:.2f}"] + [f"{r.c('gbdt','cross','PB-DKW',0,pi_max=pm,delta=cfg['delta'],col=c)[0]:.3f}" for c in ("coverage", "mean_fai", "mean_sens")])
    for dl in sorted(r.cov[(r.cov.exp == "COV") & (r.cov.method == "PB-DKW")].delta.dropna().unique()):
        rows.append(["δ", f"{dl:.2f}"] + [f"{r.c('gbdt','cross','PB-DKW',0,pi_max=cfg['pi_max'],delta=dl,col=c)[0]:.3f}" for c in ("coverage", "mean_fai", "mean_sens")])
    return pd.DataFrame(rows, columns=["Parameter", "Value", "Coverage P(FAI ≤ α)", "Mean FAI", "Mean timely sensitivity"])


def af2():
    d = Doc(line_numbers=False, spacing=1.15, size=10)
    d.p("**Additional file 2. Supplementary tables and figures**", size=13)
    for i, (f, cap) in enumerate(S_TABLES, 1):
        df = rd(f"{TAB}/{f}")
        d.table(df, f"{cap}", font_size=7, label=f"S{i}")
    d.table(pi_delta_table(), "PB-DKW with the whole silent pool for different prevalence bounds π~max~ (δ = 0.05) and confidence levels δ (π~max~ = 0.15); LightGBM, cross-hospital, α = 0.10; mean over seeds and directions.", font_size=8, label=f"S{len(S_TABLES)+1}")
    for i, (f, cap) in enumerate(S_FIGS, 1):
        d.figure(f"{FIG}/{f}", cap, width_cm=15.0, label=f"S{i}")
    d.save(f"{SUP}/Additional_file_2_supplementary_tables_figures.docx")


# --------------------------------------------------------------------------------------------- Additional file 3: search record and audits
def af3():
    d = Doc(line_numbers=False, spacing=1.1, size=9.5)
    d.p("**Additional file 3. Literature search record, reference audit and claim–evidence audit**", size=13)
    d.h("A. Literature search record", 2)
    d.p("Searches were run on 2026-12-09 against the OpenAlex works API (relevance-ranked, top results screened by title and abstract) and by web search; titles and abstracts, not full texts, were used for the citing statements (the abstract-level fact on which each statement relies is in the repository file `supplementary/citation_context.csv`). "
        "The search was not a systematic review. No claim of absence of prior work is made beyond the retrieved records.")
    sr = rd("search_record.csv")[["source", "query"]]; d.table(sr, "Queries.", font_size=7.5, col_widths=[3.0, 13.0])
    d.h("B. Reference audit", 2)
    d.p("Each cited reference was re-queried in the DOI registry (Crossref or DataCite) or, where no DOI exists, in OpenAlex; title similarity, first author and year were compared with the printed reference.")
    ra = rd(f"{SUP}/reference_audit.csv")[["n", "key", "doi", "registry", "title_similarity", "first_author_match", "year_match", "status"]]
    d.table(ra, "Reference audit.", font_size=7, col_widths=[0.8, 3.6, 4.2, 2.0, 1.4, 1.4, 1.2, 1.2])
    d.h("C. Claim–evidence audit", 2)
    d.p("Each headline claim was recomputed from the raw per-run result files by code independent of the text generator (`manuscript/claim_audit.py`).")
    ca = rd(f"{SUP}/claim_evidence_audit.csv")[["id", "section", "claim", "recomputed", "status"]]
    d.table(ca, "Claim–evidence audit.", font_size=7, col_widths=[1.2, 2.4, 6.3, 5.0, 1.1])
    d.h("D. Number-provenance scan and independent re-computation", 2)
    pv = pd.read_csv(f"{SUP}/number_provenance.csv") if os.path.exists(f"{SUP}/number_provenance.csv") else pd.DataFrame()
    d.p("Every numeral in the manuscript text (Abstract to Conclusions, captions included; reference markers and figure/table/hypothesis labels removed) was searched in the machine-generated result files and the configuration, verbatim or as a rounded value (also ×100 for percentages) (`manuscript/number_provenance.py`). "
        "This is a necessary, not a sufficient, check: it shows that a number occurs in the results, not that it is attached to the right quantity; the claim–evidence audit above does the latter for the headline claims. "
        f"Unmatched numerals: {len(pv)}" + ("" if pv.empty else " (" + "; ".join(f"{a} in “…{b.strip()}…”" for a, b in zip(pv.numeral, pv.context)) + "). 40,336 is the sum of the two hospitals' stay counts (20,336 + 20,000) computed by the code.") + " ")
    import glob
    ic = [pd.read_csv(f) for f in sorted(glob.glob(f"{RES}/independent_check_*.csv"))]
    if ic:
        ic = pd.concat(ic)
        d.p(f"An independent plain-loop re-implementation of FAI, timely sensitivity and the SRC and PB-DKW thresholds (`code/tools/independent_check.py`) was compared with the pipeline in {len(ic)} cells "
            f"({ic.model.nunique()} score generators × {ic.seed.nunique()} seeds × 4 transport directions × 2 rules): maximum absolute difference {max(ic.abs_diff_fai.max(), ic.abs_diff_sens.max()):.1e}.")
    d.save(f"{SUP}/Additional_file_3_search_and_audits.docx")


# --------------------------------------------------------------------------------------------- Additional file 4: protocol
def af4():
    for src, name in (("../code/experiments/PREREGISTRATION.md", "Additional_file_4a_PREREGISTRATION"), ("../code/experiments/DEVIATIONS.md", "Additional_file_4b_DEVIATIONS")):
        out = f"{SUP}/{name}.docx"
        subprocess.run(["pandoc", src, "-f", "gfm", "-o", out], check=True)
    # keep plain-text copies next to them
    for f in ("PREREGISTRATION.md", "DEVIATIONS.md"):
        subprocess.run(["cp", f"../code/experiments/{f}", f"{SUP}/{f}"], check=True)


if __name__ == "__main__":
    af1(); af2(); af3(); af4()
    print(sorted(os.listdir(SUP)))

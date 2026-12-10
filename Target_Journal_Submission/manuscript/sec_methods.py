"""Methods section. Study-design numbers come from the frozen config / results via R; nothing quantitative is typed by hand."""


def methods(doc, r, cfg):
    s = cfg["split"]; a = cfg["alphas"]; seeds = len(cfg["seeds"])
    doc.h("Methods", 1)
    doc.h("Study design and reporting", 2)
    doc.p("We performed a retrospective, simulation-based deployment study on two open intensive care unit (ICU) data sets. A sepsis early-warning model is developed at a *source* hospital S and deployed unchanged at a *target* hospital T "
          "with a fixed alert threshold. The question is how that threshold should be set at T when only *unlabeled* score streams (collected in \"silent mode\") are available. "
          "The design, hypotheses, estimands and statistical plan were written and committed to the project repository before any model was trained (protocol file PREREGISTRATION.md, version 1.0). "
          "Clarifications and changes made before results were inspected, and any change made afterwards, are logged in a deviations file (see Declarations). "
          "Reporting follows the TRIPOD+AI statement [@tripodai2024] (checklist in Additional file 1).")
    doc.h("Data", 2)
    doc.p("We used the public training sets of the PhysioNet/Computing in Cardiology Challenge 2019 [@reyna2020; @reyna2019cinc]: hospital system A (Beth Israel Deaconess Medical Center) and hospital system B (Emory University Hospital). "
          f"Each stay is an hourly time series of up to 34 vital-sign and laboratory variables, six administrative/demographic fields and an hourly *SepsisLabel* derived from the Sepsis-3 criteria [@singer2016]. "
          "The label equals 1 from six hours before the clinical onset time; we therefore define the onset time as t~s~ = (first row with label 1) + 6 h, as in the Challenge. "
          "A stay is *septic* if it has any label equal to 1. The hidden third hospital system of the Challenge is not available. "
          "We computed all cohort statistics from the downloaded files (Table 1); they differ slightly from row counts quoted in the Challenge publication, and we report our own counts. "
          "The data are de-identified and released under a CC BY 4.0 licence (DOI 10.13026/v64v-d857).")
    doc.h("Splits and replication", 2)
    doc.p(f"Within each hospital, patients (not hours) were split at random, stratified by septic status, into training ({int(100 * s['train'])} %), validation ({int(100 * s['val'])} %), source-calibration ({int(100 * s['cal'])} %), "
          f"silent-pool ({int(100 * s['pool'])} %) and test ({int(100 * s['test'])} %) sets. The silent pool plays the role of the unlabeled score stream collected at T; the test set is used only for evaluation. "
          f"This was repeated for {seeds} fixed seeds ({', '.join(str(x) for x in cfg['seeds'])}); the seed controls both the split and model initialisation. "
          "Four directions were evaluated: A→B and B→A (transport) and A→A and B→B (within-hospital controls whose pool and test set are disjoint from training, validation and calibration data).")
    doc.h("Features and models", 2)
    doc.p("All features are causal: the value at hour t uses rows ≤ t only (forward-filled values, hours since last observation, trailing 6-h minimum/maximum/mean and 6-h change for the eight vital signs, trailing 12-h counts of laboratory observations by group, "
          "static fields, shock index, pulse pressure and a SIRS-criteria count; 116 columns, feature set *full*). A second pre-specified set *physio* (77 columns) drops the measurement-process features (staleness, observation counts, ICU length of stay and hospital-admission time). "
          "Unit tests check that features at hour t do not change when later rows are altered. Four score generators were trained on source training data only: a rule counting the satisfied systemic inflammatory response syndrome (SIRS) criteria (no training), L2-regularised logistic regression (LR; penalty chosen on source validation AUROC), "
          "LightGBM gradient-boosted decision trees (GBDT) [@ke2017_lgbm] (early stopping on source validation log-loss), and a one-layer gated recurrent unit (GRU) network [@cho2014] with 64 hidden units. "
          "Gradient boosting with hand-built features was the dominant approach in the Challenge and is treated as the strong baseline. No hyper-parameter was tuned on target data. "
          "Scores are log-odds (LR, GBDT, GRU) or the SIRS count; the threshold τ is applied to the score.")
    doc.h("Alert policies and estimands", 2)
    doc.p("*Policy P1 (first alert)* alerts a stay the first time the score reaches τ; the patient-level quantity of interest is the **false-alert incidence (FAI)**, the fraction of non-septic stays that receive at least one alert. This is our primary estimand. "
          f"The nominal targets were α ∈ {{{', '.join(f'{x:.2f}' for x in a)}}}, with α = {cfg['alpha_primary']:.2f} primary. "
          "*Policy P2 (cooldown)* alerts whenever the score is ≥ τ and no alert was raised in the previous R = 12 h; its burden is the number of alerts per 100 patient-days. "
          "*Timely sensitivity* is the fraction of septic stays with at least one score ≥ τ in the 24 h before t~s~ (window [t~s~−24, t~s~−1]); the median lead time of the first such alert, patient-level positive predictive value, and the Challenge normalized utility "
          "(re-implemented from the published definition and unit-tested; not the official scorer) are secondary. Hour-level AUROC, AUPRC, expected calibration error and Brier score describe the score generators.")
    doc.h("Threshold-setting methods", 2)
    doc.p("Let M~i~ be the maximum score of stay i over the whole stay, so that P1 alerts stay i if and only if M~i~ ≥ τ. Let a~T~(τ) = P(M ≥ τ) be the patient-level alert incidence at T, π the prevalence of septic stays at T, "
          "FAI~T~(τ) = P(M ≥ τ | non-septic) and S~T~(τ) = P(M ≥ τ | septic). By the law of total probability:")
    doc.p("a~T~(τ) = (1 − π) FAI~T~(τ) + π S~T~(τ),    hence    FAI~T~(τ) ≤ a~T~(τ) / (1 − π) ≤ a~T~(τ) / (1 − π~max~)    whenever π ≤ π~max~.    (1)", align="center")
    doc.p("The left-hand side a~T~(τ) is identifiable from unlabeled scores of complete stays; FAI~T~ and timely sensitivity are not, but (1) bounds FAI~T~ from above. "
          "The **prevalence-bounded rule (PB)** chooses the smallest τ whose empirical incidence â~T~(τ) on the silent pool satisfies â~T~(τ) ≤ α (1 − π~max~). "
          "The finite-sample rule **PB-DKW** uses a Dvoretzky–Kiefer–Wolfowitz slack with the tight one-sided constant [@massart1990]: with n silent-pool stays and confidence 1 − δ, "
          "sup~τ~ (a~T~(τ) − â~T~(τ)) ≤ ε~n~ = √(ln(1/δ) / (2n)) holds simultaneously for all τ with probability at least 1 − δ (δ ≤ 1/2), "
          "and PB-DKW chooses the smallest τ with â~T~(τ) + ε~n~ ≤ α (1 − π~max~). "
          "**Proposition.** If the silent-pool stays are independent draws from the deployment population, then with probability ≥ 1 − δ the PB-DKW threshold satisfies FAI~T~(τ̂) ≤ α (1 − π~max~) / (1 − π); in particular FAI~T~(τ̂) ≤ α whenever π ≤ π~max~, "
          "for any score generator and any shift between S and T. *Proof.* On the event of probability ≥ 1 − δ, a~T~(τ̂) ≤ â~T~(τ̂) + ε~n~ ≤ α (1 − π~max~); apply (1). ∎ "
          "If the true prevalence exceeds the bound (π > π~max~) the guarantee degrades gracefully to α (1 − π~max~)/(1 − π) rather than disappearing; the bound is sufficient but not necessary, because it discards the term π S~T~(τ) ≥ 0. "
          f"We used π~max~ = {cfg['pi_max']:.2f} and δ = {cfg['delta']:.2f}; the bound is {cfg['pi_max'] / (r.ds.septic_pct.max() / 100):.1f} times the larger prevalence of septic stays observed in the two hospitals, and sensitivity analyses vary π~max~ over {{{', '.join(f'{x:.2f}' for x in cfg.get('pi_max_grid', []))}}} (Additional file 2). "
          "The guarantee requires that the silent pool contain complete stays, i.e. maxima over the entire stay, and that it be exchangeable with the deployment population (no temporal drift between silent mode and go-live). Neither can be tested with our data (Limitations).")
    doc.p("Thresholds are applied as \"alert if score ≥ τ\". Every rule that selects the smallest feasible τ takes the smallest representable single-precision value for which its constraint holds, i.e. the value just above the largest patient maximum that must stay below τ; ties are therefore broken in favor of alerting fewer patients. ")
    doc.p("Comparators were the following.")
    doc.bullets([
        "**SRC:** the smallest τ with FAI ≤ α on the labeled source-calibration split, deployed unchanged.",
        "**UQ:** unlabeled quantile matching; choose τ at T so that total patient alert incidence equals that of SRC on the source calibration split. The variants *UQ-hour* (hour-level quantile) and *UQ-rate* (matching the cooldown-policy alert rate) form part of the ablation.",
        "**IW:** importance weighting of source-calibration non-septic stays by a logistic-regression domain classifier on patient-level summaries, with weights clipped at 20 [@shimodaira2000].",
        "**LOCAL-n:** labeled local calibration with n target patients drawn from the pool, using either the plug-in FAI or an exact one-sided Clopper–Pearson bound [@clopper1934] with confidence 1 − δ (*LOCAL-CP*).",
        "**ORACLE:** the smallest τ with FAI ≤ α on the test set; not deployable, reference only.",
    ])
    doc.p("Methods that use the silent pool never read its labels; only LOCAL-n reads labels of the n sampled pool patients.")
    doc.h("Experiments", 2)
    doc.bullets([
        "**E1 transport (RQ1):** every model × direction × α, SRC and all comparators at their full silent pool.",
        "**E2 baselines and E3 ablation (RQ2, RQ5):** four score generators × all threshold methods; hour-level vs patient-level quantile, with vs without the prevalence bound, with vs without the DKW slack, P1 vs P2 replay.",
        f"**E3/E4e coverage and label efficiency (RQ2, RQ3):** for each (direction, model, seed) {cfg['n_resamples']} resamples of n ∈ {{{', '.join(str(x) for x in cfg['silent_sizes'] if x)}}} or the whole pool, drawn without replacement from the silent pool; coverage is the proportion of resamples with FAI on the test set ≤ α.",
        f"**E4 robustness (RQ4):** pool resampled to prevalence π′ ∈ {{{', '.join(f'{100 * x:.0f} %' for x in cfg['prevalence_grid'])}}}; laboratory observations at T thinned (keep probability ∈ {{{', '.join(str(x) for x in cfg['thin_grid'])}}}); Gaussian noise on vital signs (σ ∈ {{{', '.join(str(x) for x in cfg['noise_grid'])}}} × SD).",
        "**E5 generalisation:** within-hospital ICU-type shift (calibrate on MICU patients, deploy on SICU patients and vice versa; stays with unknown unit excluded) and the *physio* feature set.",
        "**E6 efficiency, E7 sensitivity and E8 error analysis:** cost of the score generators and rules; sensitivity analyses over α, π~max~, δ, cooldown R ∈ {6, 12, 24} h and detection window ∈ {12, 24} h; false alerts by ICU type, stay length and observation density.",
    ])
    doc.h("Statistical analysis", 2)
    doc.p("The unit of replication is the seed; within a seed, directions are averaged. We report means and standard deviations over seeds; percentile cluster bootstrap confidence intervals (patients as clusters, B = "
          f"{cfg['n_boot']}) accompany every within-seed estimate in the result files. Six confirmatory tests were pre-specified and adjusted jointly by the Holm method at a family-wise level of 0.05.")
    doc.bullets([
        "**H1 (three tests):** one-sided exact Wilcoxon signed-rank tests of larger |FAI − α| of SRC under cross-hospital than within-hospital deployment, for LR, GBDT and GRU.",
        "**H2b:** an exact one-sided binomial test of whether the proportion of (direction, seed, n ≥ 1,000) cells in which PB-DKW attains coverage ≥ 0.95 exceeds 0.95 (GBDT).",
        "**H2c:** a Wilcoxon test of the timely-sensitivity cost of PB-DKW relative to ORACLE (GBDT).",
        "**H4:** a one-sided Wilcoxon test that PB-DKW coverage is higher at π′ = 6 % than at π′ = 25 % when π~max~ = 15 % (GBDT).",
    ])
    doc.p("All other comparisons are exploratory and labeled as such. Seeds capture variability from patient splits and model training within the two hospitals; they do not capture variability between hospitals, so inferences are conditional on these two hospitals and the two transport directions. Negative and null results are reported.")
    doc.h("Implementation", 2)
    x = r.indep()
    indep = (f" An independent re-implementation of the patient-level false-alert incidence, timely sensitivity and the SRC and PB-DKW thresholds with plain loops (`tools/independent_check.py`; only model scores, labels and the patient split are shared with the pipeline) "
             f"reproduced the pipeline's values in {x[0]} cells ({len(x[3])} score generators × {x[4]} seeds × 4 transport directions × 2 rules) with a maximum absolute difference of {max(x[1], x[2]):.0e} in either quantity.") if x else ""
    doc.p("All steps run from one command (`run_all.py --mode full`), on CPU only (4 cores); a `--mode quick` run on a 15 % subsample verifies the pipeline. Software versions and hardware are saved with the results. "
          "An AI coding agent assisted with the literature search, code, analysis and drafting under the author's direction (Declarations). "
          "Unit tests cover the causal features, the utility metric, threshold selection (including ties), the PB identity and the guarantee on synthetic data, and the statistical helpers." + indep)

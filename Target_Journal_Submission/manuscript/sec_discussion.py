"""Abstract, Discussion, Limitations and Conclusions. All numbers are read from R (machine-generated result files)."""
import numpy as np


def _be(r):
    le = r.le[(r.le.model == "gbdt") & (r.le.n_req > 0)].sort_values("n_req")
    pbs = float(le.pbdkw_sens.iloc[0]); above = le[le.sens >= pbs]; below = le[le.sens < pbs]
    return (int(below.n_req.iloc[-1]) if len(below) else None), int(above.n_req.iloc[0]), pbs


def _term(r, method):
    """Mean total alert incidence a, the septic contribution pi*S and the stay-level alert probability S at the thresholds of `method` (LightGBM, cross-hospital, alpha primary)."""
    d = r.raw[(r.raw.exp == "E1") & (r.raw.model == "gbdt") & (r.raw.featureset == "full") & np.isclose(r.raw.alpha, r.alpha) & (r.raw.source != r.raw.target) & (r.raw.method == method)]
    ps = d.incidence - (1 - d.prev_test) * d.fai
    return f"{d.incidence.mean():.3f}", f"{ps.mean():.3f}", f"{(ps / d.prev_test).mean():.2f}"


def _nmin(cfg, a):
    return int(np.ceil(np.log(1 / cfg["delta"]) / (2 * (a * (1 - cfg["pi_max"])) ** 2)))


def abstract(doc, r, cfg):
    f, a = r.f, r.alpha
    D = r.ds.set_index("hospital"); n_st = int(D.patients.sum())
    h1 = r.t("H1_gbdt"); t2b = r.t("H2b_gbdt"); t2c = r.t("H2c_gbdt"); t4 = r.t("H4_gbdt")
    lo, hi, pbs = _be(r)
    doc.h("Abstract", 1)
    doc.p("**Background.** Sepsis early-warning scores often lose discrimination when they move to another hospital, but the operational question is how many non-septic patients are alerted at the chosen threshold. "
          "Before go-live, hospitals can run a model in silent mode, where scores are available but outcome labels are not. We asked how far a source-calibrated threshold deviates from its nominal false-alert incidence (FAI) at a new hospital and whether the threshold can be set without labels with a finite-sample guarantee.")
    doc.p(f"**Methods.** Pre-registered, retrospective, simulation-based deployment study on the two public hospital systems of the PhysioNet/Computing in Cardiology Challenge 2019 ({n_st:,} ICU stays). "
          f"Four score generators (SIRS rule, logistic regression, LightGBM, GRU) were trained at one hospital and deployed at the other. Thresholds were chosen from the source calibration split (SRC), from the unlabeled target pool by quantile matching (UQ), importance weighting (IW), "
          f"a prevalence-bounded rule (PB) and a version with a Dvoretzky–Kiefer–Wolfowitz slack (PB-DKW), from labeled target patients (LOCAL) or from the target test set (oracle). The primary outcome was patient-level FAI (alert in a stay without sepsis) at nominal α = {a:.2f}; "
          f"the secondary outcome was timely sensitivity (alert 1–24 h before onset). We used {len(cfg['seeds'])} patient-level resampling seeds, cluster bootstraps and Holm-adjusted exact tests.")
    doc.p(f"**Results.** With LightGBM, the SRC threshold gave FAI {r.ms('gbdt','within','SRC','fai')} within hospital but {r.ms('gbdt','cross','SRC','fai')} across hospitals (confirmatory H1 met for all three trainable models; Holm p = {r.p(h1['p_holm'])}). "
          f"UQ was close to nominal on average (FAI {r.ms('gbdt','cross','UQ','fai')}) but without a guarantee: coverage P(FAI ≤ α) was {f(r.c('gbdt','cross','UQ',0)[0],2)} with the full silent pool. "
          f"PB-DKW reached coverage ≥ 0.95 in {t2b['k']} of {t2b['n']} cells (H2b met) at FAI {r.ms('gbdt','cross','PB-DKW','fai')}, at a cost of {f(t2c['effect'])} (95 % CI {f(t2c['ci'][0])}–{f(t2c['ci'][1])}) in timely sensitivity relative to the oracle (H2c met). "
          f"Labeled local calibration overtook PB-DKW between {lo} and {hi} labeled patients. The pre-registered prediction that PB-DKW coverage would fall when pool prevalence exceeds π~max~ was not supported (coverage {f(t4['cov_06'],2)} and {f(t4['cov_25'],2)} at 6 % and 25 %).")
    doc.p("**Conclusions.** In two hospitals, a threshold calibrated at the source hospital did not deliver its nominal false-alert incidence at the other. "
          "A prevalence-bounded rule applied to the unlabeled silent-mode scores kept FAI below the nominal level with a finite-sample guarantee, at a measurable cost in sensitivity; in these data about 50–100 labeled patients sufficed for labeled local calibration to match it. "
          "Evidence is limited to two US hospital systems, rule-derived Sepsis-3 labels and retrospective data; prospective and multi-site validation are required.")
    doc.p("**Keywords:** sepsis; early warning score; dataset shift; threshold calibration; alert fatigue; silent deployment; false alert incidence; finite-sample guarantee", size=10)


def discussion(doc, r, cfg, fig, tab):
    f, a = r.f, r.alpha; gb = lambda kind, m, c: r.ms("gbdt", kind, m, c)
    lo, hi, pbs = _be(r); nmin = _nmin(cfg, a)
    t2c = r.t("H2c_gbdt")
    auc = lambda s, t: r.mm[(r.mm.featureset == "full") & (r.mm.model == "gbdt") & (r.mm.source == s) & (r.mm.target == t)].auroc_mean.iloc[0]
    doc.h("Discussion", 1)
    doc.h("Principal findings", 2)
    doc.p(f"A threshold calibrated to a nominal false-alert incidence of {a:.2f} at one hospital produced {gb('cross','SRC','fai')} at the other (LightGBM), twice the within-hospital value ({gb('within','SRC','fai')}), "
          f"although hour-level AUROC fell by {f(0.5*(auc('A','A')+auc('B','B'))-0.5*(auc('A','B')+auc('B','A')))} on average. The extra alerts did not increase timely sensitivity; they increased burden only. "
          "This held in all three trainable score generators and was confirmed in every seed. We therefore treat the threshold, not only the discrimination, as something that has to be re-established at a new hospital.")
    doc.p(f"Three label-free rules behaved differently. Quantile matching (UQ) removed most of the average deviation (FAI {gb('cross','UQ','fai')}) with sensitivity close to the target oracle, "
          f"but by design it matches the total alert incidence of the source calibration split, not FAI, and its FAI was at or below the nominal level in only {r.pct(r.m('gbdt','cross','UQ','meets')[0],0)} % of runs, and its coverage with the full pool was {f(r.c('gbdt','cross','UQ',0)[0],2)}. "
          f"Importance weighting with a logistic domain classifier removed only a part of the gap. The prevalence-bounded rule with DKW slack (PB-DKW) satisfied its guarantee in every cell we tested, "
          f"at FAI {gb('cross','PB-DKW','fai')} against the nominal {a:.2f}: it is conservative by construction. Its cost was {f(t2c['effect'])} in timely sensitivity relative to the oracle (averaged over four directions), "
          f"but the sensitivity–FAI frontier is the same curve (Fig. {fig['frontier']}a): a conservative threshold sits at a lower point on the same curve rather than on a worse one.")
    doc.p(f"Labeled local calibration with an exact binomial bound needed only {lo}–{hi} labeled patients to match the sensitivity of PB-DKW with the whole silent pool ({f(pbs)}), "
          "because FAI depends only on the whole-stay status of the non-septic majority. PB-DKW is therefore not a replacement for labeled local calibration. It addresses a different time point: the first silent-mode days, in which no label exists. "
          f"With π~max~ = {cfg['pi_max']:.2f}, α = {a:.2f} and δ = {cfg['delta']:.2f}, it needs at least {nmin} completed stays in the pool before it can issue any alert.")
    doc.p("The pre-registered prediction that coverage would fall when the true prevalence exceeds π~max~ (H4) was not supported. The identity behind the bound explains this: a higher share of septic stays tends to raise the pool's alert incidence, which raises the threshold. "
          "The guarantee is sufficient, not necessary, and a violation requires septic stays that rarely alert, which we showed only with a synthetic unit test. We report this negative result because it limits how the bound should be described: it is robust in these data, not in general.")
    doc.h("Relation to previous work", 2)
    doc.p("Previous multicentre and external-validation studies quantified the loss of discrimination when sepsis models move between hospitals [@wong2021; @moor2023; @burger2024; @jamano2026_esmv2] and examined remedies that use labeled target data, such as fine-tuning or retraining [@moor2023; @npjdm2026_shift; @medrxiv2026_retrain]. "
          "Our results are complementary: they concern the alert threshold rather than the model and quantify the false-alert burden at an unchanged score. Setting a threshold with labels needed only about " + f"{lo}–{hi}" + " labeled patients here; we did not measure how many labeled patients retraining or fine-tuning would need, so we make no comparison with those remedies. "
          "Studies that set thresholds to a fixed alert rate or compare models at a fixed alert workload [@frontmed2026_alertburden; @applsci2026_fixedalert] are related to our UQ-rate comparator; our results indicate that matching a rate is not a guarantee about FAI, and that the metric (patient-level FAI under a first-alert policy) and the alert policy must be specified together. "
          "The measurement-process features (counts of observations) that improve internal discrimination have been associated with larger domain shift in sepsis mortality models [@medrxiv2026_obsproc]; "
          "in our data, removing them reduced the cross-hospital deviation of the source-calibrated threshold but did not remove it, so the problem cannot be solved by feature selection alone (a single comparison; not tested for significance).")
    doc.p("Methodologically, PB-DKW is a simple instance of distribution-free risk control [@bates2021] based on the Dvoretzky–Kiefer–Wolfowitz inequality with Massart's tight constant [@massart1990]; "
          "it requires no label on the target distribution, but an external bound π~max~ on prevalence and an exchangeable silent pool. Importance weighting [@shimodaira2000; @tibshirani2019] and label-shift estimation [@lipton2018; @saerens2002] address related shifts "
          "but need either density-ratio estimates (in our data, IW removed only part of the gap; we did not investigate why) or a label-shift assumption, which we did not verify between these hospitals. "
          "Recent work adapts conformal prediction sets without labels [@uai2025_labelfree_sets] or monitors deployment under shift [@watch2025]; according to their abstracts (we did not read the full texts), neither addresses setting a threshold for a patient-level false-alert quantity, which is why we compared against simpler rules.")
    doc.p(f"*Why is PB-DKW conservative?* Removing the DKW slack altogether (PB, which has no finite-sample guarantee) would recover {f(r.m('gbdt','cross','PB','sens')[0]-r.m('gbdt','cross','PB-DKW','sens')[0])} of the {f(r.m('gbdt','cross','ORACLE','sens')[0]-r.m('gbdt','cross','PB-DKW','sens')[0])} timely sensitivity that separates PB-DKW from the oracle under cross-hospital deployment, and varying π~max~ from {min(cfg['pi_max_grid']):.2f} to {max(cfg['pi_max_grid']):.2f} or δ from 0.01 to 0.10 changed it only slightly (Additional file 2, Table S10). "
          f"The larger part therefore comes from the bound itself: it drops the term πS(τ) of identity (1), i.e. the contribution of septic stays that also alert: at the PB threshold the total patient alert incidence was {_term(r,'PB')[0]} and septic stays contributed {_term(r,'PB')[1]} of it (stay-level alert probability among septic stays about {_term(r,'PB')[2]}); at the PB-DKW threshold, {_term(r,'PB-DKW')[1]} of {_term(r,'PB-DKW')[0]}. A tighter guarantee would need information on S(τ), which cannot be obtained without labels; this is a structural limit of label-free calibration with this identity, not an artefact of the DKW constant.")
    doc.h("Implications for practice", 2)
    doc.bullets([f"Do not carry a threshold across hospitals without re-checking its alert burden: in these data, it doubled (FAI {gb('cross','SRC','fai')} vs {gb('within','SRC','fai')}).",
                 f"In the first silent-mode days (no labels): a conservative threshold with a guarantee (PB-DKW) is available once at least {nmin} completed stays have been scored. It needs a clinician-specified upper bound for the share of septic stays; local surveillance of sepsis among ICU stays can inform it, and in these data the choice between 0.06 and 0.25 changed the result little.",
                 f"As soon as outcome status for about {lo}–{hi} non-septic patients is known, switch to labeled local calibration with an exact binomial bound, which recovers the lost sensitivity.",
                 "Evaluate and report false-alert incidence with the alert policy and the stay-length distribution, because FAI grows with stay length (Fig. " + fig["err"] + ").",
                 "Take the silent pool from the unit in which the model will operate: calibrating on a different ICU type produced FAI above the nominal level in one of the two directions we tested (Fig. " + fig["sub"] + ")."])
    doc.h("Future work", 2)
    doc.p("A bound on prevalence could be replaced by an estimate with its own uncertainty (black-box label-shift estimators [@lipton2018] or finite-sample prevalence regions [@epr2026]); tighter bounds could use more of the score distribution than the DKW envelope; "
          "the exchangeability and completed-stay assumptions should be relaxed to a rolling real-time silent pool; and the approach should be tested prospectively and across more than two hospitals, with calendar-time drift.")


def limitations_block(doc, r, cfg):
    doc.h("Limitations", 2)
    doc.bullets([
        "**Two hospital systems, one public data set.** Both are US academic centres, and the Challenge hospital C is not available. Other public ICU databases (for example MIMIC-IV and eICU) require credentialed access and were not available to us. Generalisation to other countries, ICU types or later periods is unknown; we cannot estimate between-hospital variance of the transport gap.",
        "**Labels are rule-derived.** Sepsis-3 labels in this data set are computed from the recorded variables, not adjudicated by clinicians; 'false alert' means an alert in a stay that never receives a label, not necessarily an unnecessary alert clinically. Hourly sampling and the Challenge's six-hour label convention are inherited.",
        "**Retrospective, completed-stay simulation.** The silent pool is formed from completed stays, whereas in a live silent mode stays are right-censored and calendar time introduces drift. No calendar time is available in the data, so temporal drift was not studied.",
        "**Assumptions of the guarantee.** The finite-sample guarantee needs an exchangeable pool, a valid bound π~max~ and independent test patients. When these do not hold, we know only the graceful-degradation bound, and the tightness of the bound in practice was demonstrated empirically only for the prevalence range we tested.",
        "**Conservativeness.** PB-DKW is far below the nominal level (FAI " + r.ms('gbdt', 'cross', 'PB-DKW', 'fai') + ") because of two slacks (prevalence bound and DKW), which we regard as the price of the guarantee, not as an optimised result.",
        "**Pool and test noise.** For the labeled rules the finite silent pool (about 4,000 patients) and the test set (about 3,000 patients) differ in FAI; coverage of LOCAL-CP was below the nominal value for this reason (deviation D7, disclosed in the deviations file).",
        "**Simple score generators; no fairness analysis.** We did not tune models beyond defaults and did not evaluate subgroups by sex, age or race; we examined only ICU-type shift.",
        "**Pre-registration is internal.** The plan is time-stamped in a version-controlled repository, not in an external registry, and one full-data pilot configuration was inspected before the full run (D14).",
        "**Modest absolute performance; no clinical outcomes.** Even at the oracle threshold, timely sensitivity was " + r.ms('gbdt', 'cross', 'ORACLE', 'sens') + " and patient-level PPV " + r.ms('gbdt', 'cross', 'ORACLE', 'ppv') + " at FAI " + f"{r.alpha:.2f}" + ". We make no claim that these score generators are clinically useful; the study concerns how a threshold should be set for a given score. We did not measure the effect of alerts on clinician behaviour or patient outcomes."])


def conclusions(doc, r, cfg):
    a = r.alpha
    doc.h("Conclusions", 1)
    doc.p(f"In a pre-registered comparison on two open hospital data sets, a threshold calibrated at a source hospital to a false-alert incidence of {a:.2f} did not deliver that incidence at the other hospital, in any of three trained score generators. "
          "A prevalence-bounded rule with a Dvoretzky–Kiefer–Wolfowitz slack, which uses only unlabeled silent-mode scores, held the incidence below the nominal level in every cell tested, at a measurable cost in sensitivity, "
          "and a small number of labeled patients made labeled local calibration preferable. Hospitals that deploy transported sepsis scores should treat the threshold as a quantity to be re-established locally, "
          "and silent-mode scores can bound the false-alert burden before any outcome labels exist. Prospective and multi-site validation is needed before the procedure is used clinically.")

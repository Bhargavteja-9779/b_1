# Pre-registered study design (frozen before any model was trained)

Version 1.0 — written 2026-12-09, before feature extraction, model training, or any results were inspected.
Anything that changes after this commit is logged in `experiments/DEVIATIONS.md` with a reason.

## 1. Question

A sepsis early-warning model developed at hospital S is deployed at hospital T with a fixed alert
threshold. Clinicians care about *alert burden* (how many patients are alerted, how many of them
needlessly) and *timely detection*. Labels at T (Sepsis-3 adjudication) are slow and expensive, but T can
run the model in "silent mode" and collect *unlabeled* score streams immediately.

**Working title:** Silent-mode calibration of alert thresholds for transported sepsis early-warning
models: a two-hospital open-data study.

### Research questions and hypotheses

* **RQ1 – transport gap.** How far do false-alert incidence (FAI), alert rate and timely sensitivity of a
  *source-calibrated* threshold deviate from the nominal target when the model is moved between two
  hospitals, compared with within-hospital deployment?
  *H1:* the absolute deviation of achieved FAI from nominal is larger for cross-hospital than for
  within-hospital deployment (direction of deviation is not pre-specified).
* **RQ2 – what is identifiable without labels.** Which alert-burden quantities are identifiable from
  unlabeled target data, and does a prevalence-bounded rule (PB) control the false-alert incidence among
  non-septic patients with its stated guarantee?
  *H2a (identity):* total patient alert incidence / alert rate is exactly controlled by label-free quantile
  matching. *H2b:* PB-DKW achieves realised FAI ≤ α in ≥ 95 % of silent-sample resamples for every
  silent-sample size n ≥ 1000 provided the prevalence bound holds. *H2c (cost):* PB pays a measurable
  sensitivity cost relative to a target-oracle threshold; the cost is quantified, not assumed.
* **RQ3 – label efficiency.** How many labeled target patients does labeled local calibration need to
  match PB-DKW in coverage and sensitivity? *H3:* the break-even labeled sample size exists within the
  tested range (n_L ≤ all available) — reported either way.
* **RQ4 – robustness.** (a) prevalence-bound misspecification (true π > π_max); (b) measurement-intensity
  shift (thinning of laboratory observations at T); (c) sensor-style noise; (d) within-hospital subgroup
  shift (calibrate on one ICU type, deploy on the other); (e) silent-sample size.
  *H4:* PB-DKW coverage fails in (a) exactly when π > π_max (as predicted by the identity) and is
  otherwise preserved under (b)–(d); source-calibrated thresholds (SRC) are not protected.
* **RQ5 – model dependence.** Are conclusions consistent across LR, gradient boosting, GRU and a SIRS rule?

### Contribution being tested (stated precisely)

1. A label-free identification result for patient-level alert burden: total alert incidence and alert
   rate are identifiable from unlabeled data; false-alert incidence among non-septic patients is bounded
   by `a(τ)/(1-π_max)`; timely sensitivity is not identifiable without labels.
2. A prevalence-bounded unlabeled calibration rule (PB) and its finite-sample version (PB-DKW, Dvoretzky–
   Kiefer–Wolfowitz slack on the patient-maximum-score distribution).
3. A systematic empirical comparison on a fully open two-hospital dataset of: source-fixed (SRC),
   unlabeled quantile matching (UQ), covariate-shift importance weighting (IW), PB, PB-DKW, local labeled
   calibration (LOCAL-n) and target-oracle (ORACLE) thresholds, across four model families and two alert policies.

Novelty is **not** claimed for quantile thresholds, fixed-alert-rate evaluation, conformal abstention, or
multi-site sepsis transport studies; these exist (see `manuscript/literature_matrix.csv`).

## 2. Data (open access, CC BY 4.0)

PhysioNet/Computing in Cardiology Challenge 2019, training sets A (Beth Israel Deaconess Medical Center,
20,336 stays) and B (Emory University Hospital, 20,000 stays), DOI 10.13026/v64v-d857. Hourly rows, 34 clinical
variables (8 vitals, 26 labs), 6 administrative/demographic variables, `SepsisLabel` (Sepsis-3; label = 1
from t_sepsis − 6 h). Counts quoted from the Challenge paper (Reyna et al., Crit Care Med 2020):
A 1,790 septic (8.8 %), B 1,142 septic (5.7 %). Download script verifies file count (40,336) and stores SHA-256.

Definitions: `onset index f` = first row with `SepsisLabel=1`; `t_s = f + 6` (official definition);
septic patient = any `SepsisLabel=1`. Timely-detection window = rows `[t_s−24, t_s−1]`.

## 3. Leakage audit (executed before modelling; script `src/data/audit.py`)

Checks: exact duplicate patient time series within and across hospitals; duplicate patient IDs; near-duplicates
(identical static vector + identical first 5 rows); all features strictly causal (forward fill and trailing
windows only); preprocessing statistics (imputation medians, scalers) fitted on source-train only;
hyper-parameters selected on source-validation only; target labels never used by label-free methods;
the test split of each hospital is touched only for final evaluation; silent pool and test are
patient-disjoint.

## 4. Splits (patient level, stratified by septic status)

Per hospital and per seed: train 45 %, val 10 %, cal 10 % (labeled source calibration), pool 20 %
(target "silent-mode" pool; its labels are used only by LOCAL-n / IW-free diagnostics), test 15 %.
Seeds (fixed now): `[11, 23, 37, 41, 59, 61, 73, 89, 97, 101]` (10 seeds). Seed controls split and model init.

Directions: A→B, B→A (transport), A→A, B→B (within-hospital controls; "target" pool/test are the same
hospital's pool/test, disjoint from train/val/cal).

## 5. Features (all causal; hour t uses rows ≤ t)

* 34 forward-filled values (NaN retained for tree models; train-median imputation + missing-indicator for LR/GRU).
* Staleness (hours since last observation) for each of 34 variables — *measurement-process features*.
* Trailing 6-h min/max/mean and 6-h delta for the 8 vitals; trailing 12-h count of observations per lab group.
* Static: Age, Gender, Unit1, Unit2, HospAdmTime, ICULOS.
* Derived: shock index (HR/SBP), pulse pressure, SIRS criteria count (Temp, HR, Resp, WBC).
Feature set `full` is primary. Feature set `physio` (no staleness / counts / ICULOS / HospAdmTime) is a
pre-specified robustness variant.

## 6. Models (trained on source-train only; selection on source-val only)

| ID | Model | Selection |
|----|-------|-----------|
| SIRS | rule: count of SIRS criteria (Temp, HR, Resp, WBC) available at hour t | none |
| LR | L2 logistic regression, C ∈ {0.01, 0.1, 1} | val AUROC (hour level) |
| GBDT | LightGBM, 31 leaves, lr 0.05, ≤ 600 trees, early stopping (30 rounds) on val log-loss | val log-loss |
| GRU | 1-layer GRU(64) + MLP head, inputs = standardized values + mask + Δt + static; Adam 2e-3, ≤ 10 epochs, early stopping on val loss | val loss |

The GBDT is the strong/competitive baseline (gradient boosting with hand-built features was the dominant
approach in the Challenge entries) — not weakened. No hyper-parameter search is run on target data.

## 7. Alert policies

* **P1 first-alert:** alert when score ≥ τ for the first time in a stay (patient-level incidence).
* **P2 cooldown:** alert whenever score ≥ τ and no alert in the previous R = 12 h (alert rate per 100 patient-days).

## 8. Estimands (measured on the target test split)

* FAI = fraction of **non-septic** patients with ≥ 1 alert over the whole stay (P1). **Primary.**
* Alert rate = P2 alerts per 100 patient-days over all patients.
* Timely sensitivity = fraction of **septic** patients with ≥ 1 alert in `[t_s−24, t_s−1]`.
* Secondary: median lead time of first alert before t_s; hour-level AUROC / AUPRC; Challenge normalized utility
  (re-implemented from the published definition); expected calibration error of scores; patient-level PPV.

Nominal targets: α ∈ {0.05, **0.10**, 0.20} for FAI (primary α = 0.10).

## 9. Threshold-setting methods

| ID | Uses target labels? | Rule |
|----|----|----|
| SRC | no | τ_S: smallest τ with FAI_S(τ) ≤ α on **source-cal** (labeled), deployed unchanged |
| UQ | no | τ with target-pool total patient alert incidence = source-cal total patient alert incidence at τ_S |
| IW | no | source-cal negatives re-weighted by domain-classifier density ratio (gradient-boosted classifier on patient-level summary features, weights clipped at 20); τ s.t. weighted FAI = α |
| PB | no | τ: smallest τ with â_T(τ) ≤ α(1−π_max) on target pool, π_max = 0.15 |
| PB-DKW | no | as PB with â_T(τ) + ε_n ≤ α(1−π_max), ε_n = sqrt(ln(1/δ)/(2n)), δ = 0.05 (one-sided DKW) |
| LOCAL-n | yes (n labeled target patients) | n patients drawn at random from the pool; smallest τ with empirical FAI among the non-septic ones ≤ α (plug-in variant) or with the one-sided 95 % Clopper–Pearson upper bound on FAI ≤ α (guaranteed variant) |
| ORACLE | yes (test labels) | smallest τ with FAI on test ≤ α (reference only, not deployable) |

Identity used by PB: `a(τ) = (1−π)·FAI(τ) + π·S_full(τ)` with `S_full ≥ 0` ⇒ `FAI(τ) ≤ a(τ)/(1−π) ≤ a(τ)/(1−π_max)`.
`a(τ)` is the patient-level alert incidence over entire stays (identifiable from unlabeled data).
π_max sensitivity set: {0.06, 0.09, 0.15, 0.25}.

## 10. Experiments (each answers a research question)

* **E1 Main transport evaluation (RQ1):** all models × 4 directions × α; metrics of §8 for SRC.
* **E2 Baseline comparison (RQ2, RQ5):** SIRS, LR, GBDT, GRU × methods of §9.
* **E3 Ablation of the proposed rule (RQ2):** PB vs UQ (remove bound); PB vs PB-DKW (remove slack);
  patient-level vs hour-level quantile; first-alert vs cooldown policy replay.
* **E4 Robustness (RQ4):** prevalence resampling of target pool+test (π ∈ {3 %, 6 %, 9 %, 15 %, 25 %}); thinning of
  lab observations at target (keep prob ∈ {1.0, 0.75, 0.5, 0.25}); additive Gaussian noise on vitals (σ = 0, 0.25, 0.5 × train SD);
  silent-pool size n ∈ {100, 250, 500, 1000, 2000, full}.
* **E5 Generalization (RQ1, RQ4d, RQ5):** A↔B vs within; ICU-type shift (calibrate on Unit1 = MICU patients, deploy on Unit2 = SICU patients and vice versa; patients with neither flag excluded); feature set `physio`.
* **E6 Computational efficiency:** parameters, training wall-clock, per-patient-hour inference latency, peak memory, calibration cost.
* **E7 Sensitivity:** α, π_max, δ, cooldown R ∈ {6, 12, 24}, detection window {12 h, 24 h}.
* **E8 Error analysis:** composition of false alerts by ICU type, stay length, ICULOS at first alert, measurement density; cases where PB-DKW coverage fails.

## 11. Statistical analysis plan

* Unit of analysis = patient (cluster). Within a seed: percentile cluster bootstrap (B = 2000) over test patients
  for every estimand. Across seeds: mean ± SD of seed-level estimates; paired comparisons on seed-level
  paired differences.
* Coverage of the guarantee: for each (direction, model, seed, n) draw 200 silent-pool resamples (without
  replacement), set τ̂, record 1[FAI_test(τ̂) ≤ α]; report proportion with Clopper–Pearson 95 % CI.
* Confirmatory tests (family of 6, Holm correction at α = 0.05): (1) H1 per model family (LR, GBDT, GRU): Wilcoxon
  signed-rank on seed-level |FAI−α| (cross vs within, matched by source/target pairs of seeds);
  (2) H2b coverage ≥ 0.95 for GBDT (one-sided exact binomial across all resamples, cluster-collapsed by seed);
  (3) H2c sensitivity cost PB-DKW vs ORACLE (Wilcoxon across seeds, GBDT).
  All other analyses are exploratory and labeled as such.
* Effect sizes: paired mean differences with bootstrap CIs; rank-biserial for Wilcoxon.
* No claim of significance without these tests; no seed selection; all seeds reported.

## 12. Decision rules and honest-reporting commitments

* If PB-DKW coverage < 0.95 in more than 10 % of (config) cells where π ≤ π_max, report it as a violation and investigate
  (likely exchangeability breaks).
* If PB's sensitivity cost vs ORACLE is large, report it; the claim is *guaranteed* control, not efficiency.
* Negative or null results (e.g. no cross-hospital deviation for some model) are reported as such.
* Pilot runs on a ≤ 10 % subset are for debugging only; any change after seeing full results is logged as a deviation.
* Compute: CPU only (4 cores); `--mode quick` (2 seeds, subsample) verifies the pipeline; `--mode full` runs everything above.

## 13. Known limitations declared in advance

Two hospitals only; no calendar time (no temporal drift analysis); data ~2000s–2010s-era practice; Sepsis-3 labels
are derived by rule, not adjudicated; hourly binning of vitals; the Challenge's hidden hospital C is unavailable.

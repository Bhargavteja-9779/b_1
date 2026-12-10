# Review round 4 — study design, leakage and validity (adversarial methodologist)

**Reviewer stance:** look for any path by which target labels, the test set, or the future could have influenced a threshold or a model.

**Checks run:** (i) read `src/evaluation/calibration.py` — the label-free rules (`tau_uq`, `tau_pb` incl. PB-DKW, `tau_iw`, `tau_uq_rate`) take only unlabeled pool maxima/features and (for UQ, IW) source-calibration data; only `tau_src` (source labels), `tau_local` (labels of the *n* sampled pool patients) and `tau_oracle` (test labels; reference only) read labels. (ii) `results/leakage_audit.json`: no duplicate IDs or exact/near-duplicate series within or across hospitals, no split overlap or missing patients. (iii) `pytest tests/` — 16 tests pass (causal features, utility metric, threshold selection with ties, PB identity, guarantee on synthetic data, statistical helpers). (iv) Preprocessing (imputation medians, scalers) fitted on source-train only; early stopping and L2 penalty chosen on source-validation only (audit file).

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | Moderate | The PB-DKW rule is stated for independent draws from the deployment population. The silent pool and test set are random patient subsets of the *same* hospital, so the proposition's premise holds by construction in the simulation but would be violated by temporal drift or by a pool drawn from a different unit. | Premise is stated in the Proposition and Limitations; the ICU-type experiment (pool from the wrong unit gives FAI 0.122 > α) is reported as a deliberate violation. |
| 2 | Moderate | Timely sensitivity uses t~s~ = first label row + 6 h. If the label convention differs from the paper's description the window would shift. | Convention taken from the Challenge description (onset = first label row + 6 h); the onset time itself is not in the files, so the convention cannot be verified independently; window sensitivity (12 vs 24 h) is reported. |
| 3 | Minor | ORACLE reads test labels; could be mistaken for a deployable method. | Labelled "not deployable, reference only" in Methods, Table 5 and figures. |
| 4 | Minor | IW domain classifier is fitted on pool features vs source-cal features. | Uses no labels; documented as deviation D1 (logistic classifier instead of GBDT, pre-result). |
| 5 | Minor | Within-hospital controls (A→A, B→B) use a disjoint calibration split, so FAI(SRC) within is not trivially nominal. | Reported 0.101 vs nominal 0.10, SD 0.008. |
| 6 | Minor | Test sets are ≈ 3,000 patients so FAI on a single test set has SE ≈ 0.006; "FAI ≤ α" indicators near the boundary are noisy (e.g., UQ). | Reported as such (coverage and run-level shares); D7. |
| 7 | Minor | Seeds change both split and model initialisation; coupling cannot be separated. | Stated in Methods; the paired design (same seeds across methods) removes this variability from method comparisons. |

**Not resolved:** the premise of exchangeability between silent mode and go-live cannot be tested with these data (no calendar time) — remains a stated limitation and the main threat to external validity.

**Reviewer's decision:** accept methodologically; no re-run required. Next: novelty / prior-art reviewer.

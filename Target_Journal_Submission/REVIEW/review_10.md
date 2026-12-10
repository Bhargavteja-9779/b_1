# Review round 10 — hostile handling editor and independent re-computation

**Reviewer stance:** assumes the paper is wrong or irrelevant until shown otherwise; looks for a reason to desk-reject, and for a bug nobody has looked for.

**Checks run:**
1. *Independent re-computation (new).* The pipeline's evaluation code (vectorised patient maxima, first-alert policy, FAI, timely sensitivity, SRC and PB-DKW threshold selection) was re-implemented from the written definitions with plain Python loops (`code/tools/independent_check.py`); only model scores, labels and the patient split are shared with the pipeline. It was run for 3 score generators × 10 seeds × 4 transport directions × 2 rules = 240 cells and compared with `raw_results.csv`.
2. Desk-rejection read of the title, abstract, first page of the Background and the Conclusions as an editor would read them.
3. Re-read of the 13 risk categories in `rejection_risk_report.md`.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | **Major** | No part of the evaluation code had been checked by independent re-implementation; the claim audit recomputes headline numbers from the pipeline's own per-run files, which would not expose a bug in the per-run evaluation itself. | The independent re-implementation reproduced FAI and timely sensitivity in all 240 cells, maximum absolute difference of the order of 1e-16. **The first attempt disagreed by one patient (about 0.0004) in 6 of 16 cells; the cause was not a bug but an undocumented tie convention** (the pipeline takes the smallest representable single-precision threshold just above the largest patient maximum that must stay below τ; the first version of the independent code took the observed value itself). The convention is now stated in Methods and the independent check uses it. The check is part of `run_all.py` (writes `results/independent_check_<model>.csv`) and is cited in Methods → Implementation. |
| 2 | **Major** | Desk-rejection risk: "this is a methods note on a challenge data set, not critical care research". | Cannot be removed by editing. The Background and cover letter state the clinical decision (setting a sepsis-alert threshold before go-live without labels) and the clinical cost (non-septic stays alerted; 11,746 vs 5,600 for the oracle across seeds). Residual risk documented as high-moderate in the risk report; fallback journals listed. |
| 3 | Major | "The headline guarantee is the textbook DKW inequality applied to a prevalence-bounded identity; the contribution is trivial." | Stated by the authors themselves in Background ("elementary"); contribution framed as combination + application + comparison, including negative results. Cannot be changed further without inflating. |
| 4 | Moderate | "Sensitivity cost of 0.132 (about a third of the oracle's 0.400) makes the guaranteed rule unusable." | Reported without softening in Abstract, Results and Discussion; the label-efficiency result (labeled local calibration overtakes PB-DKW at 50–100 patients) is presented as the practical recommendation. |
| 5 | Moderate | "Two hospitals; inference at the hospital level is impossible." | Stated: seeds do not capture between-hospital variance; all inference is conditional on the two hospitals (Statistical analysis, Limitations). |
| 6 | Moderate | "Labels are rule-derived Sepsis-3; no clinical outcome; 'timely sensitivity' is a surrogate." | Stated in Limitations; wording in the Abstract and Conclusions avoids clinical-benefit claims. |
| 7 | Moderate | "Written by an AI agent: who is responsible?" | Disclosed in Methods, Declarations and cover letter; human verification and responsibility are explicit author actions that have not happened yet; the final verdict below depends on them. |
| 8 | Minor | Journal-specific requirements (word limits, article type, AI policy, figure format) are unverified. | Flagged in front matter and in `journal_selection/journal_verification.md`. |
| 9 | Minor | Abstract still very dense in numbers. | Kept: all four decision-relevant numbers; within 350 words. |

**Reviewer's decision:** no bug was found; the one discrepancy found turned out to be an undocumented convention, which is now documented and tested. The paper's most likely failure mode is an editorial scope/novelty decision, not a technical error.

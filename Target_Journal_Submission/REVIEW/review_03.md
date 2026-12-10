# Review round 3 — clinical (critical-care physician and quality-improvement lead)

**Reviewer stance:** would a hospital sepsis committee understand what to do with this, and is anything misleading for patients?

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | **Major** | The paper reports sensitivity and false-alert incidence but not what a clinician experiences per alert (positive predictive value). | Patient-level PPV for SRC, UQ, PB-DKW and oracle added to Results (0.229 / 0.242 / 0.364 / 0.249 for LightGBM, cross-hospital). Note that PPV is higher for the conservative rule because it alerts fewer non-septic stays; this is stated. |
| 2 | **Major** | Absolute performance is poor (timely sensitivity 0.40 at FAI 0.10 with the oracle; PPV 0.25). A reader could infer that the paper endorses these models. | New Limitations bullet "Modest absolute performance; no clinical outcomes": no claim of clinical usefulness; the study concerns how to set a threshold for a given score. Title/abstract unchanged (they already say "evaluation"). |
| 3 | Moderate | How would a hospital choose π_max? | Practice bullet: local sepsis surveillance among ICU stays can inform it; in these data results changed little between 0.06 and 0.25 (Table S10). Observed prevalences 5.7 % and 8.8 % are in Table 1. |
| 4 | Moderate | "False alert" = alert in a stay that never receives a Sepsis-3 label; some may be clinically justified (other deterioration). | Already in Limitations ("Labels are rule-derived"); the Methods define FAI as a property of the label, not a judgement of clinical appropriateness. |
| 5 | Moderate | Alert-fatigue evidence cited is from ambulatory care (Ancker 2017). | The sentence says "In ambulatory care"; no extrapolation to ICUs is claimed. |
| 6 | Minor | The first-alert policy ignores repeat alerts; P2 results are reported (alerts per 100 patient-days) with cooldown 6/12/24 h in Additional file 2. | Fig. 8c,d and Results "Ablation and alert policies". |
| 7 | Minor | Timely window 24 h before onset; clinicians may want 6 h. | Window sensitivity (12 vs 24 h) reported; a shorter window lowers all sensitivities and does not change method ordering (Additional file 2). |
| 8 | Minor | Use only in ICU adults in two US hospitals. | Limitations. |

**Reviewer's decision:** minor revision; points 1–3 addressed. Next: design/leakage methodologist.

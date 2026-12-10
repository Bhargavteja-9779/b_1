# Review round 1 — claim–evidence and numerical provenance (adversarial auditor)

**Reviewer stance:** assume every number and every verb in the draft is wrong until it is traced to a machine-generated file.

**Checks run (all scripted, outputs in `supplementary/`):**
1. `manuscript/claim_audit.py` — 33 headline claims recomputed from the raw per-run files (`raw_results.csv`, `coverage_cells.csv`, `subgroup.csv`, `error_analysis.csv`, `model_metrics.csv`) by code independent of the text generator.
2. Number-provenance scan — all 418 numerals in the manuscript body were looked up in the result CSV/JSON files and the frozen config. Result: 416 found verbatim; the other two are a dataset DOI (10.13026) and the sum of the two hospital cohorts (40,336 = 20,336 + 20,000).
3. Compared every textual statement of mechanism ("because …") with what was actually tested.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | **Major** | The unperturbed baseline of the robustness summary (`perturb = none`) reported SRC FAI 0.176, but E1 on the same five seeds gives 0.210. Cause: the baseline was built from E1 rows of *both* feature sets (full and physio). This also affected the baseline marker in Fig. 9b,c, Table S9 and the robustness block of `metrics.json`. | Fixed in `analysis.py::summarize_robust` (restrict to the feature set of the perturbation runs); analysis stage re-run without retraining or re-running experiments; logged as post-result change **P1** in `DEVIATIONS.md`; the Declarations and Methods no longer say "no change after results". Claim audit now checks baseline = E1. |
| 2 | Moderate | Table 6 silently dropped the whole-pool rows (filter used "All"/"0", the file uses "all"). The text cited those rows. | Filter fixed; caption explains that PB-DKW issues no alert below the minimum pool size. |
| 3 | Moderate | "Coverage of PB-DKW was 1.00 at every silent-pool size" is true but trivial for n < 208 (no alert is issued, FAI = 0). | Sentence now says so explicitly. |
| 4 | Minor | Table 5 column "Seeds with FAI ≤ α" is actually seed × direction runs (n = 20). | Renamed "Runs with FAI ≤ α (%)"; caption states n = 20; tables regenerated. |
| 5 | Minor | "the bound is about twice the largest prevalence" — actual ratio is 0.15 / 0.088 = 1.7. | Now computed from the data file. |
| 6 | Minor | Text said "adjudicated patients"; labels are rule-derived, not adjudicated. | Reworded. |
| 7 | Minor | "finite pool of 4,000 patients" — pools are 4,067 (A) and 4,000 (B); test sets about 3,000. | "about 4,000 / about 3,000". |
| 8 | Moderate | Unsupported mechanism claims: (a) label-free rules "tracked" shifts *because* they are re-estimated; (b) UQ misses α *because* it ignores prevalence; (c) density-ratio estimates "unreliable under measurement-process shift"; (d) a comparison of labels needed for thresholds versus retraining that the study never measured; (e) "calibrating on a different ICU type reproduced the transport gap" (true in one of two directions only); (f) "AUROC fell by only 0.062". | (a) "consistent with … not tested directly"; (b) replaced by the design fact (UQ matches total incidence, not FAI); (c) removed; (d) explicit "we make no comparison"; (e) "one of two directions"; (f) "only" removed. |
| 9 | Moderate | Abstract: "a few dozen to a few hundred labeled patients" overgeneralises the observed break-even of 50–100. | Abstract now states the observed range. |
| 10 | Minor | Reference list: collaborative-group author printed first (Ancker 2017), HTML tags in a Crossref title (Saerens 2002), lower-case venue strings from OpenAlex, missing page ranges for two conference papers. | Formatter fixed; see round 8 / reference audit (29/29 OK). |

**Not resolved / accepted:** none. All 33 audited claims PASS after fixes.

**Reviewer's decision:** minor revision → accept after fixes 1–10. Next round: statistics.

# Final audit and determination

Date of audit: 2026-12-10. Target journal: **Critical Care** (BMC / Springer Nature); fallback: Frontiers in Physiology. Branch `claude/practical-gauss-50qxmx`.

## Determination

**READY FOR HUMAN FINALISATION AND SUBMISSION — conditional.**
All work that can be done and verified by the agent is done and every automated check passes. The package **cannot be submitted as it stands**, and nothing in it should be read as a guarantee of acceptance or of acceptance within 72 days. Eleven items can only be completed by the human author(s) (list below); the manuscript marks each of them in the text as `[Author action]` or `[Unverified]`. If any of the unverified journal requirements turns out to conflict with the manuscript (word limit, article type, AI policy), the manuscript must be adapted before submission.

## What was checked, and the result

| Check | Result |
|---|---|
| Journal choice | 85 journals' submission-to-acceptance times measured by us from PubMed history dates. Critical Care: median 67 d (IQR 53–85, P90 111, n = 299; 61.9 % of sampled papers ≤ 72 d). JIF 9.3 (2024, Springer page snippet); Q1 corroborated, **not read from JCR**. Publisher guidelines, speed statistics, acceptance rate and APC **not verified** (bot-blocked). No OUP journal measured met the 72-day ceiling. |
| Claim–evidence audit | 33 headline claims recomputed from raw per-run files: **33 PASS, 0 FAIL** (`supplementary/claim_evidence_audit.csv`). |
| Number provenance | 443 numerals in Abstract–Conclusions: 442 found in result files/config (verbatim or rounded); the one remaining, 40,336, is the sum of the two hospitals' stay counts (`supplementary/number_provenance.csv`). Necessary, not sufficient. |
| Citation audit | 31 of 31 references matched against Crossref/DataCite/OpenAlex records (title similarity, first author, year); full author lists restored; 49 citation contexts listed (`supplementary/reference_audit.csv`, `citation_context.csv`). |
| Leakage | `leakage_audit.json`: 0 duplicate series, 0 split overlaps; label-free rules read only unlabeled arrays; no tuning on target data. |
| Unit tests | 16 passed. |
| Independent re-computation | Plain-loop re-implementation of FAI, timely sensitivity, SRC and PB-DKW thresholds: 240 cells (3 models × 10 seeds × 4 directions × 2 rules), maximum absolute difference 1e-16; a first mismatch (one patient in 6 of 16 cells) was an undocumented tie convention, now documented. |
| Fresh-clone reproduction, quick mode | Finished in 0.6 min; all numeric columns identical to committed results (timing columns differ); repeated on the final commit with the independent-check step. |
| Fresh-clone reproduction, full mode | Retrained from scratch, 42.7 min on 4 CPU cores; **all result files identical to the committed ones** (difference 0 in every non-timing column; same confirmatory effects and Holm p-values). Same container image only; other hardware/library builds not tested. |
| Visual QA | All 12 main figures, 2 supplementary figures and 9 tables inspected after the last regeneration; 25-page PDF checked as contact sheet and by page. Legibility and caption defects found were fixed in rounds 7–8 and earlier (see `review_08.md`). |
| Adversarial review | 10 rounds (`REVIEW/review_01..10.md`), 86 findings, each with a recorded resolution; two rounds triggered re-computation (round 1: P1 baseline aggregation error corrected without re-running experiments, logged as post-result change P1; round 10: tie-convention documentation). |
| Rejection-risk report | `REVIEW/rejection_risk_report.md` (13 categories). Highest residual risks: journal scope fit, single data set / two hospitals, human-only items, and the 72-day ceiling (not controllable). |

## Main results as reported (all from `code/results`, LightGBM unless stated)

* Source-calibrated threshold at nominal α = 0.10: FAI 0.101 within hospital, 0.211 across hospitals (H1 confirmed for all three trainable models, Holm p = 0.006).
* Unlabeled quantile matching (UQ): FAI 0.108 on average but coverage P(FAI ≤ α) 0.25 with the whole pool.
* PB-DKW: coverage ≥ 0.95 in 120/120 cells (H2b confirmed), FAI 0.043, cost 0.132 (95 % CI 0.124–0.139) in timely sensitivity relative to the oracle (H2c confirmed).
* Labeled local calibration overtakes PB-DKW between 50 and 100 labeled patients.
* H4 (coverage would fall when true prevalence exceeds the assumed bound): **not supported**. Importance weighting removed only a small part of the gap (exploratory).

## Deviations and post-result changes (all logged in `code/experiments/DEVIATIONS.md`)

D1–D15 before results; D14 (pilot of one configuration inspected before the full run); P1 after results (aggregation error in the unperturbed robustness baseline, fixed without re-running experiments). No hypothesis, outcome or test was changed after results were seen; the one post-result change corrected an aggregation bug in a robustness baseline.

## Human-only items (cannot be completed or verified here)

1. Author names, affiliations, ORCID iDs, corresponding author; contributions (CRediT).
2. Verification of the full content by the human author(s) and confirmation of responsibility.
3. Ethics/exemption wording required by the home institution (data are public and de-identified, CC BY 4.0, verified on the PhysioNet page).
4. Funding and competing-interest statements.
5. Public repository URL and archival DOI (the code runs from the public data with one command; no repository exists yet).
6. Confirmation that the work is not under consideration elsewhere; suggested/excluded reviewers.
7. The journal's current Instructions for Authors: article type, abstract format and word limits (abstract is 349 words), reference style, figure format — **unverified**.
8. The journal's AI-use policy — **unverified**.
9. Official TRIPOD+AI item numbers for Additional file 1 (the crosswalk is by topic).
10. Journal JIF/quartile from JCR (Q1 corroborated only; JIF 9.3 from a publisher-page snippet, aggregators disagree), APC and waiver status.
11. Native-speaker copy-edit and clinician read-through.

## Package

`journal_selection/`, `manuscript/` (`Manuscript.docx`, `Manuscript.pdf`, builders, audits, literature records), `code/` (pipeline, tests, configs, protocol, locked requirements), `results/`, `figures/`, `tables/`, `supplementary/` (Additional files 1–4, cover letter, audits), `REVIEW/` (this folder), `MANIFEST.md` (SHA-256 of every file outside `code/`).

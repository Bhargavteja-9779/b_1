# Review round 2 — statistics and inference (adversarial biostatistician)

**Reviewer stance:** find every place where the inference is weaker than the wording.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | **Major** | H2b treats the 120 (direction × seed × n) cells as independent Bernoulli trials; they share seeds, test patients and nested pools. With coverage 1.00 in every cell the test is a formality and its p-value overstates the evidence. | Kept as pre-registered (cannot change the confirmatory plan) but the Results now say that it treats cells as independent and add the seed-level view the reviewer asked for: all 10 of 10 seeds had every cell ≥ 0.95, one-sided exact 95 % lower bound for the proportion of seeds 0.74 (computed in `sec_results.py::_seed_view` from `coverage_cells.csv`). |
| 2 | **Major** | Seeds resample patients and training inside two fixed hospitals. They do not capture between-hospital variability; with n = 2 hospitals no inference about "hospitals in general" is possible. Wording such as "this held in all three models and every seed" can be read as general. | Statistical-analysis paragraph now states that inference is conditional on these two hospitals and the two transport directions; the Limitations already list n = 2; Abstract/Conclusion are phrased as "in two hospitals". |
| 3 | Moderate | H1 p-value floor: with 10 paired seeds the exact one-sided Wilcoxon p cannot be below 1/1024 and Holm over six tests gives 0.0059. Readers may over-read "p = 0.006". | Text already says it is the smallest attainable value; claim C25 checks it; effect sizes with CIs are given. |
| 4 | Moderate | PB-DKW is "conservative by construction" but the cause was asserted, not measured (DKW constant? π_max? omitted term?). | Added a measured decomposition (Discussion, "Why is PB-DKW conservative?"): PB without the slack recovers only 0.036 of the 0.110 sensitivity gap to the oracle; π_max (0.06–0.25) and δ (0.01–0.10) change the result little (new Table S10, generated from `summary_coverage.csv`); at the PB threshold septic stays contribute 0.028 of the 0.085 total alert incidence — the term the identity discards. |
| 5 | Moderate | LOCAL-CP coverage 0.95–0.97 vs nominal 0.95 and plug-in 0.51: is the comparator fair? | D7 documents that the test set (≈3,000) and pool (≈4,000) differ in FAI; CP is exact for the pool, not the test; stated in Limitations. No change in conclusions. |
| 6 | Minor | Percentile bootstrap intervals are computed (B = 2000) but mostly not shown in the paper. | They are in `raw_results.csv` (`*_lo/_hi`); the manuscript reports SD over seeds, which is the pre-specified summary. |
| 7 | Minor | SIRS cannot reach α because scores are integers; "UQ 0.000" rows in Table S3 look like failures. | Caption of Table S3 explains integer scores; Results state it. |
| 8 | Minor | Exploratory pairwise comparisons (Holm within family 0.123) are not significant; was this reported? | Yes, reported as exploratory in the result files; the text uses them only descriptively (IW gain with CI) and flags them as exploratory. |

**Not changed (by design):** the pre-registered tests; no new confirmatory test was added after seeing results.

**Reviewer's decision:** minor revision; points 1, 2, 4 addressed. Next: clinical reviewer.

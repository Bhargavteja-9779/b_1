# Deviations and clarifications relative to PREREGISTRATION.md v1.0

All entries below were written **before any full-run result was inspected**. They are implementation
clarifications or changes forced by compute / data facts, not responses to results. Anything decided after
looking at full-run results is listed in the section "Post-result changes" (empty until such a change occurs).

## Pre-result clarifications and changes

| # | Pre-registration text | What was implemented | Reason |
|---|---|---|---|
| D1 | IW: "gradient-boosted classifier on patient-level summary features, weights clipped at 20" | L2 logistic-regression domain classifier on 15 patient-level summary covariates (means of 9 vitals/labs, 5 static fields, log stay length, observed fraction), weights clipped at 20 and normalised to mean 1 | Simpler and more stable estimator with ~4,000 target patients; the logistic form avoids a second tuned model. IW is a comparator, not the proposed method |
| D2 | Confirmatory test (1): "Wilcoxon on seed-level |FAI−α| (cross vs within, matched by source/target pairs of seeds)" | Per model family and seed, the cross-hospital value is the mean over the two transport directions (A→B, B→A) of |FAI−α|; the within-hospital value is the mean over the two controls (A→A, B→B); one-sided exact Wilcoxon signed-rank (cross > within) over the 10 seeds | The pairing unit "seed" is the only replication unit shared by the four directions |
| D3 | Confirmatory test (2): "H2b coverage ≥ 0.95 for GBDT (one-sided exact binomial across all resamples, cluster-collapsed by seed)" | For PB-DKW, GBDT, n ≥ 1000, π ≤ π_max: the number of (direction, seed, n) cells whose coverage ≥ 0.95 is compared with 0.95 by an exact one-sided binomial test on cells (clusters = cells). Coverage per cell is estimated from 200 resamples | Resamples within a pool are strongly dependent, so the cell is the independent unit |
| D4 | Confirmatory test (3): "H2c sensitivity cost PB-DKW vs ORACLE (Wilcoxon across seeds, GBDT)" | Two-sided exact Wilcoxon on seed-level mean (over the four directions) sensitivity difference ORACLE − PB-DKW at α = 0.10 (n = whole pool). The family therefore contains: H1 × 3 models, H2b, H2c, and H4 (below) = 6 tests, Holm-adjusted | The pre-registration said "family of 6" but listed 5 items; H4 (PB-DKW coverage at π' = 25 % vs 6 %) is added as the sixth because H4 is the only other directional hypothesis |
| D5 | H4 test not specified | Wilcoxon on cell-level coverage of PB-DKW (GBDT, n = 1000, π_max = 0.15, primary α) at π' = 6 % vs π' = 25 %, paired by (direction, seed) | Needed to test the hypothesis as stated |
| D6 | Silent-pool resampling "without replacement" from the silent pool | Draws are made without replacement from the hospital's pool split (≈ 4,000 patients). For n = 1,000/2,000 the draws overlap strongly and the finite-population correction shrinks sampling variance relative to an infinite pool. Whole-pool results (n = 0) have a single draw per seed | Pool size is fixed by the 20 % split; reported as a limitation, not hidden |
| D7 | "Coverage" reference | FAI is measured on the 15 % test split (≈ 3,000 patients, ≈ 2,800 non-septic), which has its own sampling noise (SD of FAI ≈ 0.006 at FAI = 0.10). Coverage statistics are therefore *conditional on the pool/test pair of each seed*; the cell-level mean over seeds estimates marginal coverage | Debugging on a single seed (A→B, GBDT, seed 11) showed LOCAL-CP coverage of 0.89 against test but 0.98 against the pool itself because the pool-vs-test FAI offset was 0.006; this is finite-sample noise in the reference, not a coding error. Seed-level aggregation was therefore specified before the full run |
| D8 | Models: "GRU ≤ 10 epochs, patience" | GRU early stopping patience = 2 epochs on validation loss; CPU training on 1-h steps over full stays | Wall-clock budget on 4 CPU cores |
| D9 | Physio feature-set runs: all 10 seeds | 5 seeds (11, 23, 37, 41, 59) and models LR/GBDT/GRU only | Compute; declared in config (`physio_seeds`) before the run |
| D10 | E4 perturbation experiments: all seeds | `robustness_seeds` (5 seeds) and `full_methods=False` (SRC, UQ, PB, PB-DKW, ORACLE only) | Compute; declared in config |
| D11 | Paper-quoted row counts | The downloaded files contain 790,215 (A) and 761,995 (B) hourly rows, not the counts printed in the Challenge paper; patient counts match (20,336 / 20,000). We report our own counts | Verified directly from files; SHA-256 in `data/raw/.../MANIFEST_sha256.json` |
| D12 | Timely-sensitivity window | Rows `[t_s−24, t_s−1]` where `t_s = first label row + 6` (as pre-registered). Hour-level utility uses the Challenge definition implemented in `src/evaluation/utility.py` and checked by unit tests | – |
| D13 | Journal and timeline | The target journal was selected in Phase 0 using self-measured PubMed submission-to-acceptance dates; limits of that evidence are listed in `journal_selection/selected_journal.md` | – |

## Post-result changes

(none yet)

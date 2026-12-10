# Review round 6 — reproducibility (adversarial reproducer)

**Reviewer stance:** clones the repository on a clean machine, follows the README and compares every number with what the paper reports. Does not trust the committed result files.

**Checks run (all on 2026-12-10 in this container, 4 CPU cores):**
1. *Fresh clone, quick mode.* `git clone` of the branch into an empty directory; raw data downloaded with `scripts/download_data.py` (40,336 files, SHA-256 manifest written); `python run_all.py --mode quick`. Finished in 0.6 min. All 21 CSV files of `results_quick/` were compared with the committed ones column by column.
2. *Fresh clone, full mode.* Same clone, `python run_all.py --mode full` (training of 4 score generators × 2 source hospitals × 10 seeds plus the physio feature set, all experiments, analysis, tables and figures) from scratch; finished in 42.7 min. The 21 CSV files and `statistics.json` of `results/` were compared with the committed ones.
3. `python -m pytest tests`: 16 passed.
4. Independent re-computation of the evaluation (see round 10).

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | — | Quick mode: every numeric column of the 21 CSV files is identical to the committed files; only the wall-clock columns (`calib_ms`) differ, as expected. | Reported. |
| 2 | — | **Full mode: after retraining all models from scratch, all result files are identical to the committed results** (maximum absolute difference 0 in every non-timing column of `raw_results.csv`, `coverage_cells.csv`, `subgroup.csv`, `error_analysis.csv`, `model_metrics.csv` and all summaries; the six confirmatory tests give identical effects and Holm-adjusted p-values). Only timing columns (training seconds) differ. | The Implementation section keeps the statement "CPU results can differ in the last decimals across BLAS/LightGBM builds"; bit-identity was observed on the same container image only. Reproduction on other hardware or library versions was **not tested**. |
| 3 | Minor | The quick run writes 17 tables, the full run 18. | The extra full-run table is `tableS_physio_featureset_cross` (feature-set comparison; the quick configuration has no physio feature set). Not a defect; documented here. |
| 4 | Minor | README gave "about 1.5 min" for quick mode; measured 0.6 min (fresh clone) and 42.7 min for full mode; the run_all docstring says "about 45 minutes". | Consistent within the measurement noise; README quick-mode time kept as an upper bound. |
| 5 | Moderate | The data are downloaded from PhysioNet at run time; if the files change upstream the results would change. | `data/raw/physionet2019/MANIFEST_sha256.json` stores the SHA-256 of every file; the number of downloaded files (40,336) equals the cohort size reported. |
| 6 | Moderate | The fresh clone used the commit that predates the independent-check step and the final figure fixes. | Those changes touch only figures (`make_all.py`), the new `tools/independent_check.py` and its call in `run_all.py`; a second fresh-clone quick run on the final commit is recorded in `final_audit.md`. |
| 7 | Minor | Environment pinning: `requirements-lock.txt` lists exact versions of what ran, not a resolver output for other platforms. | Stated in README; the container image and versions are in `results/hardware.json`. |
| 8 | Minor | Public repository URL / DOI do not exist yet. | Author action (Declarations). |

**Reviewer's decision:** reproducible end to end on the tested environment, to the last bit. The residual risk is environmental (different BLAS / LightGBM / PyTorch builds), which the README discloses.

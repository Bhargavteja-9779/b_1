# Silent-mode threshold calibration for transported sepsis early-warning scores — code and results

Everything in the manuscript (numbers, tables, figures) is produced by this repository from the public PhysioNet/CinC 2019 training sets
(A: Beth Israel Deaconess Medical Center, B: Emory University Hospital; DOI 10.13026/v64v-d857; CC BY 4.0). No result is typed by hand: the manuscript text
reads machine-generated files in `results/` (see `../manuscript/ms_numbers.py`).

## Quick start

```bash
pip install -r requirements.txt          # exact versions used: requirements-lock.txt
python -m pytest -q tests                # 16 unit tests (causal features, utility metric, thresholds, PB identity/guarantee, statistics)
python run_all.py --mode quick           # pipeline check on a 15 % subsample, 2 seeds (about 1.5 min on 4 CPU cores)
python run_all.py --mode full            # complete pre-specified experiment (about 45 min on 4 CPU cores; downloads ~320 MB on first use)
```

`run_all.py` steps: data download (open S3 bucket, `scripts/download_data.py`) → leakage audit → descriptive statistics → train/score four score generators
(SIRS rule, logistic regression, LightGBM, GRU) → experiments E1–E8 → statistics → tables → figures. Stage checkpoints allow a crashed run to resume.
`--skip-train --skip-experiments` re-runs only the analysis, tables and figures from the saved raw results.

## Layout

| Path | Content |
|---|---|
| `config/default.yaml`, `config/quick.yaml` | all design parameters (seeds, splits, α, π_max, δ, grids); frozen with the protocol |
| `experiments/PREREGISTRATION.md`, `DEVIATIONS.md` | time-stamped protocol (internal pre-specification, commit ff33d26) and the log of deviations/post-result changes |
| `src/data`, `src/preprocessing`, `src/models` | loading, split/leakage audit, causal features, SIRS/LR/LightGBM/GRU |
| `src/evaluation` | threshold rules (`calibration.py`: SRC, UQ, IW, PB, PB-DKW, LOCAL, ORACLE), metrics, patient-level policies, experiments |
| `tools/independent_check.py` | plain-loop re-implementation of FAI, timely sensitivity, SRC and PB-DKW thresholds; compared with `raw_results.csv` in every full run (`results/independent_check_<model>.csv`) |
| `src/statistics` | summaries, confirmatory tests (Holm), exploratory comparisons |
| `src/visualization` | all figures and tables |
| `results/` | raw per-run results, summaries, `statistics.json`, `metrics.json`, `tables/`, `figures/` (full run); `results_quick/` (quick run) |
| `../manuscript/` | manuscript builders (`build_manuscript.py`, `build_supplement.py`), audits (`claim_audit.py`, `citation_audit.py`), literature records |

## Notes on reproducibility

* Threshold convention: a rule that selects the smallest feasible threshold uses the smallest representable single-precision value for which its constraint holds (just above the largest patient maximum that must stay below it); alerts fire at score ≥ τ.

* Seeds control the patient-level split and model initialisation; thresholds and bootstrap/coverage resampling are seeded. CPU results can differ in the last decimals across BLAS/LightGBM builds and thread counts (`SMC_THREADS`); the headline conclusions do not depend on them.
* The runner builds features in the main process, frees them, then starts lightweight worker processes (an earlier version ran out of memory with 4 workers holding all features; peak memory was not profiled per process).
* Raw data are not stored in the repository (`.gitignore`); `data/raw/physionet2019/MANIFEST_sha256.json` lists the SHA-256 of every downloaded file.
* Software: Python 3.13, PyTorch 2.15 (CPU), LightGBM 4.7, scikit-learn 1.9 (see `requirements-lock.txt`, `results/hardware.json`).

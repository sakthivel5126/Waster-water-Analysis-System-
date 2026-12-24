# Model Analysis & Validation Report (v2.0.0)

## 1. Leakage-Free Validation Methodology
- **No Full-Dataset Preprocessing:** Raw data (`Data-Melbourne_F.csv`, `1,382 × 20`) is split FIRST (`80/20`, `stratify=y_raw`, `random_state=42`). Stratification labels use a purely row-wise formula with zero cross-row statistics.
- **End-to-End Scikit-learn Pipelines:** `MelbourneZeroFixer` → `MelbourneFeatureEngineer` → `clf` are combined inside a single `Pipeline` passed directly to `cross_val_score` and `RandomizedSearchCV`. Monthly and global imputation medians are refitted independently inside every CV fold.
- **Untouched Held-Out Test Set:** Test data (`n = 277`) is never used during feature selection, ablation, or hyperparameter tuning.
- **Chronological Validation:** `TimeSeriesSplit(n_splits=5)` runs strictly on the earliest 80% chronologically, followed by holdout testing on the final 20%.

## 2. Systematic Feature-Subset Ablation (5-Fold Stratified CV)

| Subset | Features | Count | CV Accuracy | CV F1-Macro |
| :--- | :--- | :---: | :---: | :---: |
| **`wqi_raw_5` (Selected)** | `Temperature`, `BOD`, `COD`, `Nitrate_TN`, `Ammonia` | 5 | 93.30% ± 1.23% | **91.12% ± 1.45%** |
| `wqi_drivers_6` | `wqi_raw_5` + `DO_mg_L` | 6 | 93.39% ± 1.61% | 91.04% ± 1.57% |
| `base_7` | All 7 raw inputs | 7 | 93.21% ± 1.98% | 91.04% ± 2.16% |
| `notebook_11` | 7 inputs + 4 derived features | 11 | 92.49% ± 2.52% | 90.12% ± 2.38% |

**Why `notebook_11` achieved lower F1-Macro:** The flow/ratio features (`Inflow`, `Outflow`, `BOD_removal_pct`, `Organic_Load`) do not enter the deterministic WQI formula. Including them dilutes Random Forest split purity and increases variance across folds (`±0.0145` → `±0.0238`). All 11 features remain computed separately for WQI breakdown, treatment rules, and EDA.

## 3. Baseline Model Comparison (End-to-End Pipelines)

| Model | CV Accuracy | CV F1-Macro | Test Accuracy | Balanced Acc | Test F1-Macro |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Dummy Classifier (Most Frequent) | 57.3% ± 0.2% | 24.3% ± 0.1% | 57.0% | 33.3% | 24.2% |
| Logistic Regression (Scaled) | 94.9% ± 0.3% | 92.7% ± 1.7% | 95.0% | 94.8% | 93.7% |
| Decision Tree | 90.5% ± 1.5% | 86.9% ± 2.2% | 89.2% | 89.4% | 85.4% |
| Gradient Boosting | 93.2% ± 0.9% | 89.8% ± 3.0% | 93.1% | 92.2% | 91.6% |
| Extra Trees | 94.5% ± 1.4% | 92.2% ± 2.5% | 93.9% | 93.7% | 94.6% |
| Random Forest (Notebook 11, n=100) | 92.8% ± 2.2% | 90.1% ± 3.0% | 89.5% | 87.6% | 87.5% |
| Random Forest (`wqi_raw_5`, n=100) | 93.2% ± 1.0% | 91.3% ± 1.5% | 91.7% | 92.3% | 90.6% |
| **Random Forest (Tuned, `wqi_raw_5`)** | **94.6% ± 1.3%** | **92.7% ± 1.7%** | **92.4%** | **94.2%** | **93.0%** |

## 4. Overfitting & Chronological Diagnostics
- **Selected RF Hyperparameters:** `n_estimators=450`, `max_depth=10`, `min_samples_split=4`, `min_samples_leaf=2`, `max_features='log2'`, `criterion='entropy'`, `class_weight='balanced_subsample'`.
- **Train vs Test Gap:** Train accuracy `99.73%` vs Test accuracy `92.42%` (gap `7.31%`), typical for deep tree ensembles learning oblique piecewise-linear boundaries across continuous wastewater variables.
- **Chronological Validation:** 5-fold `TimeSeriesSplit` CV F1-Macro = `87.66%`; final 20% chronological holdout Accuracy = `92.42%`, F1-Macro = `87.94%`.

## 5. Remaining Validation & Target-Generation Limitations
1. **Rule-Derived Target:** `Water_Quality` is a deterministic category derived from the notebook's WQI formula (`Cell 20` & `Cell 24`). The Random Forest classifier learns this rule-derived research category rather than an independently certified water safety grade.
2. **Fold-Level Target Generation:** While input features pass through `MelbourneZeroFixer` inside an end-to-end Scikit-learn `Pipeline` (refitting medians inside every CV fold), `y_train` is computed once using `fixer_train` fitted on the training split (no test data is ever touched). At most the 5 observations with raw `Temperature == 0` could receive a slightly different monthly-median temperature—and therefore potentially different target label—if WQI labels were recomputed strictly per CV fold.
3. **Chronological Validation Scope:** The `TimeSeriesSplit(n_splits=5)` check evaluates the already-selected feature subset (`wqi_raw_5`) and hyperparameters chosen from random stratified CV on the training split. Feature selection and hyperparameter tuning were **not** re-run inside a nested chronological search, so this result should be interpreted as a temporal-stability diagnostic rather than a fully nested time-series model-selection benchmark.

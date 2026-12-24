# Methodology & Corrections vs Original Notebook

## 1. Protected Research Files
The original files `WTP_Preprocessing_FINAL.ipynb` and `Data-Melbourne_F.csv` were never edited, renamed, or moved. All production code lives in separate modules (`ml/`, `backend/`, `frontend/`, `tests/`).

## 2. Methodological Issues Identified & Fixed in New Modules
1. **Imputation Leakage:** The original notebook replaced `Temperature == 0` (5 rows) using monthly medians computed across the entire dataset prior to `train_test_split`. In `ml/preprocessing.py`, `MelbourneZeroFixer` fits monthly and global medians **strictly on the training fold**.
2. **Missing Stratification:** The original notebook split data without `stratify=y`. `ml/train.py` uses stratified 80/20 splitting (`random_state=42`) plus a separate **chronological holdout check** (last 20% by date) to surface temporal generalization.
3. **Duplicate Cell Definition:** The original notebook defined `calculate_wqi` twice (Cell 19 and Cell 20). Cell 20 is the active definition used to generate `df['WQI']`, and is faithfully implemented in `ml/wqi.py`.
4. **Rule-Derived Target Disclosure:** Because `Water_Quality` is generated deterministically from WQI (which uses `Temperature`, `BOD`, `COD`, `Nitrate_TN`, `Ammonia`, and `DO_mg_L`), the Random Forest classifier learns a rule-derived label. WQI calculation is therefore kept strictly separate from ML inference, and disagreements near class boundaries are explicitly surfaced in the UI and PDF reports.
5. **Flow-Ratio Proxy Naming:** `BOD_removal_pct` in Cell 12 calculates `clip((1 - Outflow / Inflow) * 100, 0, 100)`, which is a flow-ratio proxy rather than measured BOD removal. This is retained for research parity and clearly labelled in the feature schema and UI.

# Feature Engineering & Ablation Study

## Derived Features (Notebook Cell 12)

| Feature | Formula | Unit | Purpose |
| :--- | :--- | :--- | :--- |
| `DO_mg_L` | `468 / (31.6 + Temperature)` | mg/L | Empirical temperature-based dissolved oxygen saturation estimate (enters WQI with weight `0.20`). |
| `COD_BOD_ratio` | `COD / BOD` | ratio | Biodegradability indicator used in Poor-class chemical oxidation rule (`> 2.5`). |
| `BOD_removal_pct` | `clip((1 - Outflow / Inflow) * 100, 0, 100)` | % | Flow-ratio retention proxy from notebook (not measured BOD removal). |
| `Organic_Load` | `BOD * Inflow` | BOD × flow | Mass-loading indicator entering biological treatment units. |

## Feature Subset Comparison (End-to-End Pipeline CV)
`ml/train.py` compares 4 feature configurations using identical 5-fold StratifiedKFold cross-validation where `MelbourneZeroFixer` is refitted strictly inside every fold:

1. **`base_7`**: All 7 raw inputs.
2. **`notebook_11`**: All 7 raw inputs + 4 derived features.
3. **`wqi_drivers_6`**: `Temperature`, `BOD`, `COD`, `Nitrate_TN`, `Ammonia`, `DO_mg_L`.
4. **`wqi_raw_5`**: `Temperature`, `BOD`, `COD`, `Nitrate_TN`, `Ammonia`.

### Why `notebook_11` Can Score Slightly Lower Than Smaller Subsets
The flow and ratio features (`Inflow`, `Outflow`, `BOD_removal_pct`, `Organic_Load`) do **not** enter the deterministic WQI formula. Adding non-WQI or collinear features dilutes Random Forest split candidates and slightly increases variance without adding signal about the target boundary.

Regardless of which subset is selected for the Random Forest classifier, all 11 features are still computed separately for deterministic WQI breakdown, treatment rule evaluation, and interactive EDA.

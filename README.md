# AquaSense | Wastewater Quality Analysis & Treatment Recommendations

A full-stack machine learning application built on top of the existing wastewater research repository (`Data-Melbourne_F.csv` and `WTP_Preprocessing_FINAL.ipynb`). The system performs leakage-free preprocessing, feature engineering and ablation, Random Forest classification, deterministic Water Quality Index (WQI) calculation, explainability analysis, rule-based treatment and reuse recommendations, batch CSV processing, SQLite persistence, and downloadable PDF reporting.

> **Important Disclaimer:** Predictions, WQI scores, and treatment recommendations are research-grade decision-support outputs derived from the reference wastewater dataset. They do **not** certify water as safe for potable use, human contact, or regulatory discharge compliance. Site-specific laboratory verification is required before any reuse.

---

## Key Features

- **Preserved Research Foundation:** Original `WTP_Preprocessing_FINAL.ipynb` and `Data-Melbourne_F.csv` remain completely untouched (SHA-256 verified).
- **End-to-End ML Pipeline (v2.0.0):** Raw data is split before any fitting; `MelbourneZeroFixer`, `MelbourneFeatureEngineer`, and classification are wrapped inside a Scikit-learn `Pipeline` during 5-fold `StratifiedKFold` CV, `RandomizedSearchCV`, and `TimeSeriesSplit` chronological diagnostics. See the validation limitations below.
- **Systematic Feature Engineering Ablation:** Compared `wqi_raw_5`, `wqi_drivers_6`, `base_7`, and `notebook_11` inside end-to-end CV; selected `wqi_raw_5` (highest F1-Macro, lowest variance) while keeping all 11 features computed separately for WQI, treatment rules, and EDA.
- **Separate Deterministic WQI Engine:** Exact adaptation of the notebook's Cell 20 weighted WQI formula (`Good ≥ 75`, `Moderate 55–74.99`, `Poor < 55`), kept independent of the Random Forest classifier with explicit disagreement notices.
- **Integrated Batch Analysis:** Upload a CSV, inspect per-sample predictions and quality charts, select any sample to view its treatment steps and reuse recommendations on the same page, and download individual PDF reports or batch CSV results.
- **Rule-Based Treatment & Reuse Engine:** Structured adaptation of Cell 37 (`suggest_wtp_process`) with triggers, sequence stages, elevated-risk flags, reuse suitability notes, and explicit limitations.
- **Code-Split 7-Page React Dashboard:** Route-level `React.lazy()` code splitting (entry JS chunk `10.42 kB` minified / `3.61 kB` gzipped), light/dark themes, responsive navigation, interactive Recharts visualizations, PDF reports, and CSV exports.

---

## Application Pages

- Overview dashboard
- Water quality analysis
- Batch CSV analysis with sample-specific recommendations
- Treatment and reuse workflow
- Model performance
- Dataset insights
- Analysis history

Generated plots, trained artifacts, local history databases and screenshots are not redistributed in this update. Generate the analysis artifacts locally using the setup commands.

---

## System Architecture

```mermaid
flowchart LR
    UI["React 18 + TypeScript + Vite\n(Lazy-Loaded Pages, Recharts)"] -->|REST / JSON| API["FastAPI Backend\n(Uvicorn, Pydantic)"]
    API --> ML["ML Prediction Service\n(Joblib Pipeline + RF v2.0.0)"]
    API --> WQI["Deterministic WQI Engine\n(ml/wqi.py)"]
    API --> TRT["Treatment & Reuse Engine\n(ml/treatment.py)"]
    API --> PDF["PDF Report Generator\n(ReportLab)"]
    API --> DB["SQLite Database\n(SQLAlchemy ORM)"]
    DATA["Data-Melbourne_F.csv\n(Protected Original)"] -.-> TRAIN["EDA & Training\n(ml/eda.py, ml/train.py)"]
    TRAIN --> ART["Saved Artifacts\n(ml/artifacts/*.joblib, *.json)"]
    ART --> ML
```

---

## Verified Model Performance (v2.0.0)

Evaluated on the untouched held-out test set (`n = 277`) and end-to-end 5-fold stratified CV on training data (`n = 1,105`), `random_seed = 42`:

### Feature Subset Ablation (Training-Only CV)

| Subset | Count | CV Accuracy | CV F1-Macro |
| :--- | :---: | :---: | :---: |
| **`wqi_raw_5` (Selected)** | 5 | 93.3% ± 1.2% | **91.1% ± 1.5%** |
| `wqi_drivers_6` | 6 | 93.4% ± 1.6% | 91.0% ± 1.6% |
| `base_7` | 7 | 93.2% ± 2.0% | 91.0% ± 2.2% |
| `notebook_11` | 11 | 92.5% ± 2.5% | 90.1% ± 2.4% |

### Baseline Model Comparison

| Model | CV Accuracy | CV F1-Macro | Test Accuracy | Balanced Acc | Test F1-Macro |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Dummy Classifier (Most Frequent) | 57.3% ± 0.2% | 24.3% ± 0.1% | 57.0% | 33.3% | 24.2% |
| Logistic Regression (Scaled) | 94.9% ± 0.3% | 92.7% ± 1.7% | 95.0% | 94.8% | 93.7% |
| Decision Tree | 90.5% ± 1.5% | 86.9% ± 2.2% | 89.2% | 89.4% | 85.4% |
| Gradient Boosting | 93.2% ± 0.9% | 89.8% ± 3.0% | 93.1% | 92.2% | 91.6% |
| Extra Trees | 94.5% ± 1.4% | 92.2% ± 2.5% | 93.9% | 93.7% | 94.6% |
| Random Forest (Notebook 11, n=100) | 92.8% ± 2.2% | 90.1% ± 3.0% | 89.5% | 87.6% | 87.5% |
| Random Forest (`wqi_raw_5`, n=100) | 93.2% ± 1.0% | 91.3% ± 1.5% | 91.7% | 92.3% | 90.6% |
| **Random Forest (Tuned, `wqi_raw_5` — Active)** | **94.6% ± 1.3%** | **92.7% ± 1.7%** | **92.4%** | **94.2%** | **93.0%** |

- **Chronological Validation:** 5-fold `TimeSeriesSplit` CV F1-Macro = **87.7%**; final 20% chronological holdout Accuracy = **92.4%**, F1-Macro = **87.9%**.
- **Train vs Test Gap:** Train Accuracy `99.7%` vs Test Accuracy `92.4%` (`7.3%` gap).
- **Selected RF Hyperparameters:** `n_estimators=450`, `max_depth=10`, `min_samples_split=4`, `min_samples_leaf=2`, `max_features='log2'`, `criterion='entropy'`, `class_weight='balanced_subsample'`.

---

## Original File Integrity (SHA-256)

| File | SHA-256 Checksum | Status |
| :--- | :--- | :---: |
| `WTP_Preprocessing_FINAL.ipynb` | `DE9D41BBC3C9AE52A260BF0A40E236C4CFD61F55980D340164DCC05E014FB5BA` | Unchanged |
| `Data-Melbourne_F.csv` | `F073D6A5A0C3AA9DB486BA7C5EE52ACE058A70791C97F72890C9D46C07EB7B6D` | Unchanged |

---

## Quick Start (Windows)

Prerequisites: Python 3.13 and Node.js 24 (tested locally); install both on PATH before running the setup.

### Option 1: Automated Scripts
```bat
setup.bat
start.bat
```

### Option 2: Manual Commands
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m ml.eda
python -m ml.train
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# In a second terminal:
cd frontend
npm ci
npm run dev
```

- **Dashboard:** `http://localhost:5173`
- **Backend API:** `http://127.0.0.1:8000`
- **Swagger Docs:** `http://127.0.0.1:8000/docs`

---

## Running Tests

```powershell
# ML & Backend tests
pytest tests -v

# Frontend unit tests & production build
cd frontend
npm test
npm run build

# Playwright E2E browser tests (with backend & frontend running)
npx playwright test
```

---

## Documentation Index

- [Architecture](docs/architecture.md)
- [Workflows](docs/workflow.md)
- [Dataset](docs/dataset.md)
- [Feature Engineering](docs/feature-engineering.md)
- [Model Analysis](docs/model-analysis.md)
- [Methodology & Notebook Fixes](docs/methodology.md)
- [REST API Reference](docs/api.md)

---

## Known Limitations

1. **Rule-Derived Target:** `Water_Quality` is deterministically derived from the notebook WQI formula (`Cell 20` & `Cell 24`). The Random Forest learns this rule-derived research category rather than independently verified water safety.
2. **Missing Key Parameters:** `Data-Melbourne_F.csv` lacks pH, TSS, TDS, turbidity, conductivity, phosphorus, heavy metals, and microbial counts.
3. **Notebook Flow Proxy:** `BOD_removal_pct` is mathematically `(1 - Outflow / Inflow) * 100` (a flow-ratio proxy).
4. **Class Imbalance:** `Moderate` ~57%, `Good` ~35%, `Poor` ~7%.
5. **Validation scope:** Fold-level preprocessing is refitted, while WQI training labels are generated from the training split; chronological results are a temporal-stability diagnostic, not nested model selection. See [model analysis](docs/model-analysis.md).
6. **Unlabelled Flow Units:** `avg_inflow` and `avg_outflow` units are unlabelled in the raw CSV.

---

## Attribution

Based on the existing repository `sakthivel5126/Waster-water-Analysis-System-` and its included `Data-Melbourne_F.csv` dataset. The original source file and notebook remain unchanged. Upstream dataset redistribution terms are unverified; no additional dataset copies or generated dataset/model artifacts are included in this publication. Consult the original source before external redistribution.

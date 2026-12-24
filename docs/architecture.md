# System Architecture

The Wastewater Quality Analysis & Treatment Recommendation System follows a modular three-tier local architecture with no cloud dependencies, paid APIs, or Docker requirements.

```mermaid
flowchart LR
    subgraph Frontend["Frontend (React 18 + TypeScript + Vite)"]
        UI["7 Lazy-Loaded Pages\n(Tailwind CSS, Recharts, Lucide)"]
        API_CLIENT["API Client\n(frontend/src/services/api.ts)"]
    end

    subgraph Backend["Backend (FastAPI + Uvicorn)"]
        ROUTES["REST API Routes\n(backend/app/main.py)"]
        PDF["PDF Generator\n(ReportLab)"]
        ORM["SQLAlchemy ORM\n(AnalysisRecord)"]
    end

    subgraph ML["ML & Decision Modules (ml/)"]
        PREP["MelbourneZeroFixer\n(Training-only medians)"]
        FE["MelbourneFeatureEngineer\n(Derived features + subset)"]
        RF["RandomForestClassifier\n(Joblib Pipeline)"]
        WQI["Deterministic WQI Engine\n(ml/wqi.py)"]
        TRT["Treatment & Reuse Engine\n(ml/treatment.py)"]
    end

    UI --> API_CLIENT --> ROUTES
    ROUTES --> PDF
    ROUTES --> ORM --> DB[("SQLite DB\n(data/wastewater_analysis.db)")]
    ROUTES --> PREP --> FE --> RF
    ROUTES --> WQI
    ROUTES --> TRT
```

## Module Responsibilities
- **`ml/`**: Independent, testable Python package for EDA, preprocessing, feature engineering, training, evaluation, explainability, WQI calculation, and treatment decision rules.
- **`backend/`**: FastAPI server validating requests with Pydantic, persisting analysis records to SQLite, serving EDA/model artifacts, handling batch CSV uploads, and generating PDF reports.
- **`frontend/`**: Code-split React SPA communicating exclusively over REST JSON/CSV/PDF endpoints proxied via `/api`.

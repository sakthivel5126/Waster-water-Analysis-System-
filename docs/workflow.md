# Application & ML Workflows

## Single-Sample Prediction Workflow

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant FE as React Frontend
    participant API as FastAPI Backend
    participant ML as ML Pipeline (Joblib)
    participant WQI as Deterministic WQI
    participant TRT as Treatment Engine
    participant DB as SQLite DB

    U->>FE: Enter 7 wastewater parameters
    FE->>API: POST /api/predict
    API->>ML: Validate, preprocess, select subset & predict
    ML-->>API: Predicted class + probabilities + local impact
    API->>WQI: Compute exact Cell 20 WQI & sub-scores
    WQI-->>API: WQI score, category & breakdown
    API->>TRT: Evaluate Cell 37 rules
    TRT-->>API: Treatment stages, reuse guidance & disclaimers
    API->>DB: Persist AnalysisRecord
    API-->>FE: Full JSON analysis response
    FE-->>U: Render gauge, charts, workflow & PDF download
```

## Batch CSV Workflow
1. User uploads `.csv` file (max 5 MB, 500 rows) via drag-and-drop or file picker.
2. Frontend previews first 5 rows; user triggers `POST /api/predict/batch`.
3. Backend validates required columns and processes each row independently.
4. Invalid rows are explicitly reported with CSV row number and error message (never silently dropped).
5. Valid rows are persisted to SQLite under a shared `batch_id` and returned with summary statistics and downloadable CSV export.

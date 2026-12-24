# REST API Reference

Base URL (local development): `http://127.0.0.1:8000`
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

## Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns service health, model loaded status, version, and DB readiness. |
| `GET` | `/api/features` | Returns machine-readable input/derived feature schema and required CSV columns. |
| `POST` | `/api/predict` | Validates input, runs Random Forest + deterministic WQI + local explanations + treatment engine, persists to SQLite. |
| `POST` | `/api/predict/batch` | Accepts `.csv` multipart upload (max 5 MB, 500 rows), reports invalid rows explicitly, saves valid rows. |
| `POST` | `/api/recommendations` | Standalone treatment & reuse rule evaluation. |
| `GET` | `/api/model/metrics` | Held-out test metrics, confusion matrix, ROC/PR curves, chronological validation. |
| `GET` | `/api/model/importance` | Gini & permutation feature importance. |
| `GET` | `/api/model/comparison` | Baseline vs Random Forest comparison table. |
| `GET` | `/api/model/info` | Model configuration, feature ablation study, dependency versions & limitations. |
| `GET` | `/api/dataset/insights` | Full EDA JSON summary. |
| `GET` | `/api/dataset/charts/{filename}` | Serves generated PNG EDA charts. |
| `GET` | `/api/dashboard` | Live KPIs, WQI trends, dataset & model summaries. |
| `GET` | `/api/history` | Paginated, searchable, filterable history records. |
| `GET` | `/api/history/export` | Downloads filtered history as CSV. |
| `POST` | `/api/history/bulk-delete` | Deletes multiple records by ID array. |
| `GET` | `/api/history/{record_id}` | Returns full analysis record JSON. |
| `DELETE` | `/api/history/{record_id}` | Deletes a single record. |
| `GET` | `/api/reports/{record_id}` | Generates and returns a PDF analysis report (`application/pdf`). |
| `GET` | `/api/template/csv` | Downloads sample CSV upload template. |

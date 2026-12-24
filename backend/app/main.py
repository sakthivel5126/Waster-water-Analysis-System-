"""FastAPI application for the Wastewater Quality Analysis & Treatment System."""

from __future__ import annotations

import csv
import io
import json
import logging
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session

from backend.app.database.db import get_db, init_db
from backend.app.models.analysis import AnalysisRecord
from backend.app.schemas.api_schemas import (
    BulkDeleteRequest,
    GenericMessageResponse,
    HealthResponse,
    PredictionRequest,
    RecommendationRequest,
)
from backend.app.services.pdf_report import generate_pdf_report
from ml.config import (
    ARTIFACTS_DIR,
    CHARTS_DIR,
    CLASS_LABELS,
    DATA_PROCESSED_DIR,
    DERIVED_FEATURE_SCHEMA,
    FEATURE_SCHEMA,
    INPUT_FEATURES,
    TEMPLATES_DIR,
)
from ml.predict import get_artifacts, predict_sample
from ml.treatment import recommend_treatment

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("wastewater-api")

MAX_CSV_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CSV_ROWS = 500


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    try:
        artifacts = get_artifacts()
        logger.info("Loaded ML model %s (v%s)", artifacts.model_name, artifacts.model_version)
    except Exception as exc:
        logger.warning("ML artifacts not yet loaded at startup: %s", exc)
    yield


app = FastAPI(
    title="Wastewater Quality Analysis & Treatment Recommendation API",
    description=(
        "Full-stack API powering Random Forest wastewater quality classification, "
        "deterministic WQI calculation, explainability, rule-based treatment guidance, "
        "batch CSV analysis, SQLite history persistence, and PDF report exports."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Restrict CORS to local development origins (override via ALLOWED_ORIGINS env var)
default_origins = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"
allowed_origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", default_origins).split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


def _load_json_artifact(path: Path, name: str) -> Any:
    if not path.exists():
        raise HTTPException(status_code=503, detail=f"{name} artifact not found. Run `python -m ml.train` or `python -m ml.eda`.")
    return json.loads(path.read_text(encoding="utf-8"))


def _save_analysis(
    db: Session,
    result: dict[str, Any],
    analysis_type: str = "single",
    batch_id: str | None = None,
    sample_label: str | None = None,
) -> AnalysisRecord:
    rec = AnalysisRecord(
        id=str(uuid.uuid4())[:12].upper(),
        created_at=datetime.now(timezone.utc),
        analysis_type=analysis_type,
        batch_id=batch_id,
        sample_label=sample_label,
        input_parameters=result["input_parameters"],
        engineered_features=result["engineered_features"],
        model_version=result["model_version"],
        model_name=result["model_name"],
        wqi=result["wqi"]["wqi"],
        wqi_category=result["wqi"]["category"],
        wqi_details=result["wqi"],
        predicted_category=result["predicted_category"],
        class_probabilities=result["class_probabilities"],
        disagreement=result["disagreement"],
        disagreement_note=result["disagreement_note"],
        influential_features=result["influential_features"],
        treatment=result["treatment"],
        validation_warnings=result["validation_warnings"],
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    db_ok = True
    try:
        db.query(func.count(AnalysisRecord.id)).scalar()
    except Exception:
        db_ok = False

    model_loaded = False
    model_version = None
    try:
        art = get_artifacts()
        model_loaded = True
        model_version = art.model_version
    except Exception:
        pass

    return HealthResponse(
        status="ok" if (db_ok and model_loaded) else "degraded",
        model_loaded=model_loaded,
        model_version=model_version,
        database_ready=db_ok,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/api/features", tags=["Schema"])
def get_features() -> dict[str, Any]:
    return {
        "input_features": FEATURE_SCHEMA,
        "derived_features": DERIVED_FEATURE_SCHEMA,
        "required_csv_columns": INPUT_FEATURES,
        "class_labels": CLASS_LABELS,
    }


@app.post("/api/predict", tags=["Analysis"])
def predict_single(payload: PredictionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        raw_dict = payload.model_dump(exclude={"sample_label"})
        result = predict_sample(raw_dict)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    record = _save_analysis(
        db,
        result,
        analysis_type="single",
        sample_label=payload.sample_label,
    )
    return {
        "id": record.id,
        "created_at": record.created_at.isoformat(),
        "sample_label": record.sample_label,
        **result,
    }


@app.post("/api/predict/batch", tags=["Analysis"])
async def predict_batch(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported for batch analysis.")

    content = await file.read()
    if len(content) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail=f"CSV exceeds maximum size of {MAX_CSV_BYTES // (1024 * 1024)} MB.")

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV file appears to be empty or missing a header row.")

    headers = [h.strip() for h in reader.fieldnames if h]
    missing_cols = [col for col in INPUT_FEATURES if col not in headers]
    if missing_cols:
        raise HTTPException(
            status_code=422,
            detail=f"CSV is missing required columns: {', '.join(missing_cols)}. Download the template for exact column names.",
        )

    rows = list(reader)
    if len(rows) == 0:
        raise HTTPException(status_code=400, detail="CSV contains headers but no data rows.")
    if len(rows) > MAX_CSV_ROWS:
        raise HTTPException(status_code=400, detail=f"CSV exceeds maximum row limit of {MAX_CSV_ROWS} samples.")

    batch_id = f"BATCH-{str(uuid.uuid4())[:8].upper()}"
    results: list[dict[str, Any]] = []
    invalid_rows: list[dict[str, Any]] = []
    category_counts = {cls: 0 for cls in CLASS_LABELS}
    wqi_values: list[float] = []

    for row_num, raw_row in enumerate(rows, start=2):  # 1-indexed header is row 1
        cleaned_row = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in raw_row.items() if k}
        sample_label = cleaned_row.get("sample_label") or f"{batch_id}-R{row_num-1}"
        try:
            pred = predict_sample(cleaned_row)
            rec = _save_analysis(
                db,
                pred,
                analysis_type="batch",
                batch_id=batch_id,
                sample_label=sample_label,
            )
            category_counts[pred["predicted_category"]] = category_counts.get(pred["predicted_category"], 0) + 1
            wqi_values.append(pred["wqi"]["wqi"])
            results.append(
                {
                    "row_number": row_num,
                    "id": rec.id,
                    "sample_label": sample_label,
                    "input_parameters": pred["input_parameters"],
                    "wqi": pred["wqi"]["wqi"],
                    "wqi_category": pred["wqi"]["category"],
                    "predicted_category": pred["predicted_category"],
                    "class_probabilities": pred["class_probabilities"],
                    "disagreement": pred["disagreement"],
                    "validation_warnings": pred["validation_warnings"],
                    "sector_title": pred["treatment"]["sector_title"],
                }
            )
        except Exception as exc:
            invalid_rows.append(
                {
                    "row_number": row_num,
                    "sample_label": sample_label,
                    "error": str(exc),
                    "raw_data": {col: cleaned_row.get(col) for col in INPUT_FEATURES},
                }
            )

    avg_wqi = round(sum(wqi_values) / len(wqi_values), 2) if wqi_values else None
    min_wqi = round(min(wqi_values), 2) if wqi_values else None
    max_wqi = round(max(wqi_values), 2) if wqi_values else None

    return {
        "batch_id": batch_id,
        "filename": file.filename,
        "total_submitted": len(rows),
        "successful_count": len(results),
        "invalid_count": len(invalid_rows),
        "average_wqi": avg_wqi,
        "min_wqi": min_wqi,
        "max_wqi": max_wqi,
        "category_distribution": [
            {"category": cls, "count": category_counts.get(cls, 0)} for cls in CLASS_LABELS
        ],
        "results": results,
        "invalid_rows": invalid_rows,
    }


@app.post("/api/recommendations", tags=["Treatment"])
def get_recommendations(payload: RecommendationRequest) -> dict[str, Any]:
    return recommend_treatment(
        quality_category=payload.quality_category,
        bod=payload.BOD,
        cod=payload.COD,
        ammonia=payload.Ammonia,
        nitrate_tn=payload.Nitrate_TN,
        do_mg_l=payload.DO_mg_L,
        cod_bod_ratio=payload.COD_BOD_ratio,
    )


@app.get("/api/model/metrics", tags=["Model"])
def get_model_metrics() -> Any:
    return _load_json_artifact(ARTIFACTS_DIR / "evaluation_metrics.json", "Evaluation metrics")


@app.get("/api/model/importance", tags=["Model"])
def get_model_importance() -> Any:
    return _load_json_artifact(ARTIFACTS_DIR / "feature_importance.json", "Feature importance")


@app.get("/api/model/comparison", tags=["Model"])
def get_model_comparison() -> Any:
    return _load_json_artifact(ARTIFACTS_DIR / "model_comparison.json", "Model comparison")


@app.get("/api/model/info", tags=["Model"])
def get_model_info() -> Any:
    return _load_json_artifact(ARTIFACTS_DIR / "model_metadata.json", "Model metadata")


@app.get("/api/dataset/insights", tags=["Dataset"])
def get_dataset_insights() -> Any:
    return _load_json_artifact(DATA_PROCESSED_DIR / "eda_insights.json", "EDA insights")


@app.get("/api/dataset/charts/{filename}", tags=["Dataset"])
def get_dataset_chart(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    if not safe_name.endswith(".png"):
        raise HTTPException(status_code=400, detail="Only PNG chart files are available.")
    target = (CHARTS_DIR / safe_name).resolve()
    if not str(target).startswith(str(CHARTS_DIR.resolve())) or not target.exists():
        raise HTTPException(status_code=404, detail="Chart not found.")
    return FileResponse(target, media_type="image/png")


@app.get("/api/dashboard", tags=["Dashboard"])
def get_dashboard(db: Session = Depends(get_db)) -> dict[str, Any]:
    total_analyses = db.query(func.count(AnalysisRecord.id)).scalar() or 0
    avg_wqi_val = db.query(func.avg(AnalysisRecord.wqi)).scalar()
    latest = db.query(AnalysisRecord).order_by(desc(AnalysisRecord.created_at)).first()
    recent_records = db.query(AnalysisRecord).order_by(desc(AnalysisRecord.created_at)).limit(6).all()

    cat_rows = (
        db.query(AnalysisRecord.predicted_category, func.count(AnalysisRecord.id))
        .group_by(AnalysisRecord.predicted_category)
        .all()
    )
    cat_map = {cls: 0 for cls in CLASS_LABELS}
    for cat, cnt in cat_rows:
        cat_map[cat] = int(cnt)

    # Trend series for chart (last 20 analyses chronological)
    trend_rows = db.query(AnalysisRecord).order_by(desc(AnalysisRecord.created_at)).limit(20).all()
    trend_rows.reverse()
    wqi_trend = [
        {
            "id": r.id,
            "date": r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "",
            "wqi": r.wqi,
            "category": r.predicted_category,
        }
        for r in trend_rows
    ]

    model_info = _load_json_artifact(ARTIFACTS_DIR / "model_metadata.json", "Model metadata")
    model_metrics = _load_json_artifact(ARTIFACTS_DIR / "evaluation_metrics.json", "Evaluation metrics")
    eda = _load_json_artifact(DATA_PROCESSED_DIR / "eda_insights.json", "EDA insights")

    return {
        "total_analyses": int(total_analyses),
        "average_wqi": round(float(avg_wqi_val), 2) if avg_wqi_val is not None else None,
        "latest_analysis": latest.to_dict() if latest else None,
        "category_distribution": [
            {"category": cls, "count": cat_map.get(cls, 0)} for cls in CLASS_LABELS
        ],
        "recent_analyses": [r.to_dict() for r in recent_records],
        "wqi_trend": wqi_trend,
        "dataset_summary": {
            "name": eda["dataset_name"],
            "rows": eda["dimensions"]["rows"],
            "raw_columns": eda["dimensions"]["raw_columns"],
            "model_features": eda["dimensions"]["model_features"],
            "date_range": eda["date_range"],
            "class_distribution": eda["class_distribution"],
        },
        "model_summary": {
            "model_name": model_info["model_name"],
            "model_version": model_info["model_version"],
            "trained_at": model_info["trained_at"],
            "accuracy": model_metrics["accuracy"],
            "balanced_accuracy": model_metrics["balanced_accuracy"],
            "f1_macro": model_metrics["f1_macro"],
            "f1_weighted": model_metrics["f1_weighted"],
            "cv_f1_macro_mean": model_metrics["cv_f1_macro_mean"],
            "cv_f1_macro_std": model_metrics["cv_f1_macro_std"],
        },
    }


# NOTE: /api/history/export and /api/history/bulk-delete MUST be declared BEFORE /api/history/{record_id}
@app.get("/api/history/export", tags=["History"])
def export_history_csv(
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    query = db.query(AnalysisRecord).order_by(desc(AnalysisRecord.created_at))
    if category and category in CLASS_LABELS:
        query = query.filter(AnalysisRecord.predicted_category == category)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                AnalysisRecord.id.ilike(pattern),
                AnalysisRecord.sample_label.ilike(pattern),
                AnalysisRecord.batch_id.ilike(pattern),
            )
        )
    records = query.all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "Timestamp",
            "Type",
            "Batch_ID",
            "Sample_Label",
            *INPUT_FEATURES,
            "WQI",
            "WQI_Category",
            "Predicted_Category",
            "Prob_Good",
            "Prob_Moderate",
            "Prob_Poor",
            "Disagreement",
            "Model_Version",
        ]
    )
    for r in records:
        inp = r.input_parameters or {}
        probs = r.class_probabilities or {}
        writer.writerow(
            [
                r.id,
                r.created_at.isoformat() if r.created_at else "",
                r.analysis_type,
                r.batch_id or "",
                r.sample_label or "",
                *[inp.get(c, "") for c in INPUT_FEATURES],
                r.wqi,
                r.wqi_category,
                r.predicted_category,
                probs.get("Good", ""),
                probs.get("Moderate", ""),
                probs.get("Poor", ""),
                r.disagreement,
                r.model_version,
            ]
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="wastewater_analysis_history.csv"'},
    )


@app.post("/api/history/bulk-delete", response_model=GenericMessageResponse, tags=["History"])
def bulk_delete_history(payload: BulkDeleteRequest, db: Session = Depends(get_db)) -> GenericMessageResponse:
    deleted = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.id.in_(payload.ids))
        .delete(synchronize_session=False)
    )
    db.commit()
    return GenericMessageResponse(message=f"Deleted {deleted} analysis record(s).", deleted_count=int(deleted))


@app.get("/api/history", tags=["History"])
def list_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    query = db.query(AnalysisRecord)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                AnalysisRecord.id.ilike(pattern),
                AnalysisRecord.sample_label.ilike(pattern),
                AnalysisRecord.batch_id.ilike(pattern),
            )
        )
    if category and category in CLASS_LABELS:
        query = query.filter(AnalysisRecord.predicted_category == category)
    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from)
            query = query.filter(AnalysisRecord.created_at >= dt_from)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_from format. Use YYYY-MM-DD.")
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            dt_to = dt_to.replace(hour=23, minute=59, second=59)
            query = query.filter(AnalysisRecord.created_at <= dt_to)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_to format. Use YYYY-MM-DD.")

    total = query.count()
    items = (
        query.order_by(desc(AnalysisRecord.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "items": [r.to_dict() for r in items],
    }


@app.get("/api/history/{record_id}", tags=["History"])
def get_history_record(record_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return rec.to_dict()


@app.delete("/api/history/{record_id}", response_model=GenericMessageResponse, tags=["History"])
def delete_history_record(record_id: str, db: Session = Depends(get_db)) -> GenericMessageResponse:
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    db.delete(rec)
    db.commit()
    return GenericMessageResponse(message=f"Deleted analysis record {record_id}.", deleted_count=1)


@app.get("/api/reports/{record_id}", tags=["Reports"])
def download_pdf_report(record_id: str, db: Session = Depends(get_db)) -> Response:
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    pdf_bytes = generate_pdf_report(rec.to_dict())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="wastewater_report_{record_id}.pdf"'},
    )


@app.get("/api/template/csv", tags=["Templates"])
def download_csv_template() -> FileResponse:
    template_path = TEMPLATES_DIR / "sample_wastewater_template.csv"
    if not template_path.exists():
        raise HTTPException(status_code=404, detail="CSV template not generated yet. Run `python -m ml.eda`.")
    return FileResponse(
        template_path,
        media_type="text/csv",
        filename="sample_wastewater_template.csv",
    )

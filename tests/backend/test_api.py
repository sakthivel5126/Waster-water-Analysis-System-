"""Automated integration tests for FastAPI backend endpoints, SQLite, CSV batch, and PDF exports."""

from __future__ import annotations

import io
import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Use isolated temporary SQLite DB for tests
_tmp_db = Path(tempfile.gettempdir()) / "test_wastewater_api.db"
if _tmp_db.exists():
    _tmp_db.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.as_posix()}"

from backend.app.database.db import init_db  # noqa: E402
from backend.app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    init_db()
    with TestClient(app) as c:
        yield c
    if _tmp_db.exists():
        try:
            _tmp_db.unlink()
        except OSError:
            pass


def test_health_and_schema(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["model_loaded"] is True
    assert body["database_ready"] is True

    f = client.get("/api/features")
    assert f.status_code == 200
    assert len(f.json()["input_features"]) == 7
    assert len(f.json()["derived_features"]) == 4


def test_predict_history_export_pdf_and_delete(client: TestClient):
    payload = {
        "Temperature": 19.3,
        "BOD": 365.0,
        "COD": 730.0,
        "Nitrate_TN": 60.378,
        "Ammonia": 27.0,
        "Inflow": 2.589,
        "Outflow": 2.941,
        "sample_label": "Pytest-Sample-1",
    }
    res = client.post("/api/predict", json=payload)
    assert res.status_code == 200
    data = res.json()
    rec_id = data["id"]
    assert data["predicted_category"] in ("Good", "Moderate", "Poor")
    assert 0 <= data["wqi"]["wqi"] <= 100

    # History retrieval
    hist = client.get("/api/history?search=Pytest-Sample-1")
    assert hist.status_code == 200
    assert hist.json()["total"] >= 1

    # Single detail
    det = client.get(f"/api/history/{rec_id}")
    assert det.status_code == 200
    assert det.json()["sample_label"] == "Pytest-Sample-1"

    # Export CSV route must NOT be caught by /api/history/{record_id}
    exp = client.get("/api/history/export")
    assert exp.status_code == 200
    assert "text/csv" in exp.headers["content-type"]
    assert rec_id in exp.text

    # PDF Report
    pdf = client.get(f"/api/reports/{rec_id}")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    # Delete
    d = client.delete(f"/api/history/{rec_id}")
    assert d.status_code == 200
    assert d.json()["deleted_count"] == 1
    assert client.get(f"/api/history/{rec_id}").status_code == 404


def test_predict_rejects_invalid_payload(client: TestClient):
    res = client.post(
        "/api/predict",
        json={"Temperature": 200, "BOD": 300, "COD": 600, "Nitrate_TN": 50, "Ammonia": 20, "Inflow": 3, "Outflow": 2.5},
    )
    assert res.status_code == 422


def test_batch_csv_reports_invalid_rows(client: TestClient):
    csv_content = (
        "Temperature,BOD,COD,Nitrate_TN,Ammonia,Inflow,Outflow,sample_label\n"
        "19.3,365,730,60.3,27,2.6,2.9,GoodRow\n"
        "20.0,-999,700,55,25,3.0,2.5,BadRow\n"
    )
    files = {"file": ("batch_test.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    res = client.post("/api/predict/batch", files=files)
    assert res.status_code == 200
    body = res.json()
    assert body["total_submitted"] == 2
    assert body["successful_count"] == 1
    assert body["invalid_count"] == 1
    assert body["invalid_rows"][0]["sample_label"] == "BadRow"

    # Clean up saved valid row
    valid_id = body["results"][0]["id"]
    client.delete(f"/api/history/{valid_id}")


def test_model_and_dataset_endpoints(client: TestClient):
    for ep in [
        "/api/model/metrics",
        "/api/model/importance",
        "/api/model/comparison",
        "/api/model/info",
        "/api/dataset/insights",
        "/api/dashboard",
        "/api/template/csv",
    ]:
        r = client.get(ep)
        assert r.status_code == 200, f"Endpoint {ep} failed with {r.status_code}"

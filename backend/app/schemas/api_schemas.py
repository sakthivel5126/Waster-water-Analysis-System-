"""Pydantic request and response schemas for the FastAPI backend."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    Temperature: float = Field(..., ge=-5.0, le=55.0, description="Temperature in °C")
    BOD: float = Field(..., ge=1.0, le=5000.0, description="Biochemical Oxygen Demand in mg/L")
    COD: float = Field(..., ge=1.0, le=10000.0, description="Chemical Oxygen Demand in mg/L")
    Nitrate_TN: float = Field(..., ge=0.1, le=500.0, description="Total Nitrogen (TN) in mg/L")
    Ammonia: float = Field(..., ge=0.1, le=300.0, description="Ammonia in mg/L")
    Inflow: float = Field(..., ge=0.01, le=100.0, description="Average daily inflow")
    Outflow: float = Field(..., ge=0.01, le=100.0, description="Average daily outflow")
    sample_label: str | None = Field(default=None, max_length=120, description="Optional sample identifier")


class RecommendationRequest(BaseModel):
    quality_category: str = Field(..., pattern="^(Good|Moderate|Poor)$")
    BOD: float = Field(..., ge=0.0, le=5000.0)
    COD: float = Field(..., ge=0.0, le=10000.0)
    Ammonia: float = Field(..., ge=0.0, le=300.0)
    Nitrate_TN: float = Field(..., ge=0.0, le=500.0)
    DO_mg_L: float = Field(..., ge=0.0, le=20.0)
    COD_BOD_ratio: float | None = Field(default=None, ge=0.0, le=50.0)


class BulkDeleteRequest(BaseModel):
    ids: list[str] = Field(..., min_length=1, max_length=500)


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: str | None = None
    database_ready: bool
    timestamp: str


class GenericMessageResponse(BaseModel):
    message: str
    deleted_count: int = 0
    data: dict[str, Any] | None = None

"""SQLAlchemy ORM model for persisted wastewater analysis records."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from backend.app.database.db import Base


class AnalysisRecord(Base):
    __tablename__ = "analysis_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    analysis_type: Mapped[str] = mapped_column(String(16), default="single", index=True)
    batch_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    sample_label: Mapped[str | None] = mapped_column(String(120), nullable=True)

    input_parameters: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    engineered_features: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False, default="Random Forest")

    wqi: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    wqi_category: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    wqi_details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    predicted_category: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    class_probabilities: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)

    disagreement: Mapped[bool] = mapped_column(Boolean, default=False)
    disagreement_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    influential_features: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    treatment: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    validation_warnings: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "analysis_type": self.analysis_type,
            "batch_id": self.batch_id,
            "sample_label": self.sample_label,
            "input_parameters": self.input_parameters,
            "engineered_features": self.engineered_features,
            "model_version": self.model_version,
            "model_name": self.model_name,
            "wqi": self.wqi,
            "wqi_category": self.wqi_category,
            "wqi_details": self.wqi_details,
            "predicted_category": self.predicted_category,
            "class_probabilities": self.class_probabilities,
            "disagreement": self.disagreement,
            "disagreement_note": self.disagreement_note,
            "influential_features": self.influential_features,
            "treatment": self.treatment,
            "validation_warnings": self.validation_warnings,
        }

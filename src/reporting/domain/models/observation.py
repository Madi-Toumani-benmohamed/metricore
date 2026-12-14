"""Observation models for normalized metric data."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class ObservationStatus(str, Enum):
    """Status of a metric observation."""

    AVAILABLE = "available"
    MISSING = "missing"
    NOT_APPLICABLE = "not_applicable"
    NOT_INSTRUMENTED = "not_instrumented"


class MetricObservation(BaseModel):
    """Normalized metric observation from any data source."""

    workspace_id: str = Field(..., description="Workspace identifier")
    tenant_id: str = Field(..., description="Tenant identifier")
    service_id: str = Field(..., description="Service identifier")
    metric_id: str = Field(..., description="Metric identifier")
    window_start: datetime = Field(..., description="Window start timestamp")
    window_end: datetime = Field(..., description="Window end timestamp")
    value: float | None = Field(None, description="Observed value (None for missing)")
    unit: str = Field(..., description="Unit of measurement")
    status: ObservationStatus = Field(..., description="Observation status")

    @model_validator(mode="after")
    def validate_window(self) -> "MetricObservation":
        if self.window_end <= self.window_start:
            raise ValueError("window_end must be after window_start")
        return self

    @model_validator(mode="after")
    def validate_value_status_consistency(self) -> "MetricObservation":
        if self.status == ObservationStatus.AVAILABLE and self.value is None:
            raise ValueError("Value must be present when status is 'available'")
        if self.status in (
            ObservationStatus.MISSING,
            ObservationStatus.NOT_APPLICABLE,
            ObservationStatus.NOT_INSTRUMENTED,
        ) and self.value is not None:
            raise ValueError(f"Value must be None when status is '{self.status.value}'")
        return self

    @property
    def window_duration_seconds(self) -> float:
        """Duration of the observation window in seconds."""
        return (self.window_end - self.window_start).total_seconds()

    @property
    def is_available(self) -> bool:
        """Check if the observation has a valid value."""
        return self.status == ObservationStatus.AVAILABLE and self.value is not None

    @property
    def is_zero(self) -> bool:
        """Check if the observation value is exactly zero."""
        return self.status == ObservationStatus.AVAILABLE and self.value == 0.0

    @property
    def is_missing(self) -> bool:
        """Check if the observation is missing."""
        return self.status in (
            ObservationStatus.MISSING,
            ObservationStatus.NOT_APPLICABLE,
            ObservationStatus.NOT_INSTRUMENTED,
        )

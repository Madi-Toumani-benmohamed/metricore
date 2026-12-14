"""JSON data provider implementation."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from reporting.domain.models import MetricObservation, ObservationStatus
from reporting.providers.base import DataProvider, DataProviderError


class JSONDataProvider(DataProvider):
    """Load observations from a JSON file."""

    def __init__(self, file_path: Path):
        self.file_path = file_path
        self._data: dict[str, Any] | None = None
        self._observations: list[MetricObservation] | None = None

    @property
    def source_name(self) -> str:
        return f"JSON file: {self.file_path.name}"

    def validate_source(self) -> bool:
        """Validate the JSON file exists and is readable.
        
        Raises:
            DataProviderError: If the file is invalid or cannot be parsed.
        """
        self._load_and_parse()
        return True

    def get_source_metadata(self) -> dict:
        """Get metadata about the JSON dataset."""
        if self._data is None:
            self._load_and_parse()

        dataset = self._data.get("dataset", {})
        return {
            "name": dataset.get("name", "unknown"),
            "description": dataset.get("description", ""),
            "generated_at": dataset.get("generated_at"),
            "period": dataset.get("period"),
            "schema_version": self._data.get("schema_version"),
            "observation_count": len(self._data.get("observations", [])),
        }

    def load_data(
        self, period_start: datetime, period_end: datetime
    ) -> list[MetricObservation]:
        """Load observations within the given period."""
        if self._data is None:
            self._load_and_parse()
        if self._observations is None:
            self._parse_observations()

        # Ensure period boundaries are timezone-aware if observations are
        def _ensure_utc(dt: datetime) -> datetime:
            if dt.tzinfo is None:
                return dt.replace(tzinfo=UTC)
            return dt.astimezone(UTC)

        period_start_utc = _ensure_utc(period_start)
        period_end_utc = _ensure_utc(period_end)

        # Filter by period
        filtered = [
            obs
            for obs in self._observations
            if obs.window_start >= period_start_utc and obs.window_end <= period_end_utc
        ]

        return filtered

    def _load_and_parse(self) -> None:
        """Load and parse the JSON file."""
        if not self.file_path.exists():
            raise DataProviderError(f"JSON file not found: {self.file_path}")

        try:
            with self.file_path.open("r", encoding="utf-8") as f:
                self._data = json.load(f)
        except json.JSONDecodeError as e:
            raise DataProviderError(f"Invalid JSON in {self.file_path}: {e}") from e
        except OSError as e:
            raise DataProviderError(f"Cannot read {self.file_path}: {e}") from e

        # Validate schema version
        schema_version = self._data.get("schema_version")
        if schema_version != "1.0":
            raise DataProviderError(
                f"Unsupported schema version: {schema_version}. Expected '1.0'"
            )

        # Validate dataset period
        dataset = self._data.get("dataset", {})
        period = dataset.get("period", {})
        if not period.get("start") or not period.get("end"):
            raise DataProviderError("Dataset period missing start or end")

        self._parse_observations()

    def _parse_observations(self) -> None:
        """Parse observations from the loaded data."""
        observations = []
        seen_keys = set()

        for idx, obs_data in enumerate(self._data.get("observations", [])):
            try:
                obs = self._parse_observation(obs_data, idx)
                # Check for duplicates
                key = (
                    obs.workspace_id,
                    obs.tenant_id,
                    obs.service_id,
                    obs.metric_id,
                    obs.window_start,
                    obs.window_end,
                )
                if key in seen_keys:
                    raise DataProviderError(
                        f"Duplicate observation at index {idx}: {key}"
                    )
                seen_keys.add(key)
                observations.append(obs)
            except (ValueError, KeyError) as e:
                raise DataProviderError(
                    f"Invalid observation at index {idx}: {e}"
                ) from e

        self._observations = observations

    def _parse_observation(self, data: dict, index: int) -> MetricObservation:
        """Parse a single observation."""
        # Parse timestamps
        window = data.get("window", {})
        window_start = self._parse_datetime(window.get("start"), f"observation {index} window.start")
        window_end = self._parse_datetime(window.get("end"), f"observation {index} window.end")

        # Parse status
        status_str = data.get("status", "available")
        try:
            status = ObservationStatus(status_str)
        except ValueError:
            raise ValueError(f"Invalid status: {status_str}")

        # Parse value
        value = data.get("value")
        if value is not None:
            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"Invalid value: {value}")

        return MetricObservation(
            workspace_id=data["workspace_id"],
            tenant_id=data["tenant_id"],
            service_id=data["service_id"],
            metric_id=data["metric_id"],
            window_start=window_start,
            window_end=window_end,
            value=value,
            unit=data.get("unit", ""),
            status=status,
        )

    def _parse_datetime(self, value: str | None, field_name: str) -> datetime:
        """Parse ISO datetime string."""
        if not value:
            raise ValueError(f"Missing {field_name}")
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as e:
            raise ValueError(f"Invalid datetime in {field_name}: {value}") from e

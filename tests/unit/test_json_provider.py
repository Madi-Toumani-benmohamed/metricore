"""Unit tests for JSON data provider."""

import json
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from reporting.providers.base import DataProviderError
from reporting.providers.json_provider import JSONDataProvider


@pytest.fixture
def sample_json_data():
    return {
        "schema_version": "1.0",
        "dataset": {
            "name": "test-data",
            "description": "Test data",
            "generated_at": "2026-12-14T10:00:00Z",
            "period": {
                "start": "2026-11-01T00:00:00Z",
                "end": "2026-12-01T00:00:00Z",
            },
        },
        "observations": [
            {
                "workspace_id": "ws-1",
                "tenant_id": "tenant-1",
                "service_id": "svc-1",
                "metric_id": "http_requests",
                "window": {
                    "start": "2026-11-01T00:00:00Z",
                    "end": "2026-11-02T00:00:00Z",
                },
                "value": 1000,
                "unit": "requests",
                "status": "available",
            },
            {
                "workspace_id": "ws-1",
                "tenant_id": "tenant-1",
                "service_id": "svc-1",
                "metric_id": "cpu_usage",
                "window": {
                    "start": "2026-11-01T00:00:00Z",
                    "end": "2026-11-02T00:00:00Z",
                },
                "value": 0.5,
                "unit": "cores",
                "status": "available",
            },
            {
                "workspace_id": "ws-2",
                "tenant_id": "tenant-1",
                "service_id": "svc-1",
                "metric_id": "http_requests",
                "window": {
                    "start": "2026-11-01T00:00:00Z",
                    "end": "2026-11-02T00:00:00Z",
                },
                "value": 0,
                "unit": "requests",
                "status": "available",
            },
            {
                "workspace_id": "ws-1",
                "tenant_id": "tenant-1",
                "service_id": "svc-1",
                "metric_id": "memory_usage",
                "window": {
                    "start": "2026-11-01T00:00:00Z",
                    "end": "2026-11-02T00:00:00Z",
                },
                "value": None,
                "unit": "bytes",
                "status": "missing",
            },
        ],
    }


@pytest.fixture
def json_file(sample_json_data):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(sample_json_data, f)
        temp_path = Path(f.name)
    yield temp_path
    temp_path.unlink()


class TestJSONDataProvider:
    def test_load_valid_file(self, json_file):
        provider = JSONDataProvider(json_file)
        assert provider.validate_source() is True

        metadata = provider.get_source_metadata()
        assert metadata["name"] == "test-data"
        assert metadata["observation_count"] == 4

    def test_load_observations(self, json_file):
        provider = JSONDataProvider(json_file)
        period_start = datetime(2026, 11, 1)
        period_end = datetime(2026, 12, 1)

        observations = provider.load_data(period_start, period_end)
        assert len(observations) == 4

    def test_filter_by_period(self, json_file):
        provider = JSONDataProvider(json_file)
        # Period that only includes first two observations
        period_start = datetime(2026, 11, 1)
        period_end = datetime(2026, 11, 2)

        observations = provider.load_data(period_start, period_end)
        assert len(observations) == 4  # All observations are within this window

        # Period that excludes all
        period_start = datetime(2026, 10, 1)
        period_end = datetime(2026, 10, 31)

        observations = provider.load_data(period_start, period_end)
        assert len(observations) == 0

    def test_invalid_json(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("invalid json {")
            temp_path = Path(f.name)

        try:
            provider = JSONDataProvider(temp_path)
            with pytest.raises(DataProviderError, match="Invalid JSON"):
                provider.validate_source()
        finally:
            temp_path.unlink()

    def test_missing_file(self):
        provider = JSONDataProvider(Path("/nonexistent/file.json"))
        with pytest.raises(DataProviderError, match="JSON file not found"):
            provider.validate_source()

    def test_invalid_schema_version(self):
        data = {
            "schema_version": "2.0",
            "dataset": {"period": {"start": "2026-11-01", "end": "2026-12-01"}},
            "observations": [],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            temp_path = Path(f.name)

        try:
            provider = JSONDataProvider(temp_path)
            with pytest.raises(DataProviderError, match="Unsupported schema version"):
                provider.validate_source()
        finally:
            temp_path.unlink()

    def test_duplicate_observation(self):
        data = {
            "schema_version": "1.0",
            "dataset": {"period": {"start": "2026-11-01", "end": "2026-12-01"}},
            "observations": [
                {
                    "workspace_id": "ws-1",
                    "tenant_id": "tenant-1",
                    "service_id": "svc-1",
                    "metric_id": "metric-1",
                    "window": {"start": "2026-11-01T00:00:00Z", "end": "2026-11-02T00:00:00Z"},
                    "value": 100,
                    "unit": "requests",
                    "status": "available",
                },
                {
                    "workspace_id": "ws-1",
                    "tenant_id": "tenant-1",
                    "service_id": "svc-1",
                    "metric_id": "metric-1",
                    "window": {"start": "2026-11-01T00:00:00Z", "end": "2026-11-02T00:00:00Z"},
                    "value": 200,
                    "unit": "requests",
                    "status": "available",
                },
            ],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            temp_path = Path(f.name)

        try:
            provider = JSONDataProvider(temp_path)
            with pytest.raises(DataProviderError, match="Duplicate observation"):
                provider.validate_source()
        finally:
            temp_path.unlink()

    def test_invalid_observation_status(self):
        data = {
            "schema_version": "1.0",
            "dataset": {"period": {"start": "2026-11-01", "end": "2026-12-01"}},
            "observations": [
                {
                    "workspace_id": "ws-1",
                    "tenant_id": "tenant-1",
                    "service_id": "svc-1",
                    "metric_id": "metric-1",
                    "window": {"start": "2026-11-01T00:00:00Z", "end": "2026-11-02T00:00:00Z"},
                    "value": 100,
                    "unit": "requests",
                    "status": "invalid_status",
                },
            ],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            temp_path = Path(f.name)

        try:
            provider = JSONDataProvider(temp_path)
            with pytest.raises(DataProviderError, match="Invalid observation"):
                provider.validate_source()
        finally:
            temp_path.unlink()

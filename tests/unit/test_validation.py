"""Unit tests for validation engine."""

from datetime import datetime

import pytest

from reporting.config.loader import ConfigLoader
from reporting.domain.models import (
    MetricObservation,
    ObservationStatus,
)
from reporting.validation.engine import ValidationEngine


@pytest.fixture
def config_loader(tmp_path):
    """Create a config loader with test data."""
    # programs.yaml
    (tmp_path / "programs.yaml").write_text("""
version: 1
programs:
  - id: prog-1
    name: "Program 1"
    tenants:
      - id: tenant-1
        name: "Tenant 1"
        workspaces:
          - id: ws-1
            name: "Workspace 1"
          - id: ws-2
            name: "Workspace 2"
""")

    # services.yaml
    (tmp_path / "services.yaml").write_text("""
version: 1
services:
  - id: svc-1
    name: "Service 1"
    metrics:
      - id: http_requests
        name: "HTTP Requests"
        category: functional
        type: counter
        unit: requests
        aggregation: sum
      - id: cpu_usage
        name: "CPU Usage"
        category: technical
        type: gauge
        unit: cores
        aggregation: average
""")

    # report.yaml
    (tmp_path / "report.yaml").write_text("""
version: 1
report:
  title: "Test Report"
  storage:
    enabled: false
""")

    loader = ConfigLoader(
        programs_path=tmp_path / "programs.yaml",
        services_path=tmp_path / "services.yaml",
        report_path=tmp_path / "report.yaml",
    )
    loader.load_all()
    return loader


@pytest.fixture
def validation_engine(config_loader):
    return ValidationEngine(config_loader)


@pytest.fixture
def valid_observations():
    base = datetime(2026, 11, 1, 0, 0, 0)
    return [
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="svc-1",
            metric_id="http_requests",
            window_start=base,
            window_end=base.replace(hour=1),
            value=100.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        ),
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="svc-1",
            metric_id="cpu_usage",
            window_start=base,
            window_end=base.replace(hour=1),
            value=0.5,
            unit="cores",
            status=ObservationStatus.AVAILABLE,
        ),
    ]


class TestValidationEngine:
    def test_valid_observations(self, validation_engine, valid_observations):
        result = validation_engine.validate(valid_observations, "prog-1")
        assert result.is_valid is True
        assert result.validated_count == 2

    def test_unknown_workspace(self, validation_engine):
        base = datetime(2026, 11, 1, 0, 0, 0)
        obs = [
            MetricObservation(
                workspace_id="unknown-ws",
                tenant_id="tenant-1",
                service_id="svc-1",
                metric_id="http_requests",
                window_start=base,
                window_end=base.replace(hour=1),
                value=100.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
        ]
        result = validation_engine.validate(obs, "prog-1")
        assert result.is_valid is False
        assert any(e.code == "UNKNOWN_WORKSPACE" for e in result.errors)

    def test_unknown_service(self, validation_engine, valid_observations):
        base = datetime(2026, 11, 1, 0, 0, 0)
        obs = [
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="unknown-svc",
                metric_id="http_requests",
                window_start=base,
                window_end=base.replace(hour=1),
                value=100.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
        ]
        result = validation_engine.validate(obs, "prog-1")
        assert result.is_valid is False
        assert any(e.code == "UNKNOWN_SERVICE" for e in result.errors)

    def test_unknown_metric(self, validation_engine):
        base = datetime(2026, 11, 1, 0, 0, 0)
        obs = [
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="svc-1",
                metric_id="unknown-metric",
                window_start=base,
                window_end=base.replace(hour=1),
                value=100.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
        ]
        result = validation_engine.validate(obs, "prog-1")
        assert result.is_valid is False
        assert any(e.code == "UNKNOWN_METRIC" for e in result.errors)

    def test_unit_mismatch_warning(self, validation_engine):
        base = datetime(2026, 11, 1, 0, 0, 0)
        obs = [
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="svc-1",
                metric_id="http_requests",
                window_start=base,
                window_end=base.replace(hour=1),
                value=100.0,
                unit="wrong_unit",
                status=ObservationStatus.AVAILABLE,
            ),
        ]
        result = validation_engine.validate(obs, "prog-1")
        assert result.is_valid is True  # Warning, not error
        assert any(e.code == "UNIT_MISMATCH" for e in result.errors)

    def test_missing_value_error(self, validation_engine):
        base = datetime(2026, 11, 1, 0, 0, 0)
        # Invalid observation should be rejected at model creation
        with pytest.raises(Exception) as exc_info:  # pydantic ValidationError
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="svc-1",
                metric_id="http_requests",
                window_start=base,
                window_end=base.replace(hour=1),
                value=None,
                unit="requests",
                status=ObservationStatus.AVAILABLE,  # Available but no value
            )
        assert "Value must be present when status is 'available'" in str(exc_info.value)

    def test_duplicate_observation_warning(self, validation_engine):
        base = datetime(2026, 11, 1, 0, 0, 0)
        obs = [
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="svc-1",
                metric_id="http_requests",
                window_start=base,
                window_end=base.replace(hour=1),
                value=100.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="svc-1",
                metric_id="http_requests",
                window_start=base,
                window_end=base.replace(hour=1),
                value=200.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
        ]
        result = validation_engine.validate(obs, "prog-1")
        assert result.is_valid is True  # Warning, not error
        assert any(e.code == "DUPLICATE_OBSERVATION" for e in result.errors)

    def test_negative_counter_warning(self, validation_engine):
        base = datetime(2026, 11, 1, 0, 0, 0)
        obs = [
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="svc-1",
                metric_id="http_requests",  # This is a counter
                window_start=base,
                window_end=base.replace(hour=1),
                value=-50.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
        ]
        result = validation_engine.validate(obs, "prog-1")
        assert result.is_valid is True  # Warning, not error
        assert any(e.code == "NEGATIVE_COUNTER" for e in result.errors)

    def test_data_coverage_validation(self, validation_engine):
        base = datetime(2026, 11, 1, 0, 0, 0)
        # Only one observation for ws-1/http_requests, none for ws-2 or cpu_usage
        obs = [
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="svc-1",
                metric_id="http_requests",
                window_start=base,
                window_end=base.replace(hour=1),
                value=100.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
        ]
        result = validation_engine.validate_data_coverage(
            obs, "prog-1", base, base.replace(day=2)
        )
        # Should warn about missing data for ws-2 (all metrics) and ws-1/cpu_usage
        assert result.is_valid is True
        assert any(e.code == "NO_OBSERVATIONS" for e in result.errors)
        # ws-1 has observations for svc-1 (http_requests) so no INSUFFICIENT_COVERAGE
        # But ws-1 has no observations for cpu_usage metric - that would need a different check

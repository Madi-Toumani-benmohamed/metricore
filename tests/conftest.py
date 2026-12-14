"""Pytest configuration and fixtures."""

import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from reporting.config.loader import ConfigLoader
from reporting.domain.models import (
    AggregationMethod,
    MetricCategory,
    MetricObservation,
    MetricType,
    ObservationStatus,
    Program,
    Service,
    ServiceMetric,
    Tenant,
    Workspace,
)


@pytest.fixture
def sample_config_dir() -> Path:
    """Create a temporary config directory with sample files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # programs.yaml
        (tmpdir / "programs.yaml").write_text("""
version: 1
programs:
  - id: test-program
    name: "Test Program"
    description: "Test program for unit tests"
    tenants:
      - id: test-tenant
        name: "Test Tenant"
        workspaces:
          - id: ws-1
            name: "Workspace 1"
          - id: ws-2
            name: "Workspace 2"
""")

        # services.yaml
        (tmpdir / "services.yaml").write_text("""
version: 1
services:
  - id: test-service
    name: "Test Service"
    description: "Test service"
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
      - id: memory_usage
        name: "Memory Usage"
        category: technical
        type: gauge
        unit: bytes
        aggregation: maximum
""")

        # report.yaml
        (tmpdir / "report.yaml").write_text("""
version: 1
report:
  title: "Test Report"
  language: "en"
  format: "A4"
  default_period: "previous_calendar_month"
  classification:
    enabled: true
    levels:
      - id: unused
        label: "Unused"
        min: 0
        max: 0
      - id: low
        label: "Low"
        min: 1
        max: 100
      - id: high
        label: "High"
        min: 101
        max: null
  storage:
    enabled: false
  output:
    directory: "output/reports"
    filename: "{program_id}_{period_start}_{period_end}.pdf"
""")

        yield tmpdir


@pytest.fixture
def config_loader(sample_config_dir: Path) -> ConfigLoader:
    """Create a ConfigLoader with sample configuration."""
    loader = ConfigLoader(
        programs_path=sample_config_dir / "programs.yaml",
        services_path=sample_config_dir / "services.yaml",
        report_path=sample_config_dir / "report.yaml",
    )
    loader.load_all()
    return loader


@pytest.fixture
def sample_observations() -> list[MetricObservation]:
    """Create sample observations for testing."""
    base_time = datetime(2026, 11, 1, 0, 0, 0)
    return [
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="test-tenant",
            service_id="test-service",
            metric_id="http_requests",
            window_start=base_time,
            window_end=base_time.replace(day=2),
            value=1000.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        ),
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="test-tenant",
            service_id="test-service",
            metric_id="cpu_usage",
            window_start=base_time,
            window_end=base_time.replace(day=2),
            value=0.5,
            unit="cores",
            status=ObservationStatus.AVAILABLE,
        ),
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="test-tenant",
            service_id="test-service",
            metric_id="memory_usage",
            window_start=base_time,
            window_end=base_time.replace(day=2),
            value=1024 * 1024 * 512,  # 512 MB
            unit="bytes",
            status=ObservationStatus.AVAILABLE,
        ),
        MetricObservation(
            workspace_id="ws-2",
            tenant_id="test-tenant",
            service_id="test-service",
            metric_id="http_requests",
            window_start=base_time,
            window_end=base_time.replace(day=2),
            value=0.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        ),
        MetricObservation(
            workspace_id="ws-2",
            tenant_id="test-tenant",
            service_id="test-service",
            metric_id="cpu_usage",
            window_start=base_time,
            window_end=base_time.replace(day=2),
            value=None,
            unit="cores",
            status=ObservationStatus.MISSING,
        ),
    ]


@pytest.fixture
def sample_program() -> Program:
    """Create a sample program."""
    return Program(
        id="test-program",
        name="Test Program",
        description="Test program",
        tenants=[
            Tenant(
                id="test-tenant",
                name="Test Tenant",
                workspaces=[
                    Workspace(id="ws-1", name="Workspace 1"),
                    Workspace(id="ws-2", name="Workspace 2"),
                ],
            )
        ],
    )


@pytest.fixture
def sample_service() -> Service:
    """Create a sample service."""
    return Service(
        id="test-service",
        name="Test Service",
        metrics=[
            ServiceMetric(
                id="http_requests",
                name="HTTP Requests",
                category=MetricCategory.FUNCTIONAL,
                type=MetricType.COUNTER,
                unit="requests",
                aggregation=AggregationMethod.SUM,
            ),
            ServiceMetric(
                id="cpu_usage",
                name="CPU Usage",
                category=MetricCategory.TECHNICAL,
                type=MetricType.GAUGE,
                unit="cores",
                aggregation=AggregationMethod.AVERAGE,
            ),
        ],
    )

"""Unit tests for domain models."""

from datetime import datetime

import pytest

from reporting.domain.models import (
    AggregationMethod,
    ClassificationLevel,
    MetricCategory,
    MetricObservation,
    MetricType,
    ObservationStatus,
    Program,
    ReportConfig,
    Service,
    ServiceMetric,
    StorageConfig,
    Tenant,
    Workspace,
)


class TestObservationStatus:
    def test_status_values(self):
        assert ObservationStatus.AVAILABLE == "available"
        assert ObservationStatus.MISSING == "missing"
        assert ObservationStatus.NOT_APPLICABLE == "not_applicable"
        assert ObservationStatus.NOT_INSTRUMENTED == "not_instrumented"


class TestMetricObservation:
    def test_valid_observation(self):
        obs = MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=datetime(2026, 11, 1),
            window_end=datetime(2026, 11, 2),
            value=100.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        )
        assert obs.is_available is True
        assert obs.is_zero is False
        assert obs.is_missing is False

    def test_zero_observation(self):
        obs = MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=datetime(2026, 11, 1),
            window_end=datetime(2026, 11, 2),
            value=0.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        )
        assert obs.is_available is True
        assert obs.is_zero is True
        assert obs.is_missing is False

    def test_missing_observation(self):
        obs = MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=datetime(2026, 11, 1),
            window_end=datetime(2026, 11, 2),
            value=None,
            unit="requests",
            status=ObservationStatus.MISSING,
        )
        assert obs.is_available is False
        assert obs.is_zero is False
        assert obs.is_missing is True

    def test_not_applicable_observation(self):
        obs = MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=datetime(2026, 11, 1),
            window_end=datetime(2026, 11, 2),
            value=None,
            unit="requests",
            status=ObservationStatus.NOT_APPLICABLE,
        )
        assert obs.is_missing is True

    def test_invalid_window(self):
        with pytest.raises(ValueError, match="window_end must be after window_start"):
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="service-1",
                metric_id="metric-1",
                window_start=datetime(2026, 11, 2),
                window_end=datetime(2026, 11, 1),
                value=100.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            )

    def test_value_status_mismatch_available_no_value(self):
        with pytest.raises(ValueError, match="Value must be present when status is 'available'"):
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="service-1",
                metric_id="metric-1",
                window_start=datetime(2026, 11, 1),
                window_end=datetime(2026, 11, 2),
                value=None,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            )

    def test_value_status_mismatch_missing_with_value(self):
        with pytest.raises(ValueError, match="Value must be None when status is 'missing'"):
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="service-1",
                metric_id="metric-1",
                window_start=datetime(2026, 11, 1),
                window_end=datetime(2026, 11, 2),
                value=100.0,
                unit="requests",
                status=ObservationStatus.MISSING,
            )


class TestWorkspace:
    def test_workspace_creation(self):
        ws = Workspace(id="ws-1", name="Workspace 1")
        assert ws.id == "ws-1"
        assert ws.name == "Workspace 1"

    def test_workspace_equality(self):
        ws1 = Workspace(id="ws-1", name="Workspace 1")
        ws2 = Workspace(id="ws-1", name="Workspace 1")
        ws3 = Workspace(id="ws-2", name="Workspace 2")
        assert ws1 == ws2
        assert ws1 != ws3
        assert hash(ws1) == hash(ws2)


class TestTenant:
    def test_tenant_with_workspaces(self):
        ws1 = Workspace(id="ws-1", name="Workspace 1")
        ws2 = Workspace(id="ws-2", name="Workspace 2")
        tenant = Tenant(id="tenant-1", name="Tenant 1", workspaces=[ws1, ws2])

        assert tenant.get_workspace("ws-1") == ws1
        assert tenant.get_workspace("ws-2") == ws2
        assert tenant.get_workspace("ws-3") is None
        assert tenant.workspace_ids() == ["ws-1", "ws-2"]


class TestProgram:
    def test_program_with_multiple_tenants(self):
        tenant1 = Tenant(
            id="tenant-1",
            name="Tenant 1",
            workspaces=[Workspace(id="ws-1", name="Workspace 1")],
        )
        tenant2 = Tenant(
            id="tenant-2",
            name="Tenant 2",
            workspaces=[Workspace(id="ws-2", name="Workspace 2")],
        )
        program = Program(
            id="program-1",
            name="Program 1",
            tenants=[tenant1, tenant2],
        )

        assert program.get_tenant("tenant-1") == tenant1
        assert program.get_workspace("ws-1").id == "ws-1"
        assert program.get_workspace("ws-2").id == "ws-2"
        assert program.all_workspace_ids() == ["ws-1", "ws-2"]
        assert program.all_tenant_ids() == ["tenant-1", "tenant-2"]
        assert program.workspace_count() == 2


class TestServiceMetric:
    def test_metric_creation(self):
        metric = ServiceMetric(
            id="http_requests",
            name="HTTP Requests",
            category=MetricCategory.FUNCTIONAL,
            type=MetricType.COUNTER,
            unit="requests",
            aggregation=AggregationMethod.SUM,
        )
        assert metric.id == "http_requests"
        assert metric.category == MetricCategory.FUNCTIONAL
        assert metric.type == MetricType.COUNTER
        assert metric.aggregation == AggregationMethod.SUM


class TestService:
    def test_service_with_metrics(self):
        metric1 = ServiceMetric(
            id="http_requests",
            name="HTTP Requests",
            category=MetricCategory.FUNCTIONAL,
            type=MetricType.COUNTER,
            unit="requests",
            aggregation=AggregationMethod.SUM,
        )
        metric2 = ServiceMetric(
            id="cpu_usage",
            name="CPU Usage",
            category=MetricCategory.TECHNICAL,
            type=MetricType.GAUGE,
            unit="cores",
            aggregation=AggregationMethod.AVERAGE,
        )
        service = Service(
            id="test-service",
            name="Test Service",
            metrics=[metric1, metric2],
        )

        assert service.get_metric("http_requests") == metric1
        assert service.get_metric("cpu_usage") == metric2
        assert service.get_metric("unknown") is None
        assert service.get_metrics_by_category(MetricCategory.FUNCTIONAL) == [metric1]
        assert service.get_metrics_by_category(MetricCategory.TECHNICAL) == [metric2]
        assert service.metric_ids() == ["http_requests", "cpu_usage"]


class TestClassificationLevel:
    def test_classification_matching(self):
        level = ClassificationLevel(id="high", label="High", min=100, max=1000)
        assert level.matches(100) is True
        assert level.matches(500) is True
        assert level.matches(1000) is True
        assert level.matches(99) is False
        assert level.matches(1001) is False

    def test_unbounded_max(self):
        level = ClassificationLevel(id="very_high", label="Very High", min=1000, max=None)
        assert level.matches(1000) is True
        assert level.matches(10000) is True
        assert level.matches(999) is False


class TestReportConfig:
    def test_report_config_with_classification(self):
        levels = [
            ClassificationLevel(id="low", label="Low", min=0, max=10),
            ClassificationLevel(id="high", label="High", min=11, max=None),
        ]
        config = ReportConfig(classification=levels)
        assert config.get_classification(5).id == "low"
        assert config.get_classification(15).id == "high"
        assert config.get_classification(-1) is None

    def test_storage_config(self):
        storage = StorageConfig(
            enabled=True,
            provider="s3",
            bucket="test-bucket",
            prefix="reports",
            retention_months=6,
        )
        assert storage.bucket == "test-bucket"
        assert storage.retention_months == 6

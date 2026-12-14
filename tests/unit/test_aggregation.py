"""Unit tests for aggregation strategies."""

from datetime import datetime

import pytest

from reporting.domain.aggregation.strategies import (
    AggregationMethod,
    AverageStrategy,
    CountDistinctStrategy,
    CountStrategy,
    LastStrategy,
    MaximumStrategy,
    MinimumStrategy,
    SumStrategy,
    get_strategy,
)
from reporting.domain.models import MetricObservation, ObservationStatus


@pytest.fixture
def sample_observations():
    """Create sample observations for testing."""
    base = datetime(2026, 11, 1, 0, 0, 0)
    return [
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=base,
            window_end=base.replace(hour=1),
            value=100.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        ),
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=base.replace(hour=1),
            window_end=base.replace(hour=2),
            value=200.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        ),
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=base.replace(hour=2),
            window_end=base.replace(hour=3),
            value=300.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        ),
    ]


@pytest.fixture
def observations_with_missing():
    """Observations with some missing data."""
    base = datetime(2026, 11, 1, 0, 0, 0)
    return [
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=base,
            window_end=base.replace(hour=1),
            value=100.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        ),
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=base.replace(hour=1),
            window_end=base.replace(hour=2),
            value=None,
            unit="requests",
            status=ObservationStatus.MISSING,
        ),
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=base.replace(hour=2),
            window_end=base.replace(hour=3),
            value=300.0,
            unit="requests",
            status=ObservationStatus.AVAILABLE,
        ),
    ]


@pytest.fixture
def all_missing_observations():
    """All observations missing."""
    base = datetime(2026, 11, 1, 0, 0, 0)
    return [
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=base,
            window_end=base.replace(hour=1),
            value=None,
            unit="requests",
            status=ObservationStatus.MISSING,
        ),
        MetricObservation(
            workspace_id="ws-1",
            tenant_id="tenant-1",
            service_id="service-1",
            metric_id="metric-1",
            window_start=base.replace(hour=1),
            window_end=base.replace(hour=2),
            value=None,
            unit="requests",
            status=ObservationStatus.NOT_APPLICABLE,
        ),
    ]


class TestSumStrategy:
    def test_sum_all_available(self, sample_observations):
        strategy = SumStrategy()
        result = strategy.aggregate(sample_observations)
        assert result.value == 600.0
        assert result.available_count == 3
        assert result.missing_count == 0
        assert result.method == AggregationMethod.SUM

    def test_sum_with_missing(self, observations_with_missing):
        strategy = SumStrategy()
        result = strategy.aggregate(observations_with_missing)
        assert result.value == 400.0  # 100 + 300
        assert result.available_count == 2
        assert result.missing_count == 1

    def test_sum_all_missing(self, all_missing_observations):
        strategy = SumStrategy()
        result = strategy.aggregate(all_missing_observations)
        assert result.value is None
        assert result.available_count == 0
        assert result.missing_count == 1
        assert result.not_applicable_count == 1


class TestAverageStrategy:
    def test_average_all_available(self, sample_observations):
        strategy = AverageStrategy()
        result = strategy.aggregate(sample_observations)
        # Simple average: (100 + 200 + 300) / 3 = 200
        # But it's time-weighted, all windows are 1 hour so same
        assert result.value == 200.0
        assert result.available_count == 3

    def test_average_with_missing(self, observations_with_missing):
        strategy = AverageStrategy()
        result = strategy.aggregate(observations_with_missing)
        # Average of available: (100 + 300) / 2 = 200
        assert result.value == 200.0
        assert result.available_count == 2

    def test_average_all_missing(self, all_missing_observations):
        strategy = AverageStrategy()
        result = strategy.aggregate(all_missing_observations)
        assert result.value is None
        assert result.available_count == 0


class TestMinimumStrategy:
    def test_minimum(self, sample_observations):
        strategy = MinimumStrategy()
        result = strategy.aggregate(sample_observations)
        assert result.value == 100.0
        assert result.available_count == 3


class TestMaximumStrategy:
    def test_maximum(self, sample_observations):
        strategy = MaximumStrategy()
        result = strategy.aggregate(sample_observations)
        assert result.value == 300.0
        assert result.available_count == 3


class TestLastStrategy:
    def test_last(self, sample_observations):
        strategy = LastStrategy()
        result = strategy.aggregate(sample_observations)
        # Last by window_end should be the 3rd observation (300)
        assert result.value == 300.0
        assert result.available_count == 3


class TestCountStrategy:
    def test_count(self, sample_observations):
        strategy = CountStrategy()
        result = strategy.aggregate(sample_observations)
        assert result.value == 3.0
        assert result.available_count == 3

    def test_count_with_missing(self, observations_with_missing):
        strategy = CountStrategy()
        result = strategy.aggregate(observations_with_missing)
        assert result.value == 2.0  # Only available count
        assert result.available_count == 2


class TestCountDistinctStrategy:
    def test_count_distinct(self, sample_observations):
        strategy = CountDistinctStrategy()
        result = strategy.aggregate(sample_observations)
        assert result.value == 3.0  # All values distinct

    def test_count_distinct_with_duplicates(self):
        base = datetime(2026, 11, 1, 0, 0, 0)
        obs = [
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="service-1",
                metric_id="metric-1",
                window_start=base,
                window_end=base.replace(hour=1),
                value=100.0,
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
            MetricObservation(
                workspace_id="ws-1",
                tenant_id="tenant-1",
                service_id="service-1",
                metric_id="metric-1",
                window_start=base.replace(hour=1),
                window_end=base.replace(hour=2),
                value=100.0,  # Duplicate
                unit="requests",
                status=ObservationStatus.AVAILABLE,
            ),
        ]
        strategy = CountDistinctStrategy()
        result = strategy.aggregate(obs)
        assert result.value == 1.0  # Only one distinct value


class TestGetStrategy:
    def test_get_all_strategies(self):
        for method in AggregationMethod:
            strategy = get_strategy(method)
            assert strategy is not None

    def test_unknown_strategy(self):
        with pytest.raises(ValueError, match="Unknown aggregation method"):
            get_strategy("invalid_method")

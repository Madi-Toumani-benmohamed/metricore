"""Aggregation strategies for different metric types."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from reporting.domain.models import AggregationMethod, MetricObservation


@dataclass
class AggregationResult:
    """Result of an aggregation operation."""

    value: float | None
    count: int
    available_count: int
    missing_count: int
    not_applicable_count: int
    not_instrumented_count: int
    unit: str
    method: AggregationMethod

    @property
    def has_data(self) -> bool:
        return self.available_count > 0

    @property
    def coverage_ratio(self) -> float:
        total = self.available_count + self.missing_count + self.not_applicable_count + self.not_instrumented_count
        if total == 0:
            return 0.0
        return self.available_count / total


class AggregationStrategy(ABC):
    """Base class for aggregation strategies."""

    @abstractmethod
    def aggregate(self, observations: list[MetricObservation]) -> AggregationResult:
        """Aggregate a list of observations."""
        pass

    def _filter_available(self, observations: list[MetricObservation]) -> list[MetricObservation]:
        """Filter to only available observations with values."""
        return [o for o in observations if o.is_available]

    def _count_statuses(self, observations: list[MetricObservation]) -> dict:
        """Count observations by status."""
        counts = {
            "available": 0,
            "missing": 0,
            "not_applicable": 0,
            "not_instrumented": 0,
        }
        for obs in observations:
            if obs.status.value in counts:
                counts[obs.status.value] += 1
        return counts


class SumStrategy(AggregationStrategy):
    """Sum aggregation for counters."""

    def aggregate(self, observations: list[MetricObservation]) -> AggregationResult:
        counts = self._count_statuses(observations)
        available = self._filter_available(observations)

        if not available:
            return AggregationResult(
                value=None,
                count=len(observations),
                available_count=0,
                missing_count=counts["missing"],
                not_applicable_count=counts["not_applicable"],
                not_instrumented_count=counts["not_instrumented"],
                unit=observations[0].unit if observations else "",
                method=AggregationMethod.SUM,
            )

        total = sum(o.value for o in available)
        return AggregationResult(
            value=total,
            count=len(observations),
            available_count=len(available),
            missing_count=counts["missing"],
            not_applicable_count=counts["not_applicable"],
            not_instrumented_count=counts["not_instrumented"],
            unit=observations[0].unit if observations else "",
            method=AggregationMethod.SUM,
        )


class AverageStrategy(AggregationStrategy):
    """Average aggregation for gauges (time-weighted)."""

    def aggregate(self, observations: list[MetricObservation]) -> AggregationResult:
        counts = self._count_statuses(observations)
        available = self._filter_available(observations)

        if not available:
            return AggregationResult(
                value=None,
                count=len(observations),
                available_count=0,
                missing_count=counts["missing"],
                not_applicable_count=counts["not_applicable"],
                not_instrumented_count=counts["not_instrumented"],
                unit=observations[0].unit if observations else "",
                method=AggregationMethod.AVERAGE,
            )

        # Time-weighted average
        total_weight = sum(o.window_duration_seconds for o in available)
        if total_weight == 0:
            # Fallback to simple average
            avg = sum(o.value for o in available) / len(available)
        else:
            weighted_sum = sum(o.value * o.window_duration_seconds for o in available)
            avg = weighted_sum / total_weight

        return AggregationResult(
            value=avg,
            count=len(observations),
            available_count=len(available),
            missing_count=counts["missing"],
            not_applicable_count=counts["not_applicable"],
            not_instrumented_count=counts["not_instrumented"],
            unit=observations[0].unit if observations else "",
            method=AggregationMethod.AVERAGE,
        )


class MinimumStrategy(AggregationStrategy):
    """Minimum aggregation."""

    def aggregate(self, observations: list[MetricObservation]) -> AggregationResult:
        counts = self._count_statuses(observations)
        available = self._filter_available(observations)

        if not available:
            return AggregationResult(
                value=None,
                count=len(observations),
                available_count=0,
                missing_count=counts["missing"],
                not_applicable_count=counts["not_applicable"],
                not_instrumented_count=counts["not_instrumented"],
                unit=observations[0].unit if observations else "",
                method=AggregationMethod.MINIMUM,
            )

        return AggregationResult(
            value=min(o.value for o in available),
            count=len(observations),
            available_count=len(available),
            missing_count=counts["missing"],
            not_applicable_count=counts["not_applicable"],
            not_instrumented_count=counts["not_instrumented"],
            unit=observations[0].unit if observations else "",
            method=AggregationMethod.MINIMUM,
        )


class MaximumStrategy(AggregationStrategy):
    """Maximum aggregation."""

    def aggregate(self, observations: list[MetricObservation]) -> AggregationResult:
        counts = self._count_statuses(observations)
        available = self._filter_available(observations)

        if not available:
            return AggregationResult(
                value=None,
                count=len(observations),
                available_count=0,
                missing_count=counts["missing"],
                not_applicable_count=counts["not_applicable"],
                not_instrumented_count=counts["not_instrumented"],
                unit=observations[0].unit if observations else "",
                method=AggregationMethod.MAXIMUM,
            )

        return AggregationResult(
            value=max(o.value for o in available),
            count=len(observations),
            available_count=len(available),
            missing_count=counts["missing"],
            not_applicable_count=counts["not_applicable"],
            not_instrumented_count=counts["not_instrumented"],
            unit=observations[0].unit if observations else "",
            method=AggregationMethod.MAXIMUM,
        )


class LastStrategy(AggregationStrategy):
    """Last value aggregation (by window_end)."""

    def aggregate(self, observations: list[MetricObservation]) -> AggregationResult:
        counts = self._count_statuses(observations)
        available = self._filter_available(observations)

        if not available:
            return AggregationResult(
                value=None,
                count=len(observations),
                available_count=0,
                missing_count=counts["missing"],
                not_applicable_count=counts["not_applicable"],
                not_instrumented_count=counts["not_instrumented"],
                unit=observations[0].unit if observations else "",
                method=AggregationMethod.LAST,
            )

        # Sort by window_end and take the last
        last_obs = max(available, key=lambda o: o.window_end)
        return AggregationResult(
            value=last_obs.value,
            count=len(observations),
            available_count=len(available),
            missing_count=counts["missing"],
            not_applicable_count=counts["not_applicable"],
            not_instrumented_count=counts["not_instrumented"],
            unit=observations[0].unit if observations else "",
            method=AggregationMethod.LAST,
        )


class CountStrategy(AggregationStrategy):
    """Count of available observations."""

    def aggregate(self, observations: list[MetricObservation]) -> AggregationResult:
        counts = self._count_statuses(observations)
        available = self._filter_available(observations)

        return AggregationResult(
            value=float(len(available)),
            count=len(observations),
            available_count=len(available),
            missing_count=counts["missing"],
            not_applicable_count=counts["not_applicable"],
            not_instrumented_count=counts["not_instrumented"],
            unit="count",
            method=AggregationMethod.COUNT,
        )


class CountDistinctStrategy(AggregationStrategy):
    """Count of distinct values."""

    def aggregate(self, observations: list[MetricObservation]) -> AggregationResult:
        counts = self._count_statuses(observations)
        available = self._filter_available(observations)

        distinct_values = set(o.value for o in available)
        return AggregationResult(
            value=float(len(distinct_values)),
            count=len(observations),
            available_count=len(available),
            missing_count=counts["missing"],
            not_applicable_count=counts["not_applicable"],
            not_instrumented_count=counts["not_instrumented"],
            unit="count",
            method=AggregationMethod.COUNT_DISTINCT,
        )


def get_strategy(method: AggregationMethod) -> AggregationStrategy:
    """Get aggregation strategy by method."""
    strategies = {
        AggregationMethod.SUM: SumStrategy(),
        AggregationMethod.AVERAGE: AverageStrategy(),
        AggregationMethod.MINIMUM: MinimumStrategy(),
        AggregationMethod.MAXIMUM: MaximumStrategy(),
        AggregationMethod.LAST: LastStrategy(),
        AggregationMethod.COUNT: CountStrategy(),
        AggregationMethod.COUNT_DISTINCT: CountDistinctStrategy(),
    }
    strategy = strategies.get(method)
    if not strategy:
        raise ValueError(f"Unknown aggregation method: {method}")
    return strategy

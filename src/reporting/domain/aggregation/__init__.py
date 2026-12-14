"""Aggregation module."""

from .engine import AggregationEngine, AggregationResult
from .strategies import (
    AggregationStrategy,
    AverageStrategy,
    CountDistinctStrategy,
    CountStrategy,
    LastStrategy,
    MaximumStrategy,
    MinimumStrategy,
    SumStrategy,
)

__all__ = [
    "AggregationEngine",
    "AggregationResult",
    "AggregationStrategy",
    "SumStrategy",
    "AverageStrategy",
    "MinimumStrategy",
    "MaximumStrategy",
    "LastStrategy",
    "CountStrategy",
    "CountDistinctStrategy",
]

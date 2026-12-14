"""Service and metric models."""

from enum import Enum

from pydantic import BaseModel, Field


class MetricCategory(str, Enum):
    """Category of a metric."""

    FUNCTIONAL = "functional"
    TECHNICAL = "technical"


class MetricType(str, Enum):
    """Type of metric (counter or gauge)."""

    COUNTER = "counter"
    GAUGE = "gauge"


class AggregationMethod(str, Enum):
    """Aggregation method for a metric."""

    SUM = "sum"
    AVERAGE = "average"
    MINIMUM = "minimum"
    MAXIMUM = "maximum"
    LAST = "last"
    COUNT = "count"
    COUNT_DISTINCT = "count_distinct"


class ServiceMetric(BaseModel):
    """Definition of a metric for a service."""

    id: str = Field(..., description="Unique metric identifier within the service")
    name: str = Field(..., description="Human-readable metric name")
    category: MetricCategory = Field(..., description="Metric category: functional or technical")
    type: MetricType = Field(..., description="Metric type: counter or gauge")
    unit: str = Field(..., description="Unit of measurement")
    aggregation: AggregationMethod = Field(..., description="Aggregation method")
    description: str | None = Field(None, description="Metric description")

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ServiceMetric):
            return NotImplemented
        return self.id == other.id


class Service(BaseModel):
    """Service definition with its metrics."""

    id: str = Field(..., description="Unique service identifier")
    name: str = Field(..., description="Human-readable service name")
    description: str | None = Field(None, description="Service description")
    metrics: list[ServiceMetric] = Field(default_factory=list, description="Metrics for this service")

    def get_metric(self, metric_id: str) -> ServiceMetric | None:
        """Get metric by ID."""
        for metric in self.metrics:
            if metric.id == metric_id:
                return metric
        return None

    def get_metrics_by_category(self, category: MetricCategory) -> list[ServiceMetric]:
        """Get all metrics of a specific category."""
        return [m for m in self.metrics if m.category == category]

    def metric_ids(self) -> list[str]:
        """Get list of metric IDs."""
        return [m.id for m in self.metrics]

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Service):
            return NotImplemented
        return self.id == other.id

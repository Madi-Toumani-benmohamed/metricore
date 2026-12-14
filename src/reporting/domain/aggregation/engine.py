"""Aggregation engine for computing metrics."""

from collections import defaultdict
from dataclasses import dataclass, field

from reporting.config.loader import ConfigLoader
from reporting.domain.aggregation.strategies import (
    AggregationResult,
    get_strategy,
)
from reporting.domain.models import (
    AggregationMethod,
    MetricCategory,
    MetricObservation,
)


@dataclass
class MetricAggregation:
    """Aggregated metric result."""

    service_id: str
    metric_id: str
    metric_name: str
    category: MetricCategory
    unit: str
    aggregation: AggregationMethod
    result: AggregationResult

    @property
    def value(self) -> float | None:
        return self.result.value

    @property
    def has_data(self) -> bool:
        return self.result.has_data

    @property
    def coverage_ratio(self) -> float:
        return self.result.coverage_ratio


@dataclass
class ServiceAggregation:
    """Aggregated service result."""

    service_id: str
    service_name: str
    metrics: list[MetricAggregation] = field(default_factory=list)

    def get_metric(self, metric_id: str) -> MetricAggregation | None:
        for m in self.metrics:
            if m.metric_id == metric_id:
                return m
        return None

    def get_functional_metrics(self) -> list[MetricAggregation]:
        return [m for m in self.metrics if m.category == MetricCategory.FUNCTIONAL]

    def get_technical_metrics(self) -> list[MetricAggregation]:
        return [m for m in self.metrics if m.category == MetricCategory.TECHNICAL]


@dataclass
class WorkspaceAggregation:
    """Aggregated workspace result."""

    workspace_id: str
    workspace_name: str
    tenant_id: str
    tenant_name: str
    services: list[ServiceAggregation] = field(default_factory=list)

    def get_service(self, service_id: str) -> ServiceAggregation | None:
        for s in self.services:
            if s.service_id == service_id:
                return s
        return None


@dataclass
class ProgramAggregation:
    """Aggregated program result."""

    program_id: str
    program_name: str
    period_start: str
    period_end: str
    workspaces: list[WorkspaceAggregation] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def get_workspace(self, workspace_id: str) -> WorkspaceAggregation | None:
        for w in self.workspaces:
            if w.workspace_id == workspace_id:
                return w
        return None

    def all_service_ids(self) -> list[str]:
        service_ids = set()
        for ws in self.workspaces:
            for svc in ws.services:
                service_ids.add(svc.service_id)
        return sorted(service_ids)

    def total_workspace_count(self) -> int:
        return len(self.workspaces)

    def active_service_count(self) -> int:
        """Count services with at least one available functional metric."""
        active = set()
        for ws in self.workspaces:
            for svc in ws.services:
                for metric in svc.get_functional_metrics():
                    if metric.has_data and metric.value is not None and metric.value > 0:
                        active.add(svc.service_id)
        return len(active)

    def unused_service_count(self) -> int:
        """Count services with no activity (all functional metrics zero or missing)."""
        all_services = set(self.all_service_ids())
        active = set()
        for ws in self.workspaces:
            for svc in ws.services:
                for metric in svc.get_functional_metrics():
                    if metric.has_data and metric.value is not None and metric.value > 0:
                        active.add(svc.service_id)
        return len(all_services - active)


class AggregationEngine:
    """Engine for aggregating observations into metrics."""

    def __init__(self, config_loader: ConfigLoader):
        self.config_loader = config_loader

    def aggregate(
        self,
        observations: list[MetricObservation],
        program_id: str,
        period_start: str,
        period_end: str,
    ) -> ProgramAggregation:
        """Aggregate observations for a program."""
        program = self.config_loader.get_program(program_id)
        if not program:
            raise ValueError(f"Program not found: {program_id}")

        # Group observations by workspace, service, metric
        grouped = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))

        for obs in observations:
            grouped[obs.workspace_id][obs.service_id][obs.metric_id].append(obs)

        # Build workspace aggregations
        workspace_aggregations = []
        for tenant in program.tenants:
            for workspace in tenant.workspaces:
                ws_agg = self._aggregate_workspace(
                    workspace.id,
                    workspace.name,
                    tenant.id,
                    tenant.name,
                    grouped.get(workspace.id, {}),
                )
                workspace_aggregations.append(ws_agg)

        # Build program aggregation
        program_agg = ProgramAggregation(
            program_id=program.id,
            program_name=program.name,
            period_start=period_start,
            period_end=period_end,
            workspaces=workspace_aggregations,
        )

        # Generate warnings
        self._generate_warnings(program_agg)

        return program_agg

    def _aggregate_workspace(
        self,
        workspace_id: str,
        workspace_name: str,
        tenant_id: str,
        tenant_name: str,
        service_observations: dict[str, dict[str, list[MetricObservation]]],
    ) -> WorkspaceAggregation:
        """Aggregate observations for a single workspace."""
        service_aggregations = []

        for service in self.config_loader.services:
            svc_obs = service_observations.get(service.id, {})
            metric_aggregations = []

            for metric in service.metrics:
                obs_list = svc_obs.get(metric.id, [])
                strategy = get_strategy(metric.aggregation)
                result = strategy.aggregate(obs_list)

                metric_aggregations.append(
                    MetricAggregation(
                        service_id=service.id,
                        metric_id=metric.id,
                        metric_name=metric.name,
                        category=metric.category,
                        unit=metric.unit,
                        aggregation=metric.aggregation,
                        result=result,
                    )
                )

            service_aggregations.append(
                ServiceAggregation(
                    service_id=service.id,
                    service_name=service.name,
                    metrics=metric_aggregations,
                )
            )

        return WorkspaceAggregation(
            workspace_id=workspace_id,
            workspace_name=workspace_name,
            tenant_id=tenant_id,
            tenant_name=tenant_name,
            services=service_aggregations,
        )

    def _generate_warnings(self, program_agg: ProgramAggregation) -> None:
        """Generate warnings for the program aggregation."""
        for ws in program_agg.workspaces:
            for svc in ws.services:
                for metric in svc.metrics:
                    if not metric.has_data:
                        if metric.result.missing_count > 0:
                            program_agg.warnings.append(
                                f"Missing data for {ws.workspace_name}/{svc.service_name}/{metric.metric_name}"
                            )
                        elif metric.result.not_instrumented_count > 0:
                            program_agg.warnings.append(
                                f"Not instrumented: {ws.workspace_name}/{svc.service_name}/{metric.metric_name}"
                            )
                        elif metric.result.not_applicable_count > 0:
                            program_agg.warnings.append(
                                f"Not applicable: {ws.workspace_name}/{svc.service_name}/{metric.metric_name}"
                            )

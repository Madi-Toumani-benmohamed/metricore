"""Reporting engine - builds the final report data model."""

from dataclasses import dataclass, field
from datetime import datetime

from reporting.config.loader import ConfigLoader
from reporting.domain.aggregation.engine import (
    AggregationEngine,
    MetricAggregation,
    ProgramAggregation,
    WorkspaceAggregation,
)
from reporting.domain.models import (
    ClassificationLevel,
    MetricCategory,
)


@dataclass
class WorkspaceReportData:
    """Workspace data for report rendering."""

    workspace_id: str
    workspace_name: str
    tenant_id: str
    tenant_name: str
    service_count: int
    active_service_count: int
    functional_metrics: list[MetricAggregation] = field(default_factory=list)
    technical_metrics: list[MetricAggregation] = field(default_factory=list)
    unavailable_metrics: list[MetricAggregation] = field(default_factory=list)

    @property
    def has_data(self) -> bool:
        return any(m.has_data for m in self.functional_metrics + self.technical_metrics)


@dataclass
class ServiceSummary:
    """Service summary for executive view."""

    service_id: str
    service_name: str
    total_requests: float | None = None
    avg_cpu: float | None = None
    max_memory: float | None = None
    storage_used: float | None = None
    classification: ClassificationLevel | None = None
    workspace_count: int = 0
    active_workspace_count: int = 0

    @property
    def is_active(self) -> bool:
        return self.active_workspace_count > 0


@dataclass
class ReportData:
    """Complete report data for PDF rendering."""

    program_id: str
    program_name: str
    program_description: str | None
    period_start: str
    period_end: str
    generated_at: str
    report_title: str
    report_version: str
    workspace_count: int
    service_count: int
    active_service_count: int
    inactive_service_count: int
    data_coverage_ratio: float
    workspaces: list[WorkspaceReportData] = field(default_factory=list)
    service_summaries: list[ServiceSummary] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    methodology: str = ""


class ReportingEngine:
    """Build report data from aggregations."""

    def __init__(self, config_loader: ConfigLoader):
        self.config_loader = config_loader
        self.aggregation_engine = AggregationEngine(config_loader)

    def build_report(
        self,
        observations: list,
        program_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> ReportData:
        """Build complete report data for a program."""
        program = self.config_loader.get_program(program_id)
        if not program:
            raise ValueError(f"Program not found: {program_id}")

        # Run aggregation
        program_agg = self.aggregation_engine.aggregate(
            observations,
            program_id,
            period_start.isoformat(),
            period_end.isoformat(),
        )

        # Build workspace report data
        workspaces = []
        for ws_agg in program_agg.workspaces:
            ws_data = self._build_workspace_data(ws_agg)
            workspaces.append(ws_data)

        # Build service summaries
        service_summaries = self._build_service_summaries(program_agg)

        # Calculate coverage
        total_observations = sum(
            len(ws.functional_metrics) + len(ws.technical_metrics) + len(ws.unavailable_metrics)
            for ws in workspaces
        )
        available_observations = sum(
            sum(1 for m in ws.functional_metrics if m.has_data)
            + sum(1 for m in ws.technical_metrics if m.has_data)
            for ws in workspaces
        )
        coverage = available_observations / total_observations if total_observations > 0 else 0.0

        # Build methodology text
        methodology = self._build_methodology()

        return ReportData(
            program_id=program.id,
            program_name=program.name,
            program_description=program.description,
            period_start=period_start.strftime("%Y-%m-%d"),
            period_end=period_end.strftime("%Y-%m-%d"),
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            report_title=self.config_loader.report_config.title,
            report_version="0.1.0",
            workspace_count=program_agg.total_workspace_count(),
            service_count=program_agg.active_service_count() + program_agg.unused_service_count(),
            active_service_count=program_agg.active_service_count(),
            inactive_service_count=program_agg.unused_service_count(),
            data_coverage_ratio=coverage,
            workspaces=workspaces,
            service_summaries=service_summaries,
            warnings=program_agg.warnings,
            methodology=methodology,
        )

    def _build_workspace_data(self, ws_agg: WorkspaceAggregation) -> WorkspaceReportData:
        """Build workspace report data from aggregation."""
        functional_metrics = []
        technical_metrics = []
        unavailable_metrics = []

        for svc_agg in ws_agg.services:
            for metric in svc_agg.metrics:
                if metric.category == MetricCategory.FUNCTIONAL:
                    if metric.has_data:
                        functional_metrics.append(metric)
                    else:
                        unavailable_metrics.append(metric)
                elif metric.has_data:
                    technical_metrics.append(metric)
                else:
                    unavailable_metrics.append(metric)

        active_services = sum(
            1 for svc in ws_agg.services
            if any(m.has_data and m.value is not None and m.value > 0 for m in svc.get_functional_metrics())
        )

        return WorkspaceReportData(
            workspace_id=ws_agg.workspace_id,
            workspace_name=ws_agg.workspace_name,
            tenant_id=ws_agg.tenant_id,
            tenant_name=ws_agg.tenant_name,
            service_count=len(ws_agg.services),
            active_service_count=active_services,
            functional_metrics=functional_metrics,
            technical_metrics=technical_metrics,
            unavailable_metrics=unavailable_metrics,
        )

    def _build_service_summaries(self, program_agg: ProgramAggregation) -> list[ServiceSummary]:
        """Build service summaries across all workspaces."""
        summaries = []

        for service in self.config_loader.services:
            # Aggregate across workspaces
            total_requests = 0.0
            cpu_values = []
            memory_values = []
            storage_values = []
            active_workspaces = 0
            workspace_count = 0

            for ws_agg in program_agg.workspaces:
                svc_agg = ws_agg.get_service(service.id)
                if not svc_agg:
                    continue

                workspace_count += 1

                # Check if service is active in this workspace
                has_activity = False
                for metric in svc_agg.get_functional_metrics():
                    if metric.has_data and metric.value is not None and metric.value > 0:
                        has_activity = True
                        if metric.metric_id == "http_requests":
                            total_requests += metric.value
                        break

                if has_activity:
                    active_workspaces += 1

                # Collect technical metrics
                for metric in svc_agg.get_technical_metrics():
                    if metric.has_data and metric.value is not None:
                        if metric.metric_id == "cpu_usage":
                            cpu_values.append(metric.value)
                        elif metric.metric_id == "memory_usage":
                            memory_values.append(metric.value)
                        elif metric.metric_id == "storage_usage":
                            storage_values.append(metric.value)

            # Classify based on total requests (functional metric)
            classification = None
            if total_requests > 0 and self.config_loader.report_config.classification:
                classification = self.config_loader.report_config.get_classification(total_requests)

            summaries.append(
                ServiceSummary(
                    service_id=service.id,
                    service_name=service.name,
                    total_requests=total_requests if total_requests > 0 else None,
                    avg_cpu=sum(cpu_values) / len(cpu_values) if cpu_values else None,
                    max_memory=max(memory_values) if memory_values else None,
                    storage_used=storage_values[-1] if storage_values else None,
                    classification=classification,
                    workspace_count=workspace_count,
                    active_workspace_count=active_workspaces,
                )
            )

        return summaries

    def _build_methodology(self) -> str:
        """Build methodology section text."""
        lines = [
            "## Méthodologie",
            "",
            "### Période analysée",
            f"Du {self.config_loader.report_config.default_period.replace('_', ' ')}.",
            "",
            "### Sources de données",
            "Les données proviennent de fichiers JSON fictifs générés pour la V1.",
            "Une future version s'interfacera avec Grafana Mimir via PromQL.",
            "",
            "### Définitions des indicateurs",
        ]

        for service in self.config_loader.services:
            for metric in service.metrics:
                lines.append(
                    f"- **{service.name} / {metric.name}** ({metric.id}): "
                    f"{metric.description or 'Pas de description'}. "
                    f"Agrégation: {metric.aggregation.value}. Unité: {metric.unit}."
                )

        lines.extend([
            "",
            "### Règles d'agrégation",
            "- **Counter (somme)**: Les valeurs sont des incréments par fenêtre temporelle, "
            "la somme donne le total sur la période.",
            "- **Gauge (moyenne)**: Moyenne pondérée par la durée des fenêtres d'observation.",
            "- **Gauge (maximum)**: Valeur maximale observée.",
            "- **Gauge (dernière valeur)**: Dernière mesure connue dans la période.",
            "",
            "### Limites des données",
            "- Données entièrement fictives pour la V1.",
            "- Aucune métrique réelle n'a été collectée.",
            "- La couverture des données peut être incomplète.",
            "- Les seuils de classification sont indicatifs.",
            "",
            "Rapport généré le {generated_at}.",
        ])

        return "\n".join(lines)

"""Configuration loader with validation."""

from pathlib import Path
from typing import Any

import yaml

from reporting.domain.models import (
    AggregationMethod,
    ClassificationLevel,
    MetricCategory,
    MetricType,
    OutputConfig,
    Program,
    ReportConfig,
    Service,
    ServiceMetric,
    StorageConfig,
    Tenant,
    Workspace,
)


class ConfigError(Exception):
    """Configuration error with details."""

    def __init__(self, message: str, errors: list[str] | None = None):
        super().__init__(message)
        self.errors = errors or []


class ConfigLoader:
    """Load and validate configuration from YAML files."""

    def __init__(
        self,
        programs_path: Path,
        services_path: Path,
        report_path: Path,
    ):
        self.programs_path = programs_path
        self.services_path = services_path
        self.report_path = report_path
        self._programs: list[Program] | None = None
        self._services: list[Service] | None = None
        self._report_config: ReportConfig | None = None

    def load_all(self) -> None:
        """Load and validate all configuration files."""
        self._programs = self.load_programs()
        self._services = self.load_services()
        self._report_config = self.load_report_config()
        self._validate_cross_references()

    def load_programs(self) -> list[Program]:
        """Load and validate programs.yaml."""
        data = self._load_yaml(self.programs_path)
        if "version" not in data or data["version"] != 1:
            raise ConfigError(f"Invalid or missing version in {self.programs_path}")

        programs = []
        seen_program_ids = set()
        seen_workspace_ids = set()

        for p_data in data.get("programs", []):
            program_id = p_data.get("id")
            if not program_id:
                raise ConfigError("Program missing 'id'")
            if program_id in seen_program_ids:
                raise ConfigError(f"Duplicate program ID: {program_id}")
            seen_program_ids.add(program_id)

            tenants = []
            seen_tenant_ids = set()
            for t_data in p_data.get("tenants", []):
                tenant_id = t_data.get("id")
                if not tenant_id:
                    raise ConfigError(f"Tenant missing 'id' in program {program_id}")
                if tenant_id in seen_tenant_ids:
                    raise ConfigError(f"Duplicate tenant ID: {tenant_id} in program {program_id}")
                seen_tenant_ids.add(tenant_id)

                workspaces = []
                for w_data in t_data.get("workspaces", []):
                    workspace_id = w_data.get("id")
                    if not workspace_id:
                        raise ConfigError(
                            f"Workspace missing 'id' in tenant {tenant_id}, program {program_id}"
                        )
                    if workspace_id in seen_workspace_ids:
                        raise ConfigError(
                            f"Workspace '{workspace_id}' belongs to multiple programs "
                            "(not allowed in V1)"
                        )
                    seen_workspace_ids.add(workspace_id)
                    workspaces.append(
                        Workspace(id=workspace_id, name=w_data.get("name", workspace_id))
                    )

                tenants.append(
                    Tenant(id=tenant_id, name=t_data.get("name", tenant_id), workspaces=workspaces)
                )

            programs.append(
                Program(
                    id=program_id,
                    name=p_data.get("name", program_id),
                    description=p_data.get("description"),
                    tenants=tenants,
                )
            )

        if not programs:
            raise ConfigError("No programs defined")

        self._validate_program_references(programs)
        return programs

    def _validate_program_references(self, programs: list[Program]) -> None:
        """Validate program references."""
        all_workspace_ids = set()
        for program in programs:
            for tenant in program.tenants:
                for ws in tenant.workspaces:
                    if ws.id in all_workspace_ids:
                        raise ConfigError(
                            f"Workspace '{ws.id}' appears in multiple programs (not allowed in V1)"
                        )
                    all_workspace_ids.add(ws.id)

    def load_services(self) -> list[Service]:
        """Load and validate services.yaml."""
        data = self._load_yaml(self.services_path)
        if "version" not in data or data["version"] != 1:
            raise ConfigError(f"Invalid or missing version in {self.services_path}")

        services = []
        seen_service_ids = set()

        for s_data in data.get("services", []):
            service_id = s_data.get("id")
            if not service_id:
                raise ConfigError("Service missing 'id'")
            if service_id in seen_service_ids:
                raise ConfigError(f"Duplicate service ID: {service_id}")
            seen_service_ids.add(service_id)

            metrics = []
            seen_metric_ids = set()
            for m_data in s_data.get("metrics", []):
                metric_id = m_data.get("id")
                if not metric_id:
                    raise ConfigError(f"Metric missing 'id' in service {service_id}")
                if metric_id in seen_metric_ids:
                    raise ConfigError(
                        f"Duplicate metric ID: {metric_id} in service {service_id}"
                    )
                seen_metric_ids.add(metric_id)

                try:
                    metric = ServiceMetric(
                        id=metric_id,
                        name=m_data.get("name", metric_id),
                        category=MetricCategory(m_data.get("category", "functional")),
                        type=MetricType(m_data.get("type", "gauge")),
                        unit=m_data.get("unit", ""),
                        aggregation=AggregationMethod(m_data.get("aggregation", "average")),
                        description=m_data.get("description"),
                    )
                except ValueError as e:
                    raise ConfigError(
                        f"Invalid metric '{metric_id}' in service '{service_id}': {e}"
                    ) from e

                metrics.append(metric)

            services.append(
                Service(
                    id=service_id,
                    name=s_data.get("name", service_id),
                    description=s_data.get("description"),
                    metrics=metrics,
                )
            )

        if not services:
            raise ConfigError("No services defined")

        return services

    def load_report_config(self) -> ReportConfig:
        """Load and validate report.yaml."""
        data = self._load_yaml(self.report_path)
        if "version" not in data or data["version"] != 1:
            raise ConfigError(f"Invalid or missing version in {self.report_path}")

        report_data = data.get("report", {})

        classification = None
        if report_data.get("classification", {}).get("enabled"):
            levels = []
            for l_data in report_data["classification"].get("levels", []):
                levels.append(
                    ClassificationLevel(
                        id=l_data["id"],
                        label=l_data["label"],
                        min=l_data["min"],
                        max=l_data.get("max"),
                    )
                )
            classification = levels

        storage_data = report_data.get("storage", {})
        storage = StorageConfig(
            enabled=storage_data.get("enabled", True),
            provider=storage_data.get("provider", "s3"),
            bucket=storage_data.get("bucket", ""),
            prefix=storage_data.get("prefix", "reports"),
            retention_months=storage_data.get("retention_months", 6),
        )

        output_data = report_data.get("output", {})
        output = OutputConfig(
            directory=output_data.get("directory", "output/reports"),
            filename=output_data.get("filename", "{program_id}_{period_start}_{period_end}.pdf"),
        )

        return ReportConfig(
            title=report_data.get("title", "Service Consumption Report"),
            language=report_data.get("language", "fr"),
            format=report_data.get("format", "A4"),
            default_period=report_data.get("default_period", "previous_calendar_month"),
            classification=classification,
            storage=storage,
            output=output,
        )

    def _validate_cross_references(self) -> None:
        """Validate cross-references between configurations."""
        if not self._programs or not self._services:
            return

        service_ids = {s.id for s in self._services}
        all_workspace_ids = set()
        for program in self._programs:
            all_workspace_ids.update(program.all_workspace_ids())

        # These validations will be done when loading observations
        # but we can check that the configurations are structurally sound

    def _load_yaml(self, path: Path) -> dict[str, Any]:
        """Load YAML file with error handling."""
        if not path.exists():
            raise ConfigError(f"Configuration file not found: {path}")

        try:
            with path.open("r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise ConfigError(f"Invalid YAML in {path}: {e}") from e
        except OSError as e:
            raise ConfigError(f"Cannot read {path}: {e}") from e

    @property
    def programs(self) -> list[Program]:
        if self._programs is None:
            self.load_all()
        return self._programs

    @property
    def services(self) -> list[Service]:
        if self._services is None:
            self.load_all()
        return self._services

    @property
    def report_config(self) -> ReportConfig:
        if self._report_config is None:
            self.load_all()
        return self._report_config

    def get_program(self, program_id: str) -> Program | None:
        """Get program by ID."""
        for program in self.programs:
            if program.id == program_id:
                return program
        return None

    def get_service(self, service_id: str) -> Service | None:
        """Get service by ID."""
        for service in self.services:
            if service.id == service_id:
                return service
        return None

    def get_metric(self, service_id: str, metric_id: str) -> ServiceMetric | None:
        """Get metric by service and metric ID."""
        service = self.get_service(service_id)
        if service:
            return service.get_metric(metric_id)
        return None

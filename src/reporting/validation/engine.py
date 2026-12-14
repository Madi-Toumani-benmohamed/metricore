"""Validation engine for observations."""

from dataclasses import dataclass, field
from datetime import datetime

from reporting.config.loader import ConfigLoader
from reporting.domain.models import (
    MetricObservation,
    ObservationStatus,
)


@dataclass
class ValidationError:
    """A validation error or warning."""

    code: str
    message: str
    severity: str = "error"  # "error" or "warning"
    observation_index: int | None = None
    details: dict = field(default_factory=dict)


@dataclass
class ValidationResult:
    """Result of validation."""

    is_valid: bool
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)
    validated_count: int = 0
    missing_metrics: list[str] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return any(e.severity == "error" for e in self.errors)

    @property
    def has_warnings(self) -> bool:
        return any(e.severity == "warning" for e in self.errors)

    def add_error(self, code: str, message: str, **details) -> None:
        self.errors.append(
            ValidationError(code=code, message=message, severity="error", details=details)
        )
        self.is_valid = False

    def add_warning(self, code: str, message: str, **details) -> None:
        self.errors.append(
            ValidationError(code=code, message=message, severity="warning", details=details)
        )

    def get_all_issues(self) -> list[ValidationError]:
        return self.errors


class ValidationEngine:
    """Validate observations against configuration."""

    def __init__(self, config_loader: ConfigLoader):
        self.config_loader = config_loader

    def validate(
        self,
        observations: list[MetricObservation],
        program_id: str | None = None,
    ) -> ValidationResult:
        """Validate a list of observations."""
        result = ValidationResult(is_valid=True)

        if program_id:
            program = self.config_loader.get_program(program_id)
            if not program:
                result.add_error(
                    "UNKNOWN_PROGRAM", f"Program not found: {program_id}"
                )
                return result
            valid_workspace_ids = set(program.all_workspace_ids())
            valid_tenant_ids = set(program.all_tenant_ids())
        else:
            # Collect all valid workspaces and tenants from all programs
            valid_workspace_ids = set()
            valid_tenant_ids = set()
            for program in self.config_loader.programs:
                valid_workspace_ids.update(program.all_workspace_ids())
                valid_tenant_ids.update(program.all_tenant_ids())

        valid_service_ids = {s.id for s in self.config_loader.services}

        seen_obs_keys: set[tuple] = set()

        for idx, obs in enumerate(observations):
            self._validate_observation(
                obs, idx, valid_workspace_ids, valid_tenant_ids, valid_service_ids, seen_obs_keys, result
            )

        result.validated_count = len(observations)
        return result

    def _validate_observation(
        self,
        obs: MetricObservation,
        index: int,
        valid_workspace_ids: set[str],
        valid_tenant_ids: set[str],
        valid_service_ids: set[str],
        seen_obs_keys: set[tuple],
        result: ValidationResult,
    ) -> None:
        """Validate a single observation."""
        # Check workspace
        if obs.workspace_id not in valid_workspace_ids:
            result.add_error(
                "UNKNOWN_WORKSPACE",
                f"Workspace '{obs.workspace_id}' not found in configuration",
                observation_index=index,
                workspace_id=obs.workspace_id,
            )

        # Check tenant
        if obs.tenant_id not in valid_tenant_ids:
            result.add_warning(
                "UNKNOWN_TENANT",
                f"Tenant '{obs.tenant_id}' not found in configuration",
                observation_index=index,
                tenant_id=obs.tenant_id,
            )

        # Check service
        if obs.service_id not in valid_service_ids:
            result.add_error(
                "UNKNOWN_SERVICE",
                f"Service '{obs.service_id}' not found in catalog",
                observation_index=index,
                service_id=obs.service_id,
            )
            return  # Can't validate metric without service

        # Check metric
        metric = self.config_loader.get_metric(obs.service_id, obs.metric_id)
        if not metric:
            result.add_error(
                "UNKNOWN_METRIC",
                f"Metric '{obs.metric_id}' not defined for service '{obs.service_id}'",
                observation_index=index,
                service_id=obs.service_id,
                metric_id=obs.metric_id,
            )
        else:
            # Validate unit consistency
            if metric.unit and obs.unit != metric.unit:
                result.add_warning(
                    "UNIT_MISMATCH",
                    f"Unit mismatch for {obs.service_id}.{obs.metric_id}: "
                    f"expected '{metric.unit}', got '{obs.unit}'",
                    observation_index=index,
                    expected_unit=metric.unit,
                    actual_unit=obs.unit,
                )

            # Validate status-value consistency
            if obs.status == ObservationStatus.AVAILABLE and obs.value is None:
                result.add_error(
                    "MISSING_VALUE",
                    "Available observation has no value",
                    observation_index=index,
                )
            elif obs.status in (
                ObservationStatus.MISSING,
                ObservationStatus.NOT_APPLICABLE,
                ObservationStatus.NOT_INSTRUMENTED,
            ) and obs.value is not None:
                result.add_warning(
                    "VALUE_WITH_MISSING_STATUS",
                    f"Observation has value but status is '{obs.status.value}'",
                    observation_index=index,
                )

        # Check for duplicates
        obs_key = (
            obs.workspace_id,
            obs.tenant_id,
            obs.service_id,
            obs.metric_id,
            obs.window_start,
            obs.window_end,
        )
        if obs_key in seen_obs_keys:
            result.add_warning(
                "DUPLICATE_OBSERVATION",
                "Duplicate observation (same dimensions and window)",
                observation_index=index,
            )
        else:
            seen_obs_keys.add(obs_key)

        # Check for negative values on counters
        if metric and metric.type.value == "counter" and obs.value is not None and obs.value < 0:
            result.add_warning(
                "NEGATIVE_COUNTER",
                f"Negative value for counter metric: {obs.value}",
                observation_index=index,
                value=obs.value,
            )

    def validate_data_coverage(
        self,
        observations: list[MetricObservation],
        program_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> ValidationResult:
        """Validate data coverage for a program."""
        result = ValidationResult(is_valid=True)

        program = self.config_loader.get_program(program_id)
        if not program:
            result.add_error("UNKNOWN_PROGRAM", f"Program not found: {program_id}")
            return result

        # Check each workspace has observations for expected services
        workspace_ids = program.all_workspace_ids()
        service_ids = {s.id for s in self.config_loader.services}

        # Group observations by workspace and service
        obs_by_ws_service = {}
        for obs in observations:
            key = (obs.workspace_id, obs.service_id)
            if key not in obs_by_ws_service:
                obs_by_ws_service[key] = []
            obs_by_ws_service[key].append(obs)

        # Check coverage
        for ws_id in workspace_ids:
            for svc_id in service_ids:
                key = (ws_id, svc_id)
                if key not in obs_by_ws_service:
                    result.add_warning(
                        "NO_OBSERVATIONS",
                        f"No observations for workspace '{ws_id}', service '{svc_id}'",
                        details={"workspace_id": ws_id, "service_id": svc_id},
                    )
                else:
                    obs_list = obs_by_ws_service[key]
                    # Check if any observation is available
                    has_available = any(o.is_available for o in obs_list)
                    if not has_available:
                        result.add_warning(
                            "INSUFFICIENT_COVERAGE",
                            f"No available data for workspace '{ws_id}', service '{svc_id}'",
                            details={"workspace_id": ws_id, "service_id": svc_id},
                        )

        return result

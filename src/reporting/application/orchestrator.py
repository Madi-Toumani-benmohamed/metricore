"""Application orchestrator - coordinates all components."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import structlog

from reporting.config.loader import ConfigLoader
from reporting.pdf.renderer import PDFRenderer
from reporting.providers.base import DataProvider
from reporting.providers.json_provider import JSONDataProvider
from reporting.reporting.engine import ReportingEngine
from reporting.storage.base import StorageProvider
from reporting.storage.s3_provider import S3StorageProvider
from reporting.validation.engine import ValidationEngine

logger = structlog.get_logger(__name__)


@dataclass
class GenerationResult:
    """Result of a report generation."""

    program_id: str
    pdf_path: Path
    s3_url: str | None = None
    warnings: list[str] = None

    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


@dataclass
class OrchestratorResult:
    """Overall result of the orchestration."""

    success: bool
    results: list[GenerationResult]
    errors: list[str]
    run_id: str
    duration_seconds: float


class OrchestratorError(Exception):
    """Orchestrator error."""

    pass


class ApplicationOrchestrator:
    """Orchestrate the complete report generation pipeline."""

    def __init__(
        self,
        config_dir: Path,
        data_file: Path,
        output_dir: Path,
        s3_bucket: str | None = None,
        s3_prefix: str = "reports",
        s3_region: str | None = None,
        s3_endpoint: str | None = None,
    ):
        self.config_dir = config_dir
        self.data_file = data_file
        self.output_dir = output_dir
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix
        self.s3_region = s3_region
        self.s3_endpoint = s3_endpoint

        self.run_id = str(uuid.uuid4())[:8]
        self.start_time: datetime | None = None

        # Components (initialized lazily)
        self._config_loader: ConfigLoader | None = None
        self._data_provider: DataProvider | None = None
        self._validation_engine: ValidationEngine | None = None
        self._reporting_engine: ReportingEngine | None = None
        self._pdf_renderer: PDFRenderer | None = None
        self._storage_provider: StorageProvider | None = None

    def initialize(self) -> None:
        """Initialize all components."""
        logger.info("initializing_orchestrator", run_id=self.run_id)

        # Config loader
        self._config_loader = ConfigLoader(
            programs_path=self.config_dir / "programs.yaml",
            services_path=self.config_dir / "services.yaml",
            report_path=self.config_dir / "report.yaml",
        )
        self._config_loader.load_all()
        logger.info("config_loaded", programs=len(self._config_loader.programs),
                   services=len(self._config_loader.services))

        # Data provider
        self._data_provider = JSONDataProvider(self.data_file)
        if not self._data_provider.validate_source():
            raise OrchestratorError(f"Data source validation failed: {self.data_file}")
        metadata = self._data_provider.get_source_metadata()
        logger.info("data_source_validated", **metadata)

        # Validation engine
        self._validation_engine = ValidationEngine(self._config_loader)

        # Reporting engine
        self._reporting_engine = ReportingEngine(self._config_loader)

        # PDF renderer
        self._pdf_renderer = PDFRenderer()

        # Storage provider (if S3 configured)
        if self.s3_bucket:
            self._storage_provider = S3StorageProvider(
                bucket=self.s3_bucket,
                prefix=self.s3_prefix,
                region=self.s3_region,
                endpoint_url=self.s3_endpoint,
            )
            logger.info("s3_provider_initialized", bucket=self.s3_bucket, prefix=self.s3_prefix)

    def generate_reports(
        self,
        program_id: str | None = None,
        period_start: datetime | None = None,
        period_end: datetime | None = None,
    ) -> OrchestratorResult:
        """Generate reports for one or all programs."""
        self.start_time = datetime.now()
        logger.info("starting_generation", run_id=self.run_id, program_id=program_id)

        if not self._config_loader:
            self.initialize()

        # Determine period
        if period_start is None or period_end is None:
            # Use dataset period
            metadata = self._data_provider.get_source_metadata()
            dataset_period = metadata.get("period", {})
            if period_start is None:
                period_start = datetime.fromisoformat(dataset_period["start"].replace("Z", "+00:00"))
            if period_end is None:
                period_end = datetime.fromisoformat(dataset_period["end"].replace("Z", "+00:00"))

        logger.info("generation_period", start=period_start.isoformat(), end=period_end.isoformat())

        # Load and validate data
        observations = self._data_provider.load_data(period_start, period_end)
        logger.info("observations_loaded", count=len(observations))

        validation_result = self._validation_engine.validate(observations, program_id)
        if validation_result.has_errors:
            error_msgs = [f"{e.code}: {e.message}" for e in validation_result.errors if e.severity == "error"]
            raise OrchestratorError(f"Validation failed: {'; '.join(error_msgs)}")

        if validation_result.has_warnings:
            for w in validation_result.errors:
                if w.severity == "warning":
                    logger.warning("validation_warning", code=w.code, message=w.message, **w.details)

        # Determine programs to process
        programs_to_process = []
        if program_id:
            program = self._config_loader.get_program(program_id)
            if not program:
                raise OrchestratorError(f"Program not found: {program_id}")
            programs_to_process = [program]
        else:
            programs_to_process = self._config_loader.programs

        logger.info("processing_programs", count=len(programs_to_process))

        # Generate reports
        results = []
        errors = []

        for program in programs_to_process:
            try:
                result = self._generate_single_report(
                    program.id, observations, period_start, period_end
                )
                results.append(result)
                logger.info("report_generated", program_id=program.id, pdf_path=str(result.pdf_path))
            except Exception as e:
                error_msg = f"Program {program.id}: {e}"
                errors.append(error_msg)
                logger.error("generation_failed", program_id=program.id, error=str(e))

        duration = (datetime.now() - self.start_time).total_seconds()

        success = len(errors) == 0 and len(results) > 0

        logger.info("generation_complete", run_id=self.run_id, success=success,
                   reports=len(results), errors=len(errors), duration_seconds=duration)

        return OrchestratorResult(
            success=success,
            results=results,
            errors=errors,
            run_id=self.run_id,
            duration_seconds=duration,
        )

    def _generate_single_report(
        self,
        program_id: str,
        observations: list,
        period_start: datetime,
        period_end: datetime,
    ) -> GenerationResult:
        """Generate report for a single program."""
        # Build report data
        report_data = self._reporting_engine.build_report(
            observations, program_id, period_start, period_end
        )

        # Generate filename
        filename = self._config_loader.report_config.output.filename.format(
            program_id=program_id,
            period_start=period_start.strftime("%Y%m%d"),
            period_end=period_end.strftime("%Y%m%d"),
        )

        output_path = self.output_dir / filename

        # Render PDF
        self._pdf_renderer.render(report_data, output_path)

        # Upload to S3 if configured
        s3_url = None
        if self._storage_provider:
            object_key = self._storage_provider.generate_object_key(
                program_id,
                period_start.strftime("%Y-%m-%d"),
                period_end.strftime("%Y-%m-%d"),
                filename,
            )
            s3_url = self._storage_provider.upload(output_path, object_key)

            # Verify upload
            if not self._storage_provider.verify_upload(object_key, output_path.stat().st_size):
                raise OrchestratorError(f"S3 upload verification failed for {object_key}")

            logger.info("s3_upload_complete", program_id=program_id, s3_url=s3_url)

        return GenerationResult(
            program_id=program_id,
            pdf_path=output_path,
            s3_url=s3_url,
            warnings=report_data.warnings,
        )

"""CLI entry point for platform consumption reporting."""

import sys
from datetime import datetime
from pathlib import Path

import click
import structlog

from reporting.application.orchestrator import ApplicationOrchestrator, OrchestratorError

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(20),  # INFO level
)


@click.command()
@click.option(
    "--config-dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default="config",
    help="Directory containing configuration files (programs.yaml, services.yaml, report.yaml)",
)
@click.option(
    "--data-file",
    type=click.Path(exists=True, file_okay=True, dir_okay=False, path_type=Path),
    default="data/samples/consumption.json",
    help="JSON file containing consumption observations",
)
@click.option(
    "--output-dir",
    type=click.Path(file_okay=False, dir_okay=True, path_type=Path),
    default="output/reports",
    help="Output directory for generated PDFs",
)
@click.option(
    "--program-id",
    type=str,
    help="Specific program ID to generate report for (default: all programs)",
)
@click.option(
    "--period-start",
    type=str,
    help="Period start date (ISO format, e.g., 2026-11-01)",
)
@click.option(
    "--period-end",
    type=str,
    help="Period end date (ISO format, e.g., 2026-12-01)",
)
@click.option(
    "--s3-bucket",
    type=str,
    help="S3 bucket for report storage (optional)",
)
@click.option(
    "--s3-prefix",
    type=str,
    default="reports",
    help="S3 object key prefix",
)
@click.option(
    "--s3-region",
    type=str,
    help="S3 region",
)
@click.option(
    "--s3-endpoint",
    type=str,
    help="S3 endpoint URL (for S3-compatible storage)",
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Enable verbose logging",
)
def main(
    config_dir: Path,
    data_file: Path,
    output_dir: Path,
    program_id: str | None,
    period_start: str | None,
    period_end: str | None,
    s3_bucket: str | None,
    s3_prefix: str,
    s3_region: str | None,
    s3_endpoint: str | None,
    verbose: bool,
) -> None:
    """Generate service consumption reports as PDF."""
    if verbose:
        structlog.configure(
            wrapper_class=structlog.make_filtering_bound_logger(10),  # DEBUG level
        )

    logger = structlog.get_logger()
    logger.info("starting_cli", config_dir=str(config_dir), data_file=str(data_file))

    try:
        # Parse dates
        parsed_start = None
        parsed_end = None
        if period_start:
            parsed_start = datetime.fromisoformat(period_start.replace("Z", "+00:00"))
        if period_end:
            parsed_end = datetime.fromisoformat(period_end.replace("Z", "+00:00"))

        # Create orchestrator
        orchestrator = ApplicationOrchestrator(
            config_dir=config_dir,
            data_file=data_file,
            output_dir=output_dir,
            s3_bucket=s3_bucket,
            s3_prefix=s3_prefix,
            s3_region=s3_region,
            s3_endpoint=s3_endpoint,
        )

        # Initialize and generate
        orchestrator.initialize()
        result = orchestrator.generate_reports(
            program_id=program_id,
            period_start=parsed_start,
            period_end=parsed_end,
        )

        # Print results
        if result.success:
            click.echo(f"[OK] Generation successful (run: {result.run_id})")
            click.echo(f"  Duration: {result.duration_seconds:.1f}s")
            click.echo(f"  Reports generated: {len(result.results)}")

            for r in result.results:
                click.echo(f"  - {r.program_id}: {r.pdf_path}")
                if r.s3_url:
                    click.echo(f"    S3: {r.s3_url}")
                if r.warnings:
                    for w in r.warnings[:3]:
                        click.echo(f"    [!] {w}")
                    if len(r.warnings) > 3:
                        click.echo(f"    ... and {len(r.warnings) - 3} more warnings")

            sys.exit(0)
        else:
            click.echo(f"[FAIL] Generation failed (run: {result.run_id})", err=True)
            click.echo(f"  Duration: {result.duration_seconds:.1f}s", err=True)
            click.echo(f"  Reports generated: {len(result.results)}", err=True)

            for r in result.results:
                click.echo(f"  - {r.program_id}: {r.pdf_path}", err=True)

            for error in result.errors:
                click.echo(f"  [FAIL] {error}", err=True)

            sys.exit(1)

    except OrchestratorError as e:
        logger.error("orchestrator_error", error=str(e))
        click.echo(f"✗ Error: {e}", err=True)
        sys.exit(2)
    except Exception as e:
        logger.exception("unexpected_error")
        click.echo(f"✗ Unexpected error: {e}", err=True)
        sys.exit(3)


if __name__ == "__main__":
    main()

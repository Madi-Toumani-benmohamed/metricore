# AGENTS.md

# Instructions for AI Development Agents

## 1. Mission

You are responsible for implementing the Service Consumption Reporting application.

Your mission is to build a modular application that transforms service consumption data into professional PDF reports, organized by program.

You must follow the functional specifications, technical architecture and data contracts defined in the `docs/` directory.

Do not reinterpret established requirements without identifying the impact and documenting the proposed change.

## 2. Documentation hierarchy

Before making any code changes, read the following documents:

1. `docs/01-product-vision.md`
2. `docs/02-functional-specifications.md`
3. `docs/03-technical-architecture.md`
4. `docs/04-data-model.md`
5. `docs/05-report-design.md`
6. `docs/06-development-roadmap.md`
7. `docs/07-testing-strategy.md`

In case of conflicting requirements:
- Identify the conflicting statements.
- Do not silently choose an interpretation.
- Document the issue.
- Request clarification when the conflict affects implementation.

## 3. Product constraints

The following requirements are mandatory.

### V1 scope

- Input data comes exclusively from fictitious JSON datasets.
- Programs and workspaces are defined in YAML.
- Services and metrics are defined in YAML.
- The application generates one PDF per selected program.
- Reports contain a program summary and workspace-level details.
- Reports are stored in S3.
- Execution is controlled through GitLab CI.
- There is no web administration interface.
- There is no automatic email distribution.
- Grafana and Mimir integration are outside the V1 scope.

Do not implement excluded features unless explicitly requested.

## 4. Architecture rules

The application must use a modular architecture.

Maintain strict separation between:

- Configuration management.
- Data providers.
- Data validation.
- Data normalization.
- Metric aggregation.
- Reporting calculations.
- PDF rendering.
- Storage.
- Application orchestration.

The reporting engine must never depend directly on a specific data provider.

The PDF renderer must never access raw input files.

Storage implementation details must remain isolated from business logic.

Future Mimir integration must be possible without rewriting the reporting engine.

## 5. Technology guidelines

Use the technology stack defined in `docs/03-technical-architecture.md`.

Expected technologies:

- Python.
- Pydantic.
- YAML.
- JSON.
- HTML/CSS PDF rendering.
- Matplotlib.
- boto3.
- pytest.
- Ruff.
- mypy.
- uv.
- Docker.
- GitLab CI.

Do not introduce additional major dependencies without documenting their purpose and impact.

## 6. Configuration rules

All business configuration must be externalized.

Never hardcode:
- Program definitions.
- Workspace assignments.
- Service definitions.
- Metric thresholds.
- Reporting periods.
- S3 bucket names.
- Environment-specific credentials.

Configuration files must be validated before processing begins.

Do not execute arbitrary Python code from YAML configuration.

## 7. Data integrity

Data integrity is a critical requirement.

Never:
- Replace missing observations with zero.
- Invent metric values.
- Infer service usage from unrelated metrics.
- Mix functional and technical indicators into an undocumented score.
- Aggregate incompatible units.
- Treat a gauge as a counter.
- Ignore incomplete data coverage.

Always distinguish:
- Available measurements.
- Zero measurements.
- Missing measurements.
- Non-applicable measurements.
- Non-instrumented metrics.

All aggregation rules must be explicit and tested.

## 8. Reporting requirements

PDF reports must be professional and suitable for executive audiences.

Prioritize:
- Clarity.
- Consistency.
- Readability.
- Accurate figures.
- Useful visualizations.
- Appropriate pagination.

Every chart must have a clear purpose.

Never display misleading comparisons.

All units and measurement periods must be explicit.

## 9. Development methodology

Follow the phases defined in `docs/06-development-roadmap.md`.

Work incrementally.

For each phase:

1. Review the requirements.
2. Identify the implementation tasks.
3. Implement the functionality.
4. Write or update tests.
5. Execute the relevant tests.
6. Run static analysis.
7. Update documentation.
8. Summarize the result.

Do not mark a task as complete without verifying it.

Do not implement the entire application in a single unreviewed development step.

## 10. Code quality

Requirements:

- Use type hints.
- Prefer small, focused modules.
- Avoid unnecessary abstractions.
- Use clear naming conventions.
- Handle errors explicitly.
- Use structured logging.
- Avoid duplicated business logic.
- Keep functions testable.
- Document non-obvious decisions.

Do not introduce generic frameworks when a simple implementation is sufficient.

## 11. Testing requirements

Every business calculation must have unit tests.

Every data provider must have contract tests.

Every major integration must have integration tests.

PDF generation must be tested with representative datasets.

Tests must cover:
- Multiple programs.
- Multiple tenants.
- Multiple workspaces.
- Multiple services.
- Missing metrics.
- Zero values.
- Invalid configurations.
- Incomplete periods.
- S3 failures.

All critical tests must pass before declaring a phase complete.

## 12. Security requirements

- Never commit secrets.
- Use environment variables for credentials.
- Validate file paths.
- Validate external input.
- Do not execute code from configuration files.
- Limit S3 permissions to required operations.
- Avoid sensitive information in logs.
- Pin and audit dependencies.

## 13. GitLab CI requirements

The application must be executable through GitLab CI.

Pipeline parameters must support:
- Program selection.
- Period start.
- Period end.
- Data source selection.

The V1 data source must be JSON.

Generated PDFs must be available as pipeline artifacts and uploaded to S3.

Pipeline failures must return meaningful exit codes.

## 14. Change management

When requirements or architecture need to change:

1. Explain the reason.
2. Identify impacted components.
3. Evaluate compatibility.
4. Update the relevant documentation.
5. Implement the change.
6. Add regression tests.

Never silently modify data contracts or configuration schemas.

## 15. Agent reporting

At the end of each development phase, provide:

- Implemented functionality.
- Files created or modified.
- Tests executed.
- Test results.
- Known limitations.
- Remaining tasks.
- Architectural decisions made.

Clearly distinguish implemented functionality from proposed functionality.

## 16. First execution instructions

Before starting development:

1. Read all project documentation.
2. Identify inconsistencies between specifications.
3. Validate the proposed architecture.
4. Identify unresolved technical decisions.
5. Present a short implementation plan.

Then begin with Phase 0 of the development roadmap.

Do not start Grafana/Mimir integration.

Do not implement an administration interface.

Do not implement email delivery.

The immediate objective is a working V1 capable of generating reliable, professional PDF reports from fictitious JSON data.

---

End of AGENTS.md

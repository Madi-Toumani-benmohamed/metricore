"""Report configuration models."""


from pydantic import BaseModel, Field


class ClassificationLevel(BaseModel):
    """Classification level for service usage."""

    id: str = Field(..., description="Classification identifier")
    label: str = Field(..., description="Human-readable label")
    min: float = Field(..., description="Minimum value (inclusive)")
    max: float | None = Field(None, description="Maximum value (inclusive), None for unbounded")

    def matches(self, value: float) -> bool:
        """Check if a value matches this classification level."""
        if value < self.min:
            return False
        if self.max is not None and value > self.max:
            return False
        return True


class StorageConfig(BaseModel):
    """Storage configuration for reports."""

    enabled: bool = Field(True, description="Whether storage is enabled")
    provider: str = Field("s3", description="Storage provider (s3)")
    bucket: str = Field("", description="S3 bucket name")
    prefix: str = Field("reports", description="Object key prefix")
    retention_months: int = Field(6, description="Minimum retention in months")


class OutputConfig(BaseModel):
    """Output configuration for local files."""

    directory: str = Field("output/reports", description="Output directory")
    filename: str = Field(
        "{program_id}_{period_start}_{period_end}.pdf", description="Filename pattern"
    )


class ReportConfig(BaseModel):
    """Report generation configuration."""

    title: str = Field("Service Consumption Report", description="Report title")
    language: str = Field("fr", description="Report language")
    format: str = Field("A4", description="Paper format")
    default_period: str = Field("previous_calendar_month", description="Default period")
    classification: list[ClassificationLevel] | None = Field(None, description="Classification levels")
    storage: StorageConfig = Field(default_factory=StorageConfig, description="Storage configuration")
    output: OutputConfig = Field(default_factory=OutputConfig, description="Output configuration")

    def get_classification(self, value: float) -> ClassificationLevel | None:
        """Get classification level for a value."""
        if not self.classification:
            return None
        for level in self.classification:
            if level.matches(value):
                return level
        return None

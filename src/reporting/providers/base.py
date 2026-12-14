"""Base data provider interface."""

from abc import ABC, abstractmethod
from datetime import datetime

from reporting.domain.models import MetricObservation


class DataProviderError(Exception):
    """Data provider error."""

    pass


class DataProvider(ABC):
    """Abstract base class for data providers."""

    @abstractmethod
    def load_data(
        self, period_start: datetime, period_end: datetime
    ) -> list[MetricObservation]:
        """Load observations for the given period."""
        pass

    @abstractmethod
    def validate_source(self) -> bool:
        """Validate that the data source is accessible and valid."""
        pass

    @abstractmethod
    def get_source_metadata(self) -> dict:
        """Get metadata about the data source."""
        pass

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Human-readable source name."""
        pass

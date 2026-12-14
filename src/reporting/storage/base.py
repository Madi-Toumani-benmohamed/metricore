"""Base storage provider interface."""

from abc import ABC, abstractmethod
from pathlib import Path


class StorageError(Exception):
    """Storage provider error."""

    pass


class StorageProvider(ABC):
    """Abstract base class for storage providers."""

    @abstractmethod
    def upload(self, local_path: Path, object_key: str) -> str:
        """Upload a file and return the object URL."""
        pass

    @abstractmethod
    def download(self, object_key: str, local_path: Path) -> bool:
        """Download a file. Returns True if successful."""
        pass

    @abstractmethod
    def exists(self, object_key: str) -> bool:
        """Check if an object exists."""
        pass

    @abstractmethod
    def delete(self, object_key: str) -> bool:
        """Delete an object. Returns True if successful."""
        pass

    @abstractmethod
    def generate_object_key(self, program_id: str, period_start: str, period_end: str, filename: str) -> str:
        """Generate a deterministic object key."""
        pass

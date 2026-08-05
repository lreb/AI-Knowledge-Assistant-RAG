from abc import ABC, abstractmethod
from pathlib import Path

from app.models.document import LoadedDocument


class BaseLoader(ABC):
    """Contract every document loader must implement."""

    SUPPORTED: set[str] = set()

    @abstractmethod
    def can_load(self, path: Path) -> bool:
        """Return True if this loader handles the given file."""

    @abstractmethod
    def load(self, path: Path) -> LoadedDocument:
        """Parse the file and return a LoadedDocument.

        Raises:
            FileNotFoundError: if path does not exist.
            ValueError: if the file cannot be parsed.
        """

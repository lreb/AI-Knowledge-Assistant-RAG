from pathlib import Path

from app.loaders.base import BaseLoader
from app.loaders.docx_loader import DocxLoader
from app.loaders.pdf_loader import PdfLoader
from app.loaders.text_loader import TextLoader
from app.models.document import LoadedDocument
from app.utils.logger import logger

_LOADERS: list[BaseLoader] = [
    PdfLoader(),
    DocxLoader(),
    TextLoader(),
]

SUPPORTED_EXTENSIONS: set[str] = {ext for loader in _LOADERS for ext in loader.SUPPORTED}


def load_document(path: Path) -> LoadedDocument:
    """Load a document from disk using the appropriate loader.

    Raises:
        FileNotFoundError: if path does not exist.
        ValueError: if the format is unsupported or the file cannot be parsed.
    """
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    for loader in _LOADERS:
        if loader.can_load(path):
            try:
                return loader.load(path)
            except Exception as exc:
                logger.error(f"Failed to load '{path.name}': {exc}")
                raise

    raise ValueError(
        f"Unsupported file format '{path.suffix}'. "
        f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
    )

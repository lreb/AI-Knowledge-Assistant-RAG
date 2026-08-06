from dataclasses import dataclass, field
from enum import Enum


class DocumentFormat(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MARKDOWN = "md"
    HTML = "html"
    JSON = "json"
    XLSX = "xlsx"
    UNKNOWN = "unknown"


@dataclass
class DocumentMetadata:
    file_path: str
    file_name: str
    format: DocumentFormat
    size_bytes: int
    page_count: int = 0
    title: str = ""
    author: str = ""
    extra: dict = field(default_factory=dict)


@dataclass
class DocumentChunk:
    text: str
    page: int
    metadata: DocumentMetadata
    chunk_index: int = 0


@dataclass
class LoadedDocument:
    metadata: DocumentMetadata
    chunks: list[DocumentChunk]
    raw_text: str = ""

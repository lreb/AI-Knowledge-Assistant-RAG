"""Pydantic request/response schemas for the REST API."""
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

FilterValue = str | int | float | bool
_FILTERS_TYPE_ERROR = "filters values must be string/number/boolean and not object."
_ALLOWED_FILTER_KEYS = {
    "file_path",
    "file_name",
    "page",
    "title",
    "format",
    "chunk_index",
}


def _validate_filters_payload(value: Any) -> Any:
    if value is None:
        return value
    if not isinstance(value, dict):
        raise ValueError(_FILTERS_TYPE_ERROR)

    for key, filter_value in value.items():
        if key not in _ALLOWED_FILTER_KEYS:
            allowed = ", ".join(sorted(_ALLOWED_FILTER_KEYS))
            raise ValueError(
                f"filters keys must be one of: {allowed}."
            )
        if isinstance(filter_value, (str, int, float, bool)):
            continue
        raise ValueError(_FILTERS_TYPE_ERROR)
    return value


class AskRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "question": "What does fault code P0500 mean on a Toyota Tacoma?",
                "top_k": 5,
                "score_threshold": 0.0,
                "filters": {"file_name": "RepairManual.pdf", "page": 421},
            }
        }
    )

    question: str = Field(..., min_length=1, max_length=2000)
    top_k: int | None = Field(None, ge=1, le=20)
    score_threshold: float = Field(0.0, ge=0.0, le=1.0)
    filters: dict[str, FilterValue] | None = Field(
        None,
        description=(
            "Optional metadata equality filters for ChromaDB where-clause, "
            'for example: {"file_name": "RepairManual.pdf"}.'
        ),
        examples=[
            {"file_name": "RepairManual.pdf"},
            {"file_name": "RepairManual.pdf", "page": 421},
            {"format": "pdf"},
        ],
    )

    @field_validator("filters", mode="before")
    @classmethod
    def validate_filters(cls, value: Any) -> Any:
        return _validate_filters_payload(value)


class SourceResponse(BaseModel):
    file_name: str
    file_path: str
    page: int
    score: float


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceResponse]
    elapsed_ms: float
    top_k_used: int


class SearchRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "VSS sensor wiring diagram",
                "top_k": 5,
                "score_threshold": 0.0,
                "filters": {"file_name": "EWD.pdf", "page": 198},
            }
        }
    )

    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(5, ge=1, le=20)
    score_threshold: float = Field(0.0, ge=0.0, le=1.0)
    filters: dict[str, FilterValue] | None = Field(
        None,
        description=(
            "Optional metadata equality filters for ChromaDB where-clause, "
            'for example: {"file_name": "RepairManual.pdf"}.'
        ),
        examples=[
            {"file_name": "EWD.pdf"},
            {"file_name": "EWD.pdf", "page": 198},
            {"format": "pdf"},
        ],
    )

    @field_validator("filters", mode="before")
    @classmethod
    def validate_filters(cls, value: Any) -> Any:
        return _validate_filters_payload(value)


class SearchResultItem(BaseModel):
    text: str
    score: float
    file_name: str
    file_path: str
    page: int
    chunk_index: int


class SearchApiResponse(BaseModel):
    query: str
    results: list[SearchResultItem]
    total_found: int
    search_time_ms: float


class IndexRequest(BaseModel):
    directory: str | None = None


class IndexResponse(BaseModel):
    indexed: int
    failed: int
    skipped: int
    elapsed_ms: float


class HealthResponse(BaseModel):
    status: str
    ollama_reachable: bool
    model: str
    version: str = "0.6.0"

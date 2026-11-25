from pydantic import BaseModel, Field


class ExtractionRequest(BaseModel):
    url: str = Field(max_length=8192, repr=False)
    extractor: str = Field(max_length=50)
    hosts: tuple[str, ...] = Field(min_length=1, max_length=16)
    format: str = Field(max_length=256)
    format_sort: tuple[str, ...] = ()
    provider_headers: frozenset[str] = frozenset()
    max_entries: int = Field(default=1, ge=1, le=100)

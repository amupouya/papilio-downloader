from typing import ClassVar

from pydantic import BaseModel, Field, SecretStr


class ExtractionRequest(BaseModel):
    MAX_ENTRIES: ClassVar[int] = 100

    url: str = Field(max_length=8192, repr=False)
    extractor: str = Field(max_length=50)
    hosts: tuple[str, ...] = Field(min_length=1, max_length=16)
    format: str = Field(max_length=256)
    format_sort: tuple[str, ...] = ()
    provider_headers: frozenset[str] = frozenset()
    max_entries: int = Field(default=1, ge=1, le=MAX_ENTRIES)
    flat_playlist: bool = False
    include_formats: bool = False
    youtube_session: SecretStr | None = Field(
        default=None, max_length=16 * 1024, repr=False, exclude=True
    )

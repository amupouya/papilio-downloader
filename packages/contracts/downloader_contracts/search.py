"""Versioned, metadata-only platform discovery contracts."""

from enum import StrEnum
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SearchPlatform(StrEnum):
    YOUTUBE = "youtube"
    SOUNDCLOUD = "soundcloud"
    PINTEREST = "pinterest"


class SearchQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: SearchPlatform
    query: str = Field(min_length=2, max_length=200)

    @field_validator("query")
    @classmethod
    def normalize(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2 or any(ord(c) < 32 for c in value):
            raise ValueError("invalid_search")
        return value


class SearchMedia(BaseModel):
    url: str = Field(max_length=4096)
    kind: Literal["audio", "video", "image"]


class SearchCover(BaseModel):
    cover_url: str | None = Field(default=None, max_length=2048, repr=False)

    @field_validator("cover_url")
    @classmethod
    def public_image(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parts = urlsplit(value)
        host = (parts.hostname or "").lower()
        domains = ("ytimg.com", "sndcdn.com", "pinimg.com")
        if (
            parts.scheme != "https"
            or parts.username
            or parts.password
            or parts.port not in (None, 443)
            or parts.fragment
            or any(ord(char) < 33 for char in value)
            or not any(
                host == domain or host.endswith("." + domain)
                for domain in domains
            )
        ):
            raise ValueError("invalid_search_cover")
        return value


class SearchResult(SearchCover):
    download_restricted: bool = False
    id: str = Field(min_length=1, max_length=256)
    title: str = Field(max_length=500)
    webpage_url: str = Field(max_length=4096)
    creator: str | None = Field(default=None, max_length=200)
    duration: float | None = Field(default=None, ge=0)
    views: int | None = Field(default=None, ge=0)
    media: list[SearchMedia] = Field(default_factory=list, max_length=100)


class SourceSearchPage(BaseModel):
    results: list[SearchResult] = Field(max_length=200)
    continuation: dict | None = None


class SourceSearchRequest(SearchQuery):
    # Private engine wire contract. Public bot pagination never supplies this.
    continuation: dict | None = None


class SearchHit(SearchCover):
    download_restricted: bool = False
    title: str
    webpage_url: str
    creator: str | None = None
    duration: float | None = None
    views: int | None = None


class SearchView(BaseModel):
    id: str
    platform: SearchPlatform
    query: str
    offset: int
    results: list[SearchHit]
    has_next: bool
    previous_id: str | None = None
    previous_offset: int = 0


class SearchSelection(BaseModel):
    url: str
    webpage_url: str
    title: str

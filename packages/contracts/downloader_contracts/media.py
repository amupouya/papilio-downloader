"""Versioned, bounded public media facts; never an extractor response dump."""

import base64
import binascii
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MediaMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: Literal[1] = 1
    captured_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        max_length=64,
    )
    provider: str = Field(max_length=32)
    title: str | None = Field(default=None, max_length=1000)
    description: str | None = Field(default=None, max_length=30000)
    author: str | None = Field(default=None, max_length=300)
    published_at: str | None = Field(default=None, max_length=64)
    duration: float | None = Field(default=None, ge=0)
    width: int | None = Field(default=None, ge=0)
    height: int | None = Field(default=None, ge=0)
    likes: int | None = Field(default=None, ge=0)
    comments: int | None = Field(default=None, ge=0)
    views: int | None = Field(default=None, ge=0)
    reposts: int | None = Field(default=None, ge=0)
    cover_jpeg: str | None = Field(default=None, max_length=180000, repr=False)
    # Provider extensions are deliberately selected public facts, not raw data.
    facts: dict[str, str | int | float | bool] = Field(
        default_factory=dict, max_length=40
    )

    @field_validator("cover_jpeg")
    @classmethod
    def valid_cover(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                content = base64.b64decode(value, validate=True)
            except (ValueError, binascii.Error):
                raise ValueError("invalid_cover") from None
            if (
                not content.startswith(b"\xff\xd8\xff")
                or len(content) > 128000
            ):
                raise ValueError("invalid_cover")
        return value

    @field_validator("facts")
    @classmethod
    def bounded_facts(cls, values):
        for key, value in values.items():
            if len(key) > 64 or (isinstance(value, str) and len(value) > 2000):
                raise ValueError("invalid_media_fact")
        return values

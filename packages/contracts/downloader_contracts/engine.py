"""Versioned private extraction wire protocol."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from downloader_contracts.api import TransferProgress
from downloader_contracts.media import MediaMetadata
from downloader_contracts.quality import DownloadProfile


class ExtractionRequest(BaseModel):
    profile: DownloadProfile = DownloadProfile.AUTO
    id: UUID
    token: UUID
    url: str = Field(min_length=8, max_length=2048)
    max_bytes: int = Field(ge=1024, le=2_000_000_000)
    fragment_concurrency: int = Field(default=2, ge=1, le=4)
    cookies: str | None = Field(default=None, repr=False, max_length=1_400_000)


class ExtractedMember(BaseModel):
    archive_name: str = Field(min_length=1, max_length=200)
    filename: str = Field(min_length=1, max_length=120)
    bytes: int = Field(gt=0)
    source_url: str | None = Field(default=None, max_length=2048)


class ExtractedArtifact(BaseModel):
    bytes: int = Field(gt=0, le=2_000_065_536)
    filename: str = Field(min_length=1, max_length=120)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_url: str | None = Field(default=None, max_length=2048)
    media: MediaMetadata | None = None
    members: list[ExtractedMember] = Field(default_factory=list, max_length=50)
    cookies: str | None = Field(default=None, repr=False, max_length=1_400_000)


class ExtractionEvent(BaseModel):
    kind: Literal["progress", "artifact", "error"]
    progress: TransferProgress | None = None
    artifact: ExtractedArtifact | None = None
    error: str | None = Field(default=None, max_length=80)

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MusicTrack(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    title: str = Field(min_length=1, max_length=500)
    artist: str = Field(min_length=1, max_length=500)
    provider: str = Field(max_length=32)
    provider_id: str = Field(max_length=100)
    album: str | None = Field(default=None, max_length=500)
    duration: float | None = Field(default=None, ge=0, le=86400)
    isrc: str | None = Field(default=None, max_length=32)
    url: str | None = Field(default=None, max_length=2048)


class MusicSearch(BaseModel):
    query: str = Field(min_length=2, max_length=200)


class MusicResults(BaseModel):
    tracks: list[MusicTrack] = Field(default_factory=list, max_length=10)
    unavailable: list[str] = Field(default_factory=list, max_length=5)


class RecognitionCreate(BaseModel):
    request_key: str = Field(min_length=1, max_length=100)
    url: str = Field(min_length=8, max_length=2048)
    status_message_id: int | None = Field(default=None, gt=0)


class RecognitionView(BaseModel):
    id: UUID
    operation: Literal["recognize", "sources"] = "recognize"
    status_message_id: int | None = Field(default=None, gt=0)
    status: Literal["queued", "processing", "matched", "not_found", "failed"]
    track: MusicTrack | None = None
    matches: list[MusicTrack] = Field(default_factory=list, max_length=10)
    error: str | None = Field(default=None, max_length=64)


class RecognitionNotice(BaseModel):
    owner_id: int = Field(gt=0)
    message_id: int = Field(gt=0)
    result: RecognitionView


class MusicSourceCreate(BaseModel):
    query: str = Field(min_length=2, max_length=200)
    request_key: str = Field(min_length=1, max_length=100)
    status_message_id: int | None = Field(default=None, gt=0)


class LyricsQuery(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    artist: str = Field(min_length=1, max_length=200)
    duration: float | None = Field(default=None, ge=0, le=86400)


class LyricsView(BaseModel):
    title: str
    artist: str
    text: str | None = Field(default=None, max_length=30000)
    synced: str | None = Field(default=None, max_length=50000)
    instrumental: bool = False
    provider: Literal["lrclib"] = "lrclib"
    status: Literal["found", "not_found", "unavailable"]

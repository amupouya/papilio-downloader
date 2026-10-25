"""Private HTTP wire models shared by backend and Telegram gateway."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from downloader_contracts.jobs import JobStatus
from downloader_contracts.media import MediaMetadata
from downloader_contracts.quality import DownloadProfile


class Admission(BaseModel):
    profile: DownloadProfile = DownloadProfile.AUTO
    owner_id: int = Field(gt=0)
    request_key: str = Field(min_length=1, max_length=100)
    url: str = Field(min_length=8, max_length=2048)
    status_message_id: int | None = Field(default=None, gt=0)


class TransferProgress(BaseModel):
    bytes: int = Field(default=0, ge=0)
    speed_bytes_per_second: int | None = Field(default=None, ge=0)
    percent: int | None = Field(default=None, ge=0, le=100)
    basis: Literal["bytes", "items", "parts"] | None = None
    completed_items: int = Field(default=0, ge=0)
    total_items: int | None = Field(default=None, ge=1)
    title: str | None = Field(default=None, max_length=120)


class JobView(BaseModel):
    profile: DownloadProfile = DownloadProfile.AUTO
    id: UUID
    status: JobStatus
    bytes: int = 0
    error: str | None = None
    filename: str = "download.dat"
    status_message_id: int | None = None
    progress: TransferProgress = Field(default_factory=TransferProgress)
    cancel_requested: bool = False
    sent_items: int = Field(default=0, ge=0)
    source_url: str | None = Field(default=None, max_length=2048)
    is_collection: bool = False


class JobPage(BaseModel):
    items: list[JobView]
    offset: int
    has_more: bool


class LibraryItem(BaseModel):
    id: UUID
    filename: str = Field(min_length=1, max_length=120)
    bytes: int = Field(gt=0)
    is_collection: bool = False


class LibraryPage(BaseModel):
    items: list[LibraryItem]
    offset: int = Field(ge=0)
    has_more: bool


class ReplayRequest(BaseModel):
    request_key: str = Field(min_length=1, max_length=100)
    status_message_id: int | None = Field(default=None, gt=0)


class SourceUsage(BaseModel):
    source: Literal[
        "youtube",
        "instagram",
        "twitter",
        "pinterest",
        "soundcloud",
        "spotify",
        "tiktok",
        "radiojavan",
        "direct",
        "other",
    ]
    files: int = Field(ge=0)
    percent_tenths: int = Field(ge=0, le=1000)


class SourceReport(BaseModel):
    total_files: int = Field(ge=0)
    sources: list[SourceUsage] = Field(max_length=10)
    period: Literal["all_time"] = "all_time"


class ProgressNotice(BaseModel):
    owner_id: int = Field(gt=0)
    message_id: int = Field(gt=0)
    job: JobView


class DeliveryRequest(BaseModel):
    cache_url: str | None = Field(default=None, max_length=2048)
    telegram_file_id: str | None = Field(
        default=None, min_length=1, max_length=512, repr=False
    )
    sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    profile: DownloadProfile = DownloadProfile.AUTO
    public_cache: bool = False
    id: UUID
    token: UUID
    owner_id: int = Field(gt=0)
    filename: str = Field(min_length=1, max_length=120)
    bytes: int = Field(gt=0)
    item_index: int | None = Field(default=None, ge=0, le=49)
    total_items: int | None = Field(default=None, ge=2)
    source_url: str | None = Field(default=None, max_length=2048)
    origin_url: str | None = Field(default=None, max_length=2048)
    media: MediaMetadata | None = None


class DeliveryResult(BaseModel):
    telegram_file_id: str | None = Field(
        default=None, min_length=1, max_length=512, repr=False
    )
    bot_id: int | None = Field(default=None, gt=0)
    sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    outcome: str
    message_id: int | None = None


class Notice(BaseModel):
    owner_id: int = Field(gt=0)
    error: str

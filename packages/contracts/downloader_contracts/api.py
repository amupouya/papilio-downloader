"""Private HTTP wire models shared by backend and Telegram gateway."""

from uuid import UUID

from pydantic import BaseModel, Field

from downloader_contracts.jobs import JobStatus


class Admission(BaseModel):
    owner_id: int = Field(gt=0)
    request_key: str = Field(min_length=1, max_length=100)
    url: str = Field(min_length=8, max_length=2048)


class JobView(BaseModel):
    id: UUID
    status: JobStatus
    bytes: int = 0
    error: str | None = None


class DeliveryRequest(BaseModel):
    id: UUID
    token: UUID
    owner_id: int = Field(gt=0)
    filename: str = Field(min_length=1, max_length=120)
    bytes: int = Field(gt=0)


class DeliveryResult(BaseModel):
    outcome: str
    message_id: int | None = None


class Notice(BaseModel):
    owner_id: int = Field(gt=0)
    error: str

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ItemPlan(BaseModel):
    id: str
    job_id: str
    owner_id: int
    artifact_token: str
    item_index: int
    total_items: int
    filename: str
    bytes: int
    created_at: datetime
    source_url: str | None = None
    origin_url: str | None = None
    media: dict | None = None
    status: Literal["pending"] = "pending"


class ItemChange(BaseModel):
    status: Literal["sending", "sent", "rejected", "unknown"]
    receipt: int | None = None


@dataclass(frozen=True)
class ItemRecord:
    id: str
    job_id: str
    owner_id: int
    artifact_token: str
    item_index: int
    total_items: int
    filename: str
    bytes: int
    status: str
    receipt: int | None
    source_url: str | None = None
    origin_url: str | None = None
    media: dict | None = None


@dataclass(frozen=True)
class DeliveredOrigin:
    url: str
    files: int


@dataclass(frozen=True)
class CollectionReceipts:
    sent_items: int
    bytes: int
    last_receipt: int | None


@dataclass(frozen=True)
class CollectionEvidence:
    outcome: Literal["sent", "rejected", "unknown"]
    confirmed: CollectionReceipts

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class DownloadClaim(BaseModel):
    token: str
    lease_until: datetime
    status: Literal["downloading"] = "downloading"
    bytes: int = 0
    progress_percent: None = None
    progress_basis: None = None
    sent_items: int = 0
    completed_items: int = 0
    total_items: None = None
    source_url: None = None
    media: None = None


class DownloadProgress(BaseModel):
    bytes: int


class CollectionProgress(BaseModel):
    bytes: int
    progress_percent: int | None
    progress_basis: str | None
    completed_items: int
    total_items: int | None
    filename: str


class DeliveryPreparation(BaseModel):
    media: dict | None = None
    filename: str
    lease_until: datetime
    status: Literal["delivering"] = "delivering"
    progress_percent: int = 100
    source_url: str | None = None


class DeliveryCount(BaseModel):
    sent_items: int
    lease_until: datetime | None


class DownloadCompletion(BaseModel):
    status: str
    error: str | None
    receipt: int | None
    lease_until: None = None


class QueuedCancellation(BaseModel):
    status: Literal["cancelled"] = "cancelled"


class TransferCancellation(BaseModel):
    cancel_requested: Literal[True] = True


class InterruptedTransfer(BaseModel):
    status: Literal["queued"] = "queued"
    token: None = None


class DeliveryWaiting(BaseModel):
    status: Literal["delivery_queued"] = "delivery_queued"
    lease_until: None = None
    telegram_ready: bool = False


class DeliveryStarted(BaseModel):
    status: Literal["delivering"] = "delivering"
    lease_until: datetime


class PrepareRetry(BaseModel):
    prepare_event_id: str
    status: Literal["queued"] = "queued"
    telegram_ready: Literal[False] = False
    token: None = None
    lease_until: None = None
    error: str | None = None


class ReferenceRetry(BaseModel):
    status: Literal["queued"] = "queued"
    token: None = None
    lease_until: None = None
    error: Literal["telegram_reference_expired"] = "telegram_reference_expired"


class AmbiguousDelivery(BaseModel):
    status: Literal["delivery_unknown"] = "delivery_unknown"
    error: Literal["delivery_unknown"] = "delivery_unknown"
    lease_until: None = None


class SpotifyCollectionChange(BaseModel):
    status: str = "planning"
    bytes: int
    filename: str
    completed_items: int
    sent_items: int
    total_items: int | None
    progress_percent: int | None
    progress_basis: str = "items"
    error: str | None = None
    receipt: int | None = None


class SpotifyCollectionSnapshot(SpotifyCollectionChange):
    playlist: dict


class TransferWaiting(BaseModel):
    status: Literal["waiting_transfer"] = "waiting_transfer"
    waiting_for: str


class TransferReleased(BaseModel):
    status: Literal["queued"] = "queued"
    waiting_for: None = None
    telegram_ready: bool


JobChange = (
    TransferWaiting
    | TransferReleased
    | SpotifyCollectionSnapshot
    | SpotifyCollectionChange
    | DownloadClaim
    | ReferenceRetry
    | DeliveryWaiting
    | DeliveryStarted
    | PrepareRetry
    | DownloadProgress
    | DeliveryPreparation
    | DownloadCompletion
    | QueuedCancellation
    | TransferCancellation
    | CollectionProgress
    | DeliveryCount
)

RecoveryChange = InterruptedTransfer | AmbiguousDelivery

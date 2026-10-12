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
    completed_items: int = 0
    total_items: None = None
    source_url: None = None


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
    filename: str
    lease_until: datetime
    status: Literal["delivering"] = "delivering"
    progress_percent: int = 100
    source_url: str | None = None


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


class AmbiguousDelivery(BaseModel):
    status: Literal["delivery_unknown"] = "delivery_unknown"
    error: Literal["delivery_unknown"] = "delivery_unknown"
    lease_until: None = None


JobChange = (
    DownloadClaim
    | DownloadProgress
    | DeliveryPreparation
    | DownloadCompletion
    | QueuedCancellation
    | TransferCancellation
    | CollectionProgress
)

RecoveryChange = InterruptedTransfer | AmbiguousDelivery

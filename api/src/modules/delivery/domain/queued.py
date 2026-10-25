from datetime import datetime
from uuid import UUID, uuid5

from pydantic import BaseModel

from downloader_contracts.messaging import Message

DELIVERY_GROUP = "downloads.delivery.v1"
DELIVERY_KIND = "download.delivery.v1"
REFERENCE_DELIVERY_KIND = "download.reference.v1"


def delivery_event(work: str, cursor: int, reference: bool = False) -> Message:
    step = str(uuid5(UUID(work), f"deliver:{cursor}"))
    return Message(
        step,
        DELIVERY_GROUP,
        REFERENCE_DELIVERY_KIND if reference else DELIVERY_KIND,
        step,
    )


class WorkChange(BaseModel):
    status: str
    cursor: int
    attempt_token: str | None = None
    lease_until: datetime | None = None

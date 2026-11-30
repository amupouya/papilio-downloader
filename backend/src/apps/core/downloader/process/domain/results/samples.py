from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class TransferProgress:
    position: int
    total_bytes: int | None
    received_bytes: int
    uploaded_bytes: int
    download_rate: float | None
    upload_rate: float | None
    observed_at: datetime
    converting_until: datetime | None = None

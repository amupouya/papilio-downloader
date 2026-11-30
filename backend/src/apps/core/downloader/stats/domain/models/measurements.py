from dataclasses import dataclass

from src.shared.enums.channels import DownloadChannel


@dataclass(frozen=True, slots=True)
class DownloadMeasurements:
    """File outcomes observed during one job, before delivery to the user."""

    channel: DownloadChannel | None
    stored_files: int
    stored_bytes: int

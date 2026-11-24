"""Aggregated delivery evidence for one channel."""

from dataclasses import dataclass

from src.shared.enums.channels import DownloadChannel


@dataclass(frozen=True, slots=True)
class ChannelStats:
    channel: DownloadChannel
    download_count: int
    download_bytes: int

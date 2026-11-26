"""Confirmed download statistics exposed to administrators."""

from papilio.schemas.outputs import BaseOutput

from src.shared.enums.channels import DownloadChannel


class ChannelStatsOutput(BaseOutput):
    channel: DownloadChannel
    download_count: int
    download_bytes: int

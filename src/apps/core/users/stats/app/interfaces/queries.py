"""Reporting over confirmed downloads."""

from collections.abc import Sequence
from typing import Protocol

from src.shared.enums.channels import DownloadChannel

from ...domain.results.channels import ChannelStats


class IUserStats(Protocol):
    async def by_channel(
        self,
        *,
        profile_id: int | None = None,
        channel: DownloadChannel | None = None,
    ) -> Sequence[ChannelStats]: ...

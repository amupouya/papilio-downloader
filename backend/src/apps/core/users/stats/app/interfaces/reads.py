"""Reporting over confirmed downloads."""

from collections.abc import Sequence
from typing import Protocol

from src.apps.core.users.stats.domain.models.channels import ChannelStats
from src.shared.enums.channels import DownloadChannel


class IUserStats(Protocol):
    async def by_channel(
        self,
        *,
        profile_id: int | None = None,
        channel: DownloadChannel | None = None,
    ) -> Sequence[ChannelStats]: ...

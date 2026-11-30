"""Read channel statistics scoped to registered profiles when requested."""

from collections.abc import Sequence

from src.apps.core.users.stats.app.interfaces.repositories import (
    IUserStatRepository,
)
from src.apps.core.users.stats.domain.models.channels import ChannelStats
from src.shared.enums.channels import DownloadChannel


class ChannelStatsReaderService:
    def __init__(self, repo: IUserStatRepository) -> None:
        self.repo = repo

    async def by_channel(
        self,
        *,
        profile_id: int | None = None,
        channel: DownloadChannel | None = None,
    ) -> Sequence[ChannelStats]:
        """Return confirmed counts and byte totals grouped by channel."""
        rows = await self.repo.by_channel(
            profile_id=profile_id, channel=channel
        )
        return rows

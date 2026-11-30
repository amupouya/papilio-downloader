"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Sequence
from typing import Protocol

from src.apps.core.users.stats.domain.models.channels import ChannelStats
from src.apps.core.users.stats.domain.models.db import UserStatModel
from src.shared.enums.channels import DownloadChannel


class IUserStatRepository(Protocol):
    async def by_channel(
        self, *, profile_id: int | None, channel: DownloadChannel | None
    ) -> Sequence[ChannelStats]: ...

    async def get_by_id(self, id: int) -> UserStatModel | None: ...

    async def insert_if_absent(self, data: UserStatModel) -> bool: ...

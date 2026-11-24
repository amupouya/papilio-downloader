"""Registration from an authoritative Telegram start update."""

from typing import Protocol

from ...domain.dtos.start import BotUserStart
from ...domain.models.records import UserProfileModel


class IUserStart(Protocol):
    async def register(self, data: BotUserStart) -> UserProfileModel:
        """Register a profile or refresh its Telegram details."""
        ...

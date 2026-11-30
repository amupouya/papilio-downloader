"""Registration from an authoritative Telegram start update."""

from typing import Protocol

from src.apps.core.users.profiles.domain.models.db import UserProfileModel

from ...domain.dtos.start import BotUserStart


class IUserStart(Protocol):
    async def register(self, data: BotUserStart) -> UserProfileModel:
        """Register a profile or refresh its Telegram details."""
        ...

    async def observe(self, data: BotUserStart) -> UserProfileModel:
        """Register a requester without recording a private start."""
        ...

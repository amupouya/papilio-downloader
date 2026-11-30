from typing import Protocol

from src.apps.telegram.connections.chats.domain.models.observations import (
    ChatInstallationObservation,
)


class IChatInstallations(Protocol):
    async def profile(self, bot_id: int, chat_id: int) -> int | None: ...

    async def observe(
        self, observation: ChatInstallationObservation
    ) -> None: ...


class IChatInstallationRecords(Protocol):
    async def profile(self, bot_id: int, chat_id: int) -> int | None: ...

    async def observe(
        self, observation: ChatInstallationObservation, profile_id: int | None
    ) -> None: ...

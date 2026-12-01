from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import func, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.telegram.connections.chats.domain.models.observations import (
    ChatInstallationObservation,
)

from ..tables import TelegramChatInstallationTable


class ChatInstallationRepository:
    def __init__(self, uow: PGUnitOfWork) -> None:
        self.uow = uow

    async def profile(self, bot_id: int, chat_id: int) -> int | None:
        """Read the current installer for an enabled chat.

        Args:
            bot_id: Internal bot identity.
            chat_id: Telegram group or channel identity.
        Returns:
            Installer profile ID or None for an inactive connection.
        """
        table = TelegramChatInstallationTable
        query = select(col(table.profile_id)).where(
            col(table.bot_id) == bot_id, col(table.chat_id) == chat_id
        )
        result = await self.uow.execute(query)
        return result.scalar_one_or_none()

    async def observe(
        self, observation: ChatInstallationObservation, profile_id: int | None
    ) -> None:
        """Apply a newer membership observation for this bot and chat.

        Args:
            observation: Chat and order of the Telegram update.
            profile_id: Current installer, or None to revoke the connection.
        """
        table = TelegramChatInstallationTable
        statement = insert(table).values(
            bot_id=observation.bot_id,
            chat_id=observation.chat_id,
            profile_id=profile_id,
            observed_at=observation.observed_at,
            update_id=observation.update_id,
        )
        incoming = statement.excluded
        owner = (
            func.coalesce(col(table.profile_id), incoming.profile_id)
            if profile_id is not None
            else None
        )
        statement = statement.on_conflict_do_update(
            index_elements=[col(table.bot_id), col(table.chat_id)],
            set_={
                "profile_id": owner,
                "observed_at": incoming.observed_at,
                "update_id": incoming.update_id,
            },
            where=tuple_(col(table.observed_at), col(table.update_id))
            < tuple_(incoming.observed_at, incoming.update_id),
        )
        await self.uow.execute(statement)

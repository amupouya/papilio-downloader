from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, text

from src.apps.telegram.appearance.emoji.domain.models.changes import (
    TelegramEmojiChangeModel,
)


class TelegramEmojiChangeTable(
    TelegramEmojiChangeModel, BaseTable, table=True
):
    __table_args__ = (
        Index(
            "uq_telegram_emoji_change_active",
            "bot_id",
            "name",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
    )

from datetime import datetime

from papilio.infra.db.schema.fields import (
    BigIntField,
    ForeignKeyField,
    TimestampField,
)
from papilio.infra.db.table import BaseTable


class TelegramChatInstallationTable(BaseTable, table=True):
    bot_id: int = ForeignKeyField(
        "tbl_telegram_bots.id", ondelete="CASCADE", primary_key=True
    )
    chat_id: int = BigIntField(primary_key=True)
    profile_id: int | None = ForeignKeyField(
        "tbl_user_profiles.id",
        ondelete="SET NULL",
        nullable=True,
        default=None,
    )
    observed_at: datetime = TimestampField()
    update_id: int = BigIntField()

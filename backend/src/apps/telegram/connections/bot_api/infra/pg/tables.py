from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, text

from src.apps.telegram.connections.bot_api.domain.models.credentials import (
    BotAPISettingsModel,
)


class BotAPISettingsTable(BotAPISettingsModel, BaseTable, table=True):
    table_name = "tbl_telegram_bot_api_settings"
    __table_args__ = (
        Index(
            "uq_telegram_bot_api_settings_singleton",
            text("(true)"),
            unique=True,
        ),
    )

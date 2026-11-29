from papilio.infra.db.table import BaseTable
from sqlalchemy import Index

from src.apps.telegram.connections.bots.domain.models.records import (
    TelegramBotModel,
)
from src.apps.telegram.connections.bots.domain.models.registration import (
    BotRegistrationModel,
)


class BotRegistrationTable(BotRegistrationModel, BaseTable, table=True):
    pass


class TelegramBotTable(TelegramBotModel, BaseTable, table=True):
    __table_args__ = (Index("ix_telegram_bots_health", "checked_at", "id"),)

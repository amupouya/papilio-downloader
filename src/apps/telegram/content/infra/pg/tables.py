from papilio.infra.db.table import BaseTable

from src.apps.telegram.content.domain.models.records import (
    TelegramContentModel,
)


class TelegramContentTable(TelegramContentModel, BaseTable, table=True):
    table_name = "tbl_telegram_content"

from papilio.infra.db.table import BaseTable

from src.apps.telegram.appearance.content.domain.models.images import (
    TelegramImageModel,
)
from src.apps.telegram.appearance.content.domain.models.records import (
    TelegramContentModel,
)


class TelegramContentTable(TelegramContentModel, BaseTable, table=True):
    table_name = "tbl_telegram_content"


class TelegramImageTable(TelegramImageModel, BaseTable, table=True):
    table_name = "tbl_telegram_images"

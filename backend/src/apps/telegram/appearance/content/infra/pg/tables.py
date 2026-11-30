from papilio.infra.db.table import BaseTable

from src.apps.telegram.appearance.content.domain.models.db import (
    TelegramContentModel,
    TelegramContentPresetModel,
    TelegramImageModel,
)


class TelegramContentTable(TelegramContentModel, BaseTable, table=True):
    table_name = "tbl_telegram_content"


class TelegramContentPresetTable(
    TelegramContentPresetModel, BaseTable, table=True
):
    table_name = "tbl_telegram_content_presets"


class TelegramImageTable(TelegramImageModel, BaseTable, table=True):
    table_name = "tbl_telegram_images"

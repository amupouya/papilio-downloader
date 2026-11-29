from papilio.infra.db.table import BaseTable

from src.apps.telegram.appearance.settings.domain.models.records import (
    TelegramSettingModel,
)


class TelegramSettingTable(TelegramSettingModel, BaseTable, table=True):
    pass

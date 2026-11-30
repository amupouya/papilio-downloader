from papilio.infra.db.table import BaseTable

from src.apps.telegram.appearance.miniapp.domain.models.db import (
    MiniAppAppearanceModel,
)


class MiniAppAppearanceTable(MiniAppAppearanceModel, BaseTable, table=True):
    table_name = "tbl_telegram_mini_app_appearances"

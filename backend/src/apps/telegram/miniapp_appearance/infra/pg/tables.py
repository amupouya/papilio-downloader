from papilio.infra.db.table import BaseTable

from ...domain.models.records import MiniAppAppearanceModel


class MiniAppAppearanceTable(MiniAppAppearanceModel, BaseTable, table=True):
    table_name = "tbl_telegram_mini_app_appearances"

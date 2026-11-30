from papilio.infra.db.table import BaseTable

from ...domain.models.records import UserSettingsModel


class UserSettingsTable(UserSettingsModel, BaseTable, table=True):
    table_name = "tbl_format_preferences"

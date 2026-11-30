from papilio.infra.db.table import BaseTable

from src.apps.core.users.settings.domain.models.db import UserSettingsModel


class UserSettingsTable(UserSettingsModel, BaseTable, table=True):
    table_name = "tbl_format_preferences"

from papilio.infra.db.table import BaseTable

from src.modules.preferences.domain.models import UserPreferenceModel


class UserPreferenceTable(UserPreferenceModel, BaseTable, table=True):
    pass

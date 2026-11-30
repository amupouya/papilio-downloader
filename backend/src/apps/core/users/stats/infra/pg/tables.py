from papilio.infra.db.table import BaseTable

from src.apps.core.users.stats.domain.models.db import UserStatModel


class UserStatTable(UserStatModel, BaseTable, table=True):
    pass

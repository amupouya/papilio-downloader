from papilio.infra.db.table import BaseTable

from src.apps.core.users.totals.domain.models.db import UserTotalModel


class UserTotalTable(UserTotalModel, BaseTable, table=True):
    pass

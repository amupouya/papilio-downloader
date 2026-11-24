from papilio.infra.db.table import BaseTable

from ...domain.models.records import UserTotalModel


class UserTotalTable(UserTotalModel, BaseTable, table=True):
    pass

from papilio.infra.db.table import BaseTable

from ...domain.models.downloads import UserStatModel


class UserStatTable(UserStatModel, BaseTable, table=True):
    pass

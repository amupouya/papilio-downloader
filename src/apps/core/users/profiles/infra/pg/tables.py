from papilio.infra.db.table import BaseTable

from ...domain.models.records import UserProfileModel


class UserProfileTable(UserProfileModel, BaseTable, table=True):
    pass

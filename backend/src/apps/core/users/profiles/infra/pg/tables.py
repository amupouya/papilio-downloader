from papilio.infra.db.table import BaseTable

from src.apps.core.users.profiles.domain.models.db import UserProfileModel


class UserProfileTable(UserProfileModel, BaseTable, table=True):
    pass

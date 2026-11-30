"""Users table with an indexed, required role reference."""

from papilio.infra.db.table import BaseTable

from src.apps.core.access.users.domain.models.db import UserModel


class UserTable(UserModel, BaseTable, table=True):
    pass

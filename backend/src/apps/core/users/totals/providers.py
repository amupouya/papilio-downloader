from dishka import Provider, Scope, provide

from src.apps.core.users.totals.app.interfaces.repositories import (
    IUserTotalRepository,
)

from .app.interfaces.services import IUserTotals
from .app.services.records import UserTotalService
from .infra.pg.repositories.records import UserTotalRepository


class UserTotalProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(UserTotalRepository, provides=IUserTotalRepository)
    service = provide(UserTotalService, provides=IUserTotals)

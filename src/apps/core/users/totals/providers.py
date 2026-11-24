from dishka import Provider, Scope, provide

from .app.interfaces.services import IUserTotals
from .app.services.records import UserTotalService
from .infra.pg.repositories.records import UserTotalRepository


class UserTotalProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(UserTotalRepository)
    service = provide(UserTotalService, provides=IUserTotals)

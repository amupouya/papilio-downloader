from dishka import Provider, Scope, provide

from .app.commands.start import UserStartCommand
from .app.interfaces.commands import IUserStart
from .app.interfaces.queries import IUserProfiles
from .app.queries.records import UserProfileQuery
from .infra.pg.repositories.records import UserProfileRepository


class UserProfileProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(UserProfileRepository)
    start = provide(UserStartCommand, provides=IUserStart)
    query = provide(UserProfileQuery, provides=IUserProfiles)

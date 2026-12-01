from dishka import Provider, Scope, provide

from src.apps.core.users.profiles.app.interfaces.repositories import (
    IUserProfileRepository,
)

from .app.interfaces.reads import IUserProfiles
from .app.interfaces.writes import IUserStart
from .app.services.reader import UserProfileReaderService
from .app.services.start import UserStartService
from .infra.pg.repositories.profiles import UserProfileRepository


class UserProfileProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(UserProfileRepository, provides=IUserProfileRepository)
    start = provide(UserStartService, provides=IUserStart)
    query = provide(UserProfileReaderService, provides=IUserProfiles)

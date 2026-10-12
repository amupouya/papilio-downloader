from dishka import Provider, Scope, alias, provide

from src.modules.source_auth.app.sessions import SourceSessions
from src.modules.source_auth.infra.cipher import AccountCipher
from src.modules.source_auth.infra.mysql import AccountRepository
from src.modules.source_auth.infra.probe import YouTubeSessionProbe
from src.modules.source_auth.interfaces import (
    ISourceSessions,
    SessionCipher,
    SessionData,
    SessionProbe,
)
from src.modules.source_auth.tasks.schedulers import (
    CheckSession,
    ScheduleChecks,
)


class SourceAuthProvider(Provider):
    scope = Scope.REQUEST
    repository = provide(AccountRepository, provides=SessionData)
    cipher = provide(AccountCipher, provides=SessionCipher, scope=Scope.APP)
    probe = provide(
        YouTubeSessionProbe, provides=SessionProbe, scope=Scope.APP
    )
    sessions = provide(SourceSessions)
    contract = alias(SourceSessions, provides=ISourceSessions)
    check = provide(CheckSession)
    schedule = provide(ScheduleChecks)

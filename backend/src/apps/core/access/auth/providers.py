"""Bind password authentication and authorization in request scope."""

from dishka import Provider, Scope, provide

from src.apps.core.access.auth.app.interfaces.repositories import (
    ISessionRepository,
)
from src.apps.core.access.auth.app.interfaces.services import (
    IAdminIdentityService,
    ISessionService,
)
from src.apps.core.access.auth.app.interfaces.writes import (
    IPasswordLoginService,
    ISessionRevocationService,
    ITokenLogoutService,
    ITokenRefreshService,
)
from src.apps.core.access.auth.app.services.identity import (
    AdminIdentityService,
)
from src.apps.core.access.auth.app.services.logout import TokenLogoutService
from src.apps.core.access.auth.app.services.password import (
    PasswordLoginService,
)
from src.apps.core.access.auth.app.services.refresh import TokenRefreshService
from src.apps.core.access.auth.app.services.revoke import (
    SessionRevocationService,
)
from src.apps.core.access.auth.app.services.sessions import SessionService
from src.apps.core.access.auth.infra.pg.repositories.sessions import (
    SessionRepository,
)


class AuthProvider(Provider):
    scope = Scope.REQUEST

    identity = provide(AdminIdentityService, provides=IAdminIdentityService)
    password_login = provide(
        PasswordLoginService, provides=IPasswordLoginService
    )
    session_repo = provide(SessionRepository, provides=ISessionRepository)
    sessions = provide(SessionService, provides=ISessionService)
    session_command = provide(
        SessionRevocationService, provides=ISessionRevocationService
    )
    refresh = provide(TokenRefreshService, provides=ITokenRefreshService)
    logout = provide(TokenLogoutService, provides=ITokenLogoutService)

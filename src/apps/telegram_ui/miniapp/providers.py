from dishka import Provider, Scope, provide

from src.apps.telegram_ui.miniapp.app.interfaces.sessions import (
    IMiniAppProof,
    IMiniAppSessions,
)
from src.apps.telegram_ui.miniapp.app.services.sessions import MiniAppSessions
from src.apps.telegram_ui.miniapp.infra.aiogram.proof import (
    AiogramMiniAppProof,
)


class MiniAppProvider(Provider):
    scope = Scope.REQUEST

    proof = provide(
        AiogramMiniAppProof, provides=IMiniAppProof, scope=Scope.APP
    )
    sessions = provide(MiniAppSessions, provides=IMiniAppSessions)

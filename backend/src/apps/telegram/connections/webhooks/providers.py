from dishka import Provider, Scope, provide

from src.apps.telegram.connections.webhooks.app.executions.changes import (
    WebhookChangeExecution,
)
from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangeExecution,
    IWebhookChangePipeline,
    IWebhookChangeRepository,
    IWebhookChangeService,
)
from src.apps.telegram.connections.webhooks.app.pipelines.changes import (
    WebhookChangePipeline,
)
from src.apps.telegram.connections.webhooks.app.services.changes import (
    WebhookChanges,
)
from src.apps.telegram.connections.webhooks.app.services.edit_changes import (
    WebhookChangeService,
)
from src.apps.telegram.connections.webhooks.app.services.observations import (
    WebhookObservationReaderService,
)
from src.apps.telegram.connections.webhooks.infra.aiogram.observations import (
    TelegramWebhookReader,
)
from src.apps.telegram.connections.webhooks.infra.aiogram.registration import (
    TelegramWebhookGateway,
)

from .app.interfaces.observations import (
    ITelegramWebhookReader,
    IWebhookObservationReaderService,
)
from .app.interfaces.registration import (
    ITelegramWebhookGateway,
)
from .infra.pg.repositories.changes import (
    WebhookChangeRepository,
)


class TelegramWebhookAppProvider(Provider):
    scope = Scope.APP

    gateway = provide(TelegramWebhookGateway, provides=ITelegramWebhookGateway)
    reader = provide(TelegramWebhookReader, provides=ITelegramWebhookReader)
    execution = provide(
        WebhookChangeExecution, provides=IWebhookChangeExecution
    )
    pipeline = provide(WebhookChangePipeline, provides=IWebhookChangePipeline)


class TelegramWebhookRequestProvider(Provider):
    scope = Scope.REQUEST

    observation = provide(
        WebhookObservationReaderService,
        provides=IWebhookObservationReaderService,
    )
    repository = provide(
        WebhookChangeRepository, provides=IWebhookChangeRepository
    )
    changes = provide(WebhookChanges)
    command = provide(WebhookChangeService, provides=IWebhookChangeService)

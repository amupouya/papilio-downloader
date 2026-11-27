from dishka import Provider, Scope, provide

from src.apps.telegram.webhooks.app.commands.changes import (
    WebhookChangeCommand,
)
from src.apps.telegram.webhooks.app.executions.changes import (
    WebhookChangeExecution,
)
from src.apps.telegram.webhooks.app.interfaces.changes import (
    IWebhookChangeCommand,
    IWebhookChangeExecution,
    IWebhookChangePipeline,
    IWebhookChangeRepository,
)
from src.apps.telegram.webhooks.app.interfaces.observations import (
    ITelegramWebhookReader,
    IWebhookObservationQuery,
)
from src.apps.telegram.webhooks.app.interfaces.registration import (
    ITelegramWebhookGateway,
)
from src.apps.telegram.webhooks.app.pipelines.changes import (
    WebhookChangePipeline,
)
from src.apps.telegram.webhooks.app.queries.observations import (
    WebhookObservationQuery,
)
from src.apps.telegram.webhooks.app.services.changes import WebhookChanges
from src.apps.telegram.webhooks.infra.aiogram.observations import (
    TelegramWebhookReader,
)
from src.apps.telegram.webhooks.infra.aiogram.registration import (
    TelegramWebhookGateway,
)
from src.apps.telegram.webhooks.infra.pg.repositories.changes import (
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
        WebhookObservationQuery, provides=IWebhookObservationQuery
    )
    repository = provide(
        WebhookChangeRepository, provides=IWebhookChangeRepository
    )
    changes = provide(WebhookChanges)
    command = provide(WebhookChangeCommand, provides=IWebhookChangeCommand)

from dishka import Provider, Scope, provide

from src.apps.telegram.webhooks.app.interfaces.registration import (
    ITelegramWebhookGateway,
    ITelegramWebhooks,
)
from src.apps.telegram.webhooks.app.services.registration import (
    TelegramWebhooks,
)
from src.apps.telegram.webhooks.infra.aiogram.registration import (
    TelegramWebhookGateway,
)


class TelegramWebhooksProvider(Provider):
    scope = Scope.APP

    gateway = provide(TelegramWebhookGateway, provides=ITelegramWebhookGateway)
    webhooks = provide(
        TelegramWebhooks, provides=ITelegramWebhooks, scope=Scope.REQUEST
    )

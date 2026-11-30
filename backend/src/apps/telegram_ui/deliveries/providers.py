from dishka import Provider, Scope, provide

from src.apps.telegram_ui.deliveries.app.commands.admission import (
    TelegramAdmission,
)
from src.apps.telegram_ui.deliveries.app.commands.completion import (
    TelegramDeliveryCompletion,
)
from src.apps.telegram_ui.deliveries.app.commands.records import (
    TelegramRequests,
)
from src.apps.telegram_ui.deliveries.app.executions.records import (
    TelegramDeliveryExecution,
)
from src.apps.telegram_ui.deliveries.app.interfaces.expirations import (
    ITelegramExpiryTimer,
    ITelegramMessageRemoval,
)
from src.apps.telegram_ui.deliveries.app.interfaces.progress import (
    ITelegramProgressCards,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramDeliveryExecution,
    ITelegramDeliveryRecords,
    ITelegramDeliveryWorker,
    ITelegramFileDelivery,
    ITelegramRequests,
)
from src.apps.telegram_ui.deliveries.app.pipelines.records import (
    TelegramDeliveryWorker,
)
from src.apps.telegram_ui.deliveries.infra.aiogram.expirations import (
    TelegramMessageRemoval,
)
from src.apps.telegram_ui.deliveries.infra.aiogram.files import (
    TelegramFileDelivery,
)
from src.apps.telegram_ui.deliveries.infra.aiogram.progress import (
    TelegramProgressCards,
)
from src.apps.telegram_ui.deliveries.infra.broker.expirations import (
    TelegramExpiryTimer,
)
from src.apps.telegram_ui.deliveries.infra.pg.repositories.records import (
    TelegramDeliveryRepository,
)


class TelegramDeliveryProvider(Provider):
    scope = Scope.APP

    records = provide(
        TelegramDeliveryRepository,
        provides=ITelegramDeliveryRecords,
        scope=Scope.REQUEST,
    )
    requests = provide(
        TelegramRequests, provides=ITelegramRequests, scope=Scope.REQUEST
    )
    admission = provide(TelegramAdmission, scope=Scope.REQUEST)
    completion = provide(TelegramDeliveryCompletion, scope=Scope.REQUEST)
    execution = provide(
        TelegramDeliveryExecution, provides=ITelegramDeliveryExecution
    )
    gateway = provide(TelegramFileDelivery, provides=ITelegramFileDelivery)
    progress = provide(TelegramProgressCards, provides=ITelegramProgressCards)
    worker = provide(TelegramDeliveryWorker, provides=ITelegramDeliveryWorker)
    expiry_timer = provide(TelegramExpiryTimer, provides=ITelegramExpiryTimer)
    message_removal = provide(
        TelegramMessageRemoval, provides=ITelegramMessageRemoval
    )

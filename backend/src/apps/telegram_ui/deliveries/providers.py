from dishka import Provider, Scope, provide

from src.apps.telegram_ui.deliveries.app.interfaces.deliveries import (
    ITelegramDeliveryRecords,
    ITelegramDeliveryWorker,
    ITelegramFileDelivery,
    ITelegramRequests,
)
from src.apps.telegram_ui.deliveries.app.interfaces.expirations import (
    ITelegramExpiryTimer,
    ITelegramMessageRemoval,
)
from src.apps.telegram_ui.deliveries.app.interfaces.progress import (
    ITelegramProgressCards,
)
from src.apps.telegram_ui.deliveries.app.pipelines.delivery import (
    TelegramDeliveryWorker,
)
from src.apps.telegram_ui.deliveries.app.services.admission import (
    TelegramAdmission,
)
from src.apps.telegram_ui.deliveries.app.services.completion import (
    TelegramDeliveryCompletion,
)
from src.apps.telegram_ui.deliveries.app.services.edit import TelegramRequests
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
from src.apps.telegram_ui.deliveries.infra.pg.repositories.deliveries import (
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
    gateway = provide(TelegramFileDelivery, provides=ITelegramFileDelivery)
    progress = provide(TelegramProgressCards, provides=ITelegramProgressCards)
    worker = provide(TelegramDeliveryWorker, provides=ITelegramDeliveryWorker)
    expiry_timer = provide(TelegramExpiryTimer, provides=ITelegramExpiryTimer)
    message_removal = provide(
        TelegramMessageRemoval, provides=ITelegramMessageRemoval
    )

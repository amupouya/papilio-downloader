from typing import Annotated

from dishka import FromDishka
from papilio_tasks.apps.schedulers import TaskRouter
from pydantic import Field

from src.apps.telegram_ui.deliveries.app.interfaces.deliveries import (
    ITelegramDeliveryWorker,
)
from src.apps.telegram_ui.deliveries.infra.broker.config import BrokerConfig
from src.apps.telegram_ui.deliveries.infra.broker.tasks import deliver_files

router = TaskRouter()


@router.task(deliver_files, schedule=BrokerConfig.delivery_schedule)
async def deliver(
    limit: Annotated[int, Field(ge=1, le=16)],
    *,
    worker: FromDishka[ITelegramDeliveryWorker],
) -> int:
    """Run a bounded send tick independently of webhook requests."""
    result = await worker.run(limit)
    return result

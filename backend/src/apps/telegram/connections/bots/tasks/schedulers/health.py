from typing import Annotated

from dishka import FromDishka
from papilio_tasks.apps.schedulers import TaskRouter
from pydantic import Field

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBotHealth,
)
from src.apps.telegram.connections.bots.infra.broker.config import BrokerConfig
from src.apps.telegram.connections.bots.infra.broker.tasks import observe_bots

router = TaskRouter()


@router.task(observe_bots, schedule=BrokerConfig.observation_schedule)
async def observe(
    limit: Annotated[int, Field(ge=1, le=64)],
    *,
    health: FromDishka[ITelegramBotHealth],
) -> int:
    """Refresh a bounded batch of Telegram connection observations."""
    count = await health.refresh(limit)
    return count

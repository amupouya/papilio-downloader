"""Native worker entrypoint for the isolated RabbitMQ transport integration."""

import os

from pydantic import SecretStr

from src.config.settings import TaskSettings
from src.config.task_application import create_task_app

settings = TaskSettings(
    url=os.environ["PD_TEST_RESULT_REDIS_URL"],
    broker_url=SecretStr(os.environ["PD_TEST_RABBIT_URL"]),
    queue_name="downloader.transport.integration",
    schedule_prefix="downloader.transport.schedule",
    result_prefix="downloader.transport.results",
    result_ttl=300,
)
app = create_task_app(settings)
broker, scheduler = app.broker, app.scheduler


@broker.task(task_name="downloader.transport.echo")
async def echo(value: int) -> int:
    return value

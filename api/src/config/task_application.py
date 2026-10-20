"""Compose native Papilio RabbitMQ tasks with Redis scheduling and results."""

from collections.abc import Sequence

from dishka import Provider
from papilio_tasks.apps.lifecycle import Producers
from papilio_tasks.apps.schedulers.application import (
    create_beat,
    create_broker,
)
from papilio_tasks.apps.schedulers.backends.rabbit import (
    RabbitBroker,
    RabbitQueue,
)
from papilio_tasks.apps.schedulers.redis import SchedulerApplication
from papilio_tasks.apps.schedulers.registry.rabbit import RabbitRegistrar
from papilio_tasks.apps.taskiq import worker_producers
from papilio_tasks.infra.taskiq.sources.backends.redis import RedisSource
from papilio_tasks.infra.taskiq.sources.base import Source
from taskiq.schedule_sources import LabelScheduleSource
from taskiq_redis import RedisAsyncResultBackend

from src.config.settings import TaskSettings


def create_task_app(
    settings: TaskSettings,
    *,
    providers: Sequence[Provider] = (),
    modules: Sequence[str] = (),
) -> SchedulerApplication:
    source = RedisSource(settings.url, prefix=settings.schedule_prefix)
    transport = RabbitBroker(
        settings.broker_url.get_secret_value(),
        queues=[RabbitQueue(name=settings.queue_name)],
        qos=2,
    )
    transport.native.with_result_backend(
        RedisAsyncResultBackend(
            settings.url,
            result_ex_time=settings.result_ttl,
            prefix_str=settings.result_prefix,
        )
    )
    broker = create_broker(
        registrar=RabbitRegistrar(transport),
        providers=providers,
        modules=modules,
        retry_source=source,
    )
    worker_producers(broker, Producers())
    scheduler = create_beat(
        broker, sources=[source, Source(LabelScheduleSource(broker))]
    )
    return SchedulerApplication(broker, scheduler, settings, source)

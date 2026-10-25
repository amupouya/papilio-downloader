import pytest
from pydantic import SecretStr

from src.config.settings import TaskSettings
from src.config.task_application import create_task_app


@pytest.mark.asyncio
async def test_split_lanes_use_native_routing_and_selected_subscriptions(
    monkeypatch,
):
    from dataclasses import replace

    from src.config.providers import task_providers
    from src.config.settings import load_settings
    from src.modules.downloads.tasks.schedulers import (
        PrepareDownload,
        SendPreparedDownload,
        SendReferencedDownload,
    )
    from src.modules.storage.tasks.schedulers import ArchiveAttemptTask

    monkeypatch.setenv("PD_TASK_LANES", "delivery,fast")
    settings = load_settings()
    tasks = replace(settings.tasks, separate_queues=True)
    app = create_task_app(
        tasks, providers=task_providers(settings), modules=settings.app.modules
    )
    try:
        prefix = tasks.queue_name + ":"
        assert app.broker.consume_names == (
            prefix + "delivery",
            prefix + "fast",
        )
        assert app.broker._qos == 1
        assert (
            PrepareDownload.task().labels["queue_name"] == prefix + "transfer"
        )
        assert (
            SendPreparedDownload.task().labels["queue_name"]
            == prefix + "delivery"
        )
        assert (
            SendReferencedDownload.task().labels["queue_name"]
            == prefix + "fast"
        )
        assert (
            ArchiveAttemptTask.task().labels["queue_name"]
            == prefix + "archive"
        )
    finally:
        await app.stop()


@pytest.mark.asyncio
async def test_rabbit_transport_preserves_durable_queue_and_bounded_prefetch():
    settings = TaskSettings(
        url="redis://127.0.0.1:6379/15",
        broker_url=SecretStr("amqp://test:test@127.0.0.1/test"),
        queue_name="test.downloads",
        schedule_prefix="test.schedule",
        result_ttl=300,
    )
    app = create_task_app(settings)
    try:
        assert app.broker.__class__.__module__.startswith("papilio_tasks.")
        native = app.broker
        assert native._qos == 2
        queue = native._task_queues[0]
        assert queue.name == "test.downloads" and queue.durable
        assert not queue.auto_delete
        assert native.result_backend.result_ex_time == 300
    finally:
        await app.stop()


@pytest.mark.asyncio
async def test_all_production_task_classes_bind_to_the_same_rabbit_broker():
    from src.config.providers import task_providers
    from src.config.settings import load_settings
    from src.modules.downloads.tasks.schedulers import Download, Recover
    from src.modules.recognition.tasks.schedulers import RecognizeAudioTask
    from src.modules.storage.tasks.schedulers import (
        ArchiveAttemptTask,
        SweepRecognitionInputs,
    )

    settings = load_settings()
    app = create_task_app(
        settings.tasks,
        providers=task_providers(settings),
        modules=settings.app.modules,
    )
    try:
        assert Download.task().broker is app.broker
        assert Recover.task().broker is app.broker
        assert ArchiveAttemptTask.task().broker is app.broker
        assert RecognizeAudioTask.task().broker is app.broker
        assert SweepRecognitionInputs.task().labels["schedule"] == [
            {"interval": 300}
        ]
        assert Recover.task().labels["schedule"] == [{"interval": 10}]
    finally:
        await app.stop()

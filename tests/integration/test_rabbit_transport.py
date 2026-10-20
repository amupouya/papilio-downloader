"""Native worker, beat and broker-restart test on isolated services."""

import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from taskiq.kicker import AsyncKicker
from taskiq.task import AsyncTaskiqTask


@pytest.mark.asyncio
async def test_confirmed_task_survives_rabbit_restart_and_beat_executes(
    tmp_path,
):
    rabbit = os.getenv("PD_TEST_RABBIT_CONTAINER")
    if not rabbit:
        pytest.skip("Requires an isolated test RabbitMQ and result Redis")
    assert rabbit == "papilio-downloader-rabbit-test"
    assert "127.0.0.1" in os.environ["PD_TEST_RABBIT_URL"]
    assert os.environ["PD_TEST_RESULT_REDIS_URL"].endswith("/15")
    from src.config.task_application import create_task_app
    from tests.rabbit_worker import app, echo, settings

    env = dict(os.environ, PYTHONPATH=".:api:bots:packages/contracts")
    await app.connect()
    confirmed = await echo.kiq(42)
    await app.stop()
    restart = await asyncio.create_subprocess_exec(
        "docker",
        "restart",
        rabbit,
        stdout=asyncio.subprocess.DEVNULL,
    )
    assert await restart.wait() == 0
    log = (tmp_path / "worker.log").open("wb")
    worker = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "taskiq",
        "worker",
        "tests.rabbit_worker:broker",
        "--workers",
        "1",
        "--max-async-tasks",
        "2",
        "--log-level",
        "WARNING",
        env=env,
        stdout=log,
        stderr=log,
    )
    client = create_task_app(settings)
    beat = None
    try:
        result = await AsyncTaskiqTask(
            confirmed.task_id, client.broker.result_backend
        ).wait_result(timeout=40, check_interval=0.1)
        assert not result.is_err and result.return_value == 42
        await client.connect()
        live_restart = await asyncio.create_subprocess_exec(
            "docker",
            "restart",
            rabbit,
            stdout=asyncio.subprocess.DEVNULL,
        )
        assert await live_restart.wait() == 0
        await asyncio.wait_for(client.broker.write_channel.ready(), 40)
        kicker = AsyncKicker(echo.task_name, client.broker, {})
        resumed = await kicker.kiq(99)
        recovered = await resumed.wait_result(timeout=40, check_interval=0.1)
        assert not recovered.is_err and recovered.return_value == 99
        task_id = uuid4().hex
        await (
            echo.kicker()
            .with_task_id(task_id)
            .schedule_by_time(
                client.source.native,
                datetime.now(timezone.utc) + timedelta(seconds=2),
                73,
            )
        )
        beat = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "taskiq",
            "scheduler",
            "tests.rabbit_worker:scheduler",
            "--log-level",
            "WARNING",
            env=env,
            stdout=log,
            stderr=log,
        )
        scheduled = await AsyncTaskiqTask(
            task_id, client.broker.result_backend
        ).wait_result(timeout=40, check_interval=0.1)
        assert not scheduled.is_err and scheduled.return_value == 73
    finally:
        if beat is not None:
            beat.terminate()
            await asyncio.wait_for(beat.wait(), 15)
        worker.terminate()
        await asyncio.wait_for(worker.wait(), 15)
        await client.stop()
        log.close()

"""Real Rabbit workers and MySQL with external source/Telegram doubles."""

import asyncio
import hashlib
import os
import signal
import sys
from pathlib import Path
from uuid import uuid4

import pytest
import yaml
from aiogram.types import FSInputFile
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from pydantic import SecretStr

from downloader_contracts.engine import ExtractedArtifact, ExtractionEvent
from src.config.providers import task_providers
from src.config.settings import DownloaderSettings
from src.config.task_application import create_task_app
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.interfaces import Jobs
from tests.integration.test_delivery_pipeline import (
    TelegramDouble,
    gateway,
    settings,
)

pytestmark = pytest.mark.integration
ENGINE_KEY = "external-test-key-32-characters-long"


class SlowTelegram(TelegramDouble):
    def __init__(self):
        super().__init__()
        self.started, self.release = asyncio.Event(), asyncio.Event()

    async def send_video(self, owner, video, **kwargs):
        if isinstance(video, FSInputFile):
            self.started.set()
            await self.release.wait()
        result = await super().send_video(owner, video, **kwargs)
        return result


async def eventually(operation, predicate, timeout=30):
    async with asyncio.timeout(timeout):
        while True:
            value = await operation()
            if predicate(value):
                return value
            await asyncio.sleep(0.05)


async def test_native_transfer_progresses_during_blocked_upload(
    container, tmp_path
):
    config = await settings(container)
    config.public_coalescing_enabled = True
    socket = Path("/tmp") / ("pd-cap-" + uuid4().hex[:10] + ".sock")
    config.source_engine_socket = socket
    config.source_engine_key = SecretStr(ENGINE_KEY)
    body = b"controlled-external-source-video"
    source_calls = []

    async def extract(request):
        assert request.headers["X-Engine-Key"] == ENGINE_KEY
        value = await request.json()
        source_calls.append(value["id"])
        event = ExtractionEvent(
            kind="artifact",
            artifact=ExtractedArtifact(
                bytes=len(body),
                filename="clip.mp4",
                sha256=hashlib.sha256(body).hexdigest(),
            ),
        )
        return web.Response(
            body=event.model_dump_json().encode() + b"\n" + body
        )

    external = web.Application()
    external.router.add_post("/extract", extract)
    runner = web.AppRunner(external)
    await runner.setup()
    await web.UnixSite(runner, str(socket)).start()
    telegram = SlowTelegram()
    children, logs = [], []
    broker = None
    try:
        async with TestClient(
            TestServer(gateway(config, telegram).app)
        ) as server:
            config.gateway_url = str(server.make_url("")).rstrip("/")
            raw = yaml.safe_load(
                Path(os.environ["PAPILIO_CONFIG"]).read_text()
            )
            raw["downloader"].update(config.model_dump(mode="json"))
            raw["downloader"]["source_engine_key"] = ENGINE_KEY
            raw["downloader"]["service_key"] = (
                config.service_key.get_secret_value()
            )
            raw["downloader"]["source_session_key"] = (
                config.source_session_key.get_secret_value()
            )
            raw["tasks"].update(
                separate_queues=True,
                queue_name="native-cap-" + uuid4().hex[:10],
            )
            path = tmp_path / "native.yml"
            path.write_text(yaml.safe_dump(raw))
            path.chmod(0o600)
            settings_value = DownloaderSettings.model_validate(raw)
            app = create_task_app(
                settings_value.tasks,
                providers=task_providers(settings_value),
                modules=settings_value.app.modules,
            )
            broker = app.broker
            await broker.startup()
            for lanes, concurrency in (
                ("transfer", "1"),
                ("delivery,fast", "2"),
            ):
                log = (tmp_path / (lanes.replace(",", "-") + ".log")).open("w")
                logs.append(log)
                env = dict(
                    os.environ, PAPILIO_CONFIG=str(path), PD_TASK_LANES=lanes
                )
                child = await asyncio.create_subprocess_exec(
                    sys.executable,
                    "-m",
                    "taskiq",
                    "worker",
                    "src.apps.scheduler:broker",
                    "--workers",
                    "1",
                    "--max-async-tasks",
                    concurrency,
                    "--log-level",
                    "WARNING",
                    env=env,
                    stdout=log,
                    stderr=asyncio.subprocess.STDOUT,
                )
                children.append(child)
            seed_url = "https://www.youtube.com/watch?v=zzzzzzzzzzz"
            telegram.release.set()
            async with container() as scope:
                seed = await (await scope.get(Commands)).admit(
                    789, "native:seed", seed_url
                )

            async def read_job(id):
                async with container() as scope:
                    job = await (await scope.get(Jobs)).get(id)
                    return job

            await eventually(
                lambda: read_job(seed.id),
                lambda row: row.status == "completed",
            )
            telegram.release.clear()
            telegram.started.clear()
            async with container() as scope:
                first = await (await scope.get(Commands)).admit(
                    123,
                    "native:one",
                    "https://www.youtube.com/watch?v=abcdefghijk",
                )
            await asyncio.wait_for(telegram.started.wait(), 30)
            async with container() as scope:
                second = await (await scope.get(Commands)).admit(
                    456,
                    "native:two",
                    "https://www.youtube.com/watch?v=lmnopqrstuv",
                )

            async def read_second():
                async with container() as scope:
                    job = await (await scope.get(Jobs)).get(second.id)
                    return job

            ready = await eventually(
                read_second, lambda row: row.status == "delivery_queued"
            )
            assert ready.bytes == len(body) and len(source_calls) == 3
            assert telegram.calls == 1
            async with container() as scope:
                replay = await (await scope.get(Commands)).admit(
                    789, "native:replay", seed_url
                )
                assert replay.telegram_ready
            await eventually(
                lambda: read_job(replay.id),
                lambda row: row.status == "completed",
            )
            assert telegram.replays == 1 and telegram.uploads == 1
            assert len(source_calls) == 3
            telegram.release.set()
            await eventually(
                read_second, lambda row: row.status == "completed"
            )
            async with container() as scope:
                assert (
                    await (await scope.get(Jobs)).get(first.id)
                ).status == "completed"
            assert telegram.uploads == 3
    finally:
        telegram.release.set()
        for child in children:
            if child.returncode is None:
                child.send_signal(signal.SIGTERM)
        if children:
            try:
                await asyncio.wait_for(
                    asyncio.gather(*(child.wait() for child in children)), 10
                )
            except TimeoutError:
                for child in children:
                    if child.returncode is None:
                        child.kill()
                await asyncio.gather(*(child.wait() for child in children))
        for log in logs:
            log.close()
        if broker is not None:
            await broker.shutdown()
        await runner.cleanup()
        socket.unlink(missing_ok=True)

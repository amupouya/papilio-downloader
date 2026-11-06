import asyncio
import hashlib
import os
import time
from unittest.mock import AsyncMock
from uuid import uuid4

import aiohttp
import pytest
from aiohttp import web
from pydantic import SecretStr, ValidationError

from downloader_contracts.engine import ExtractionRequest
from downloader_contracts.media import MediaMetadata
from downloader_contracts.quality import DownloadProfile
from src.apps.unknown_engine import compose
from src.config.settings import Runtime
from src.config.unknown_engine import UnknownEngineSettings
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.app.unknown import UnknownExtraction
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import ExtractionRequired
from src.modules.sources.infra.edge_http import EdgeGateway
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.infra.remote import UnknownRemoteExtractor
from src.modules.sources.infra.warp_readiness import WarpReadiness
from src.modules.storage.infra.files import LocalArtifacts


@pytest.mark.parametrize(
    "field", ["unknown_engine_socket", "unknown_engine_key"]
)
def test_unknown_route_cannot_be_partially_configured(tmp_path, field):
    with pytest.raises(ValidationError, match="requires socket and key"):
        Runtime(
            service_key="x" * 32,
            **{
                field: tmp_path / "engine.sock"
                if field.endswith("socket")
                else "k" * 32
            },
        )


async def test_unknown_engine_native_di_has_no_database(tmp_path):
    app = await compose(
        UnknownEngineSettings(
            service_key="x" * 32,
            artifact_root=tmp_path,
            socket=tmp_path / "engine.sock",
            readiness=tmp_path / "absent",
        )
    )
    runner = web.AppRunner(app)
    await runner.setup()
    await runner.cleanup()


def test_warp_readiness_expires_and_missing_sidecar_fails_closed(tmp_path):
    path = tmp_path / "ready"
    route = WarpReadiness(path)
    assert not route.ready()
    path.write_bytes(b"ready\n")
    assert route.ready()
    old = time.time() - 16
    os.utime(path, (old, old))
    assert not route.ready()
    future = time.time() + 30
    os.utime(path, (future, future))
    assert not route.ready()
    path.unlink()
    assert not route.ready()


@pytest.mark.parametrize(
    "url,cookies,code",
    [
        ("https://youtube.com/watch?v=example", None, "unsupported_source"),
        ("https://public.example/page", "c2VjcmV0", "source_auth_unavailable"),
        ("http://127.0.0.1/video", None, "unsafe_url"),
        ("https://public.example/page", None, "source_engine_unavailable"),
    ],
)
async def test_unknown_service_never_accepts_credentials_or_other_routes(
    tmp_path,
    url,
    cookies,
    code,
):
    engine = AsyncMock()
    extraction = UnknownExtraction(engine, WarpReadiness(tmp_path / "absent"))
    command = ExtractionRequest(
        id=uuid4(),
        token=uuid4(),
        url=url,
        cookies=cookies,
        max_bytes=50000000,
    )
    with pytest.raises(ValueError, match=code):
        await extraction.execute(command, AsyncMock())
    engine.download.assert_not_awaited()


async def test_unknown_ipc_has_separate_key_integrity_metadata_and_cleanup(
    tmp_path,
):
    helper = tmp_path / "helper"
    helper.mkdir()
    marker = tmp_path / "ready"
    marker.write_bytes(b"ready\n")
    cfg = Runtime(service_key="n" * 32, artifact_root=helper)
    data = b"verified isolated source output"
    metadata = MediaMetadata(provider="other", title="fixture", width=640)

    class Engine:
        async def download(self, id, token, url, progress, **options):
            assert options == {"profile": DownloadProfile.VIDEO_480}
            assert url == "https://public.example/page"
            path = helper / f"{id}-{token}.dat"
            path.write_bytes(data)
            path.with_suffix(".sha256").write_text(
                hashlib.sha256(data).hexdigest()
            )
            return SourceFile(len(data), "video.mp4", media=metadata)

    gateway = EdgeGateway(
        cfg,
        LocalArtifacts(cfg),
        UnknownExtraction(
            Engine(),
            WarpReadiness(marker),
        ),
    )
    runner = web.AppRunner(gateway.app)
    await runner.setup()
    socket = tmp_path / "unknown.sock"
    await web.UnixSite(runner, str(socket)).start()
    receiver = UnknownRemoteExtractor(
        Runtime(
            service_key="x" * 32,
            artifact_root=tmp_path / "worker",
            source_engine_socket=tmp_path / "wrong.sock",
            source_engine_key=SecretStr("wrong" * 8),
            unknown_engine_socket=socket,
            unknown_engine_key=SecretStr("n" * 32),
        )
    )
    try:
        job, token = str(uuid4()), str(uuid4())
        result = await receiver.download(
            job,
            token,
            "https://public.example/page",
            AsyncMock(return_value=True),
            profile=DownloadProfile.VIDEO_480,
        )
        assert result.media == metadata
        assert (
            tmp_path / "worker" / f"{job}-{token}.dat"
        ).read_bytes() == data
        assert not any(p.name != ".artifact-locks" for p in helper.iterdir())
        marker.unlink()
        async with aiohttp.ClientSession(
            connector=aiohttp.UnixConnector(path=str(socket)),
            headers={"X-Engine-Key": "n" * 32},
        ) as client:
            async with client.get("http://unknown/health") as response:
                assert response.status == 503
            command = ExtractionRequest(
                id=uuid4(),
                token=uuid4(),
                url="https://public.example/page",
                max_bytes=50_000_000,
            )
            async with client.post(
                "http://unknown/extract", json=command.model_dump(mode="json")
            ) as response:
                assert response.status == 503
        with pytest.raises(ValueError, match="source_engine_unavailable"):
            await receiver.download(
                str(uuid4()),
                str(uuid4()),
                "https://public.example/page",
                AsyncMock(return_value=True),
            )
    finally:
        await runner.cleanup()


async def test_unknown_remote_retains_shared_heavy_slot_and_provider_routes(
    tmp_path,
):
    cfg = Runtime(
        service_key="x" * 32,
        unknown_engine_socket=tmp_path / "unknown.sock",
        unknown_engine_key="n" * 32,
    )
    process = ExtractorProcess(cfg)
    entered, release = asyncio.Event(), asyncio.Event()

    async def run(id, token, url, progress, **kwargs):
        if "youtube" in url:
            entered.set()
            await release.wait()
        return SourceFile(10, "video.mp4")

    process._run = run
    direct, remote = AsyncMock(), AsyncMock()
    direct.download.side_effect = ExtractionRequired(
        "https://public.example/page"
    )
    remote.download.return_value = SourceFile(10, "video.mp4")
    sources = SourceTransfers(
        direct,
        process,
        process,
        cfg,
        unknown=remote,
        heavy=process,
    )

    async def download(url):
        return await sources.download(
            str(uuid4()),
            str(uuid4()),
            url,
            AsyncMock(return_value=True),
            profile=DownloadProfile.VIDEO_480,
        )

    known = asyncio.create_task(
        download("https://youtube.com/watch?v=example")
    )
    await asyncio.wait_for(entered.wait(), 1)
    unknown = asyncio.create_task(download("https://public.example/page"))
    try:
        await asyncio.sleep(0)
        assert (
            await download("https://soundcloud.com/artist/track")
        ).bytes == 10
        remote.download.assert_not_awaited()
        unknown.cancel()
        with pytest.raises(asyncio.CancelledError):
            await unknown
        remote.download.assert_not_awaited()
        release.set()
        await known
        result = await download("https://public.example/page")
        assert not result.public
        remote.download.assert_awaited_once()
        assert (
            remote.download.call_args.kwargs["profile"]
            == DownloadProfile.VIDEO_480
        )
    finally:
        release.set()
        for task in (known, unknown):
            if not task.done():
                task.cancel()
        await asyncio.gather(known, unknown, return_exceptions=True)


async def test_unknown_service_failure_does_not_fall_back_to_local_extractor(
    tmp_path,
):
    cfg = Runtime(
        service_key="x" * 32,
        unknown_engine_socket=tmp_path / "unknown.sock",
        unknown_engine_key="n" * 32,
    )
    direct, process, remote = AsyncMock(), AsyncMock(), AsyncMock()
    process.heavy_slots = asyncio.Semaphore(1)
    direct.download.side_effect = ExtractionRequired(
        "https://public.example/page"
    )
    remote.download.side_effect = ValueError("source_engine_unavailable")
    sources = SourceTransfers(
        direct, process, process, cfg, unknown=remote, heavy=process
    )
    with pytest.raises(ValueError, match="source_engine_unavailable"):
        await sources.download(
            str(uuid4()),
            str(uuid4()),
            "https://public.example/page",
            AsyncMock(),
        )
    process.download.assert_not_awaited()
    process.normalize.assert_not_awaited()
    assert not process.heavy_slots.locked()


def test_warp_health_command_checks_the_actual_marker_protocol(tmp_path):
    from pathlib import Path

    import yaml

    compose = yaml.safe_load(
        Path("deploy/compose.unknown-warp.yml").read_text()
    )
    command = compose["services"]["warp"]["healthcheck"]["test"]
    marker = tmp_path / "ready"
    marker.write_bytes(b"ready\n")
    code = command[-1].replace("/run/warp-readiness/ready", str(marker))
    exec(code)
    stale = time.time() - 16
    os.utime(marker, (stale, stale))
    with pytest.raises(AssertionError):
        exec(code)


async def test_large_engine_wire_artifact_still_obeys_request_budget(tmp_path):
    from downloader_contracts.engine import ExtractedArtifact, ExtractionEvent
    from src.modules.sources.infra.remote import RemoteExtractor

    event = ExtractionEvent(
        kind="artifact",
        artifact=ExtractedArtifact(
            bytes=50_000_001,
            filename="video.mp4",
            sha256="0" * 64,
        ),
    )

    class Stream:
        async def readline(self):
            return event.model_dump_json().encode() + b"\n"

    receiver = RemoteExtractor(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    command = ExtractionRequest(
        id=uuid4(),
        token=uuid4(),
        url="https://public.example/video",
        max_bytes=50_000_000,
    )
    with pytest.raises(ValueError, match="too_large"):
        await receiver.receive(Stream(), command, AsyncMock())
    assert not any(p.name != ".artifact-locks" for p in tmp_path.iterdir())

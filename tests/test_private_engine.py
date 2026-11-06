import asyncio
import hashlib
from unittest.mock import AsyncMock
from uuid import uuid4

import aiohttp
import pytest
from aiohttp import web
from pydantic import SecretBytes, SecretStr

from downloader_contracts.api import TransferProgress
from downloader_contracts.engine import (
    ExtractedArtifact,
    ExtractionEvent,
    ExtractionRequest,
)
from src.apps.source_engine import compose
from src.config.settings import Runtime
from src.modules.sources.app.edge import EdgeExtraction
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.infra.edge_http import EdgeGateway
from src.modules.sources.infra.remote import RemoteExtractor
from src.modules.storage.infra.files import LocalArtifacts


async def test_private_engine_composition_needs_no_database(tmp_path):
    app = await compose(Runtime(service_key="x" * 32, artifact_root=tmp_path))
    runner = web.AppRunner(app)
    await runner.setup()
    await runner.cleanup()


async def test_private_socket_transport_auth_progress_integrity_cleanup(
    tmp_path,
):
    helper_root = tmp_path / "helper"
    helper_root.mkdir()
    worker_root = tmp_path / "worker"
    cfg = Runtime(service_key="x" * 32, artifact_root=helper_root)
    payload = b"verified engine output"

    class Engine:
        async def download(self, id, token, url, progress, cookies):
            assert cookies.get_secret_value() == b"private-session"
            await progress(
                TransferProgress(bytes=7, percent=30, basis="bytes")
            )
            path = helper_root / f"{id}-{token}.dat"
            path.write_bytes(payload)
            path.with_suffix(".sha256").write_text(
                hashlib.sha256(payload).hexdigest()
            )
            return SourceFile(len(payload), "video.mp4")

    gateway = EdgeGateway(cfg, LocalArtifacts(cfg), EdgeExtraction(Engine()))
    runner = web.AppRunner(gateway.app)
    await runner.setup()
    socket = tmp_path / "engine.sock"
    await web.UnixSite(runner, str(socket)).start()
    try:
        async with aiohttp.ClientSession(
            connector=aiohttp.UnixConnector(path=str(socket))
        ) as client:
            async with client.post("http://engine/extract", json={}) as r:
                assert r.status == 401
        receiver = RemoteExtractor(
            Runtime(
                service_key="x" * 32,
                artifact_root=worker_root,
                source_engine_socket=socket,
                source_engine_key=SecretStr("x" * 32),
            )
        )
        job, token = str(uuid4()), str(uuid4())
        progress = AsyncMock(return_value=True)
        result = await receiver.download(
            job,
            token,
            "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            progress,
            SecretBytes(b"private-session"),
        )
        assert result.filename == "video.mp4"
        assert (worker_root / f"{job}-{token}.dat").read_bytes() == payload
        assert progress.call_args.args[0].percent == 30
        assert not any(
            p.name != ".artifact-locks" for p in helper_root.iterdir()
        )
        async with gateway.capacity:
            async with aiohttp.ClientSession(
                connector=aiohttp.UnixConnector(path=str(socket)),
                headers={"X-Engine-Key": "x" * 32},
            ) as client:
                async with client.post("http://engine/extract", json={}) as r:
                    assert r.status == 503
    finally:
        await runner.cleanup()


@pytest.mark.parametrize("failure", ["short", "extra", "digest", "cancel"])
async def test_incomplete_remote_artifacts_never_become_deliverable(
    tmp_path,
    failure,
):
    data = b"complete-file"
    metadata = (
        ExtractionEvent(
            kind="artifact",
            artifact=ExtractedArtifact(
                bytes=len(data),
                filename="file.mp4",
                sha256=hashlib.sha256(data).hexdigest(),
            ),
        )
        .model_dump_json()
        .encode()
        + b"\n"
    )

    class Stream:
        async def readline(self):
            return metadata

        async def iter_chunked(self, n):
            if failure == "cancel":
                yield data[:2]
                raise asyncio.CancelledError
            yield {
                "short": data[:2],
                "extra": data + b"extra",
                "digest": b"x" * len(data),
            }[failure]

    request = ExtractionRequest(
        id=uuid4(),
        token=uuid4(),
        url="https://youtube.com/watch?v=jNQXAC9IVRw",
        max_bytes=50_000_000,
    )
    engine = RemoteExtractor(
        Runtime(
            service_key="x" * 32,
            artifact_root=tmp_path,
        )
    )
    with pytest.raises(
        asyncio.CancelledError if failure == "cancel" else ValueError
    ):
        await engine.receive(Stream(), request, AsyncMock(return_value=True))
    assert not any(p.name != ".artifact-locks" for p in tmp_path.iterdir())


async def test_private_engine_rejects_other_hosts_before_extraction():
    engine = AsyncMock()
    command = ExtractionRequest(
        id=uuid4(),
        token=uuid4(),
        url="https://example.com/file.mp4",
        max_bytes=50_000_000,
    )
    with pytest.raises(ValueError, match="unsupported_source"):
        await EdgeExtraction(engine).execute(command, AsyncMock())
    engine.download.assert_not_awaited()


@pytest.mark.parametrize("provider", ["youtube.com", "open.spotify.com"])
async def test_source_app_selects_configured_private_engine(
    provider, tmp_path
):
    process, remote = AsyncMock(), AsyncMock()
    remote.download.return_value = SourceFile(10, "file.mp4")
    sources = SourceTransfers(
        AsyncMock(),
        process,
        process,
        Runtime(
            service_key="x" * 32,
            artifact_root=tmp_path,
            source_engine_socket=tmp_path / "engine.sock",
            source_engine_sources=["youtube", "spotify"],
        ),
        remote=remote,
    )
    result = await sources.download(
        str(uuid4()),
        str(uuid4()),
        f"https://{provider}/test",
        AsyncMock(return_value=True),
    )
    assert result.bytes == 10
    remote.download.assert_awaited_once()
    process.download.assert_not_awaited()

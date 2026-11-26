from collections.abc import AsyncGenerator
from hashlib import sha256

import pytest
from anyio import Event, create_task_group, fail_after, sleep

from src.apps.core.storage.files.infra.native.xor import xor_chunk
from src.apps.core.storage.files.infra.s3.client import S3Clients
from src.apps.core.storage.files.infra.s3.multipart import S3Multipart
from src.apps.core.storage.files.routers.streams import RequestBodyStream
from src.apps.core.storage.providers.domain.dtos.configs import S3Config

from .conftest import S3Peer

pytestmark = pytest.mark.integration


class Observer:
    def __init__(self) -> None:
        self.read = 0
        self.written = 0
        self.finished = False

    async def received(self, size: int) -> None:
        self.read += size

    async def uploaded(self, size: int) -> None:
        self.written += size

    async def source_finished(self) -> None:
        self.finished = True


@pytest.mark.parametrize("truncated", [False, True])
async def test_parts_arrive_before_eof_and_incomplete_parts_are_aborted(
    s3_peer: S3Peer, s3_config: S3Config, truncated: bool
) -> None:
    first = b"source-a" * (S3Multipart.part_bytes // 8)
    last = b"source-z"
    allow_eof = Event()
    observer = Observer()

    async def chunks() -> AsyncGenerator[bytes]:
        for i in range(0, len(first), 1024 * 1024):
            yield first[i : i + 1024 * 1024]
        await allow_eof.wait()
        if truncated:
            raise OSError("source disconnected")
        yield last

    async def upload() -> None:
        async with S3Clients() as clients:
            storage = S3Multipart(clients)
            async with RequestBodyStream(
                chunks(), max_bytes=len(first) + len(last)
            ) as source:
                async with storage.prepare(
                    source,
                    s3_config,
                    max_bytes=len(first) + len(last),
                    observer=observer,
                ) as prepared:
                    assert not truncated
                    await prepared.complete()
            content = prepared.content
            stored = s3_peer.path(f"/{s3_config.bucket}/{content.storage_key}")
            masked = stored.read_bytes()
            assert sha256(masked).hexdigest() == content.sha256
            assert (
                xor_chunk(masked, bytes.fromhex(content.nonce), 0)
                == first + last
            )

    async def run() -> None:
        if truncated:
            with pytest.raises(ExceptionGroup) as failure:
                await upload()
            assert failure.value.subgroup(OSError) is not None
        else:
            await upload()

    with fail_after(8):
        async with create_task_group() as tasks:
            tasks.start_soon(run)
            while not s3_peer.part_written.is_set() or observer.written == 0:
                await sleep(0.01)
            assert not observer.finished
            assert observer.read == observer.written == len(first)
            assert s3_peer.parts[1].read_bytes() != first
            allow_eof.set()

    assert observer.finished is not truncated
    assert not s3_peer.parts
    assert s3_peer.aborted.is_set() is truncated
    assert len(list(s3_peer.root.iterdir())) == int(not truncated)

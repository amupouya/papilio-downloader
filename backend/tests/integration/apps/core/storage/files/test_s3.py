from hashlib import sha256
from pathlib import Path

import pytest
from anyio import EndOfStream
from botocore.exceptions import ClientError

from src.apps.core.storage.files.domain.results.staging import StagedFile
from src.apps.core.storage.files.infra.s3.client import S3Clients
from src.apps.core.storage.files.infra.s3.storage import S3FileStorage
from src.apps.core.storage.providers.domain.dtos.configs import S3Config

from .conftest import S3Peer

pytestmark = pytest.mark.integration


async def test_s3_stream_reuses_connection_and_respects_new_credentials(
    s3_peer: S3Peer, s3_config: S3Config, tmp_path: Path
) -> None:
    data = b"stored object" * 7000
    path = tmp_path / "object"
    path.write_bytes(data)
    staged = StagedFile(
        path=path,
        storage_key="test/key",
        sha256=sha256(data).hexdigest(),
        nonce="00" * 32,
        size_bytes=len(data),
        fingerprint=sha256(data).hexdigest(),
    )
    key = staged.storage_key
    async with S3Clients() as clients:
        storage = S3FileStorage(clients)
        assert (
            await storage.save_if_absent(staged, s3_config, storage_key=key)
            == key
        )
        assert (
            await storage.save_if_absent(staged, s3_config, storage_key=key)
            is None
        )
        async with storage.open(s3_config, storage_key=key) as reader:
            assert await reader.receive(7) == data[:7]
            assert b"".join([chunk async for chunk in reader]) == data[7:]
            with pytest.raises(EndOfStream):
                await reader.receive()

        assert len(s3_peer.ports) == 3
        assert len(set(s3_peer.ports)) == 1

        rotated = s3_config.model_copy(
            update={"aws_access_key_id": "rotated-key"}
        )
        async with storage.open(rotated, storage_key=key) as reader:
            assert await reader.receive(4) == data[:4]
        assert s3_peer.access_keys == ["test-key", "rotated-key"]

        with pytest.raises(ClientError, match="NoSuchKey"):
            async with storage.open(s3_config, storage_key="missing"):
                pytest.fail("An absent object was opened")

import asyncio
import hashlib
import time
from pathlib import Path
from uuid import uuid4

from botocore.exceptions import ClientError
from pydantic import SecretStr

from src.config.settings import ObjectStorage, Runtime
from src.modules.storage.domain.collections import ArtifactAttempt
from src.modules.storage.infra.content_objects import ContentAddressedObjects


class MemoryS3:
    def __init__(self):
        self.objects = {}
        self.uploads = 0

    def head_object(self, *, Bucket, Key):
        value = self.objects.get((Bucket, Key))
        if value is None:
            response = {
                "Error": {"Code": "404"},
                "ResponseMetadata": {"HTTPStatusCode": 404},
            }
            raise ClientError(
                response,
                "HeadObject",
            )
        body, metadata = value
        return {"ContentLength": len(body), "Metadata": metadata}

    def upload_file(self, filename, bucket, key, *, ExtraArgs, Config):
        self.uploads += 1
        self.objects[(bucket, key)] = (
            Path(filename).read_bytes(),
            ExtraArgs["Metadata"],
        )


def storage() -> ObjectStorage:
    return ObjectStorage(
        enabled=True,
        endpoint="https://objects.example.test",
        region="test-1",
        bucket="private-media",
        access_key=SecretStr("test-access"),
        secret_key=SecretStr("test-secret"),
    )


def test_same_content_reuses_verified_private_object(tmp_path, monkeypatch):
    client = MemoryS3()
    monkeypatch.setattr(
        "src.modules.storage.infra.content_objects.boto3.client",
        lambda *args, **kwargs: client,
    )
    objects = ContentAddressedObjects(
        Runtime(service_key="x" * 32, artifact_root=tmp_path), storage()
    )
    content = b"same object content"
    ids = (str(uuid4()), str(uuid4()))
    tokens = (str(uuid4()), str(uuid4()))
    for id, token in zip(ids, tokens, strict=True):
        (tmp_path / f"{id}-{token}.dat").write_bytes(content)
        objects.persist(ArtifactAttempt(id, token, 0))

    digest = hashlib.sha256(content).hexdigest()
    key = f"sha256/{digest[:2]}/{digest}"
    assert client.uploads == 1
    assert list(client.objects) == [("private-media", key)]
    assert client.objects[("private-media", key)][0] == content


def test_object_store_upload_can_run_off_event_loop(tmp_path, monkeypatch):
    client = MemoryS3()
    monkeypatch.setattr(
        "src.modules.storage.infra.content_objects.boto3.client",
        lambda *args, **kwargs: client,
    )
    objects = ContentAddressedObjects(
        Runtime(service_key="x" * 32, artifact_root=tmp_path), storage()
    )
    id, token = str(uuid4()), str(uuid4())
    (tmp_path / f"{id}-{token}.dat").write_bytes(b"media")
    ticks = 0

    def blocking_persist(attempt):
        time.sleep(0.05)
        return objects.persist(attempt)

    async def scenario():
        nonlocal ticks
        attempt = ArtifactAttempt(id, token, 0)
        upload = asyncio.create_task(
            asyncio.to_thread(blocking_persist, attempt)
        )
        for _ in range(5):
            await asyncio.sleep(0.005)
            ticks += 1
        await upload

    asyncio.run(scenario())
    assert ticks == 5

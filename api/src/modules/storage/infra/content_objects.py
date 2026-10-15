"""Private, content-addressed object storage for completed media artifacts."""

import hashlib
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import UUID

import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from src.config.settings import ObjectStorage, Runtime


class ContentAddressedObjects:
    def __init__(self, runtime: Runtime, config: ObjectStorage):
        self.root, self.config = runtime.artifact_root, config
        self._client = None
        self._locks: dict[str, tuple[threading.Lock, int]] = {}
        self._locks_guard = threading.Lock()

    def persist(self, id: str, token: str, member_count: int) -> None:
        if not self.config.enabled:
            return
        stem = f"{UUID(id)}-{UUID(token)}"
        directory = self.root / f"{stem}.items"
        if member_count:
            if not 1 <= member_count <= 50 or directory.is_symlink():
                raise ValueError("incomplete_file")
            paths = tuple(
                directory / f"{index}.dat" for index in range(member_count)
            )
        else:
            paths = (self.root / f"{stem}.dat",)
        for path in paths:
            self._persist_file(path)

    def _persist_file(self, path: Path) -> None:
        if path.is_symlink() or not path.is_file():
            raise ValueError("incomplete_file")
        size = path.stat().st_size
        if size <= 0:
            raise ValueError("incomplete_file")
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        key = f"sha256/{digest[:2]}/{digest}"
        with self._key_lock(digest):
            client = self._s3()
            try:
                try:
                    head = client.head_object(
                        Bucket=self.config.bucket, Key=key
                    )
                except ClientError as error:
                    code = str(error.response.get("Error", {}).get("Code", ""))
                    status = error.response.get("ResponseMetadata", {}).get(
                        "HTTPStatusCode"
                    )
                    if (
                        code not in {"404", "NoSuchKey", "NotFound"}
                        and status != 404
                    ):
                        raise
                else:
                    if (
                        head.get("ContentLength") != size
                        or head.get("Metadata", {}).get("sha256") != digest
                    ):
                        raise ValueError("storage_integrity_conflict")
                    return
                client.upload_file(
                    str(path),
                    self.config.bucket,
                    key,
                    ExtraArgs={
                        "Metadata": {"sha256": digest},
                        "ContentType": "application/octet-stream",
                    },
                    Config=TransferConfig(
                        multipart_threshold=8 * 1024 * 1024,
                        multipart_chunksize=8 * 1024 * 1024,
                        max_concurrency=2,
                        use_threads=True,
                    ),
                )
                head = client.head_object(Bucket=self.config.bucket, Key=key)
                if (
                    head.get("ContentLength") != size
                    or head.get("Metadata", {}).get("sha256") != digest
                ):
                    raise ValueError("storage_integrity_conflict")
            except ValueError:
                raise
            except (BotoCoreError, ClientError, OSError):
                raise ValueError("storage_unavailable") from None

    def _s3(self):
        if self._client is None:
            assert self.config.access_key and self.config.secret_key
            self._client = boto3.client(
                "s3",
                endpoint_url=self.config.endpoint,
                region_name=self.config.region,
                aws_access_key_id=self.config.access_key.get_secret_value(),
                aws_secret_access_key=self.config.secret_key.get_secret_value(),
                config=BotoConfig(
                    signature_version="s3v4",
                    s3={"addressing_style": "path"},
                    connect_timeout=5,
                    read_timeout=30,
                    max_pool_connections=8,
                    retries={"mode": "standard", "max_attempts": 3},
                ),
            )
        return self._client

    @contextmanager
    def _key_lock(self, key: str) -> Iterator[None]:
        with self._locks_guard:
            lock, users = self._locks.get(key, (threading.Lock(), 0))
            self._locks[key] = (lock, users + 1)
        lock.acquire()
        try:
            yield
        finally:
            lock.release()
            with self._locks_guard:
                _, users = self._locks[key]
                if users == 1:
                    del self._locks[key]
                else:
                    self._locks[key] = (lock, users - 1)

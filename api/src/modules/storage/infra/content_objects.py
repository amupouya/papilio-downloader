"""Private, content-addressed object storage for completed media artifacts."""

import hashlib
import shutil
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import UUID

import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from src.config.settings import ObjectStorage, Runtime
from src.modules.storage.domain.collections import (
    ArchiveReceipt,
    ArtifactAttempt,
    StoredObject,
)


class ContentAddressedObjects:
    def __init__(self, runtime: Runtime, config: ObjectStorage):
        self.root, self.config = runtime.artifact_root, config
        self._client = None
        self._locks: dict[str, tuple[threading.Lock, int]] = {}
        self._locks_guard = threading.Lock()

    @property
    def enabled(self) -> bool:
        return self.config.enabled

    def persist(self, attempt: ArtifactAttempt) -> ArchiveReceipt:
        stem = f"{UUID(attempt.id)}-{UUID(attempt.token)}"
        directory = self.root / f"{stem}.items"
        if attempt.member_count:
            if not 1 <= attempt.member_count <= 50 or directory.is_symlink():
                raise ValueError("incomplete_file")
            paths = tuple(
                directory / f"{index}.dat"
                for index in range(attempt.member_count)
            )
        else:
            paths = (self.root / f"{stem}.dat",)
        objects = tuple(self._persist_file(path) for path in paths)
        return ArchiveReceipt(attempt.id, attempt.token, objects)

    def _persist_file(self, path: Path) -> StoredObject:
        if path.is_symlink() or not path.is_file():
            raise ValueError("incomplete_file")
        size = path.stat().st_size
        if size <= 0:
            raise ValueError("incomplete_file")
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        checksum_path = path.with_suffix(".sha256")
        if checksum_path.exists():
            if checksum_path.is_symlink() or (
                checksum_path.read_text().strip() != digest
            ):
                raise ValueError("incomplete_file")
        key = f"sha256/{digest[:2]}/{digest}"
        with self._key_lock(digest):
            client = self._s3()
            try:
                exists = True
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
                    exists = False
                else:
                    if (
                        head.get("ContentLength") != size
                        or head.get("Metadata", {}).get("sha256") != digest
                    ):
                        raise ValueError("storage_integrity_conflict")
                if not exists:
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
                    head = client.head_object(
                        Bucket=self.config.bucket, Key=key
                    )
                    if (
                        head.get("ContentLength") != size
                        or head.get("Metadata", {}).get("sha256") != digest
                    ):
                        raise ValueError("storage_integrity_conflict")
            except ValueError:
                raise
            except (BotoCoreError, ClientError, OSError):
                raise ValueError("storage_unavailable") from None
        return StoredObject(key, digest, size)

    def verify(self, receipt: ArchiveReceipt) -> None:
        client = self._s3()
        try:
            for stored in receipt.objects:
                head = client.head_object(
                    Bucket=self.config.bucket, Key=stored.key
                )
                if (
                    head.get("ContentLength") != stored.bytes
                    or head.get("Metadata", {}).get("sha256") != stored.sha256
                ):
                    raise ValueError("storage_integrity_conflict")
        except ValueError:
            raise
        except (BotoCoreError, ClientError, OSError):
            raise ValueError("storage_unavailable") from None

    def restore(self, receipt, id, token, collection, checkpoint):
        stem = f"{UUID(id)}-{UUID(token)}"
        self.root.mkdir(parents=True, exist_ok=True)
        total = sum(item.bytes for item in receipt.objects)
        if shutil.disk_usage(self.root).free < total + 100_000_000:
            raise ValueError("storage_full")
        directory = self.root / f"{stem}.items"
        if collection:
            directory.mkdir(mode=0o700)
        completed = 0
        last_report = 0.0
        try:
            for index, stored in enumerate(receipt.objects):
                if stored.key != f"sha256/{stored.sha256[:2]}/{stored.sha256}":
                    raise ValueError("storage_integrity_conflict")
                path = (
                    (directory / f"{index}.dat")
                    if collection
                    else self.root / f"{stem}.dat"
                )
                part = path.with_suffix(".part")
                response = self._s3().get_object(
                    Bucket=self.config.bucket, Key=stored.key
                )
                body = response["Body"]
                digest, size = hashlib.sha256(), 0
                try:
                    if response["ContentLength"] != stored.bytes:
                        raise ValueError("storage_integrity_conflict")
                    with part.open("xb") as output:
                        for chunk in body.iter_chunks(chunk_size=262144):
                            size += len(chunk)
                            if size > stored.bytes:
                                raise ValueError("storage_integrity_conflict")
                            output.write(chunk)
                            digest.update(chunk)
                            instant = time.monotonic()
                            if instant - last_report >= 0.25:
                                if not checkpoint(completed + size):
                                    raise ValueError("cancelled")
                                last_report = instant
                    if (
                        size != stored.bytes
                        or digest.hexdigest() != stored.sha256
                    ):
                        raise ValueError("storage_integrity_conflict")
                    part.rename(path)
                    path.with_suffix(".sha256").write_text(stored.sha256)
                    completed += size
                    if not checkpoint(completed):
                        raise ValueError("cancelled")
                finally:
                    body.close()
        except BaseException as error:
            if collection:
                shutil.rmtree(directory, ignore_errors=True)
            else:
                for suffix in ("part", "dat", "sha256"):
                    (self.root / f"{stem}.{suffix}").unlink(missing_ok=True)
            if isinstance(error, (BotoCoreError, ClientError, OSError)):
                raise ValueError("storage_unavailable") from None
            raise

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

from base64 import b64encode
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from hashlib import sha256
from logging import getLogger
from typing import TYPE_CHECKING

from anyio import (
    EndOfStream,
    create_memory_object_stream,
    create_task_group,
    move_on_after,
    to_thread,
)
from anyio.abc import ByteReceiveStream, ObjectSendStream
from botocore.exceptions import BotoCoreError, ClientError

from src.apps.core.storage.files.app.interfaces.progress import (
    IFileTransferObserver,
)
from src.apps.core.storage.files.domain.results.content import PreparedContent
from src.apps.core.storage.files.infra.content.masking import (
    FileMask,
    MaskedFileStream,
)
from src.apps.core.storage.files.infra.s3.client import S3Clients
from src.apps.core.storage.providers.domain.dtos.configs import S3Config

if TYPE_CHECKING:
    from types_aiobotocore_s3.client import S3Client
    from types_aiobotocore_s3.type_defs import CompletedPartTypeDef


class PreparedMultipart:
    def __init__(
        self,
        client: "S3Client",
        bucket: str,
        upload_id: str,
        content: PreparedContent,
        parts: "list[CompletedPartTypeDef]",
    ) -> None:
        self.client = client
        self.bucket = bucket
        self.upload_id = upload_id
        self.content = content
        self.parts = parts
        self.completed = False

    async def complete(self) -> None:
        """Publish the object from its ordered, acknowledged parts.

        Returns:
            None once S3 has accepted completion.
        Raises:
            ClientError: S3 did not confirm the conditional publication.
        """
        await self.client.complete_multipart_upload(
            Bucket=self.bucket,
            Key=self.content.storage_key,
            UploadId=self.upload_id,
            MultipartUpload={"Parts": self.parts},
            IfNoneMatch="*",
        )
        self.completed = True


class S3Multipart:
    part_bytes = 8 * 1024 * 1024
    max_parts = 10_000
    abort_timeout = 10

    def __init__(self, clients: S3Clients) -> None:
        self.clients = clients
        self.logger = getLogger(__name__)

    @asynccontextmanager
    async def prepare(
        self,
        source: ByteReceiveStream,
        config: S3Config,
        *,
        max_bytes: int,
        observer: IFileTransferObserver,
    ) -> AsyncGenerator[PreparedMultipart]:
        """Upload bounded masked parts; abort on exit unless completed.

        Args:
            source: Borrowed original byte stream.
            config: Selected S3 connection and bucket.
            max_bytes: Upper bound on original file bytes.
            observer: Receiver of read and destination-acknowledged counts.
        Yields:
            Completed hashes and a pending upload ready for publication.
        Raises:
            Exception: The source or any multipart operation failed.
        """
        mask = FileMask(max_bytes)
        masked = MaskedFileStream(source, mask, observer)
        async with self.clients.open(config) as client:
            response = await client.create_multipart_upload(
                Bucket=config.bucket,
                Key=mask.key,
                ContentType="application/octet-stream",
                ChecksumAlgorithm="SHA256",
            )
            upload_id = response["UploadId"]
            prepared = None
            try:
                parts = await self._upload_parts(
                    client, config.bucket, upload_id, masked
                )
                prepared = PreparedMultipart(
                    client, config.bucket, upload_id, mask.content(), parts
                )
                yield prepared
            finally:
                if prepared is None or not prepared.completed:
                    await self._abort(
                        client, config.bucket, mask.key, upload_id
                    )

    async def _upload_parts(
        self,
        client: "S3Client",
        bucket: str,
        upload_id: str,
        source: MaskedFileStream,
    ) -> "list[CompletedPartTypeDef]":
        minimum = (
            source.mask.max_bytes + self.max_parts - 1
        ) // self.max_parts
        part_size = max(self.part_bytes, minimum)
        send, receive = create_memory_object_stream[bytes](1)
        parts: list[CompletedPartTypeDef] = []
        async with receive, create_task_group() as tasks:
            tasks.start_soon(self._read_parts, source, part_size, send)
            async for part in receive:
                number = len(parts) + 1
                digest = await to_thread.run_sync(sha256, part)
                checksum = b64encode(digest.digest()).decode("ascii")
                result = await client.upload_part(
                    Bucket=bucket,
                    Key=source.mask.key,
                    UploadId=upload_id,
                    PartNumber=number,
                    Body=part,
                    ChecksumSHA256=checksum,
                )
                parts.append(
                    {
                        "PartNumber": number,
                        "ETag": result["ETag"],
                        "ChecksumSHA256": checksum,
                    }
                )
                await source.observer.uploaded(len(part))
        return parts

    @staticmethod
    async def _read_parts(
        source: MaskedFileStream, part_size: int, send: ObjectSendStream[bytes]
    ) -> None:
        async with send:
            part = bytearray()
            while True:
                try:
                    chunk = await source.receive(part_size - len(part))
                except EndOfStream:
                    break
                part.extend(chunk)
                if len(part) == part_size:
                    await send.send(bytes(part))
                    part.clear()
            if part:
                await send.send(bytes(part))

    async def _abort(
        self, client: "S3Client", bucket: str, key: str, upload_id: str
    ) -> None:
        with move_on_after(self.abort_timeout, shield=True):
            try:
                await client.abort_multipart_upload(
                    Bucket=bucket, Key=key, UploadId=upload_id
                )
            except (BotoCoreError, ClientError):
                self.logger.warning(
                    "Could not abort incomplete multipart upload",
                    exc_info=True,
                )

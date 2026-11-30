from anyio import CancelScope, EndOfStream, fail_after
from anyio.abc import ByteReceiveStream
from faststream.nats import NatsBroker

from src.apps.core.downloader.download.domain.dtos.transfers import (
    UploadReceipt,
)
from src.apps.core.downloader.download.domain.models.events import (
    UploadTransfer,
)
from src.apps.core.downloader.download.infra.broker.config import BrokerConfig
from src.apps.core.downloader.download.infra.broker.transfers import (
    upload_ready,
)
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.shared.media.errors import MediaSourceError


class NatsFileHandoff:
    def __init__(self, broker: NatsBroker | None) -> None:
        self.broker = broker

    async def send(
        self,
        download_id: int,
        position: int,
        source: ByteReceiveStream,
        data: FileUpload,
        *,
        total_bytes: int | None,
    ) -> int:
        """Serve bounded reads for a queued upload and await its receipt.

        Args:
            download_id: Job that owns this transfer.
            position: One-based file position.
            source: Validated source owned by the download worker.
            data: Logical file metadata sent to Storage.
            total_bytes: Expected source size in bytes, if supplied.
        Returns:
            The committed Storage file ID reported by the uploader.
        Raises:
            MediaSourceError: The origin reported an incomplete source.
            OSError: The worker returned no committed file.
            TimeoutError: A live side stopped responding.
        """
        if self.broker is None:
            raise RuntimeError("File handoff requires the download worker")
        client = self.broker.connection
        inbox = client.new_inbox()
        requests = await client.subscribe(f"{inbox}.*", pending_msgs_limit=2)
        owner = None
        finished = False
        failure = None
        try:
            await client.flush(timeout=BrokerConfig.wait_seconds)
            await upload_ready.publish(
                UploadTransfer(
                    download_id=download_id,
                    position=position,
                    inbox=inbox,
                    total_bytes=total_bytes,
                    data=data,
                ),
                headers={"Nats-Msg-Id": inbox},
            )
            while True:
                message = await requests.next_msg(
                    timeout=BrokerConfig.wait_seconds
                )
                if message.subject == f"{inbox}.result":
                    if failure is not None:
                        raise failure
                    receipt = UploadReceipt.model_validate_json(message.data)
                    if not finished or receipt.file_id is None:
                        raise OSError(
                            "The upload worker did not confirm storage"
                        )
                    return receipt.file_id

                headers = message.headers or {}
                requester = headers.get(BrokerConfig.owner_header)
                if not requester or (owner is not None and owner != requester):
                    continue
                owner = requester
                limit = int(headers[BrokerConfig.size_header])
                if (
                    not 0
                    < limit
                    <= min(client.max_payload, BrokerConfig.chunk_bytes)
                ):
                    raise ValueError("Invalid transfer block size")
                status = None
                chunk = b""
                try:
                    if finished:
                        raise EndOfStream
                    with fail_after(BrokerConfig.wait_seconds):
                        chunk = await source.receive(limit)
                except EndOfStream:
                    finished = True
                    status = "end"
                except MediaSourceError as error:
                    failure = error
                    status = "failed"
                await client.publish(
                    message.reply,
                    chunk,
                    headers={BrokerConfig.status_header: status}
                    if status
                    else None,
                )
        finally:
            with CancelScope(shield=True):
                await requests.unsubscribe()

from downloader_contracts.messaging import Message
from src.modules.delivery.domain.queued import (
    DELIVERY_GROUP,
    DELIVERY_KIND,
    REFERENCE_DELIVERY_KIND,
)
from src.modules.downloads.domain.messages import (
    COALESCE_GROUP,
    COALESCE_KIND,
    COLLECTION_GROUP,
    COLLECTION_KIND,
    DOWNLOAD_GROUP,
    DOWNLOAD_KIND,
    PERSONAL_GROUP,
    PERSONAL_KIND,
    PREPARE_GROUP,
    PREPARE_KIND,
    REUSE_KIND,
)
from src.modules.downloads.tasks.schedulers import (
    Download,
    PersonalCollectionTask,
    PrepareCachedDownload,
    PrepareDownload,
    ReleaseTransferFollowers,
    SendPreparedDownload,
    SendReferencedDownload,
    SpotifyCollectionTask,
)
from src.modules.recognition.public import (
    GROUP as RECOGNITION_GROUP,
)
from src.modules.recognition.public import (
    KIND as RECOGNITION_KIND,
)
from src.modules.recognition.public import (
    RecognizeAudioTask,
)
from src.modules.storage.domain.messages import ARCHIVE_GROUP, ARCHIVE_KIND
from src.modules.storage.tasks.schedulers import ArchiveAttemptTask


class NativeTaskPublication:
    async def publish(self, message: Message) -> None:
        if message.group == PERSONAL_GROUP and message.kind == PERSONAL_KIND:
            await PersonalCollectionTask.enqueue(message.id)
            return
        if message.group == COALESCE_GROUP and message.kind == COALESCE_KIND:
            await ReleaseTransferFollowers.enqueue(message.id)
            return
        if message.group == PREPARE_GROUP:
            if message.kind == REUSE_KIND:
                await PrepareCachedDownload.enqueue(message.id)
            elif message.kind == PREPARE_KIND:
                await PrepareDownload.enqueue(message.id)
            else:
                raise ValueError("unregistered_message_group")
            return
        if message.group == DELIVERY_GROUP:
            if message.kind == REFERENCE_DELIVERY_KIND:
                await SendReferencedDownload.enqueue(message.id)
            elif message.kind == DELIVERY_KIND:
                await SendPreparedDownload.enqueue(message.id)
            else:
                raise ValueError("unregistered_message_group")
            return
        if (
            message.group == RECOGNITION_GROUP
            and message.kind == RECOGNITION_KIND
        ):
            await RecognizeAudioTask.enqueue(message.id)
            return
        if (
            message.group == COLLECTION_GROUP
            and message.kind == COLLECTION_KIND
        ):
            await SpotifyCollectionTask.enqueue(message.id)
            return
        if message.group != DOWNLOAD_GROUP or message.kind != DOWNLOAD_KIND:
            if message.group != ARCHIVE_GROUP or message.kind != ARCHIVE_KIND:
                raise ValueError("unregistered_message_group")
            await ArchiveAttemptTask.enqueue(message.id)
            return
        await Download.enqueue(message.id)

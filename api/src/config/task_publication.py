from downloader_contracts.messaging import Message
from src.modules.downloads.domain.messages import (
    COLLECTION_GROUP,
    COLLECTION_KIND,
    DOWNLOAD_GROUP,
    DOWNLOAD_KIND,
)
from src.modules.downloads.tasks.schedulers import (
    Download,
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

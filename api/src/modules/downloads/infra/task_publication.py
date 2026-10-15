from downloader_contracts.messaging import Message
from src.modules.downloads.domain.messages import DOWNLOAD_GROUP, DOWNLOAD_KIND
from src.modules.downloads.tasks.schedulers import Download
from src.modules.storage.domain.messages import ARCHIVE_GROUP, ARCHIVE_KIND
from src.modules.storage.tasks.schedulers import ArchiveAttemptTask


class NativeTaskPublication:
    async def publish(self, message: Message) -> None:
        if message.group != DOWNLOAD_GROUP or message.kind != DOWNLOAD_KIND:
            if message.group != ARCHIVE_GROUP or message.kind != ARCHIVE_KIND:
                raise ValueError("unregistered_message_group")
            await ArchiveAttemptTask.enqueue(message.id)
            return
        await Download.enqueue(message.id)

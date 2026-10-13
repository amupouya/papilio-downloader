from downloader_contracts.messaging import Message
from src.modules.downloads.domain.messages import DOWNLOAD_GROUP, DOWNLOAD_KIND
from src.modules.downloads.tasks.schedulers import Download


class NativeTaskPublication:
    async def publish(self, message: Message) -> None:
        if message.group != DOWNLOAD_GROUP or message.kind != DOWNLOAD_KIND:
            raise ValueError("unregistered_message_group")
        await Download.enqueue(message.id)

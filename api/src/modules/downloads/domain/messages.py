from uuid import UUID, uuid5

from downloader_contracts.messaging import Message
from src.modules.downloads.domain.records import JobRecord

COLLECTION_GROUP = "downloads.spotify.v1"
COLLECTION_KIND = "spotify.advance.v1"

DOWNLOAD_GROUP = "downloads.transfer.v1"
DOWNLOAD_KIND = "download.requested.v1"


def member_id(parent: str, index: int) -> str:
    return str(uuid5(UUID(parent), "spotify-member:" + str(index)))


def advance_message(child: JobRecord) -> Message | None:
    if child.parent_id is None:
        return None
    return Message(
        str(uuid5(UUID(child.id), COLLECTION_KIND)),
        COLLECTION_GROUP,
        COLLECTION_KIND,
        child.id,
    )

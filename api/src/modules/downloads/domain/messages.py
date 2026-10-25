from uuid import UUID, uuid5

from downloader_contracts.messaging import Message
from src.modules.downloads.domain.records import JobRecord

COLLECTION_GROUP = "downloads.spotify.v1"
COLLECTION_KIND = "spotify.advance.v1"
PERSONAL_GROUP = "downloads.collections.v1"
PERSONAL_KIND = "collection.advance.v1"

PREPARE_GROUP = "downloads.prepare.v2"
PREPARE_KIND = "download.prepare.v2"
REUSE_KIND = "download.reuse.v2"

DOWNLOAD_GROUP = "downloads.transfer.v1"
DOWNLOAD_KIND = "download.requested.v1"
COALESCE_GROUP = "downloads.coalesce.v1"
COALESCE_KIND = "download.followers.v1"


def coalesce_message(id: str) -> Message:
    return Message(
        str(uuid5(UUID(id), COALESCE_KIND)), COALESCE_GROUP, COALESCE_KIND, id
    )


def member_id(parent: str, index: int) -> str:
    return str(uuid5(UUID(parent), "spotify-member:" + str(index)))


def advance_message(child: JobRecord) -> Message | None:
    if child.parent_id is None:
        return None
    personal = child.collection_kind == "personal"
    kind = PERSONAL_KIND if personal else COLLECTION_KIND
    return Message(
        str(uuid5(UUID(child.id), kind)),
        PERSONAL_GROUP if personal else COLLECTION_GROUP,
        kind,
        child.id,
    )

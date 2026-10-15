from uuid import UUID

from downloader_contracts.messaging import Message

ARCHIVE_GROUP = "storage.archive.v1"
ARCHIVE_KIND = "storage.archive.requested.v1"


def archive_message(id: str, token: str) -> Message:
    attempt = str(UUID(token))
    return Message(attempt, ARCHIVE_GROUP, ARCHIVE_KIND, attempt)

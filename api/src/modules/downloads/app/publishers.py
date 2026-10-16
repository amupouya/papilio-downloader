from downloader_contracts.messaging import Message
from src.modules.downloads.domain.messages import (
    COLLECTION_GROUP,
    COLLECTION_KIND,
    DOWNLOAD_GROUP,
    DOWNLOAD_KIND,
)
from src.modules.downloads.domain.records import JobRecord
from src.modules.messaging.outbox.public import publish_message, stage_message


def admitted_message(job: JobRecord) -> Message | None:
    if job.status == "planning":
        return Message(job.id, COLLECTION_GROUP, COLLECTION_KIND, job.id)
    if job.status != "queued":
        return None
    return Message(job.id, DOWNLOAD_GROUP, DOWNLOAD_KIND, job.id)


publish_admission = publish_message(admitted_message)
stage_admission = stage_message(admitted_message)

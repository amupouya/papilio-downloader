from downloader_contracts.messaging import Message
from src.modules.downloads.domain.messages import (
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
from src.modules.downloads.domain.records import JobRecord
from src.modules.messaging.outbox.public import publish_message, stage_message


def admitted_message(job: JobRecord) -> Message | None:
    if job.status == "planning":
        if job.collection_kind == "personal":
            return Message(job.id, PERSONAL_GROUP, PERSONAL_KIND, job.id)
        return Message(job.id, COLLECTION_GROUP, COLLECTION_KIND, job.id)
    if job.status != "queued":
        return None
    if job.pipeline:
        return Message(
            job.prepare_event_id or job.id,
            PREPARE_GROUP,
            REUSE_KIND if job.telegram_ready else PREPARE_KIND,
            job.prepare_event_id or job.id,
        )
    return Message(job.id, DOWNLOAD_GROUP, DOWNLOAD_KIND, job.id)


publish_admission = publish_message(admitted_message)
stage_admission = stage_message(admitted_message)


def message_result(message: Message | None) -> Message | None:
    return message

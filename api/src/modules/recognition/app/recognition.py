from uuid import UUID, uuid4

from papilio.infra.db.tools.decorators import transactional

from src.modules.downloads.interfaces import JobData
from src.modules.messaging.outbox.public import (
    IOutbox,
    publish_message,
    stage_message,
)
from src.modules.recognition.domain.records import (
    RecognitionRecord,
    RecognitionRejected,
    recognition_message,
)
from src.modules.recognition.interfaces import RecognitionData
from src.modules.sources.interfaces import ISourceTransfers


class Recognitions:
    def __init__(
        self,
        data: RecognitionData,
        outbox: IOutbox,
        admission: JobData,
        sources: ISourceTransfers,
    ):
        self.data, self.outbox, self.admission, self.sources = (
            data,
            outbox,
            admission,
            sources,
        )

    @publish_message(recognition_message)
    @transactional
    @stage_message(recognition_message)
    async def create(
        self, owner: int, key: str, url: str, message_id: int | None = None
    ) -> RecognitionRecord:
        if owner <= 0:
            raise RecognitionRejected("not_found")
        url = self.sources.validate(url)
        await self.admission.gate()
        previous = await self.data.by_key(owner, key)
        if previous is not None:
            if previous.input_kind != "url" or previous.input_value != url:
                raise RecognitionRejected("idempotency_conflict")
            return previous
        value = RecognitionRecord(
            str(uuid4()), owner, key, url, status_message_id=message_id
        )
        await self.data.admit(value)
        return value

    @publish_message(recognition_message)
    @transactional
    @stage_message(recognition_message)
    async def create_upload(
        self,
        owner: int,
        key: str,
        upload_id: str,
        digest: str,
        message_id: int | None = None,
    ) -> RecognitionRecord:
        if (
            owner <= 0
            or len(digest) != 64
            or any(c not in "0123456789abcdef" for c in digest)
        ):
            raise RecognitionRejected("not_found")
        await self.admission.gate()
        previous = await self.data.by_key(owner, key)
        if previous is not None:
            if (
                previous.input_kind != "upload"
                or previous.input_digest != digest
            ):
                raise RecognitionRejected("idempotency_conflict")
            return previous
        value = RecognitionRecord(
            str(uuid4()),
            owner,
            key,
            str(UUID(upload_id)),
            input_kind="upload",
            input_digest=digest,
            status_message_id=message_id,
        )
        await self.data.admit(value)
        return value

    @transactional
    async def get(self, owner: int, id: str) -> RecognitionRecord:
        value = await self.data.get(id)
        if value is None or value.owner_id != owner:
            raise RecognitionRejected("not_found")
        return value

    @transactional
    async def active_inputs(self) -> tuple[tuple[int, str], ...]:
        return await self.data.active_inputs()

    @transactional
    async def protected_artifacts(self) -> tuple[str, ...]:
        return await self.data.protected_artifacts()

    @publish_message(recognition_message)
    @transactional
    @stage_message(recognition_message)
    async def search_sources(
        self, owner: int, key: str, query: str, message_id: int | None = None
    ) -> RecognitionRecord:
        if owner <= 0 or not 2 <= len(query.strip()) <= 200:
            raise RecognitionRejected("invalid_music_query")
        value_text = query.strip()
        await self.admission.gate()
        previous = await self.data.by_key(owner, key)
        if previous is not None:
            if (
                previous.input_kind != "sources"
                or previous.input_value != value_text
            ):
                raise RecognitionRejected("idempotency_conflict")
            return previous
        value = RecognitionRecord(
            str(uuid4()),
            owner,
            key,
            value_text,
            input_kind="sources",
            status_message_id=message_id,
        )
        await self.data.admit(value)
        return value

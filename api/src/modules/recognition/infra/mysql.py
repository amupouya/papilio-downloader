from datetime import datetime, timezone
from typing import Literal, cast

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select
from sqlmodel import col

from downloader_contracts.music import MusicTrack
from src.modules.recognition.domain.models import RecognitionModel
from src.modules.recognition.domain.records import (
    RecognitionRecord,
    RecognitionRejected,
)
from src.modules.recognition.infra.tables import RecognitionTable


def record(row: RecognitionModel) -> RecognitionRecord:
    return RecognitionRecord(
        row.id,
        row.owner_id,
        row.request_key,
        row.input_value,
        row.status,
        row.token,
        MusicTrack.model_validate(row.track) if row.track else None,
        row.error,
        row.status_message_id,
        tuple(MusicTrack.model_validate(item) for item in row.matches),
        cast(Literal["url", "upload", "sources"], row.input_kind),
        row.input_digest,
    )


class RecognitionRepository(MySQLRepository[RecognitionModel]):
    table = RecognitionTable

    async def protected_artifacts(self) -> tuple[str, ...]:
        result = await self.uow.execute(
            select(col(self.table.id), col(self.table.token)).where(
                col(self.table.status) == "processing",
                col(self.table.token).is_not(None),
            )
        )
        return tuple(f"{id}-{token}" for id, token in result.all())

    async def active_inputs(self) -> tuple[tuple[int, str], ...]:
        result = await self.uow.execute(
            select(
                col(self.table.owner_id), col(self.table.input_value)
            ).where(
                col(self.table.status).in_(("queued", "processing")),
                col(self.table.input_kind) == "upload",
            )
        )
        return tuple((owner, value) for owner, value in result.all())

    async def by_key(self, owner: int, key: str) -> RecognitionRecord | None:
        result = await self.uow.execute(
            select(self.table).where(
                col(self.table.owner_id) == owner,
                col(self.table.request_key) == key,
            )
        )
        row = result.scalar_one_or_none()
        return record(row) if row else None

    async def get(
        self, id: str, lock: bool = False
    ) -> RecognitionRecord | None:
        stmt = (
            select(self.table)
            .where(col(self.table.id) == id)
            .execution_options(populate_existing=True)
        )
        if lock:
            stmt = stmt.with_for_update()
        result = await self.uow.execute(stmt)
        row = result.scalar_one_or_none()
        return record(row) if row else None

    async def admit(self, value: RecognitionRecord) -> None:
        # The caller holds the existing admission gate; the unique constraint
        # independently protects request identity.
        active = await self.uow.execute(
            select(col(self.table.id))
            .where(
                col(self.table.owner_id) == value.owner_id,
                col(self.table.status).in_(("queued", "processing")),
            )
            .limit(1)
        )
        if active.scalar_one_or_none() is not None:
            raise RecognitionRejected("recognition_busy")
        await self.create(
            RecognitionModel(
                id=value.id,
                owner_id=value.owner_id,
                request_key=value.request_key,
                status_message_id=value.status_message_id,
                input_value=value.input_value,
                input_kind=value.input_kind,
                input_digest=value.input_digest,
                created_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
        )

    async def claim(self, id: str, token: str) -> RecognitionRecord | None:
        result = await self.uow.execute(
            select(self.table)
            .where(col(self.table.id) == id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        if row is None:
            raise RecognitionRejected("recognition_not_found")
        if row.status not in {"queued", "processing"}:
            return None
        row.status, row.token = "processing", token
        return record(row)

    async def finish(
        self,
        id: str,
        token: str,
        track: MusicTrack | None,
        error: str | None,
        matches: tuple[MusicTrack, ...] = (),
    ) -> None:
        result = await self.uow.execute(
            select(self.table)
            .where(col(self.table.id) == id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        if row is None or row.token != token or row.status != "processing":
            raise RecognitionRejected("stale_recognition_attempt")
        row.status = (
            "failed"
            if error
            else "matched"
            if track or matches
            else "not_found"
        )
        row.track = track.model_dump(mode="json") if track else None
        row.error = error
        row.matches = [item.model_dump(mode="json") for item in matches]

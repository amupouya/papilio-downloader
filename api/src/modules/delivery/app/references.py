from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID, uuid5

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import DeliveryRequest, DeliveryResult
from downloader_contracts.media import MediaMetadata
from src.config.settings import Runtime
from src.modules.delivery.domain.models import TelegramFileModel
from src.modules.delivery.domain.references import TelegramArtifact
from src.modules.delivery.interfaces import ITelegramFileData
from src.modules.sources.public import canonical_download_url


def origin_key(url: str) -> str:
    return sha256(canonical_download_url(url).encode()).hexdigest()


class TelegramReferences:
    def __init__(self, data: ITelegramFileData, config: Runtime):
        self.data, self.config = data, config

    @transactional
    async def available(
        self,
        owner: int,
        url: str,
        profile: str = "auto",
        public_only: bool = False,
    ) -> bool:
        bot = self.config.telegram_bot_id
        if not self.config.telegram_file_cache_enabled or bot is None:
            return False
        since = datetime.now(UTC).replace(tzinfo=None) - timedelta(
            seconds=self.config.artifact_cache_seconds
        )
        available = await self.data.available(
            owner,
            origin_key(url),
            profile,
            bot,
            since,
            self.config.max_bytes,
            public_only,
        )
        return available

    @transactional
    async def find(
        self, owner: int, url: str, profile: str = "auto"
    ) -> tuple[TelegramArtifact, ...]:
        bot = self.config.telegram_bot_id
        if not self.config.telegram_file_cache_enabled or bot is None:
            return ()
        since = datetime.now(UTC).replace(tzinfo=None) - timedelta(
            seconds=self.config.artifact_cache_seconds
        )
        rows = await self.data.find(
            owner, origin_key(url), profile, bot, since
        )
        if (
            not rows
            or len(rows) > 50
            or sum(r.bytes for r in rows) > self.config.max_bytes
        ):
            return ()
        expected = rows[0].total_items
        if expected != len(rows) or any(
            row.total_items != expected
            or row.item_index != (index if expected > 1 else -1)
            or row.filename.lower().endswith((".m3u8", ".mpd"))
            or row.bytes <= 0
            for index, row in enumerate(rows)
        ):
            return ()
        return tuple(
            TelegramArtifact(
                row.file_id,
                row.sha256,
                row.filename,
                row.bytes,
                row.item_index,
                row.total_items,
                row.source_url,
                MediaMetadata.model_validate(row.media) if row.media else None,
            )
            for row in rows
        )

    @transactional
    async def remember(
        self, request: DeliveryRequest, result: DeliveryResult
    ) -> None:
        bot = self.config.telegram_bot_id
        if result.outcome == "cache_miss" and request.telegram_file_id and bot:
            await self.data.invalidate(request.telegram_file_id, bot)
            return
        if (
            not self.config.telegram_file_cache_enabled
            or bot is None
            or not request.cache_url
            or request.telegram_file_id is not None
            or result.outcome != "sent"
            or not result.message_id
            or not result.telegram_file_id
            or result.bot_id != bot
            or not result.sha256
        ):
            return
        await self.data.remember(
            TelegramFileModel(
                id=str(
                    uuid5(
                        UUID(str(request.token)),
                        f"telegram-file:{request.item_index}",
                    )
                ),
                job_id=str(request.id),
                item_index=request.item_index
                if request.item_index is not None
                else -1,
                total_items=request.total_items or 1,
                owner_id=request.owner_id,
                bot_id=bot,
                origin_key=origin_key(request.cache_url),
                profile=request.profile.value,
                file_id=result.telegram_file_id,
                sha256=result.sha256,
                filename=request.filename,
                bytes=request.bytes,
                public=request.public_cache,
                source_url=request.source_url,
                media=request.media.model_dump(mode="json")
                if request.media
                else None,
                created_at=datetime.now(UTC).replace(tzinfo=None),
            )
        )

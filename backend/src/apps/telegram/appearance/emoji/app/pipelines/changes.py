from datetime import timedelta

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now

from src.apps.telegram.appearance.emoji.app.interfaces.changes import (
    IEmojiChangeRepository,
)
from src.apps.telegram.appearance.emoji.app.interfaces.sets import (
    ITelegramEmojiGateway,
)
from src.apps.telegram.appearance.emoji.domain.dtos.sets import (
    EmojiAsset,
    EmojiSetCreate,
)
from src.apps.telegram.appearance.emoji.domain.enums.sticker import StickerType
from src.apps.telegram.appearance.emoji.domain.models.db import (
    TelegramEmojiChangeModel,
)
from src.apps.telegram.appearance.emoji.domain.models.progress import (
    EmojiClaim,
    EmojiWork,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.shared.messenger.changes import TelegramChangeStatus


class EmojiChangePipeline:
    def __init__(
        self, container: AsyncContainer, gateway: ITelegramEmojiGateway
    ) -> None:
        self.container = container
        self.gateway = gateway

    async def apply(self, id: int) -> bool:
        """Run a claimed mutation once and record its outcome.

        Args:
            id: Exact local change identity.
        Returns:
            True to check an earlier live claim again after a delay.
        """
        claim = await self._claim(id)
        work = claim.work
        if work is not None:
            if work.new_set is None:
                status = await self.gateway.add(
                    work.access, work.name, work.asset, work.owner_id
                )
            else:
                status = await self.gateway.create_set(
                    work.access, work.new_set, work.owner_id
                )
            await self._finish(id, status)
        return claim.retry_later

    stale_after = timedelta(seconds=60)

    @request_scoped
    @transactional
    async def _claim(
        self,
        id: int,
        *,
        records: IEmojiChangeRepository = Inject(),
        bots: ITelegramBots = Inject(),
    ) -> EmojiClaim:
        """Prepare one mutation without holding SQL during Telegram I/O.

        Args:
            id: Local change identity.
            records: Scoped repository.
            bots: Scoped bot credential owner.
        Returns:
            The detached work or a timed redelivery decision.
        """
        row = await records.claim(
            id,
            expected=TelegramChangeStatus.QUEUED,
            status=TelegramChangeStatus.RUNNING,
        )
        claim = EmojiClaim()
        if row is not None:
            claim = await self._prepare(row, records, bots)
        else:
            previous = await records.get_by_id(id)
            if (
                previous is not None
                and previous.status is TelegramChangeStatus.RUNNING
            ):
                cutoff = utc_now() - self.stale_after
                if (
                    previous.updated_at is not None
                    and previous.updated_at <= cutoff
                ):
                    await records.finish(
                        id,
                        expected=TelegramChangeStatus.RUNNING,
                        status=TelegramChangeStatus.UNCONFIRMED,
                        stale_before=cutoff,
                    )
                else:
                    claim = EmojiClaim(retry_later=True)
        return claim

    async def _prepare(
        self,
        row: TelegramEmojiChangeModel,
        records: IEmojiChangeRepository,
        bots: ITelegramBots,
    ) -> EmojiClaim:
        access = await bots.access(row.bot_id)
        owner = access.owner_telegram_id
        kind = row.kind
        claim = EmojiClaim()
        if owner is not None and row.image is not None:
            asset = EmojiAsset(row.image, row.filename, row.fallback)
            if row.title is None and kind is None:
                claim = EmojiClaim(
                    EmojiWork(access, owner, row.name, asset, None)
                )
            elif row.title is not None and (
                kind is StickerType.REGULAR or kind is StickerType.CUSTOM_EMOJI
            ):
                creation = EmojiSetCreate(row.name, row.title, kind, asset)
                claim = EmojiClaim(
                    EmojiWork(access, owner, row.name, asset, creation)
                )
        if claim.work is None:
            await records.finish(
                row.id,
                expected=TelegramChangeStatus.RUNNING,
                status=TelegramChangeStatus.REJECTED,
            )
        return claim

    @request_scoped
    @transactional
    async def _finish(
        self,
        id: int,
        status: TelegramChangeStatus,
        *,
        records: IEmojiChangeRepository = Inject(),
    ) -> None:
        """Record the terminal Telegram outcome and discard the upload.

        Args:
            id: The claimed change.
            status: The observed terminal result.
            records: Scoped repository.
        Returns:
            None. Prior completed or recovered results are preserved.
        """
        await records.finish(
            id, expected=TelegramChangeStatus.RUNNING, status=status
        )

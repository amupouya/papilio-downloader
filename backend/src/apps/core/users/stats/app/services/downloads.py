"""Coordinate idempotent receipt recording with the user's totals."""

from papilio.errors.exceptions import ConflictException
from papilio.infra.db.tools.decorators import transactional

from src.apps.core.users.stats.app.interfaces.repositories import (
    IUserStatRepository,
)
from src.apps.core.users.stats.domain.models.db import UserStatModel
from src.apps.core.users.stats.domain.models.events import ConfirmedDownload
from src.apps.core.users.totals.app.interfaces.services import IUserTotals


class ConfirmedDownloadService:
    def __init__(
        self, receipts: IUserStatRepository, totals: IUserTotals
    ) -> None:
        self.receipts = receipts
        self.totals = totals

    @transactional
    async def record(self, data: ConfirmedDownload) -> bool:
        """Record trusted confirmation and advance totals in one transaction.

        Args:
            data: Stable delivery identity, source channel and observed bytes.

        Returns:
            True when recorded, False when replaying identical evidence.

        Raises:
            ConflictException: The delivery ID already has different evidence.
        """
        receipt = UserStatModel(
            id=data.delivery_id,
            profile_id=data.profile_id,
            channel=data.channel,
            size_bytes=data.size_bytes,
            count=data.count,
            confirmed_at=data.confirmed_at,
        )
        inserted = await self.receipts.insert_if_absent(receipt)
        if inserted:
            await self.totals.add_download(
                data.profile_id, count=data.count, size_bytes=data.size_bytes
            )
        else:
            existing = await self.receipts.get_by_id(data.delivery_id)
            if existing is None or existing.to_dict() != receipt.to_dict():
                raise ConflictException(
                    message="Download delivery already has different evidence",
                    message_code="confirmed_download_conflict",
                    unique_dict={"delivery_id": data.delivery_id},
                )
        return inserted

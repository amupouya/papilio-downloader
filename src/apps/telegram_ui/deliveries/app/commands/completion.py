from collections import defaultdict

from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.outbox import OutboxWriter
from papilio_tasks.apps.outbox import decorators as outbox

from src.apps.core.users.stats.domain.dtos.downloads import ConfirmedDownload
from src.apps.core.users.stats.infra.broker.publishers import (
    download_confirmed,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramDeliveryRecords,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    ConfirmedFile,
    DeliveryOutcome,
    ReadyDelivery,
)


def select_receipts(
    receipts: tuple[ConfirmedDownload, ...],
) -> tuple[ConfirmedDownload, ...]:
    return receipts


class TelegramDeliveryCompletion:
    def __init__(
        self, records: ITelegramDeliveryRecords, outbox: OutboxWriter
    ) -> None:
        self.records = records
        self.outbox = outbox

    @transactional
    @outbox.publish_batch(download_confirmed, select=select_receipts)
    async def commit(
        self, delivery: ReadyDelivery, outcome: DeliveryOutcome
    ) -> tuple[ConfirmedDownload, ...]:
        """Commit the status and queue receipts for confirmed files.

        Args:
            delivery: Claimed delivery with one owned Core job per source link.
            outcome: Terminal observation and any positively confirmed files.
        Returns:
            One receipt per delivered job, or an empty tuple on replay.
        """
        saved = await self.records.finish(delivery.id, outcome.status)
        by_job: dict[int, list[ConfirmedFile]] = defaultdict(list)
        if saved:
            for item in outcome.confirmed:
                by_job[item.file.download_id].append(item)
        return tuple(
            ConfirmedDownload(
                delivery_id=job_id,
                profile_id=delivery.profile_id,
                channel=files[0].file.channel,
                size_bytes=sum(item.size_bytes for item in files),
                count=len(files),
                confirmed_at=max(item.confirmed_at for item in files),
            )
            for job_id, files in by_job.items()
        )

from datetime import timedelta

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
    ITelegramCredentials,
)
from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangeRepository,
)
from src.apps.telegram.connections.webhooks.domain.results.changes import (
    WebhookChangeJob,
    WebhookClaim,
    WebhookTarget,
)
from src.shared.messenger.changes import TelegramChangeStatus


class WebhookChangeExecution:
    stale_after = timedelta(seconds=60)

    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

    @request_scoped
    @transactional
    async def claim(
        self,
        id: int,
        *,
        records: IWebhookChangeRepository = Inject(),
        bots: ITelegramBots = Inject(),
        credentials: ITelegramCredentials = Inject(),
    ) -> WebhookClaim:
        """Prepare one pending operation and release SQL before Telegram I/O.

        Args:
            id: Local change identity.
            records: Scoped change repository.
            bots: Scoped bot credential owner.
            credentials: Ciphertext decoder for a custom webhook secret.
        Returns:
            Materialized work or a redelivery decision for a prior claim.
        """
        row = await records.claim(
            id,
            expected=TelegramChangeStatus.QUEUED,
            status=TelegramChangeStatus.RUNNING,
        )
        claim = WebhookClaim()
        if row is not None:
            access = await bots.access(row.bot_id)
            target = None
            if row.url is not None:
                secret = (
                    credentials.open(row.secret_ciphertext)
                    if row.secret_ciphertext is not None
                    else None
                )
                target = WebhookTarget(
                    row.url, tuple(row.allowed_updates), secret
                )
            claim = WebhookClaim(WebhookChangeJob(access, target))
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
                    claim = WebhookClaim(retry_later=True)
        return claim

    @request_scoped
    @transactional
    async def finish(
        self,
        id: int,
        status: TelegramChangeStatus,
        *,
        records: IWebhookChangeRepository = Inject(),
    ) -> None:
        """Write the terminal observation in a fresh short transaction.

        Args:
            id: Exact claimed change.
            status: The gateway's response classification.
            records: Scoped change repository.
        Returns:
            None. Completed or recovered claims remain unchanged.
        """
        await records.finish(
            id, expected=TelegramChangeStatus.RUNNING, status=status
        )

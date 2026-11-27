from src.apps.telegram.webhooks.app.interfaces.changes import (
    IWebhookChangeExecution,
)
from src.apps.telegram.webhooks.app.interfaces.registration import (
    ITelegramWebhookGateway,
)


class WebhookChangePipeline:
    def __init__(
        self,
        execution: IWebhookChangeExecution,
        gateway: ITelegramWebhookGateway,
    ) -> None:
        self.execution = execution
        self.gateway = gateway

    async def apply(self, id: int) -> bool:
        """Execute one webhook change and persist what Telegram reported.

        Args:
            id: Exact local webhook change.
        Returns:
            True only when a prior live claim needs timed redelivery.
        """
        claim = await self.execution.claim(id)
        job = claim.job
        if job is not None:
            if job.target is None:
                status = await self.gateway.remove(job.access)
            else:
                status = await self.gateway.register(job.access, job.target)
            await self.execution.finish(id, status)
        return claim.retry_later

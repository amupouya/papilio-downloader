from src.apps.telegram.appearance.emoji.app.interfaces.changes import (
    IEmojiChangeExecution,
)
from src.apps.telegram.appearance.emoji.app.interfaces.sets import (
    ITelegramEmojiGateway,
)


class EmojiChangePipeline:
    def __init__(
        self, execution: IEmojiChangeExecution, gateway: ITelegramEmojiGateway
    ) -> None:
        self.execution = execution
        self.gateway = gateway

    async def apply(self, id: int) -> bool:
        """Run a claimed mutation once and record its outcome.

        Args:
            id: Exact local change identity.
        Returns:
            True to check an earlier live claim again after a delay.
        """
        claim = await self.execution.claim(id)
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
            await self.execution.finish(id, status)
        return claim.retry_later

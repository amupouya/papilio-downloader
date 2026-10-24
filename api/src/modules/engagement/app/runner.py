import asyncio
import time

from dishka import AsyncContainer

from downloader_contracts.reminders import MembershipResult, ReminderRequest
from src.config.settings import Runtime
from src.modules.engagement.app.commands import EngagementCommands
from src.modules.engagement.interfaces import IReminderGateway


class ReminderRunner:
    def __init__(
        self,
        container: AsyncContainer,
        gateway: IReminderGateway,
        config: Runtime,
    ):
        self.container, self.gateway, self.policy = (
            container,
            gateway,
            config.reminders,
        )
        self.capacity = asyncio.Lock()

    async def run(self) -> None:
        if not self.policy.enabled or self.capacity.locked():
            return
        async with self.capacity:
            async with self.container() as scope:
                await (await scope.get(EngagementCommands)).recover()
            start = time.monotonic()
            for _ in range(self.policy.per_tick):
                if time.monotonic() - start > 8:
                    break
                async with self.container() as scope:
                    row = await (await scope.get(EngagementCommands)).claim()
                if row is None:
                    break
                if row.token is None:
                    raise RuntimeError("Missing reminder attempt token")
                member = (
                    await self.gateway.membership(row.owner_id, row.channel)
                    if row.kind == "channel"
                    else MembershipResult(status="member")
                )
                async with self.container() as scope:
                    ready = await (
                        await scope.get(EngagementCommands)
                    ).prepare_send(row.id, row.token, member)
                if ready:
                    result = await self.gateway.send(
                        ReminderRequest.model_validate(
                            {
                                "owner_id": row.owner_id,
                                "channel": row.channel,
                                "kind": row.kind,
                            }
                        )
                    )
                    async with self.container() as scope:
                        await (await scope.get(EngagementCommands)).finish(
                            row.id, row.token, result
                        )
                    await asyncio.sleep(self.policy.send_interval_seconds)

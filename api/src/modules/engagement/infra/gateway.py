import httpx

from downloader_contracts.reminders import (
    MembershipRequest,
    MembershipResult,
    ReminderRequest,
    ReminderResult,
)
from src.config.settings import Runtime


class ReminderGateway:
    def __init__(self, config: Runtime):
        self.config = config

    async def membership(self, owner: int, channel: str) -> MembershipResult:
        try:
            async with httpx.AsyncClient(
                trust_env=False, timeout=10
            ) as client:
                r = await client.post(
                    self.config.gateway_url + "/internal/reminders/membership",
                    json=MembershipRequest(
                        owner_id=owner, channel=channel
                    ).model_dump(),
                    headers={
                        "X-Service-Key": (
                            self.config.service_key.get_secret_value()
                        )
                    },
                )
                r.raise_for_status()
                return MembershipResult.model_validate(r.json())
        except (httpx.HTTPError, ValueError):
            return MembershipResult(status="unavailable")

    async def send(self, request: ReminderRequest) -> ReminderResult:
        try:
            async with httpx.AsyncClient(
                trust_env=False, timeout=15
            ) as client:
                r = await client.post(
                    self.config.gateway_url + "/internal/reminders/send",
                    json=request.model_dump(),
                    headers={
                        "X-Service-Key": (
                            self.config.service_key.get_secret_value()
                        )
                    },
                )
                r.raise_for_status()
                return ReminderResult.model_validate(r.json())
        except (httpx.HTTPError, ValueError):
            return ReminderResult(outcome="unknown")

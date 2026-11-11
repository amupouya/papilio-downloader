import httpx

from downloader_contracts.reminders import MembershipRequest, MembershipResult
from src.config.settings import Runtime


class DownloadMembershipGateway:
    def __init__(self, client: httpx.AsyncClient, config: Runtime):
        self.client, self.config = client, config

    async def membership(self, owner: int, channel: str) -> MembershipResult:
        try:
            response = await self.client.post(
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
            response.raise_for_status()
            return MembershipResult.model_validate(response.json())
        except (httpx.HTTPError, ValueError):
            return MembershipResult(status="unavailable")

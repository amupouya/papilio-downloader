import httpx

from downloader_bot.config.settings import BotSettings
from downloader_contracts.api import Admission, JobView


class BackendFailed(ValueError):
    pass


class Backend:
    def __init__(self, client: httpx.AsyncClient, settings: BotSettings):
        self.client, self.settings = client, settings

    async def request(self, method: str, path: str, **kwargs):
        key = self.settings.service_key.get_secret_value()
        try:
            response = await self.client.request(
                method,
                self.settings.backend_url + path,
                headers={"X-Service-Key": key},
                **kwargs,
            )
            if response.status_code == 409:
                raise BackendFailed(str(response.json().get("detail", "busy")))
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            if isinstance(error, BackendFailed):
                raise
            raise BackendFailed("backend_unavailable") from None

    async def admit(self, body: Admission) -> JobView:
        return JobView.model_validate(
            await self.request(
                "POST",
                "/internal/jobs",
                json=body.model_dump(),
            )
        )

    async def jobs(self, owner: int) -> list[JobView]:
        return [
            JobView.model_validate(row)
            for row in await self.request(
                "GET",
                f"/internal/jobs/{owner}",
            )
        ]

    async def usage(self, owner: int) -> dict[str, int]:
        return await self.request("GET", f"/internal/usage/{owner}")

    async def cancel(self, owner: int, id: str) -> None:
        await self.request("POST", f"/internal/jobs/{owner}/{id}/cancel")

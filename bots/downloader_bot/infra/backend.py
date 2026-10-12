import httpx

from downloader_bot.config.settings import BotSettings
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_contracts.api import Admission, JobPage, JobView, SourceReport


class Backend:
    async def source_report(self, owner: int) -> SourceReport:
        return SourceReport.model_validate(
            await self.request("GET", f"/internal/reports/sources/{owner}")
        )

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
            if response.status_code in {404, 409}:
                raise DownloadRequestFailed(
                    str(response.json().get("detail", "busy"))
                )
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            if isinstance(error, DownloadRequestFailed):
                raise
            raise DownloadRequestFailed("backend_unavailable") from None

    async def admit(self, body: Admission) -> JobView:
        return JobView.model_validate(
            await self.request(
                "POST",
                "/internal/jobs",
                json=body.model_dump(),
            )
        )

    async def get(self, owner: int, id: str) -> JobView:
        payload = await self.request("GET", f"/internal/jobs/{owner}/{id}")
        return JobView.model_validate(payload)

    async def page(self, owner: int, offset: int) -> JobPage:
        payload = await self.request(
            "GET", f"/internal/history/{owner}", params={"offset": offset}
        )
        return JobPage.model_validate(payload)

    async def jobs(self, owner: int) -> list[JobView]:
        rows = await self.request("GET", f"/internal/jobs/{owner}")
        return [JobView.model_validate(row) for row in rows]

    async def usage(self, owner: int) -> dict[str, int]:
        result = await self.request("GET", f"/internal/usage/{owner}")
        return result

    async def cancel(self, owner: int, id: str) -> None:
        await self.request("POST", f"/internal/jobs/{owner}/{id}/cancel")

import re

import httpx

from downloader_bot.config.settings import BotSettings
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_contracts.api import Admission, JobPage, JobView, SourceReport
from downloader_contracts.playlists import (
    PlaylistCreate,
    PlaylistDownload,
    PlaylistView,
)
from downloader_contracts.tips import (
    TipCheckout,
    TipCreate,
    TipReceipt,
    TipRefund,
    TipView,
)


class Backend:
    async def tip_scan_offset(self) -> int:
        return (await self.request("GET", "/internal/tips/scan"))["offset"]

    async def tip_scan_advance(self, expected: int, offset: int) -> None:
        await self.request(
            "POST",
            "/internal/tips/scan",
            json={"expected": expected, "offset": offset},
        )

    async def tip_refund(self, body: TipRefund) -> None:
        await self.request(
            "POST", "/internal/tips/refund", json=body.model_dump()
        )

    async def tip_create(self, owner: int, body: TipCreate) -> TipView:
        return TipView.model_validate(
            await self.request(
                "POST",
                f"/internal/tips/{owner}/orders",
                json=body.model_dump(),
            )
        )

    async def tip_check(self, body: TipCheckout) -> None:
        await self.request(
            "POST", "/internal/tips/check", json=body.model_dump()
        )

    async def tip_capture(self, body: TipReceipt) -> TipView:
        return TipView.model_validate(
            await self.request(
                "POST", "/internal/tips/receipt", json=body.model_dump()
            )
        )

    async def tip_support(self, owner: int, text: str) -> None:
        await self.request(
            "POST", f"/internal/tips/{owner}/support", json={"text": text}
        )

    async def playlist_list(self, owner: int) -> list[PlaylistView]:
        return [
            PlaylistView.model_validate(row)
            for row in await self.request(
                "GET", f"/internal/playlists/{owner}"
            )
        ]

    async def playlist_get(self, owner: int, id: str) -> PlaylistView:
        return PlaylistView.model_validate(
            await self.request("GET", f"/internal/playlists/{owner}/{id}")
        )

    async def playlist_create(
        self, owner: int, body: PlaylistCreate
    ) -> PlaylistView:
        return PlaylistView.model_validate(
            await self.request(
                "POST", f"/internal/playlists/{owner}", json=body.model_dump()
            )
        )

    async def playlist_change(
        self, owner: int, id: str, action: str, data: dict
    ) -> PlaylistView:
        if action not in {"add", "rename", "move"} and not (
            action.startswith("remove/") and action.partition("/")[2].isdigit()
        ):
            raise DownloadRequestFailed("playlist_not_found")
        return PlaylistView.model_validate(
            await self.request(
                "POST", f"/internal/playlists/{owner}/{id}/{action}", json=data
            )
        )

    async def playlist_delete(
        self, owner: int, id: str, revision: int
    ) -> None:
        await self.request(
            "POST",
            f"/internal/playlists/{owner}/{id}/delete",
            json={"revision": revision},
        )

    async def playlist_download(
        self, owner: int, id: str, body: PlaylistDownload
    ) -> JobView:
        return JobView.model_validate(
            await self.request(
                "POST",
                f"/internal/playlists/{owner}/{id}/download",
                json=body.model_dump(),
            )
        )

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
                payload = response.json()
                envelope = payload.get("error")
                code = payload.get("detail") or (
                    envelope.get("message")
                    if isinstance(envelope, dict)
                    else None
                )
                raise DownloadRequestFailed(
                    code
                    if isinstance(code, str)
                    and re.fullmatch(r"[a-z_]{1,64}", code)
                    else "busy"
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

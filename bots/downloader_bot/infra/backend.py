import asyncio
import re
from pathlib import Path

import httpx

from downloader_bot.config.settings import BotSettings
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_contracts.access import DownloadAccessView
from downloader_contracts.api import (
    Admission,
    JobPage,
    JobView,
    LibraryPage,
    ReplayRequest,
    SourceReport,
)
from downloader_contracts.music import (
    LyricsQuery,
    LyricsView,
    MusicSourceCreate,
    RecognitionCreate,
    RecognitionView,
)
from downloader_contracts.playlists import (
    PlaylistAdd,
    PlaylistCreate,
    PlaylistDownload,
    PlaylistRetry,
    PlaylistShareUpdate,
    PlaylistShareView,
    PlaylistView,
    SharedPlaylistView,
)
from downloader_contracts.preferences import (
    PreferenceModeUpdate,
    PreferenceQualityUpdate,
    PreferenceView,
)
from downloader_contracts.quality import MediaOptions
from downloader_contracts.reminders import ReminderPreference
from downloader_contracts.search import (
    SearchQuery,
    SearchSelection,
    SearchView,
)
from downloader_contracts.tips import (
    TipCheckout,
    TipCreate,
    TipReceipt,
    TipRefund,
    TipView,
)


class Backend:
    async def download_access(self, owner: int) -> DownloadAccessView:
        return DownloadAccessView.model_validate(
            await self.request("GET", f"/internal/download-access/{owner}")
        )

    async def search(self, owner: int, body: SearchQuery) -> SearchView:
        result = await self.request(
            "POST",
            f"/internal/search/{owner}",
            json=body.model_dump(mode="json"),
            timeout=16,
        )
        return SearchView.model_validate(result)

    async def search_page(
        self, owner: int, id: str, offset: int
    ) -> SearchView:
        result = await self.request(
            "GET",
            f"/internal/search/{owner}/{id}",
            params={"offset": offset},
            timeout=16,
        )
        return SearchView.model_validate(result)

    async def search_selection(
        self, owner: int, id: str, index: int
    ) -> SearchSelection:
        result = await self.request(
            "GET", f"/internal/search/{owner}/{id}/selection/{index}"
        )
        return SearchSelection.model_validate(result)

    async def register_reminders(self, owner: int) -> ReminderPreference:
        return ReminderPreference.model_validate(
            await self.request("POST", f"/internal/reminders/{owner}")
        )

    async def reminder_preference(
        self, owner: int, enabled: bool
    ) -> ReminderPreference:
        return ReminderPreference.model_validate(
            await self.request(
                "PATCH",
                f"/internal/reminders/{owner}",
                json={"enabled": enabled},
            )
        )

    async def media_options(self, url: str) -> MediaOptions:
        return MediaOptions.model_validate(
            await self.request(
                "POST",
                "/internal/sources/media-options",
                json={"url": url},
            )
        )

    async def music_sources(
        self, owner: int, query: str, key: str, message_id: int
    ) -> RecognitionView:
        body = MusicSourceCreate(
            query=query, request_key=key, status_message_id=message_id
        )
        return RecognitionView.model_validate(
            await self.request(
                "POST",
                f"/internal/recognition/{owner}/sources",
                json=body.model_dump(),
            )
        )

    async def lyrics(self, query: LyricsQuery) -> LyricsView:
        return LyricsView.model_validate(
            await self.request(
                "POST",
                "/internal/music/lyrics",
                json=query.model_dump(),
                timeout=12,
            )
        )

    async def recognize(
        self, owner: int, body: RecognitionCreate
    ) -> RecognitionView:
        return RecognitionView.model_validate(
            await self.request(
                "POST",
                f"/internal/recognition/{owner}",
                json=body.model_dump(),
            )
        )

    async def recognition(self, owner: int, id: str) -> RecognitionView:
        return RecognitionView.model_validate(
            await self.request("GET", f"/internal/recognition/{owner}/{id}")
        )

    async def recognize_job(
        self, owner: int, job: str, key: str, message_id: int
    ) -> RecognitionView:
        return RecognitionView.model_validate(
            await self.request(
                "POST",
                f"/internal/recognition/{owner}/from-job/{job}",
                json={"request_key": key, "status_message_id": message_id},
            )
        )

    async def recognize_file(
        self, owner: int, path: Path, key: str, message_id: int
    ) -> RecognitionView:
        async def chunks():
            stream = await asyncio.to_thread(path.open, "rb")
            try:
                while chunk := await asyncio.to_thread(stream.read, 65536):
                    yield chunk
            finally:
                await asyncio.to_thread(stream.close)

        return RecognitionView.model_validate(
            await self.request(
                "POST",
                f"/internal/recognition/{owner}/upload",
                params={"key": key, "message_id": message_id},
                content=chunks(),
                timeout=50,
            )
        )

    async def media_details(self, owner: int, job: str, index: int):
        from downloader_contracts.media import MediaMetadata

        payload = await self.request(
            "GET", f"/internal/media/{owner}/{job}", params={"index": index}
        )
        return MediaMetadata.model_validate(payload)

    async def share_publish(
        self, owner: int, id: str, body: PlaylistShareUpdate
    ) -> PlaylistShareView:
        payload = await self.request(
            "POST",
            f"/internal/playlist-shares/{owner}/{id}",
            json=body.model_dump(mode="json"),
        )
        return PlaylistShareView.model_validate(payload)

    async def share_revoke(self, owner: int, id: str) -> None:
        await self.request(
            "POST", f"/internal/playlist-shares/{owner}/{id}/revoke"
        )

    async def shared_view(self, actor: int, token: str) -> SharedPlaylistView:
        payload = await self.request(
            "GET", f"/internal/shared-playlists/{actor}/{token}"
        )
        return SharedPlaylistView.model_validate(payload)

    async def shared_add(
        self, actor: int, token: str, body: PlaylistAdd
    ) -> SharedPlaylistView:
        payload = await self.request(
            "POST",
            f"/internal/shared-playlists/{actor}/{token}/add",
            json=body.model_dump(mode="json"),
        )
        return SharedPlaylistView.model_validate(payload)

    async def shared_download(
        self, actor: int, token: str, body: PlaylistDownload
    ) -> JobView:
        payload = await self.request(
            "POST",
            f"/internal/shared-playlists/{actor}/{token}/download",
            json=body.model_dump(mode="json"),
        )
        return JobView.model_validate(payload)

    async def preferences(self, owner: int) -> PreferenceView:
        payload = await self.request("GET", f"/internal/preferences/{owner}")
        return PreferenceView.model_validate(payload)

    async def preference_mode(
        self, owner: int, body: PreferenceModeUpdate
    ) -> PreferenceView:
        payload = await self.request(
            "PATCH",
            f"/internal/preferences/{owner}/mode",
            json=body.model_dump(mode="json"),
        )
        return PreferenceView.model_validate(payload)

    async def preference_quality(
        self, owner: int, body: PreferenceQualityUpdate
    ) -> PreferenceView:
        payload = await self.request(
            "PATCH",
            f"/internal/preferences/{owner}/quality",
            json=body.model_dump(mode="json"),
        )
        return PreferenceView.model_validate(payload)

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

    async def playlist_download_new(
        self, owner: int, id: str, body: PlaylistDownload
    ) -> JobView:
        return JobView.model_validate(
            await self.request(
                "POST",
                f"/internal/playlists/{owner}/{id}/download-new",
                json=body.model_dump(mode="json"),
            )
        )

    async def playlist_retry_failed(
        self, owner: int, job_id: str, body: PlaylistRetry
    ) -> JobView:
        return JobView.model_validate(
            await self.request(
                "POST",
                f"/internal/playlists/{owner}/retry/{job_id}",
                json=body.model_dump(mode="json"),
            )
        )

    async def playlist_add_library_item(
        self, owner: int, playlist_id: str, item_id: str, revision: int
    ) -> PlaylistView:
        return PlaylistView.model_validate(
            await self.request(
                "POST",
                f"/internal/playlists/{owner}/{playlist_id}/add-library/{item_id}",
                json={"revision": revision},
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
            if response.status_code in {404, 409} or (
                path.startswith("/internal/search/")
                and response.status_code in {400, 429, 503}
            ):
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

    async def library(self, owner: int, term: str, offset: int) -> LibraryPage:
        payload = await self.request(
            "GET",
            f"/internal/library/{owner}",
            params={"term": term, "offset": offset},
        )
        return LibraryPage.model_validate(payload)

    async def replay(
        self, owner: int, id: str, body: ReplayRequest
    ) -> JobView:
        return JobView.model_validate(
            await self.request(
                "POST",
                f"/internal/library/{owner}/{id}/replay",
                json=body.model_dump(mode="json"),
            )
        )

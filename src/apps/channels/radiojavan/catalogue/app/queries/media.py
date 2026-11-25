import re
from urllib.parse import urlsplit

from pydantic import SecretStr

from src.apps.channels.radiojavan.catalogue.app.interfaces.catalogues import (
    IRadioJavanCatalogue,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaCollection

_IDENTITY = re.compile(r"[A-Za-z0-9_.+~-]{1,180}")


def _check(value: str) -> None:
    if value in {".", ".."} or not _IDENTITY.fullmatch(value):
        raise MediaSourceError("invalid_source_identity")


class RadioJavan:
    def __init__(self, catalogue: IRadioJavanCatalogue) -> None:
        self.catalogue = catalogue

    async def song(self, slug: str, api_key: SecretStr) -> MediaAsset:
        _check(slug)
        return await self.catalogue.media("mp3", slug, api_key)

    async def video(self, slug: str, api_key: SecretStr) -> MediaAsset:
        _check(slug)
        return await self.catalogue.media("video", slug, api_key)

    async def podcast(self, slug: str, api_key: SecretStr) -> MediaAsset:
        _check(slug)
        return await self.catalogue.media("podcast", slug, api_key)

    async def playlist(
        self, playlist_id: str, api_key: SecretStr
    ) -> MediaCollection:
        _check(playlist_id)
        return await self.catalogue.playlist(playlist_id, api_key, kind="mp3")

    async def video_playlist(
        self, playlist_id: str, api_key: SecretStr
    ) -> MediaCollection:
        _check(playlist_id)
        return await self.catalogue.playlist(
            playlist_id, api_key, kind="video"
        )

    async def short_link(
        self, code: str, api_key: SecretStr
    ) -> MediaAsset | MediaCollection:
        _check(code)
        url = await self.catalogue.expand(f"https://rj.app/m/{code}")
        parts = urlsplit(url).path.strip("/").split("/")
        match parts:
            case ["song", slug] | ["mp3s", "mp3", slug]:
                return await self.song(slug, api_key)
            case ["video", slug] | ["videos", "video", slug]:
                return await self.video(slug, api_key)
            case ["podcast", slug] | ["podcasts", "podcast", slug]:
                return await self.podcast(slug, api_key)
            case ["playlist", "mp3", playlist_id]:
                return await self.playlist(playlist_id, api_key)
            case ["playlist", "video", playlist_id]:
                return await self.video_playlist(playlist_id, api_key)
        raise MediaSourceError("unsupported_radiojavan_destination")

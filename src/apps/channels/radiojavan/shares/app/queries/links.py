from urllib.parse import urlsplit

from pydantic import SecretStr

from src.apps.channels.radiojavan.catalogue.app.interfaces.queries import (
    IRadioJavanRecordings,
)
from src.apps.channels.radiojavan.catalogue.domain.identities import (
    check_identity,
)
from src.apps.channels.radiojavan.playlists.app.interfaces.queries import (
    IRadioJavanPlaylists,
)
from src.apps.channels.radiojavan.shares.app.interfaces.links import (
    IRadioJavanShareLinks,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaCollection


class RadioJavanShares:
    def __init__(
        self,
        links: IRadioJavanShareLinks,
        recordings: IRadioJavanRecordings,
        playlists: IRadioJavanPlaylists,
    ) -> None:
        self.links = links
        self.recordings = recordings
        self.playlists = playlists

    async def short_link(
        self, code: str, api_key: SecretStr
    ) -> MediaAsset | MediaCollection:
        """Expand a Radio Javan share and read its recording or playlist."""
        check_identity(code)
        url = await self.links.resolve(code)
        parts = urlsplit(url).path.strip("/").split("/")
        match parts:
            case ["song", slug] | ["mp3s", "mp3", slug]:
                result = await self.recordings.song(slug, api_key)
            case ["video", slug] | ["videos", "video", slug]:
                result = await self.recordings.video(slug, api_key)
            case ["podcast", slug] | ["podcasts", "podcast", slug]:
                result = await self.recordings.podcast(slug, api_key)
            case ["playlist", "mp3", playlist_id]:
                result = await self.playlists.playlist(playlist_id, api_key)
            case ["playlist", "video", playlist_id]:
                result = await self.playlists.video_playlist(
                    playlist_id, api_key
                )
            case _:
                raise MediaSourceError("unsupported_radiojavan_destination")
        return result

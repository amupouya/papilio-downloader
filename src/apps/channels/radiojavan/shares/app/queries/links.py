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
from src.apps.channels.radiojavan.shares.domain.targets import (
    ShareKind,
    share_target,
)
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
        self,
        code: str,
        api_key: SecretStr | None = None,
        *,
        variant: ShareKind = "m",
    ) -> MediaAsset | MediaCollection:
        """Expand a Radio Javan share and read its recording or playlist."""
        check_identity(code)
        url = await self.links.resolve(code, variant=variant)
        kind, identity = share_target(url)
        match kind:
            case "song":
                result = await self.recordings.song(identity, api_key)
            case "video":
                result = await self.recordings.video(identity, api_key)
            case "podcast":
                result = await self.recordings.podcast(identity, api_key)
            case "playlist":
                result = await self.playlists.playlist(identity, api_key)
            case "video_playlist":
                result = await self.playlists.video_playlist(identity, api_key)
        return result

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
from src.apps.channels.radiojavan.shares.domain.targets import ShareKind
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
        """Read the recording or playlist identified by a Radio Javan share.

        Args:
            code: Provider-issued short code.
            api_key: Optional credential for catalogue access.
            variant: The link's original short path.
        Returns:
            The original selected asset or ordered playlist.
        Raises:
            MediaSourceError: The link or the referenced source cannot be read.
        """
        check_identity(code)
        target = await self.links.resolve(code, variant=variant)
        match target.kind:
            case "song":
                result = await self.recordings.song(target.identity, api_key)
            case "video":
                result = await self.recordings.video(target.identity, api_key)
            case "podcast":
                result = await self.recordings.podcast(
                    target.identity, api_key
                )
            case "playlist":
                result = await self.playlists.playlist(
                    target.identity, api_key
                )
            case "video_playlist":
                result = await self.playlists.video_playlist(
                    target.identity, api_key
                )
        return result

from pydantic import SecretStr

from src.apps.channels.radiojavan.catalogue.app.interfaces.reads import (
    IRadioJavanRecordings,
)
from src.apps.channels.radiojavan.catalogue.domain.identities import (
    check_identity,
)
from src.apps.channels.radiojavan.playlists.app.interfaces.reads import (
    IRadioJavanPlaylists,
)
from src.apps.channels.radiojavan.shares.app.interfaces.links import (
    IRadioJavanShareLinks,
)
from src.apps.channels.radiojavan.shares.domain.models.targets import ShareKind
from src.shared.media.results import MediaCollection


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
    ) -> MediaCollection:
        """Read the recording or playlist identified by a Radio Javan share.

        Args:
            code: Provider-issued short code.
            api_key: Optional credential for catalogue access.
            variant: The link's original short path.
        Returns:
            An ordered collection, containing one item for a recording.
        Raises:
            MediaSourceError: The link or the referenced source cannot be read.
        """
        check_identity(code)
        target = await self.links.resolve(code, variant=variant)
        match target.kind:
            case "song":
                asset = await self.recordings.song(target.identity, api_key)
                result = MediaCollection((asset,))
            case "video":
                asset = await self.recordings.video(target.identity, api_key)
                result = MediaCollection((asset,))
            case "podcast":
                asset = await self.recordings.podcast(target.identity, api_key)
                result = MediaCollection((asset,))
            case "playlist":
                result = await self.playlists.playlist(
                    target.identity, api_key
                )
            case "video_playlist":
                result = await self.playlists.video_playlist(
                    target.identity, api_key
                )
        return result

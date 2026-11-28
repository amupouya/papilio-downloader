from re import fullmatch

from pydantic import SecretStr, ValidationError
from yarl import URL

from src.apps.channels.youtube.playlists.domain.results.members import (
    PlaylistMember,
    PlaylistMembers,
)
from src.apps.channels.youtube.playlists.infra.catalogues.schemas import (
    PlaylistItems,
)
from src.shared.infra.extraction.errors import ExtractionError
from src.shared.infra.ytdlp.client import YTDLP
from src.shared.infra.ytdlp.headers import YOUTUBE_PLAYER_HEADERS
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.errors import MediaSourceError


class YouTubePlaylistCatalogue:
    origin = URL("https://www.youtube.com")
    music = URL("https://music.youtube.com")

    def __init__(self, extractor: YTDLP) -> None:
        self.extractor = extractor

    async def videos(
        self,
        playlist_id: str,
        *,
        seed: str | None = None,
        session: SecretStr | None = None,
    ) -> PlaylistMembers:
        """List the ordered members of one playlist within the worker bound.

        Args:
            playlist_id: Resolved YouTube playlist identity.
            seed: Optional starting video for a generated mix.
            session: Optional operator-scoped YouTube cookie session.
        Returns:
            Ordered members and whether a generated mix continues.
        Raises:
            MediaSourceError: The playlist cannot be read in full.
        """
        is_mix = playlist_id.startswith("RD")
        if playlist_id.startswith("MPRE"):
            address = self.music / "browse" / playlist_id
        elif seed and is_mix:
            address = (self.origin / "watch").with_query(
                v=seed, list=playlist_id
            )
        else:
            address = (self.origin / "playlist").with_query(list=playlist_id)
        request = ExtractionRequest(
            url=str(address),
            extractor="YoutubeTab",
            hosts=("youtube.com", "youtubei.googleapis.com"),
            format="best",
            provider_headers=YOUTUBE_PLAYER_HEADERS,
            max_entries=ExtractionRequest.MAX_ENTRIES,
            flat_playlist=True,
            youtube_session=session,
        )
        try:
            raw = await self.extractor.extract(request)
            members = PlaylistItems.model_validate(raw)
        except ExtractionError as error:
            raise MediaSourceError(str(error)) from None
        except ValidationError:
            raise MediaSourceError("invalid_youtube_playlist") from None
        if members.has_more and not is_mix:
            raise MediaSourceError("media_collection_too_large")
        items = tuple(
            PlaylistMember(
                identity
                if (identity := member.video_id)
                and fullmatch(r"[A-Za-z0-9_-]{11}", identity)
                else None,
                bool(member.url and "/shorts/" in member.url),
            )
            for member in members.items
        )
        return PlaylistMembers(items, has_more=members.has_more)

from src.apps.channels.pinterest.search.app.interfaces.queries import (
    IPinterestSearch,
)
from src.apps.channels.soundcloud.search.app.interfaces.queries import (
    ISoundCloudSearch,
)
from src.apps.channels.youtube.search.app.interfaces.queries import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.errors import YouTubeSearchError
from src.apps.telegram_ui.interaction.domain.search import (
    SearchResult,
    SearchSource,
    SearchUnavailable,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.search import MediaSearchRequest


class TelegramChannelSearch:
    limit = 6

    def __init__(
        self,
        youtube: IYouTubeSearch,
        soundcloud: ISoundCloudSearch,
        pinterest: IPinterestSearch,
    ) -> None:
        self.youtube = youtube
        self.soundcloud = soundcloud
        self.pinterest = pinterest

    async def find(
        self, source: SearchSource, text: str
    ) -> tuple[SearchResult, ...]:
        """Fetch the first results for the selected provider.

        Args:
            source: Chosen provider with an installed search contract.
            text: User's text to validate before provider I/O.
        Returns:
            Up to six ordered results and their original links.
        """
        try:
            result = await self._find(source, text)
            return result
        except (MediaSourceError, YouTubeSearchError):
            raise SearchUnavailable from None

    async def _find(
        self, source: SearchSource, text: str
    ) -> tuple[SearchResult, ...]:
        if source is SearchSource.YOUTUBE:
            videos = await self.youtube.search(SearchRequest(query=text))
            result = tuple(
                SearchResult(
                    item.title,
                    f"https://youtu.be/{item.video_id}",
                    duration_seconds=item.duration_seconds,
                )
                for item in videos.items[: self.limit]
            )

        else:
            request = MediaSearchRequest(query=text)
            gateway = (
                self.soundcloud
                if source is SearchSource.SOUNDCLOUD
                else self.pinterest
            )
            matches = await gateway.search(request)
            result = tuple(
                SearchResult(
                    hit.title, hit.url, hit.artist, hit.duration_seconds
                )
                for hit in matches.items[: self.limit]
            )
        return result

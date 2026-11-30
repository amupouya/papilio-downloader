from src.apps.channels.pinterest.search.app.interfaces.reads import (
    IPinterestSearch,
)
from src.apps.channels.soundcloud.search.app.interfaces.reads import (
    ISoundCloudSearch,
)
from src.apps.channels.youtube.search.app.interfaces.reads import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.enums.failure import (
    SearchFailure as YouTubeSearchFailure,
)
from src.apps.telegram_ui.interaction.domain.enums.search import (
    SearchFailure,
    SearchSource,
)
from src.apps.telegram_ui.interaction.domain.models.search import SearchResult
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
    ) -> tuple[SearchResult, ...] | SearchFailure:
        """Fetch the first results for the selected provider.

        Args:
            source: Chosen provider with an installed search contract.
            text: User's text to validate before provider I/O.
        Returns:
            Ordered results, where empty means no matches, or a provider
            failure. Cancellation and unexpected failures propagate.
        """
        if source is SearchSource.YOUTUBE:
            videos = await self.youtube.search(SearchRequest(query=text))
            result: tuple[SearchResult, ...] | SearchFailure = (
                SearchFailure.UNAVAILABLE
                if isinstance(videos, YouTubeSearchFailure)
                else tuple(
                    SearchResult(
                        item.title,
                        f"https://www.youtube.com/shorts/{item.video_id}"
                        if item.is_short
                        else f"https://youtu.be/{item.video_id}",
                        duration_seconds=item.duration_seconds,
                        thumbnail_url=item.thumbnail_url,
                        creator=item.channel,
                    )
                    for item in videos.items[: self.limit]
                )
            )
        else:
            request = MediaSearchRequest(query=text)
            gateway = (
                self.soundcloud
                if source is SearchSource.SOUNDCLOUD
                else self.pinterest
            )
            try:
                matches = await gateway.search(request)
            except MediaSourceError:
                result = SearchFailure.UNAVAILABLE
            else:
                result = tuple(
                    SearchResult(
                        hit.title,
                        hit.url,
                        artist=hit.artist,
                        duration_seconds=hit.duration_seconds,
                        thumbnail_url=hit.thumbnail_url,
                        creator=hit.creator,
                    )
                    for hit in matches.items[: self.limit]
                )
        return result

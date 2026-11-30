from urllib.parse import urlsplit

from src.apps.channels.soundcloud.search.domain.results.pages import (
    SearchCursor,
)
from src.apps.channels.soundcloud.search.infra.http.schemas import (
    SoundCloudPage,
)
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.search import MediaHit, MediaSearchPage


class SoundCloudPageMapper:
    @staticmethod
    def page(
        data: SoundCloudPage, client_id: str
    ) -> MediaSearchPage[SearchCursor]:
        """Keep playable metadata in the source service's result order."""
        tracks = []
        for track in data.collection:
            if track.access in {"blocked", "preview"}:
                continue
            target = urlsplit(track.permalink_url)
            if (
                target.scheme != "https"
                or target.hostname
                not in {"soundcloud.com", "www.soundcloud.com"}
                or target.username is not None
            ):
                continue
            milliseconds = track.full_duration or track.duration
            thumbnail = MediaSourceMapper.artwork(
                track.artwork_url, ("sndcdn.com",)
            ) or MediaSourceMapper.artwork(track.avatar_url, ("sndcdn.com",))
            tracks.append(
                MediaHit(
                    str(track.id),
                    track.title,
                    track.permalink_url,
                    track.artist or track.uploader,
                    milliseconds / 1000 if milliseconds is not None else None,
                    thumbnail,
                )
            )
        cursor = (
            SearchCursor(data.next_href, client_id) if data.next_href else None
        )
        return MediaSearchPage(tuple(tracks), cursor)

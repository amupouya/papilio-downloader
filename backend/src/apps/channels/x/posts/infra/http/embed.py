from math import pi

from yarl import URL
from yt_dlp.jsinterp import js_number_to_string

from src.apps.channels.x.posts.infra.http.mappers import XEmbedMapper
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class XPostEmbed:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def read(self, post_id: str) -> MediaCollection | None:
        """Read media exposed by the provider's public embed."""
        token = js_number_to_string((int(post_id) / 1e15) * pi, 36).translate(
            str.maketrans(dict.fromkeys("0."))
        )
        url = URL("https://cdn.syndication.twimg.com/tweet-result").with_query(
            id=post_id, lang="en", token=token
        )
        try:
            data = await self.http.object(str(url))
        except MediaSourceError as error:
            if str(error) not in {"catalogue_http_403", "catalogue_http_404"}:
                raise
            result = None
        else:
            result = XEmbedMapper.collection(data, post_id)
        return result

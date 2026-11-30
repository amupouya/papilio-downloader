from collections.abc import Mapping
from urllib.parse import urlsplit

import pytest

from src.apps.channels.x.posts.app.services.media import XPosts
from src.apps.channels.x.posts.infra.catalogues.media import XPostCatalogue
from src.apps.channels.x.posts.infra.http.embed import XPostEmbed
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("expected_id", ["12345", "54321"])
async def test_public_post_reads_mixed_media_in_order(
    expected_id: str,
) -> None:
    class PublicFixture(CatalogueHTTP):
        async def object(
            self, url: str, *, headers: Mapping[str, str] | None = None
        ) -> dict[str, object]:
            assert urlsplit(url).hostname == "cdn.syndication.twimg.com"
            assert "id=12345" in url and "token=" in url
            return {
                "id_str": expected_id,
                "mediaDetails": [
                    {
                        "type": "photo",
                        "media_url_https": "https://pbs.twimg.com/media/a.jpg",
                    },
                    {
                        "type": "video",
                        "video_info": {
                            "variants": [
                                {
                                    "url": "https://video.twimg.com/a.mp4",
                                    "content_type": "video/mp4",
                                    "bitrate": 100,
                                },
                                {
                                    "url": "https://video.twimg.com/b.mp4",
                                    "content_type": "video/mp4",
                                    "bitrate": 200,
                                },
                            ]
                        },
                    },
                ],
            }

    fixture = PublicFixture.__new__(PublicFixture)
    gallery = GalleryCatalogue.__new__(GalleryCatalogue)
    posts = XPosts(XPostCatalogue(gallery, XPostEmbed(fixture)))
    if expected_id != "12345":
        with pytest.raises(MediaSourceError, match="x_post_identity_mismatch"):
            await posts.post("12345")
    else:
        selection = await posts.post("12345")
        assert [urlsplit(item.url).path for item in selection.items] == [
            "/media/a.jpg",
            "/b.mp4",
        ]

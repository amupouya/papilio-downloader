from collections.abc import Mapping

import pytest

from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.instagram.feed import InstagramReelFeed
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("member", [None, "2", "3"])
async def test_public_highlight_preserves_order_and_exact_selection(
    member: str | None,
) -> None:
    class PublicHTTP(CatalogueHTTP):
        async def object(
            self, url: str, *, headers: Mapping[str, str] | None = None
        ) -> dict[str, object]:
            assert url.endswith("?reel_ids=highlight%3A1234")
            photo = {
                "url": "https://cdninstagram.com/source.jpg",
                "width": 720,
                "height": 720,
            }
            return {
                "reels": {
                    "highlight:1234": {
                        "user": {"username": "public", "is_private": False},
                        "media_count": 2,
                        "items": [
                            {
                                "pk": 1,
                                "media_type": 1,
                                "image_versions2": {"candidates": [photo]},
                            },
                            {
                                "pk": 2,
                                "media_type": 2,
                                "video_versions": [
                                    {
                                        **photo,
                                        "url": "https://cdninstagram.com/source.mp4",
                                    }
                                ],
                                "video_duration": 8,
                            },
                        ],
                    }
                }
            }

    feed = InstagramReelFeed(PublicHTTP.__new__(PublicHTTP))
    if member == "3":
        with pytest.raises(
            MediaSourceError, match="instagram_reel_member_unavailable"
        ):
            await feed.highlight("1234", member)
    else:
        items = (await feed.highlight("1234", member)).items
        assert [item.metadata.source_id for item in items] == (
            ["1", "2"] if member is None else ["2"]
        )
        assert items[-1].duration_seconds == 8

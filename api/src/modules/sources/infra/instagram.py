"""Preserve Instagram photos, stories and carousel order at the pinned API."""

import re
from typing import Any
from urllib.parse import urlsplit

from yt_dlp.extractor.instagram import (
    InstagramBaseIE,
    InstagramIE,
    InstagramStoryIE,
)

from src.modules.sources.infra.failures import failure_code
from src.modules.sources.infra.images import original_image
from src.modules.sources.infra.instagram_stories import anonymous_stories


class InstagramImagesIE(InstagramBaseIE):
    def _extract_product_media(self, product_media):
        result = super()._extract_product_media(product_media)
        if product_media.get("media_type") == 2 and not result.get("formats"):
            # InstagramStoryIE otherwise silently drops this collection member.
            raise ValueError("source_unavailable")
        if product_media.get("media_type") != 1:
            return result
        candidates = (product_media.get("image_versions2") or {}).get(
            "candidates", []
        )
        candidates = [
            value
            for value in candidates
            if value.get("url") and value.get("width") and value.get("height")
        ]
        if candidates:
            source = max(
                candidates, key=lambda value: value["width"] * value["height"]
            )["url"]
        else:
            # Logged-out GraphQL candidates can expose URLs without dimensions.
            # Use the canonical image belonging to this photo, not a thumbnail.
            source = product_media.get("display_uri")
        if not source:
            raise ValueError("source_unavailable")
        image = original_image(source, "Instagram photo", str(result["id"]))
        # The upstream extractor checks formats even for a photo. This entry
        # stays raw and is downloaded by the bounded image adapter, not yt-dlp.
        return {
            **result,
            **image,
            "formats": [
                {
                    "format_id": "original-image",
                    "url": image["url"],
                    "ext": image["ext"],
                    "protocol": "https",
                }
            ],
        }


class InstagramMediaIE(InstagramImagesIE, InstagramIE):
    pass


class InstagramStoryMediaIE(InstagramImagesIE, InstagramStoryIE):
    pass


def instagram(client: Any, url: str) -> dict[str, Any]:
    for extractor_type in (InstagramStoryMediaIE, InstagramMediaIE):
        if extractor_type.suitable(url):
            try:
                result = extractor_type(client).extract(url)
            except Exception as error:
                story = re.fullmatch(
                    r"/stories/([\w.]+)(?:/([0-9]+))?/?", urlsplit(url).path
                )
                if (
                    not story
                    or story[1] == "highlights"
                    or failure_code(error)
                    not in {"login_required", "source_unavailable"}
                ):
                    raise
                result = anonymous_stories(client, story[1], story[2])
            return result
    return client.extract_info(url, download=False)

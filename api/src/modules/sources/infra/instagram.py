"""Preserve Instagram photos and carousel order at the pinned API."""

from typing import Any

from yt_dlp.extractor.instagram import InstagramIE

from src.modules.sources.infra.images import original_image


class InstagramMediaIE(InstagramIE):
    def _extract_product_media(self, product_media):
        result = super()._extract_product_media(product_media)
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


def instagram(client: Any, url: str) -> dict[str, Any]:
    if not InstagramMediaIE.suitable(url):
        return client.extract_info(url, download=False)
    extractor = InstagramMediaIE(client)
    return extractor.extract(url)

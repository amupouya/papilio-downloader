from urllib.parse import urlencode

from src.shared.infra.gallerydl.instagram import INSTAGRAM_MEDIA_HOSTS
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.instagram.feed_schemas import ReelFeed, ReelMember
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramReelFeed:
    _headers = {
        "User-Agent": "Mozilla/5.0",
        "X-IG-App-ID": "936619743392459",
        "Referer": "https://www.instagram.com/",
    }

    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def highlight(
        self, highlight_id: str, member_id: str | None
    ) -> MediaCollection:
        """Read the full public highlight directly by ID."""
        result = await self._read(f"highlight:{highlight_id}", member_id)
        return result

    async def _read(
        self, reel_id: str, member_id: str | None
    ) -> MediaCollection:
        params = urlencode({"reel_ids": reel_id})
        data = await self.http.object(
            f"https://i.instagram.com/api/v1/feed/reels_media/?{params}",
            headers=self._headers,
        )
        try:
            reel = ReelFeed.model_validate(data).reels.get(reel_id)
        except ValueError:
            raise MediaSourceError("incomplete_instagram_reel_feed") from None
        if reel is None:
            raise MediaSourceError("instagram_public_reel_unavailable")
        if reel.user.is_private:
            raise MediaSourceError("source_authentication_required")
        by_id = {str(item.pk): item for item in reel.items}
        if len(by_id) != len(reel.items) or (
            reel.media_count is not None and reel.media_count != len(by_id)
        ):
            raise MediaSourceError("incomplete_instagram_reel_feed")
        members = reel.items
        if member_id is not None:
            if (selected := by_id.get(member_id)) is None:
                raise MediaSourceError("instagram_reel_member_unavailable")
            members = (selected,)
        items = [self._media(item, reel.user.username) for item in members]
        return MediaSourceMapper.collection(
            {"items": items}, hosts=INSTAGRAM_MEDIA_HOSTS
        )

    @staticmethod
    def _media(item: ReelMember, author: str) -> dict[str, object]:
        video = item.media_type == 2
        candidates = item.video_versions or () if video else item.photos
        best = max(
            candidates,
            key=lambda value: value.width * value.height,
            default=None,
        )
        if best is None:
            raise MediaSourceError("incomplete_instagram_reel_feed")
        cover = max(
            item.photos,
            key=lambda value: value.width * value.height,
            default=None,
        )
        return {
            "id": str(item.pk),
            "url": best.url,
            "ext": "mp4" if video else "jpg",
            "duration": item.video_duration,
            "width": best.width,
            "height": best.height,
            "thumbnail": cover.url if cover and video else None,
            "description": item.caption,
            "uploader": author,
            "like_count": item.like_count,
            "view_count": item.view_count,
            "upload_date": str(item.taken_at) if item.taken_at else None,
        }

from pathlib import PurePosixPath

from yarl import URL

from src.apps.channels.instagram.stories.infra.http.schemas import (
    ViewerResult,
    ViewerStory,
)
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class StoryMediaMapper:
    _assets = URL("https://cdn.iqsaved.com/img2.php")
    _image_ext = {"jpg", "jpeg", "png", "webp"}

    @classmethod
    def collection(
        cls, result: ViewerResult, username: str, media_id: str | None
    ) -> MediaCollection:
        """Select originals from the matching account in story order."""
        if not (
            username.casefold()
            == result.username.casefold()
            == result.user.username.casefold()
        ):
            raise MediaSourceError("instagram_story_identity_mismatch")
        if any(
            "_" in story.id and story.id.partition("_")[2] != result.user.id
            for story in result.user.reels
        ):
            raise MediaSourceError("instagram_story_identity_mismatch")
        stories = {story.media_id: story for story in result.user.reels}
        if len(stories) != len(result.user.reels):
            raise MediaSourceError("incomplete_instagram_story_tray")
        if media_id is not None:
            selected = stories.get(media_id)
            if selected is None:
                raise MediaSourceError("instagram_story_unavailable")
            items = (selected,)
        else:
            items = result.user.reels
        return MediaSourceMapper.collection(
            {
                "items": [
                    cls._media(story, result.user.username) for story in items
                ]
            },
            hosts=("cdn.iqsaved.com",),
        )

    @classmethod
    def _media(cls, story: ViewerStory, owner: str) -> dict[str, object]:
        payload = story.video_url if story.is_video else story.display_url
        extension = (
            "mp4"
            if story.is_video
            else PurePosixPath(story.display_url_filename or ".jpg")
            .suffix[1:]
            .lower()
            or "jpg"
        )
        if not payload or (
            not story.is_video and extension not in cls._image_ext
        ):
            raise MediaSourceError("incomplete_instagram_story_tray")
        return {
            "url": str(cls._assets.with_query(url=payload)),
            "ext": extension,
            "id": story.media_id,
            "title": f"{owner} {story.media_id}",
            "uploader": owner,
            "upload_date": str(story.taken_at) if story.taken_at else None,
            "thumbnail": str(cls._assets.with_query(url=story.display_url))
            if story.is_video and story.display_url
            else None,
            "http_headers": {"User-Agent": "Mozilla/5.0"},
        }

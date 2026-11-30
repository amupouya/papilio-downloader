from pathlib import PurePosixPath
from urllib.parse import urlsplit

from src.apps.channels.threads.posts.infra.http.schemas import Post, Rendition
from src.shared.enums.media import MediaKind
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.errors import MediaSourceError
from src.shared.media.metadata import MediaMetadata
from src.shared.media.results import MediaAsset, MediaCollection


class ThreadsPostMapper:
    hosts = ("cdninstagram.com", "fbcdn.net")

    @classmethod
    def best(cls, items: tuple[Rendition, ...]) -> Rendition | None:
        """Select the largest published rendition on a Meta media host."""
        return max(
            (
                item
                for item in items
                if MediaSourceMapper.artwork(item.url, cls.hosts)
            ),
            key=lambda item: item.width * item.height,
            default=None,
        )

    @classmethod
    def collection(cls, post: Post) -> MediaCollection:
        """Map all attachments of the selected public post in order."""
        if post.user is not None and post.user.text_post_app_is_private:
            raise MediaSourceError("threads_post_unavailable")
        author = post.user.username if post.user else None
        caption = post.caption.text if post.caption else None
        items = []
        attachments = post.carousel_media or (post,)
        if post.media_type == 8 and not post.carousel_media:
            raise MediaSourceError("threads_media_unavailable")
        for attachment in attachments:
            video = attachment.media_type == 2 or bool(
                attachment.video_versions
            )
            images = (
                cls.best(attachment.image_versions2.candidates)
                if attachment.image_versions2
                else None
            )
            source = (
                cls.best(attachment.video_versions or ()) if video else images
            )
            if source is None:
                raise MediaSourceError("threads_media_unavailable")
            ending = (
                PurePosixPath(urlsplit(source.url).path)
                .suffix.lower()
                .removeprefix(".")
            )
            extension = (
                "mp4"
                if video
                else ending
                if ending in {"jpg", "jpeg", "png", "webp", "avif"}
                else "jpg"
            )
            items.append(
                MediaAsset(
                    url=source.url,
                    kind=MediaKind.VIDEO if video else MediaKind.PHOTO,
                    extension=extension,
                    title=caption,
                    artist=author,
                    artwork_url=images.url if video and images else None,
                    metadata=MediaMetadata(
                        source_id=attachment.pk or post.code,
                        description=caption,
                        author=author,
                        width=source.width or None,
                        height=source.height or None,
                    ),
                )
            )
        return MediaCollection(tuple(items))

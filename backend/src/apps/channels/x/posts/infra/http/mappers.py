from yarl import URL

from src.apps.channels.x.posts.infra.http.schemas import (
    EmbeddedPost,
    PostMedia,
)
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class XEmbedMapper:
    @classmethod
    def collection(
        cls, data: dict[str, object], post_id: str
    ) -> MediaCollection | None:
        """Map the matching public post's media in display order.

        Args:
            data: Unvalidated response from the public embed endpoint.
            post_id: Requested X post ID.
        Returns:
            Ordered media when present, or None for an empty post.
        Raises:
            MediaSourceError: The embed is invalid or identifies another post.
        """
        result = None
        if data:
            try:
                post = EmbeddedPost.model_validate(data)
            except ValueError:
                raise MediaSourceError("invalid_x_public_post") from None
            if post.id_str != post_id:
                raise MediaSourceError("x_post_identity_mismatch")
            if post.media:
                result = cls._collection(post)
        return result

    @classmethod
    def _collection(cls, post: EmbeddedPost) -> MediaCollection:
        facts = {
            "description": post.text,
            "upload_date": post.created_at,
            "uploader": post.user.name if post.user else None,
            "uploader_id": post.user.screen_name if post.user else None,
            "like_count": post.favorite_count,
            "comment_count": post.conversation_count,
            "repost_count": post.retweet_count,
            "language": post.lang,
        }
        items = [
            {**facts, **cls._media(item), "id": f"{post.id_str}-{index}"}
            for index, item in enumerate(post.media, 1)
        ]
        return MediaSourceMapper.collection(
            {"items": items}, hosts=("twimg.com",)
        )

    @staticmethod
    def _media(item: PostMedia) -> dict[str, object]:
        if item.type == "photo" and item.media_url_https:
            url = URL(item.media_url_https, encoded=True).update_query(
                name="orig"
            )
            result: dict[str, object] = {"url": str(url)}
        elif item.type != "photo" and item.video_info is not None:
            variants = item.video_info.variants
            direct = (v for v in variants if v.content_type == "video/mp4")
            if best := max(direct, key=lambda v: v.bitrate, default=None):
                duration = item.video_info.duration_millis
                result = {
                    "url": best.url,
                    "ext": "mp4",
                    "thumbnail": item.media_url_https,
                    "duration": duration / 1000
                    if duration is not None
                    else None,
                }
            else:
                for variant in variants:
                    if variant.content_type in {
                        "application/x-mpegURL",
                        "application/vnd.apple.mpegurl",
                    }:
                        result = {
                            "url": variant.url,
                            "ext": "mp4",
                            "protocol": "m3u8",
                        }
                        break
                else:
                    raise MediaSourceError("incomplete_x_public_post")
        else:
            raise MediaSourceError("incomplete_x_public_post")
        return result

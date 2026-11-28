from yarl import URL

from src.apps.channels.tiktok.videos.infra.http.schemas import (
    PlaybackPost,
    PlaybackVideo,
    ResolverVideo,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.metadata import MediaMetadata
from src.shared.media.results import MediaAsset, MediaCollection


class TikTokMediaMapper:
    @staticmethod
    def playback(
        post: PlaybackPost,
        video: PlaybackVideo,
        headers: tuple[tuple[str, str], ...],
        resolutions: tuple[int, ...],
    ) -> MediaCollection:
        """Map the selected MP4 and its ephemeral request information.

        Args:
            post: Public post metadata matched to the requested video identity.
            video: Validated player rendition.
            headers: Request headers scoped to the exact rendition URL.
            resolutions: Native renditions with an allowed playback URL.
        Returns:
            One original MP4 with public metadata and its transfer inputs.
        """
        asset = MediaAsset(
            url=video.url,
            kind=MediaKind.VIDEO,
            extension="mp4",
            title=post.description,
            size_bytes=video.size or None,
            duration_seconds=video.duration,
            artwork_url=MediaSourceMapper.artwork(
                video.cover,
                ("tiktokcdn.com", "tiktokcdn-us.com", "tiktokcdn-eu.com"),
            ),
            metadata=MediaMetadata(
                source_id=post.id,
                description=post.description,
                author=post.author.nickname,
                author_id=post.author.unique_id,
                published_at=str(post.published_at)
                if post.published_at
                else None,
                width=video.width,
                height=video.height,
                views=post.stats.views,
                likes=post.stats.likes,
                comments=post.stats.comments,
                reposts=post.stats.shares,
            ),
            request_headers=headers,
            native_resolutions=resolutions,
            has_audio=True if post.music and post.music.play_url else None,
        )
        return MediaCollection((asset,))

    @staticmethod
    def collection(
        video: ResolverVideo, endpoint: URL, hosts: tuple[str, ...]
    ) -> MediaCollection:
        media = endpoint.join(URL(video.play, encoded=True))
        return MediaSourceMapper.collection(
            {
                "url": str(media),
                "ext": "mp4",
                "id": video.id,
                "title": video.title,
                "description": video.title,
                "duration": video.duration,
                "filesize": video.size or None,
                "thumbnail": video.cover,
                "uploader": video.author.nickname if video.author else None,
                "uploader_id": video.author.unique_id
                if video.author
                else None,
                "upload_date": str(video.create_time)
                if video.create_time
                else None,
                "view_count": video.play_count,
                "like_count": video.digg_count,
                "comment_count": video.comment_count,
                "share_count": video.share_count,
                "download_count": video.download_count,
            },
            hosts=hosts,
        )

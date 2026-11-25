from yarl import URL

from src.apps.channels.tiktok.videos.infra.http.schemas import ResolverVideo
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.results import MediaCollection


class TikTokMediaMapper:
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

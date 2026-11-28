from urllib.parse import urlsplit

from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.errors import VideoDownloadError
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDetails,
    VideoSource,
)
from src.apps.channels.youtube.videos.infra.catalogues.schemas import (
    NativeTrack,
    ReadyVideo,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.results import MediaAsset


class YouTubeSourceMapper:
    @classmethod
    def source(
        cls,
        data: dict[str, object],
        requested: VideoRequest,
        *,
        max_bytes: int | None = None,
    ) -> VideoSource:
        """Map a valid selected provider response to a source for transfer."""
        try:
            source = ReadyVideo.model_validate(data)
        except ValueError:
            raise VideoDownloadError("invalid_youtube_source") from None
        tracks = source.requested_formats
        video = tracks[0] if tracks else source
        height = video.height
        if (
            source.id != requested.video_id
            or height is None
            or not 0
            < min(height, video.width or height)
            <= requested.max_height
            or source.live_status in {"is_live", "is_upcoming", "post_live"}
            or source.has_drm
            or video.ext != "mp4"
            or not video.vcodec.startswith("avc1")
        ):
            raise VideoDownloadError("invalid_youtube_source")
        audio = None
        if tracks is not None:
            selected = tracks[1]
            if (
                not requested.prefer_split
                or selected.ext != "m4a"
                or selected.vcodec != "none"
                or not selected.acodec.startswith("mp4a")
            ):
                raise VideoDownloadError("invalid_youtube_source")
            audio = MediaAsset(
                cls._url(selected),
                MediaKind.AUDIO,
                "m4a",
                size_bytes=selected.filesize,
                user_agent=selected.http_headers.get("User-Agent"),
            )
        elif not video.acodec.startswith("mp4a"):
            raise VideoDownloadError("invalid_youtube_source")
        details = VideoDetails(
            requested.video_id,
            source.title,
            height,
            source.duration,
            MediaSourceMapper.facts(source),
            MediaSourceMapper.artwork(
                source.thumbnail, ("ytimg.com", "googleusercontent.com")
            ),
        )
        return VideoSource(
            details,
            cls._url(video),
            video.filesize,
            video.http_headers.get("User-Agent"),
            audio,
            cls._resolutions(source.available_formats, max_bytes),
        )

    @classmethod
    def _resolutions(
        cls, formats: tuple[NativeTrack, ...], limit: int | None
    ) -> tuple[int, ...]:
        sizes = []
        compatible = []
        for track in formats:
            try:
                cls._url(track)
            except VideoDownloadError:
                continue
            if (
                track.filesize is not None
                and limit is not None
                and track.filesize > limit
            ):
                continue
            if (
                track.ext == "m4a"
                and track.vcodec == "none"
                and track.acodec.startswith("mp4a")
            ):
                sizes.append(track.filesize or 0)
            elif (
                track.ext == "mp4"
                and track.vcodec.startswith("avc1")
                and track.height
                and track.width
            ):
                compatible.append(track)
        resolutions = set()
        for video in compatible:
            if video.acodec.startswith("mp4a") or (
                sizes
                and (
                    limit is None
                    or (video.filesize or 0) + min(sizes) <= limit
                )
            ):
                assert video.width and video.height
                resolutions.add(min(video.width, video.height))
        return tuple(sorted(resolutions))

    @staticmethod
    def _url(track: NativeTrack) -> str:
        if track.url is None or track.protocol != "https":
            raise VideoDownloadError("invalid_youtube_source")
        try:
            destination = urlsplit(track.url)
            host = destination.hostname or ""
            if (
                destination.scheme != "https"
                or destination.port not in {None, 443}
                or destination.username is not None
                or destination.password is not None
                or not (
                    host == "googlevideo.com"
                    or host.endswith(".googlevideo.com")
                )
            ):
                raise ValueError
        except ValueError:
            raise VideoDownloadError("invalid_youtube_source") from None
        return track.url

from pathlib import PurePosixPath
from urllib.parse import urlsplit

from pydantic import ValidationError

from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.infra.media.schemas import (
    ExtractedCollection,
    ExtractedFacts,
    ExtractedMedia,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.metadata import MediaMetadata
from src.shared.media.results import MediaAsset, MediaCollection

_TYPES = {
    **dict.fromkeys(
        ("jpeg", "jpg", "png", "webp", "gif", "avif", "heic"), MediaKind.PHOTO
    ),
    **dict.fromkeys(("mp4", "webm", "mov", "mkv"), MediaKind.VIDEO),
    **dict.fromkeys(
        ("mp3", "m4a", "aac", "ogg", "opus", "wav", "flac"), MediaKind.AUDIO
    ),
}


class MediaSourceMapper:
    @classmethod
    def artwork(cls, url: str | None, hosts: tuple[str, ...]) -> str | None:
        if url and cls._valid_url(url, hosts):
            result = url
        else:
            result = None
        return result

    @staticmethod
    def facts(item: ExtractedFacts) -> MediaMetadata:
        """Keep public facts separate from signed transfer URLs and headers."""
        return MediaMetadata(
            source_id=str(item.id) if item.id is not None else None,
            description=item.description,
            author=item.uploader or item.channel,
            author_id=item.uploader_id,
            album=item.album,
            published_at=item.upload_date or item.release_date,
            width=item.width,
            height=item.height,
            views=item.view_count,
            likes=item.like_count,
            comments=item.comment_count,
            reposts=item.repost_count
            if item.repost_count is not None
            else item.share_count,
            downloads=item.download_count,
            saves=item.save_count,
            dislikes=item.dislike_count,
            channel=item.channel,
            license=item.license,
            language=item.language,
            availability=item.availability,
            tags=item.tags or (),
            categories=item.categories or (),
            artists=item.artists or (),
        )

    @classmethod
    def collection(
        cls, raw: dict[str, object], *, hosts: tuple[str, ...]
    ) -> MediaCollection:
        try:
            if "items" in raw:
                items = ExtractedCollection.model_validate(raw).items
            else:
                items = (ExtractedMedia.model_validate(raw),)
        except ValidationError:
            raise MediaSourceError("invalid_media_catalogue") from None
        return MediaCollection(
            tuple(cls._asset(item, hosts) for item in items)
        )

    @classmethod
    def _asset(
        cls, item: ExtractedMedia, hosts: tuple[str, ...]
    ) -> MediaAsset:
        try:
            target = urlsplit(item.url)
            allowed = cls._valid_url(item.url, hosts)
            extension = (
                item.extension
                or item.ext
                or PurePosixPath(target.path).suffix[1:]
            ).lower()
        except ValueError:
            raise MediaSourceError("invalid_media_destination") from None
        if not allowed:
            raise MediaSourceError("invalid_media_destination")
        if (
            item.has_drm
            or item.is_live
            or item.live_status in {"is_live", "is_upcoming"}
        ):
            raise MediaSourceError("unsupported_media_source")
        if item.format_id and "preview" in item.format_id.lower():
            raise MediaSourceError("preview_media_not_supported")
        kind = _TYPES.get(extension)
        if item.vcodec == "none" and item.acodec not in {None, "none"}:
            kind = MediaKind.AUDIO
        if kind is None:
            raise MediaSourceError("unsupported_media_format")
        protocol = item.protocol or "https"
        if protocol not in {"https", "http", "m3u8", "m3u8_native"}:
            raise MediaSourceError("unsupported_media_transport")
        manifest = ManifestFormat.HLS if protocol.startswith("m3u8") else None
        return MediaAsset(
            url=item.url,
            kind=kind,
            extension=extension,
            title=item.track or item.title or item.description,
            size_bytes=item.filesize,
            duration_seconds=item.duration,
            manifest=manifest,
            user_agent=item.http_headers.get("User-Agent"),
            artist=item.artist or item.uploader,
            artwork_url=cls.artwork(item.thumbnail, hosts),
            metadata=cls.facts(item),
            has_audio=item.acodec != "none" if item.acodec else None,
        )

    @staticmethod
    def _valid_url(url: str, hosts: tuple[str, ...]) -> bool:
        try:
            target = urlsplit(url)
            host = target.hostname or ""
            result = (
                target.scheme == "https"
                and target.port in {None, 443}
                and target.username is None
                and target.password is None
                and any(
                    host == item or host.endswith("." + item) for item in hosts
                )
            )
        except ValueError:
            result = False
        return result

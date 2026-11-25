from pathlib import PurePosixPath
from urllib.parse import urlsplit

from pydantic import ValidationError

from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.infra.media.schemas import ExtractedCollection, ExtractedMedia
from src.shared.media.errors import MediaSourceError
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
            artwork_url=item.thumbnail
            if item.thumbnail and cls._valid_url(item.thumbnail, hosts)
            else None,
        )

    @staticmethod
    def _valid_url(url: str, hosts: tuple[str, ...]) -> bool:
        try:
            target = urlsplit(url)
            host = target.hostname or ""
            return (
                target.scheme == "https"
                and target.port in {None, 443}
                and target.username is None
                and target.password is None
                and any(
                    host == item or host.endswith("." + item) for item in hosts
                )
            )
        except ValueError:
            return False

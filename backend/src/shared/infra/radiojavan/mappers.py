from pathlib import PurePosixPath
from urllib.parse import urlsplit

from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.infra.radiojavan.schemas import RadioAlbum, RadioMedia
from src.shared.media.errors import MediaSourceError
from src.shared.media.metadata import MediaMetadata
from src.shared.media.results import MediaAsset

_EXTENSIONS = {
    MediaKind.AUDIO: {"mp3", "m4a", "aac", "ogg"},
    MediaKind.VIDEO: {"mp4", "m4v", "webm", "mov"},
}


def public_path(url: str) -> str | None:
    try:
        target = urlsplit(url)
        host = target.hostname or ""
        if (
            target.scheme != "https"
            or target.port not in {None, 443}
            or target.username is not None
            or target.password is not None
            or not any(
                host == domain or host.endswith("." + domain)
                for domain in (
                    "radiojavan.com",
                    "rjmusicmedia.com",
                    "rjcdn.com",
                    "media-rj.com",
                    "rjassets.com",
                )
            )
            or "preview" in target.path.lower()
        ):
            result = None
        else:
            result = target.path
    except ValueError:
        result = None
    return result


def media(record: RadioMedia, kind: MediaKind) -> MediaAsset:
    if not record.id or record.premium_only:
        raise MediaSourceError("no_public_radiojavan_media")
    urls = (record.hq_link, record.link, record.lq_link)
    manifests = (record.hq_hls, record.hls_link, record.hls)
    artwork = record.photo_large or record.photo
    if not artwork or not public_path(artwork):
        artwork = None
    for url in (*urls, *manifests):
        if not url or not (path := public_path(url)):
            continue
        extension = PurePosixPath(path).suffix[1:].lower()
        manifest = None
        if extension == "m3u8" or (
            extension not in _EXTENSIONS[kind] and url in manifests
        ):
            manifest = ManifestFormat.HLS
            extension = "aac" if kind is MediaKind.AUDIO else "ts"
        elif extension not in _EXTENSIONS[kind]:
            continue
        return MediaAsset(
            url,
            kind,
            extension,
            title=record.song or record.title,
            duration_seconds=record.duration,
            manifest=manifest,
            artist=record.podcast_artist or record.artist,
            artwork_url=artwork,
            metadata=MediaMetadata(
                source_id=str(record.id),
                description=record.description,
                author=record.podcast_artist or record.artist,
                album=record.album.title
                if isinstance(record.album, RadioAlbum)
                else record.album,
                published_at=record.created_at,
                views=record.views
                if record.views is not None
                else record.plays,
                likes=record.likes,
                dislikes=record.dislikes,
                downloads=record.downloads,
            ),
        )
    raise MediaSourceError("no_public_radiojavan_media")

from yarl import URL

from src.shared.enums.manifests import ManifestFormat

_HLS_TYPES = {
    "application/mpegurl",
    "application/vnd.apple.mpegurl",
    "application/x-mpegurl",
    "audio/mpegurl",
    "audio/x-mpegurl",
    "video/vnd.mpegurl",
}
HTML_TYPES = frozenset({"text/html", "application/xhtml+xml"})


def manifest_format(url: URL, media_type: str) -> ManifestFormat | None:
    """Recognize a media manifest from its declared type or URL path."""
    if media_type in _HLS_TYPES:
        return ManifestFormat.HLS
    if media_type == "application/dash+xml":
        return ManifestFormat.DASH
    path = url.path.lower()
    if path.endswith(".m3u8"):
        return ManifestFormat.HLS
    if path.endswith(".mpd"):
        return ManifestFormat.DASH
    return None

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
        result = ManifestFormat.HLS
    elif media_type == "application/dash+xml":
        result = ManifestFormat.DASH
    else:
        path = url.path.lower()
        if path.endswith(".m3u8"):
            result = ManifestFormat.HLS
        elif path.endswith(".mpd"):
            result = ManifestFormat.DASH
        else:
            result = None
    return result

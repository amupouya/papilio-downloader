from io import StringIO

from yt_dlp import YoutubeDL
from yt_dlp.networking import Response
from yt_dlp.utils import DownloadError

from src.shared.infra.extraction.errors import ExtractionError
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.media.metadata import ProviderFacts
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.infra.ytdlp.transport import ExtractionTransport


class GuardedExtractor(YoutubeDL):
    def __init__(
        self, http: PublicHTTPClient, request: ExtractionRequest
    ) -> None:
        options = {
            "quiet": True,
            "noprogress": True,
            "skip_download": True,
            "noplaylist": not request.flat_playlist
            and request.max_entries == 1,
            "playlistend": request.max_entries + 1,
            "cachedir": False,
            "check_formats": False,
            "extractor_retries": 0,
            "js_runtimes": {"deno": {}},
            "remote_components": set(),
            "format": request.format,
            "format_sort": list(request.format_sort),
            "format_sort_force": bool(request.format_sort),
        }
        if request.flat_playlist:
            if request.extractor != "YoutubeTab":
                raise ExtractionError("invalid_extraction_request")
            options["extract_flat"] = "in_playlist"
        session = request.youtube_session
        if session is not None:
            if request.extractor != "Youtube" and not request.flat_playlist:
                raise ExtractionError("invalid_extraction_request")
            options["cookiefile"] = StringIO(session.get_secret_value())
        # The upstream constructor stub omits several supported options.
        super().__init__(options, auto_init=False)  # pyright: ignore[reportArgumentType]
        cookies = self.cookiejar if session is not None else None
        self.transport = ExtractionTransport(http, request, cookies=cookies)

    def urlopen(self, req: object) -> Response:
        """Send native requests through the guarded transport."""
        return self.transport.open(req, self.params.get("http_headers") or {})


_FIELDS = (
    "id",
    "title",
    "duration",
    "height",
    "filesize",
    "url",
    "ext",
    "format_id",
    "protocol",
    "acodec",
    "vcodec",
    "live_status",
    "has_drm",
    "_type",
    "artist",
    "uploader",
    "track",
    "thumbnail",
    "is_live",
    "availability",
)


def extract(
    http: PublicHTTPClient, request: ExtractionRequest
) -> dict[str, object]:
    with GuardedExtractor(http, request) as extractor:
        extractor.get_info_extractor(request.extractor)
        try:
            result = extractor.extract_info(
                request.url, download=False, ie_key=request.extractor
            )
        except DownloadError:
            unavailable = (
                "youtube_playlist_unavailable"
                if request.flat_playlist
                else "no_selected_format"
            )
            raise ExtractionError(
                extractor.transport.failure or unavailable
            ) from None
    if not isinstance(result, dict):
        raise ExtractionError("invalid_extraction_reply")
    metadata = dict(result)
    entries = metadata.get("entries")
    outcome: dict[str, object]
    if request.flat_playlist:
        if not isinstance(entries, (list, tuple)) or not entries:
            raise ExtractionError("incomplete_media_collection")
        outcome = {
            "has_more": len(entries) > request.max_entries,
            "items": [
                {"video_id": entry.get("id"), "url": entry.get("url")}
                if isinstance(entry, dict)
                else {"video_id": None}
                for entry in entries[: request.max_entries]
            ],
        }
    elif entries is None:
        outcome = _project(metadata)
        available = metadata.get("formats")
        if request.include_formats and isinstance(available, list):
            outcome["available_formats"] = [
                _project(item)
                for item in available[-128:]
                if isinstance(item, dict)
            ]
        formats = metadata.get("requested_formats")
        if (
            request.extractor == "Youtube"
            and isinstance(formats, list)
            and len(formats) == 2
        ):
            first, second = formats
            if isinstance(first, dict) and isinstance(second, dict):
                outcome["requested_formats"] = [
                    _project(first),
                    _project(second),
                ]
    else:
        if not isinstance(entries, (list, tuple)):
            raise ExtractionError("invalid_extraction_reply")
        if len(entries) > request.max_entries:
            raise ExtractionError("media_collection_too_large")
        if not entries or not all(
            isinstance(entry, dict) and entry.get("url") for entry in entries
        ):
            raise ExtractionError("incomplete_media_collection")
        outcome = {"items": [_project(entry) for entry in entries]}
    return outcome


def _project(metadata: dict[str, object]) -> dict[str, object]:
    result = {key: metadata[key] for key in _FIELDS if key in metadata}
    result.update(ProviderFacts.select(metadata))
    headers = metadata.get("http_headers")
    if isinstance(headers, dict) and isinstance(
        user_agent := headers.get("User-Agent"), str
    ):
        result["http_headers"] = {"User-Agent": user_agent}
    return result

from yt_dlp import YoutubeDL
from yt_dlp.networking import Response
from yt_dlp.utils import DownloadError

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.ytdlp.errors import ExtractionError
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.infra.ytdlp.transport import ExtractionTransport


class GuardedExtractor(YoutubeDL):
    def __init__(
        self, http: PublicHTTPClient, request: ExtractionRequest
    ) -> None:
        self.transport = ExtractionTransport(http, request)
        options = {
            "quiet": True,
            "noprogress": True,
            "skip_download": True,
            "noplaylist": True,
            "cachedir": False,
            "check_formats": False,
            "extractor_retries": 0,
            "js_runtimes": {"deno": {}},
            "remote_components": set(),
            "format": request.format,
            "format_sort": list(request.format_sort),
            "format_sort_force": bool(request.format_sort),
        }
        # The upstream constructor stub omits several supported options.
        super().__init__(options, auto_init=False)  # pyright: ignore[reportArgumentType]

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
    "protocol",
    "acodec",
    "vcodec",
    "live_status",
    "has_drm",
    "_type",
    "http_headers",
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
            raise ExtractionError(
                extractor.transport.failure or "no_selected_format"
            ) from None
    if not isinstance(result, dict):
        raise ExtractionError("invalid_extraction_reply")
    metadata = dict(result)
    return {key: metadata[key] for key in _FIELDS if key in metadata}

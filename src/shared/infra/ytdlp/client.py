from json import dumps

from src.shared.infra.extraction.process import ExtractorProcess
from src.shared.infra.ytdlp.schemas import ExtractionRequest

_WORKER = "src.shared.infra.ytdlp.worker"


class YTDLP:
    def __init__(self, process: ExtractorProcess | None = None) -> None:
        self.process = process if process is not None else ExtractorProcess()

    async def extract(self, request: ExtractionRequest) -> dict[str, object]:
        """Read selected metadata using the guarded yt-dlp worker."""
        payload = request.model_dump(mode="json")
        if request.youtube_session is not None:
            payload["youtube_session"] = (
                request.youtube_session.get_secret_value()
            )
        result = await self.process.exchange(_WORKER, dumps(payload))
        return result

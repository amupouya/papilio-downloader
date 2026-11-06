"""A bounded extraction use case; this process cannot bill or deliver jobs."""

import base64
from urllib.parse import urlsplit

from pydantic import SecretBytes

from downloader_contracts.engine import ExtractionRequest
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.interfaces import ExtractorEngine, Progress


class EdgeExtraction:
    def __init__(self, engine: ExtractorEngine):
        self.engine = engine

    def ready(self) -> bool:
        return True

    async def execute(self, request: ExtractionRequest, progress: Progress):
        host = (urlsplit(request.url).hostname or "").lower().rstrip(".")
        if not any(
            host == name or host.endswith("." + name)
            for name in (
                "youtube.com",
                "youtu.be",
                "spotify.com",
                "spotify.link",
            )
        ):
            raise TransferFailed("unsupported_source")
        cookies = None
        if request.cookies is not None:
            raw = base64.b64decode(request.cookies, validate=True)
            if len(raw) > 1_000_000:
                raise TransferFailed("source_auth_unavailable")
            cookies = SecretBytes(raw)
        result = await self.engine.download(
            str(request.id),
            str(request.token),
            request.url,
            progress,
            cookies,
            **(
                {"profile": request.profile}
                if request.profile.value != "auto"
                else {}
            ),
        )
        return result

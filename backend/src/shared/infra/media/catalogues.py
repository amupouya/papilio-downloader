from src.shared.infra.extraction.errors import ExtractionError
from src.shared.infra.gallerydl.client import GalleryDL
from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.infra.ytdlp.client import YTDLP
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class GalleryCatalogue:
    def __init__(self, engine: GalleryDL) -> None:
        self.engine = engine

    async def read(
        self, request: GalleryRequest, *, media_hosts: tuple[str, ...]
    ) -> MediaCollection:
        """Resolve every media member in the native gallery order."""
        try:
            raw = await self.engine.extract(request)
        except ExtractionError as error:
            raise MediaSourceError(str(error)) from None
        return MediaSourceMapper.collection(raw, hosts=media_hosts)


class NativeCatalogue:
    def __init__(self, engine: YTDLP) -> None:
        self.engine = engine

    async def read(
        self, request: ExtractionRequest, *, media_hosts: tuple[str, ...]
    ) -> MediaCollection:
        """Read selected complete source formats from the native extractor."""
        try:
            raw = await self.engine.extract(request)
        except ExtractionError as error:
            raise MediaSourceError(str(error)) from None
        return MediaSourceMapper.collection(raw, hosts=media_hosts)

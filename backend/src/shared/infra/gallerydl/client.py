from src.shared.infra.extraction.process import ExtractorProcess
from src.shared.infra.gallerydl.schemas import GalleryRequest


class GalleryDL:
    def __init__(self, process: ExtractorProcess) -> None:
        self.process = process

    async def extract(self, request: GalleryRequest) -> dict[str, object]:
        """Resolve ordered source media through the gallery-dl worker."""
        result = await self.process.exchange(
            "src.shared.infra.gallerydl.worker", request.model_dump_json()
        )
        return result

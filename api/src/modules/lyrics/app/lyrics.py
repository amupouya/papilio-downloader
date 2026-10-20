from downloader_contracts.music import LyricsQuery, LyricsView
from src.modules.lyrics.domain.identity import same_credit
from src.modules.lyrics.interfaces import LyricsCatalogue


class LyricsLookup:
    def __init__(self, catalogue: LyricsCatalogue):
        self.catalogue = catalogue

    async def get(self, query: LyricsQuery) -> LyricsView:
        value = await self.catalogue.get(query)
        if value.status == "found" and (
            not same_credit(query.title, value.title)
            or not same_credit(query.artist, value.artist)
            or not (value.text or value.instrumental)
        ):
            return LyricsView(
                title=query.title, artist=query.artist, status="not_found"
            )
        return value

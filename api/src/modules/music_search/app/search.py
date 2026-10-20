import asyncio

from downloader_contracts.music import MusicResults, MusicTrack
from src.modules.music_search.interfaces import MusicCatalogue


class MusicSearch:
    def __init__(self, apple: MusicCatalogue, musicbrainz: MusicCatalogue):
        self.apple, self.musicbrainz = apple, musicbrainz

    async def search(self, query: str) -> MusicResults:
        query = " ".join(query.split())[:200]
        if len(query) < 2:
            raise ValueError("music_query_required")
        values = await asyncio.gather(
            self.apple.search(query),
            self.musicbrainz.search(query),
            return_exceptions=True,
        )
        tracks: list[MusicTrack] = []
        seen = set()
        unavailable = []
        for name, value in zip(("itunes", "musicbrainz"), values, strict=True):
            if isinstance(value, BaseException):
                unavailable.append(name)
                continue
            for track in value:
                identity = (
                    track.isrc or "",
                    track.title.casefold(),
                    track.artist.casefold(),
                )
                if identity not in seen:
                    tracks.append(track)
                    seen.add(identity)
        return MusicResults(tracks=tracks[:10], unavailable=unavailable)

from dishka import Provider, Scope, provide

from src.modules.lyrics.app.lyrics import LyricsLookup
from src.modules.lyrics.infra.lrclib import LRCLib
from src.modules.lyrics.interfaces import ILyrics, LyricsCatalogue


class LyricsProvider(Provider):
    scope = Scope.APP
    catalogue = provide(LRCLib, provides=LyricsCatalogue)
    lyrics = provide(LyricsLookup, provides=ILyrics)

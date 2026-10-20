from dishka import Provider, Scope, provide

from src.modules.music_search.app.search import MusicSearch
from src.modules.music_search.infra.catalogues import (
    AppleCatalogue,
    MusicBrainzCatalogue,
)
from src.modules.music_search.interfaces import IMusicSearch


class MusicSearchProvider(Provider):
    scope = Scope.APP
    apple = provide(AppleCatalogue)
    musicbrainz = provide(MusicBrainzCatalogue)

    @provide(provides=IMusicSearch)
    def search(
        self, apple: AppleCatalogue, musicbrainz: MusicBrainzCatalogue
    ) -> MusicSearch:
        return MusicSearch(apple, musicbrainz)

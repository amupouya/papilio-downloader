from dishka import Provider, Scope, provide

from src.apps.channels.instagram.highlights.app.interfaces.catalogues import (
    IHighlightsCatalogue,
)
from src.apps.channels.instagram.highlights.app.interfaces.queries import (
    IInstagramHighlights,
)
from src.apps.channels.instagram.highlights.app.queries.media import (
    InstagramHighlights,
)
from src.apps.channels.instagram.highlights.infra.catalogues.media import (
    HighlightsCatalogue,
)


class InstagramHighlightsProvider(Provider):
    catalogue = provide(
        HighlightsCatalogue, provides=IHighlightsCatalogue, scope=Scope.APP
    )
    queries = provide(
        InstagramHighlights, provides=IInstagramHighlights, scope=Scope.APP
    )

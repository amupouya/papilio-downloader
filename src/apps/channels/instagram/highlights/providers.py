from dishka import Provider, Scope, provide

from src.apps.channels.instagram.highlights.app.interfaces.queries import (
    IInstagramHighlights,
)
from src.apps.channels.instagram.highlights.app.queries.media import (
    InstagramHighlights,
)


class InstagramHighlightsProvider(Provider):
    queries = provide(
        InstagramHighlights, provides=IInstagramHighlights, scope=Scope.APP
    )

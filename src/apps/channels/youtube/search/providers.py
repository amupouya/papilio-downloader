from dishka import Provider, Scope, provide

from src.apps.channels.youtube.search.app.interfaces.queries import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.infra.http.client import YouTubeSearch


class YouTubeSearchProvider(Provider):
    scope = Scope.APP

    search = provide(YouTubeSearch, provides=IYouTubeSearch)

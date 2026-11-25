from dishka import Provider, Scope, provide

from src.apps.channels.spotify.matching.app.interfaces.queries import (
    ISpotifyMatching,
)
from src.apps.channels.spotify.matching.app.queries.recordings import (
    SpotifyMatching,
)
from src.apps.channels.spotify.matching.app.queries.youtube import (
    YouTubeMatches,
)


class SpotifyMatchingProvider(Provider):
    scope = Scope.APP
    youtube = provide(YouTubeMatches)
    matches = provide(SpotifyMatching, provides=ISpotifyMatching)

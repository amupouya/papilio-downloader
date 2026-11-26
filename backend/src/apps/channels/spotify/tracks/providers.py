from dishka import Provider, Scope, provide

from src.apps.channels.spotify.tracks.app.interfaces.gateways import (
    ISpotifyTrackGateway,
)
from src.apps.channels.spotify.tracks.app.interfaces.matching import (
    ISpotifyMatching,
)
from src.apps.channels.spotify.tracks.app.interfaces.queries import (
    ISpotifyTracks,
)
from src.apps.channels.spotify.tracks.app.queries.matching import (
    SpotifyMatching,
)
from src.apps.channels.spotify.tracks.app.queries.records import SpotifyTracks
from src.apps.channels.spotify.tracks.app.queries.youtube import (
    YouTubeMatches,
)
from src.apps.channels.spotify.tracks.infra.http.client import (
    SpotifyTrackGateway,
)


class SpotifyTracksProvider(Provider):
    scope = Scope.APP

    gateway = provide(SpotifyTrackGateway, provides=ISpotifyTrackGateway)
    tracks = provide(SpotifyTracks, provides=ISpotifyTracks)
    youtube = provide(YouTubeMatches)
    matches = provide(SpotifyMatching, provides=ISpotifyMatching)

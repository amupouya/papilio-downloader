from dishka import Provider, Scope, provide

from src.apps.channels.spotify.tracks.app.interfaces.gateways import (
    ISpotifyTrackGateway,
)
from src.apps.channels.spotify.tracks.app.interfaces.matching import (
    ISpotifyMatching,
)
from src.apps.channels.spotify.tracks.app.interfaces.reads import (
    ISpotifyTracks,
)
from src.apps.channels.spotify.tracks.app.services.matching import (
    SpotifyMatching,
)
from src.apps.channels.spotify.tracks.app.services.reader import SpotifyTracks
from src.apps.channels.spotify.tracks.app.services.youtube import (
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

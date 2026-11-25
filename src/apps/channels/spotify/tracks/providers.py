from dishka import Provider, Scope, provide

from src.apps.channels.spotify.tracks.app.interfaces.queries import (
    ISpotifyTracks,
)
from src.apps.channels.spotify.tracks.app.queries.records import SpotifyTracks


class SpotifyTracksProvider(Provider):
    tracks = provide(SpotifyTracks, provides=ISpotifyTracks, scope=Scope.APP)

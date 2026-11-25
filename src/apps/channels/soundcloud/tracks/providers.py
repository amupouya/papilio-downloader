from dishka import Provider, Scope, provide

from src.apps.channels.soundcloud.tracks.app.interfaces.catalogues import (
    ISoundCloudCatalogue,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.queries import (
    ISoundCloudTracks,
)
from src.apps.channels.soundcloud.tracks.app.queries.media import (
    SoundCloudTracks,
)
from src.apps.channels.soundcloud.tracks.infra.catalogues.media import (
    SoundCloudCatalogue,
)


class SoundCloudTracksProvider(Provider):
    scope = Scope.APP

    catalogue = provide(SoundCloudCatalogue, provides=ISoundCloudCatalogue)
    queries = provide(SoundCloudTracks, provides=ISoundCloudTracks)

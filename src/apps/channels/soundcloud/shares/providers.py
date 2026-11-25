from dishka import Provider, Scope, provide

from src.apps.channels.soundcloud.shares.app.interfaces.queries import (
    ISoundCloudShares,
)
from src.apps.channels.soundcloud.shares.app.queries.links import (
    SoundCloudShares,
)


class SoundCloudSharesProvider(Provider):
    queries = provide(
        SoundCloudShares, provides=ISoundCloudShares, scope=Scope.APP
    )

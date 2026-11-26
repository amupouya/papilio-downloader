from dishka import Provider, Scope, provide

from src.apps.channels.soundcloud.shares.app.interfaces.links import (
    ISoundCloudShareLinks,
)
from src.apps.channels.soundcloud.shares.app.interfaces.queries import (
    ISoundCloudShares,
)
from src.apps.channels.soundcloud.shares.app.queries.links import (
    SoundCloudShares,
)
from src.apps.channels.soundcloud.shares.infra.http.links import (
    SoundCloudShareLinks,
)


class SoundCloudSharesProvider(Provider):
    links = provide(
        SoundCloudShareLinks, provides=ISoundCloudShareLinks, scope=Scope.APP
    )
    queries = provide(
        SoundCloudShares, provides=ISoundCloudShares, scope=Scope.APP
    )

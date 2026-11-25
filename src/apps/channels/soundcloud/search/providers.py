from dishka import Provider, Scope, provide

from src.apps.channels.soundcloud.search.app.interfaces.gateway import (
    ISoundCloudSearchGateway,
)
from src.apps.channels.soundcloud.search.app.interfaces.queries import (
    ISoundCloudSearch,
)
from src.apps.channels.soundcloud.search.app.queries.pages import (
    SoundCloudSearch,
)
from src.apps.channels.soundcloud.search.infra.http.client import (
    SoundCloudSearchGateway,
)
from src.apps.channels.soundcloud.search.infra.http.identity import (
    SoundCloudIdentity,
)


class SoundCloudSearchProvider(Provider):
    scope = Scope.APP
    identity = provide(SoundCloudIdentity)
    gateway = provide(
        SoundCloudSearchGateway, provides=ISoundCloudSearchGateway
    )
    search = provide(SoundCloudSearch, provides=ISoundCloudSearch)
